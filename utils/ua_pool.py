import random
from typing import Optional

try:
    from fake_useragent import UserAgent
    _HAS_FAKE_UA = True
except ImportError:
    _HAS_FAKE_UA = False


class UAPool:
    """User-Agent 池，优先从 fake-useragent 获取，降级到内置列表"""
    
    FALLBACK_UAS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:126.0) Gecko/20100101 Firefox/126.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 Edg/124.0.0.0",
    ]
    
    def __init__(self, extra_uas: Optional[list] = None):
        self._ua = UserAgent() if _HAS_FAKE_UA else None
        self._fallback = list(extra_uas or self.FALLBACK_UAS)
    
    def random(self) -> str:
        """返回随机 User-Agent"""
        if self._ua:
            try:
                return self._ua.random
            except Exception:
                pass
        return random.choice(self._fallback)
    
    def desktop(self) -> str:
        """返回桌面端 User-Agent（用于需要桌面版页面的场景）"""
        desktop_uas = [ua for ua in self._fallback 
                       if "Mobile" not in ua and "Android" not in ua and "iPhone" not in ua]
        if desktop_uas:
            return random.choice(desktop_uas)
        return self._fallback[0]
