import json
import pytest
from scrapers.baidu import BaiduScraper


def make_baidu_html(cards_data):
    """构造包含 s-data 的百度页面 HTML"""
    json_str = json.dumps(cards_data, ensure_ascii=False)
    return f"<html><!--s-data:{json_str}--></html>"


class TestBaiduScraper:
    def setup_method(self):
        self.scraper = BaiduScraper({"url": "https://top.baidu.com/board", "method": "http"}, None)
    
    def test_parse_normal_data(self):
        html = make_baidu_html({
            "cards": [{
                "content": [
                    {"word": "测试热搜", "url": "https://baidu.com/s?wd=测试", "hotScore": 12345, "hotTag": "1", "index": 1},
                    {"word": "另一条", "url": "https://baidu.com/s?wd=另一条", "hotScore": 6789, "hotTag": "2", "index": 2},
                ]
            }]
        })
        items = self.scraper.parse(html)
        assert len(items) == 2
        assert items[0].title == "测试热搜"
        assert items[0].tag == "热"
        assert items[1].tag == "新"
    
    def test_parse_top_item(self):
        html = make_baidu_html({
            "cards": [{
                "content": [
                    {"word": "置顶", "url": "https://baidu.com", "hotScore": 99999, "isTop": True, "index": 0},
                ]
            }]
        })
        items = self.scraper.parse(html)
        assert items[0].tag == "置顶"
        assert items[0].rank == 0
    
    def test_parse_empty_cards(self):
        html = make_baidu_html({"cards": []})
        items = self.scraper.parse(html)
        assert items == []
    
    def test_parse_no_sdata(self):
        items = self.scraper.parse("<html><body>no data</body></html>")
        assert items == []
    
    def test_parse_invalid_json(self):
        items = self.scraper.parse("<html><!--s-data:not-json--></html>")
        assert items == []
