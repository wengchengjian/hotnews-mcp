import asyncio
import httpx
from typing import Optional
from .ua_pool import UAPool
from .logger import get_logger

logger = get_logger("http_client")


class HttpClient:
    """带反爬处理的 HTTP 客户端"""
    
    def __init__(
        self,
        timeout: float = 15,
        max_retries: int = 3,
        retry_base_delay: float = 2,
        request_interval: tuple = (1, 3),
        ua_pool: Optional[UAPool] = None,
    ):
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_base_delay = retry_base_delay
        self.request_interval = request_interval
        self.ua_pool = ua_pool or UAPool()
        self._last_request_time = 0
        self._client: Optional[httpx.AsyncClient] = None
    

    def _get_client(self) -> httpx.AsyncClient:
        """复用 httpx 客户端实例，避免重复创建连接池"""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=self.timeout,
                follow_redirects=True,
                limits=httpx.Limits(max_connections=10, max_keepalive_connections=5),
            )
        return self._client

    async def close(self):
        """关闭底层 HTTP 客户端"""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    async def _throttle(self):
        """请求节流，避免过于频繁"""
        import random
        now = asyncio.get_event_loop().time()
        elapsed = now - self._last_request_time
        interval = random.uniform(*self.request_interval)
        if elapsed < interval:
            await asyncio.sleep(interval - elapsed)
        self._last_request_time = asyncio.get_event_loop().time()
    
    async def get(
        self,
        url: str,
        headers: Optional[dict] = None,
        cookies: Optional[dict] = None,
        follow_redirects: bool = True,
    ) -> httpx.Response:
        """带重试和指数退避的 GET 请求"""
        await self._throttle()
        
        _headers = {
            "User-Agent": self.ua_pool.random(),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Connection": "keep-alive",
            # 不设置 Accept-Encoding，让 httpx 自动处理解压
        }
        if headers:
            _headers.update(headers)
        
        last_error = None
        client = self._get_client()
        for attempt in range(self.max_retries):
            try:
                resp = await client.get(url, headers=_headers, cookies=cookies)
                resp.raise_for_status()
                return resp
            except (httpx.HTTPStatusError, httpx.RequestError, httpx.TimeoutException) as e:
                last_error = e
                delay = self.retry_base_delay * (2 ** attempt)
                logger.warning(
                    f"请求失败 (attempt {attempt + 1}/{self.max_retries}): "
                    f"{url} -> {type(e).__name__}: {e}, {delay}s 后重试"
                )
                await asyncio.sleep(delay)
        
        raise last_error
