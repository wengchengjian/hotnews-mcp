from .base import BaseScraper, HotItem
from .weibo import WeiboScraper
from .zhihu import ZhihuScraper
from .baidu import BaiduScraper
from .douyin import DouyinScraper
from .bilibili import BilibiliScraper
from .douban import DoubanScraper

# 解析器注册表：config.yaml 中的 parser 字段对应这里的 key
SCRAPER_REGISTRY = {
    "weibo": WeiboScraper,
    "zhihu": ZhihuScraper,
    "baidu": BaiduScraper,
    "douyin": DouyinScraper,
    "bilibili": BilibiliScraper,
    "douban": DoubanScraper,
}

__all__ = [
    "BaseScraper", "HotItem", "SCRAPER_REGISTRY",
    "WeiboScraper", "ZhihuScraper", "BaiduScraper",
    "DouyinScraper", "BilibiliScraper", "DoubanScraper",
]
