import sys
import os
import pytest

# 添加项目根目录到 path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils import HttpClient, UAPool


@pytest.fixture
def mock_http():
    """返回一个 HttpClient 实例（测试中不实际发请求）"""
    ua_pool = UAPool()
    return HttpClient(timeout=5, max_retries=1, ua_pool=ua_pool)


@pytest.fixture
def sample_html_dir():
    """返回测试用 HTML 快照目录"""
    return os.path.join(os.path.dirname(__file__), "fixtures")
