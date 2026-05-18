import pytest
from scrapers.weibo import WeiboScraper


# 模拟微博热搜页面 HTML
WEIBO_HTML = """
<html>
<body>
<div class="main">
  <table>
    <tbody>
      <tr>
        <td class="td-01"></td>
        <td class="td-02"><a href="/search?top&Refer=top&q=测试置顶">测试置顶</a><span>置顶</span></td>
        <td class="td-03"></td>
      </tr>
      <tr>
        <td class="td-01">1</td>
        <td class="td-02"><a href="/search?top&Refer=top&q=热搜第一">热搜第一</a><span>123456</span></td>
        <td class="td-03"><i class="icon-txt">热</i></td>
      </tr>
      <tr>
        <td class="td-01">2</td>
        <td class="td-02"><a href="/search?top&Refer=top&q=2026中国网络文明大会">2026中国网络文明大会</a><span>89974</span></td>
        <td class="td-03"></td>
      </tr>
      <tr>
        <td class="td-01">3</td>
        <td class="td-02"><a href="/search?top&Refer=top&q=热搜第三">热搜第三</a><span>50000</span></td>
        <td class="td-03"><i class="icon-txt">新</i></td>
      </tr>
    </tbody>
  </table>
</div>
</body>
</html>
"""


class TestWeiboScraper:
    def setup_method(self):
        self.scraper = WeiboScraper({"url": "https://s.weibo.com/top/summary", "method": "http"}, None)
    
    def test_parse_returns_list(self):
        items = self.scraper.parse(WEIBO_HTML)
        assert isinstance(items, list)
    
    def test_parse_finds_all_items(self):
        items = self.scraper.parse(WEIBO_HTML)
        assert len(items) == 4
    
    def test_parse_top_item_rank_zero(self):
        items = self.scraper.parse(WEIBO_HTML)
        top = [i for i in items if i.rank == 0]
        assert len(top) == 1
        assert top[0].title == "测试置顶"
    
    def test_parse_rank_numbers(self):
        items = self.scraper.parse(WEIBO_HTML)
        ranks = sorted([i.rank for i in items if i.rank > 0])
        assert ranks == [1, 2, 3]
    
    def test_parse_heat_from_span_not_title(self):
        """热度值应从 span 标签提取，而非标题中的数字（如 2026）"""
        items = self.scraper.parse(WEIBO_HTML)
        item_2026 = [i for i in items if "2026" in i.title]
        assert len(item_2026) == 1
        # 热度应为 89974，不应是 2026
        assert item_2026[0].heat_value == 89974
    
    def test_parse_tags(self):
        items = self.scraper.parse(WEIBO_HTML)
        hot = [i for i in items if i.tag == "热"]
        new = [i for i in items if i.tag == "新"]
        assert len(hot) == 1
        assert len(new) == 1
    
    def test_parse_urls(self):
        items = self.scraper.parse(WEIBO_HTML)
        for item in items:
            assert item.url.startswith("https://s.weibo.com")
    
    def test_parse_empty_html(self):
        items = self.scraper.parse("<html><body></body></html>")
        assert items == []
    
    def test_parse_platform_field(self):
        items = self.scraper.parse(WEIBO_HTML)
        for item in items:
            assert item.platform == "weibo"
