import re
from .base import BaseScraper, HotItem


class WeiboScraper(BaseScraper):
    PLATFORM = "weibo"
    PLATFORM_NAME = "微博热搜"
    DEFAULT_URL = "https://s.weibo.com/top/summary"
    
    def parse(self, html: str) -> list[HotItem]:
        soup = self._soup(html)
        items = []
        
        # 微博热搜表格：每一行是一个 tr
        rows = soup.select("table tbody tr")
        
        for row in rows:
            try:
                td_rank = row.select_one("td.td-01")
                td_title = row.select_one("td.td-02")
                td_tag = row.select_one("td.td-03")
                
                if not td_title:
                    continue
                
                # 提取排名
                rank_text = td_rank.get_text(strip=True) if td_rank else ""
                if rank_text is None:
                    rank_text = ""
                if not rank_text or rank_text in ("•", "·", ""):
                    # 置顶项，rank 设为 0
                    rank = 0
                else:
                    try:
                        rank = int(rank_text)
                    except ValueError:
                        rank = 0
                
                # 提取标题和链接
                a_tag = td_title.select_one("a")
                if not a_tag:
                    continue
                
                title = a_tag.get_text(strip=True)
                href = a_tag.get("href", "")
                url = f"https://s.weibo.com{href}" if href.startswith("/") else href
                
                # 提取热度
                # 提取热度（从 span/em 标签中获取，避免匹配标题中的数字）
                heat = None
                heat_value = None
                heat_el = td_title.select_one("span") or td_title.select_one("em")
                if heat_el:
                    heat_text = heat_el.get_text(strip=True)
                    heat_match = re.search(r"(\d+)", heat_text)
                    if heat_match:
                        heat = heat_match.group(0)
                        heat_value = int(heat)
                
                # 提取标签
                tag = None
                if td_tag:
                    tag_text = td_tag.get_text(strip=True)
                    if tag_text:
                        tag = tag_text
                
                items.append(HotItem(
                    platform=self.PLATFORM,
                    rank=rank,
                    title=title,
                    url=url,
                    heat=heat,
                    heat_value=heat_value,
                    tag=tag,
                ))
            except Exception as e:
                self.logger.debug(f"解析微博行失败: {e}")
                continue
        
        return items
