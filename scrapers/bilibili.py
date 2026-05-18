import json
import re
from .base import BaseScraper, HotItem


class BilibiliScraper(BaseScraper):
    PLATFORM = "bilibili"
    PLATFORM_NAME = "B站热搜"
    DEFAULT_URL = "https://www.bilibili.com/v/popular/rank/all"
    
    # B站排行榜 API（更稳定）
    API_URL = "https://api.bilibili.com/x/web-interface/ranking/v2?rid=0&type=all"
    
    async def fetch(self) -> list[HotItem]:
        """覆写 fetch，优先使用 API"""
        try:
            self.logger.info(f"开始抓取 {self.PLATFORM_NAME} (API)")
            
            headers = {"Referer": "https://www.bilibili.com"}
            resp = await self.http.get(self.API_URL, headers=headers)
            data = resp.json()
            
            if data.get("code") != 0:
                self.logger.warning(f"B站 API 返回错误: {data.get('message')}")
                return await super().fetch()  # 降级到页面解析
            
            video_list = data.get("data", {}).get("list", [])
            items = []
            for idx, v in enumerate(video_list, 1):
                title = v.get("title", "")
                bvid = v.get("bvid", "")
                url = f"https://www.bilibili.com/video/{bvid}" if bvid else ""
                stat = v.get("stat", {})
                heat = str(stat.get("view", 0))
                
                items.append(HotItem(
                    platform=self.PLATFORM,
                    rank=idx,
                    title=title,
                    url=url,
                    heat=heat,
                    heat_value=int(heat) if heat.isdigit() else None,
                ))
            
            self.logger.info(f"{self.PLATFORM_NAME} 抓取成功，共 {len(items)} 条")
            return items
            
        except Exception as e:
            self.logger.error(f"{self.PLATFORM_NAME} API 抓取失败: {e}")
            return await super().fetch()  # 降级到页面解析
    
    def parse(self, html: str) -> list[HotItem]:
        """页面解析（降级方案）"""
        items = []
        soup = self._soup(html)
        rank_items = soup.select(".rank-item .content")
        for idx, item in enumerate(rank_items, 1):
            title_el = item.select_one(".title")
            if not title_el:
                continue
            title = title_el.get_text(strip=True)
            link = item.select_one("a")
            url = link.get("href", "") if link else ""
            if url and not url.startswith("http"):
                url = f"https:{url}"
            
            play_el = item.select_one(".detail-state .data-box")
            heat = play_el.get_text(strip=True) if play_el else ""
            
            items.append(HotItem(
                platform=self.PLATFORM,
                rank=idx,
                title=title,
                url=url,
                heat=heat,
            ))
        
        return items
