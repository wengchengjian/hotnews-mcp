import pytest
from unittest.mock import AsyncMock, MagicMock
from scrapers.bilibili import BilibiliScraper


class TestBilibiliScraper:
    def setup_method(self):
        self.scraper = BilibiliScraper({"url": "https://www.bilibili.com/v/popular/rank/all", "method": "http"}, None)
    
    def test_parse_html_fallback(self):
        """页面解析降级方案测试"""
        html = """
        <html><body>
        <div class="rank-item">
            <div class="content">
                <a href="//www.bilibili.com/video/BV1xx411c7mD">
                    <div class="title">测试视频标题</div>
                </a>
                <div class="detail-state"><span class="data-box">100万</span></div>
            </div>
        </div>
        </body></html>
        """
        items = self.scraper.parse(html)
        assert len(items) == 1
        assert items[0].title == "测试视频标题"
        assert items[0].url.startswith("https:")
    
    def test_parse_empty_html(self):
        items = self.scraper.parse("<html><body></body></html>")
        assert items == []
