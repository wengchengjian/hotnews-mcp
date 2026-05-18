import json
import re
from .base import BaseScraper, HotItem


class DouyinScraper(BaseScraper):
    PLATFORM = "douyin"
    PLATFORM_NAME = "抖音热点"
    DEFAULT_URL = "https://www.douyin.com/hot"
    
    # 抖音热搜 API
    API_URL = "https://www.iesdouyin.com/web/api/v2/hotsearch/billboard/word/"
    API_URL_V2 = "https://www.douyin.com/aweme/v1/web/hot/search/list/"
    
    async def fetch(self) -> list[HotItem]:
        """覆写 fetch，优先使用 API"""
        try:
            self.logger.info(f"开始抓取 {self.PLATFORM_NAME} (API)")
            
            # 尝试 v2 API
            headers = {
                "Referer": "https://www.douyin.com/",
                "Cookie": "ttwid=1",
            }
            resp = await self.http.get(self.API_URL_V2, headers=headers)
            data = resp.json()
            
            items = []
            trending_list = data.get("data", {}).get("trending_list", [])
            if trending_list:
                for idx, item_data in enumerate(trending_list, 1):
                    word = item_data.get("word", "")
                    if not word:
                        # 尝试从 sentence 结构获取
                        word = item_data.get("sentence", {}).get("text", "")
                    
                    hot_value = item_data.get("hot_value", 0)
                    label = item_data.get("label", 0)
                    
                    tag = None
                    if label == 1:
                        tag = "热"
                    elif label == 2:
                        tag = "新"
                    elif label == 3:
                        tag = "沸"
                    
                    if word:
                        items.append(HotItem(
                            platform=self.PLATFORM,
                            rank=idx,
                            title=word,
                            url=f"https://www.douyin.com/search/{word}",
                            heat=str(hot_value),
                            heat_value=int(hot_value) if hot_value else None,
                            tag=tag,
                        ))
            
            if items:
                self.logger.info(f"{self.PLATFORM_NAME} API 抓取成功，共 {len(items)} 条")
                return items
            
            # v2 无数据，尝试 v1 API
            resp = await self.http.get(self.API_URL, headers=headers)
            data = resp.json()
            
            word_list = data.get("word_list", [])
            for idx, item_data in enumerate(word_list, 1):
                word = item_data.get("word", "")
                hot_value = item_data.get("hot_value", 0)
                label = item_data.get("label", 0)
                
                tag = None
                if label == 1:
                    tag = "热"
                elif label == 2:
                    tag = "新"
                elif label == 3:
                    tag = "沸"
                
                if word:
                    items.append(HotItem(
                        platform=self.PLATFORM,
                        rank=idx,
                        title=word,
                        url=f"https://www.douyin.com/search/{word}",
                        heat=str(hot_value),
                        heat_value=int(hot_value) if hot_value else None,
                        tag=tag,
                    ))
            
            if items:
                self.logger.info(f"{self.PLATFORM_NAME} API v1 抓取成功，共 {len(items)} 条")
                return items
            
            # API 都无数据，降级到页面解析
            return await super().fetch()
            
        except Exception as e:
            self.logger.error(f"{self.PLATFORM_NAME} API 抓取失败: {e}")
            return await super().fetch()
    
    def parse(self, html: str) -> list[HotItem]:
        """页面解析（降级方案）"""
        items = []
        
        # 尝试从 RENDER_DATA 提取
        match = re.search(r'<script\s+id="RENDER_DATA"\s+type="application/json">(.*?)</script>', html, re.DOTALL)
        if match:
            try:
                from urllib.parse import unquote
                raw = unquote(match.group(1))
                data = json.loads(raw)
                
                # 遍历找到热搜列表
                hot_list = None
                for key, val in data.items():
                    if isinstance(val, dict):
                        for sub_key, sub_val in val.items():
                            if isinstance(sub_val, dict) and "trending_list" in sub_val:
                                hot_list = sub_val["trending_list"]
                                break
                        if hot_list:
                            break
                
                if hot_list:
                    for idx, item_data in enumerate(hot_list, 1):
                        word = item_data.get("word", "")
                        if not word:
                            continue
                        
                        hot_value = item_data.get("hot_value", 0)
                        label = item_data.get("label", 0)
                        
                        tag = None
                        if label == 1:
                            tag = "热"
                        elif label == 2:
                            tag = "新"
                        elif label == 3:
                            tag = "沸"
                        
                        items.append(HotItem(
                            platform=self.PLATFORM,
                            rank=idx,
                            title=word,
                            url=f"https://www.douyin.com/search/{word}",
                            heat=str(hot_value),
                            heat_value=int(hot_value) if hot_value else None,
                            tag=tag,
                        ))
                    if items:
                        return items
            except (json.JSONDecodeError, KeyError, Exception) as e:
                self.logger.debug(f"解析抖音 JSON 失败: {e}")
        
        # 降级：DOM 解析
        soup = self._soup(html)
        hot_items = soup.select("[class*='hot-item'], [class*='HotItem']")
        for idx, item in enumerate(hot_items, 1):
            title_el = item.select_one("[class*='title'], [class*='word']")
            if not title_el:
                continue
            title = title_el.get_text(strip=True)
            heat_el = item.select_one("[class*='hot-value'], [class*='heat']")
            heat = heat_el.get_text(strip=True) if heat_el else ""
            
            items.append(HotItem(
                platform=self.PLATFORM,
                rank=idx,
                title=title,
                url=f"https://www.douyin.com/search/{title}",
                heat=heat,
            ))
        
        return items
