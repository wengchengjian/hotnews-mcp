import json
import re
from .base import BaseScraper, HotItem


class ZhihuScraper(BaseScraper):
    PLATFORM = "zhihu"
    PLATFORM_NAME = "知乎热榜"
    DEFAULT_URL = "https://www.zhihu.com/hot"
    
    # 知乎热搜 API（无需登录）
    API_URL = "https://www.zhihu.com/api/v4/search/top_search"
    
    async def fetch(self) -> list[HotItem]:
        """覆写 fetch，优先使用 API"""
        try:
            self.logger.info(f"开始抓取 {self.PLATFORM_NAME} (API)")
            
            headers = {"Referer": "https://www.zhihu.com/"}
            resp = await self.http.get(self.API_URL, headers=headers)
            data = resp.json()
            
            items = []
            words = data.get("top_search", {}).get("words", [])
            for idx, word_data in enumerate(words, 1):
                query = word_data.get("query", "") or word_data.get("display_query", "")
                if query:
                    url = f"https://www.zhihu.com/search?q={query}&type=content"
                    items.append(HotItem(
                        platform=self.PLATFORM,
                        rank=idx,
                        title=query,
                        url=url,
                    ))
            
            if items:
                self.logger.info(f"{self.PLATFORM_NAME} API 抓取成功，共 {len(items)} 条")
                return items
            
            # API 无数据，降级到页面解析
            return await super().fetch()
            
        except Exception as e:
            self.logger.error(f"{self.PLATFORM_NAME} API 抓取失败: {e}")
            return await super().fetch()
    
    def parse(self, html: str) -> list[HotItem]:
        """页面解析（降级方案）"""
        items = []
        
        # 尝试从 SSR 数据提取
        match = re.search(r'<script id="js-initialData"\s*type="text/json">(.*?)</script>', html, re.DOTALL)
        if match:
            try:
                data = json.loads(match.group(1))
                hot_list = data.get("initialState", {}).get("topstory", {}).get("hotList", [])
                for idx, item_data in enumerate(hot_list, 1):
                    target = item_data.get("target", {})
                    title = target.get("titleArea", {}).get("text", "")
                    url = target.get("link", {}).get("url", "")
                    heat = target.get("metricsArea", {}).get("text", "")
                    
                    if title:
                        items.append(HotItem(
                            platform=self.PLATFORM,
                            rank=idx,
                            title=title,
                            url=url,
                            heat=heat,
                        ))
                if items:
                    return items
            except (json.JSONDecodeError, KeyError) as e:
                self.logger.debug(f"解析知乎 JSON 失败: {e}")
        
        # 降级：DOM 解析
        soup = self._soup(html)
        hot_items = soup.select(".HotList-item, .HotItem")
        for idx, item in enumerate(hot_items, 1):
            title_el = item.select_one(".HotList-itemTitle, .HotItem-title")
            if not title_el:
                continue
            title = title_el.get_text(strip=True)
            link_el = item.select_one("a")
            url = link_el.get("href", "") if link_el else ""
            if url and not url.startswith("http"):
                url = f"https://www.zhihu.com{url}"
            
            metrics_el = item.select_one(".HotList-itemMetrics, .HotItem-metrics")
            heat = metrics_el.get_text(strip=True) if metrics_el else ""
            
            items.append(HotItem(
                platform=self.PLATFORM,
                rank=idx,
                title=title,
                url=url,
                heat=heat,
            ))
        
        return items
