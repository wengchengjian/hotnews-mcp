import pytest
from scrapers.base import BaseScraper


class ConcreteScraper(BaseScraper):
    PLATFORM = "test"
    PLATFORM_NAME = "测试"
    def parse(self, html):
        return []


class TestCaptchaDetection:
    def setup_method(self):
        self.scraper = ConcreteScraper({"url": "http://test.com", "method": "http"}, None)
    
    def test_detect_captcha_text(self):
        html = "<html><body>请完成验证码</body></html>"
        assert self.scraper._is_captcha_page(html) is True
    
    def test_detect_captcha_english(self):
        html = "<html><body>Please enter the captcha</body></html>"
        assert self.scraper._is_captcha_page(html) is True
    
    def test_detect_visitor_redirect(self):
        html = "<html><body>passport.weibo.com/visitor</body></html>"
        assert self.scraper._is_captcha_page(html) is True
    
    def test_detect_passport_in_url(self):
        """修复 #3: 通过 final_url 检测跳转到登录页"""
        html = "<html><body>some content</body></html>"
        assert self.scraper._is_captcha_page(html, final_url="https://passport.weibo.com/sso/login") is True
    
    def test_detect_verify_in_url(self):
        html = "<html><body>normal</body></html>"
        assert self.scraper._is_captcha_page(html, final_url="https://verify.zhihu.com/captcha") is True
    
    def test_normal_page_not_captcha(self):
        html = "<html><body>微博热搜</body></html>"
        assert self.scraper._is_captcha_page(html) is False
    
    def test_normal_page_with_numbers(self):
        html = "<html><body>2026中国网络文明大会</body></html>"
        assert self.scraper._is_captcha_page(html) is False
