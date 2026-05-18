import json
import re
from .base import BaseScraper, HotItem


class DoubanScraper(BaseScraper):
    PLATFORM = "douban"
    PLATFORM_NAME = "豆瓣热榜"
    DEFAULT_URL = "https://movie.douban.com/chart"
    
    # 豆瓣热门电影 API
    API_URL = "https://movie.douban.com/j/search_subjects?type=movie&tag=%E7%83%AD%E9%97%A8&page_limit=20&page_start=0"
    
    def parse(self, html: str) -> list[HotItem]:
        items = []
        soup = self._soup(html)
        
        # 豆瓣热门电影列表
        movie_items = soup.select(".article .indent .item, .chart-list .item")
        
        for idx, item in enumerate(movie_items, 1):
            title_el = item.select_one("a.nbg, .title a, h6 a")
            if not title_el:
                continue
            
            title = title_el.get("title", "") or title_el.get_text(strip=True)
            url = title_el.get("href", "")
            
            # 提取评分
            rating_el = item.select_one(".rating_nums, .star .rating-stars")
            heat = rating_el.get_text(strip=True) if rating_el else ""
            
            # 提取评价人数
            vote_el = item.select_one(".rating_people, .star .pl")
            vote_text = vote_el.get_text(strip=True) if vote_el else ""
            vote_match = re.search(r"(\d+)", vote_text)
            heat_value = int(vote_match.group(1)) if vote_match else None
            
            if title:
                items.append(HotItem(
                    platform=self.PLATFORM,
                    rank=idx,
                    title=title,
                    url=url,
                    heat=f"{heat}分 {vote_text}".strip(),
                    heat_value=heat_value,
                ))
        
        return items
