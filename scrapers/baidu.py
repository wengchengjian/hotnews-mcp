import json
import re
from .base import BaseScraper, HotItem


class BaiduScraper(BaseScraper):
    PLATFORM = "baidu"
    PLATFORM_NAME = "百度热搜"
    DEFAULT_URL = "https://top.baidu.com/board?tab=realtime"
    
    def parse(self, html: str) -> list[HotItem]:
        items = []
        
        # 百度热搜数据在 <!--s-data:{...}--> 中
        match = re.search(r'<!--s-data:(.*?)-->', html, re.DOTALL)
        if not match:
            return items
        
        try:
            data = json.loads(match.group(1))
        except json.JSONDecodeError as e:
            self.logger.debug(f"解析百度 JSON 失败: {e}")
            return items
        
        # 提取 cards 中的热搜列表（兼容两种结构：顶层或 data 嵌套）
        cards = data.get("cards", [])
        if not cards and "data" in data:
            cards = data["data"].get("cards", [])
        for card in cards:
            content_list = card.get("content", [])
            for content_item in content_list:
                # content 可能是嵌套结构
                inner = content_item.get("content", [content_item])
                for idx, item_data in enumerate(inner):
                    word = item_data.get("word", "")
                    if not word:
                        continue
                    
                    url = item_data.get("url", "")
                    hot_score = item_data.get("hotScore", "")
                    hot_tag = item_data.get("hotTag", "")
                    index = item_data.get("index", idx)
                    is_top = item_data.get("isTop", False)
                    
                    # 解析标签
                    tag = None
                    if is_top:
                        tag = "置顶"
                        index = 0
                    elif hot_tag == "1":
                        tag = "热"
                    elif hot_tag == "2":
                        tag = "新"
                    elif hot_tag == "3":
                        tag = "沸"
                    
                    heat_value = None
                    if isinstance(hot_score, (int, float)):
                        heat_value = int(hot_score)
                    elif isinstance(hot_score, str) and hot_score.isdigit():
                        heat_value = int(hot_score)
                    
                    items.append(HotItem(
                        platform=self.PLATFORM,
                        rank=index if isinstance(index, int) else idx + 1,
                        title=word,
                        url=url,
                        heat=str(hot_score) if hot_score else "",
                        heat_value=heat_value,
                        tag=tag,
                    ))
        
        return items
