import asyncio
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, asdict, field
from datetime import datetime
from typing import Optional

from bs4 import BeautifulSoup

from utils import HttpClient, UAPool, get_logger


@dataclass
class HotItem:
    """统一热搜条目格式"""
    platform: str          # 平台标识
    rank: int              # 排名
    title: str             # 标题
    url: str               # 链接
    heat: Optional[str] = None       # 热度值（原始字符串）
    heat_value: Optional[int] = None # 热度数值（可选）
    tag: Optional[str] = None        # 标签（热/新/沸等）
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> dict:
        return asdict(self)



class _BrowserManager:
    """单例浏览器管理器，复用 Playwright 实例避免重复启动开销"""
    def __init__(self):
        self._playwright = None
        self._browser = None
        self._ref_count = 0
        self._lock = asyncio.Lock()
    
    async def acquire(self):
        async with self._lock:
            if self._browser is None:
                from playwright.async_api import async_playwright
                self._playwright = await async_playwright().start()
                self._browser = await self._playwright.chromium.launch(headless=True)
            self._ref_count += 1
            return self._browser
    
    async def release(self):
        async with self._lock:
            self._ref_count -= 1
            if self._ref_count <= 0:
                if self._browser:
                    await self._browser.close()
                    self._browser = None
                if self._playwright:
                    await self._playwright.stop()
                    self._playwright = None
                self._ref_count = 0

_browser_manager = _BrowserManager()

class BaseScraper(ABC):
    """爬虫基类，所有平台解析器继承此类"""
    
    PLATFORM: str = ""     # 平台标识，子类必须覆盖
    PLATFORM_NAME: str = "" # 平台中文名
    DEFAULT_URL: str = ""  # 默认抓取地址
    
    def __init__(self, config: dict, http_client: HttpClient):
        self.config = config
        self.http = http_client
        self.url = config.get("url", self.DEFAULT_URL)
        self.method = config.get("method", "http")
        self.logger = get_logger(f"scraper.{self.PLATFORM}")
    
    async def fetch(self) -> list[HotItem]:
        """抓取入口，带错误隔离"""
        try:
            self.logger.info(f"开始抓取 {self.PLATFORM_NAME} ({self.url})")
            
            final_url = ""
            if self.method == "browser":
                result = await self._fetch_with_browser()
                if result is None:
                    self.logger.warning(f"{self.PLATFORM_NAME} 浏览器返回空内容")
                    return []
                html, final_url = result
            else:
                html = await self._fetch_with_http()
            
            if not html:
                self.logger.warning(f"{self.PLATFORM_NAME} 返回空内容")
                return []
            
            # 检测验证码页面
            if self._is_captcha_page(html, final_url=final_url):
                self.logger.error(f"{self.PLATFORM_NAME} 触发验证码，跳过本次抓取")
                return []
            
            items = self.parse(html)
            self.logger.info(f"{self.PLATFORM_NAME} 抓取成功，共 {len(items)} 条")
            return items
            
        except Exception as e:
            self.logger.error(f"{self.PLATFORM_NAME} 抓取失败: {type(e).__name__}: {e}", exc_info=True)
            return []
    
    async def _fetch_with_http(self) -> Optional[str]:
        """HTTP 方式抓取"""
        resp = await self.http.get(self.url)
        return resp.text
    
    async def _fetch_with_browser(self) -> Optional[tuple]:
        """Playwright 浏览器方式抓取，复用全局浏览器实例"""
        try:
            browser = await _browser_manager.acquire()
            try:
                context = await browser.new_context(
                    user_agent=self.http.ua_pool.desktop(),  # 浏览器模式强制桌面 UA，避免返回移动端页面
                    viewport={"width": 1920, "height": 1080},
                )
                page = await context.new_page()
                
                # 屏蔽图片/字体等非必要资源
                await page.route("**/*.{png,jpg,jpeg,gif,svg,ico,woff,woff2}", 
                                 lambda route: route.abort())
                
                await page.goto(self.url, wait_until="networkidle", timeout=30000)
                await page.wait_for_timeout(3000)  # 等待 JS 动态渲染完成
                
                html = await page.content()
                final_url = page.url
                return html, final_url
            except Exception as e:
                self.logger.error(f"浏览器抓取异常: {type(e).__name__}: {e}")
                return None
            finally:
                await context.close()
                await _browser_manager.release()
        except ImportError:
            self.logger.warning("playwright 未安装，降级为 HTTP 方式")
            return await self._fetch_with_http()

    def _is_captcha_page(self, html: str, final_url: str = "") -> bool:
        """检测是否为验证码/登录拦截页面"""
        captcha_patterns = [
            r"验证码", r"captcha", r"verify", r"人机验证",
            r"sec\.weibo\.com", r"passport\.weibo\.com",
            r"verify\.zhihu\.com", r"login\.zhihu\.com",
            r"passport\.douyin\.com", r"accounts\.douyin\.com",
            r"passport\.bilibili\.com",
        ]
        lower = html.lower()
        # 检查 HTML 内容
        if any(re.search(p, lower) for p in captcha_patterns):
            return True
        # 检查最终跳转 URL（浏览器模式下更可靠）
        if final_url:
            url_lower = final_url.lower()
            url_indicators = ["passport", "login", "verify", "captcha", "signin"]
            if any(ind in url_lower for ind in url_indicators):
                return True
        return False
    
    @abstractmethod
    def parse(self, html: str) -> list[HotItem]:
        """解析 HTML，返回 HotItem 列表，子类必须实现"""
        ...
    
    def _soup(self, html: str) -> BeautifulSoup:
        return BeautifulSoup(html, "lxml")
