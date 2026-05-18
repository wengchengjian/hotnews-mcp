import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch


class TestCacheLogic:
    """测试 HotNewsServer 的缓存行为"""
    
    def test_cache_valid(self):
        from server import HotNewsServer
        config = {
            "platforms": {"weibo": {"name": "微博", "enabled": True, "method": "http", "parser": "weibo"}},
            "scraping": {"timeout": 5, "max_retries": 1},
        }
        server = HotNewsServer(config)
        
        # 模拟缓存
        server._cache["weibo"] = (datetime.now(), [{"rank": 1, "title": "test"}])
        assert server._is_cache_valid("weibo") is True
    
    def test_cache_expired(self):
        from server import HotNewsServer
        config = {
            "platforms": {"weibo": {"name": "微博", "enabled": True, "method": "http", "parser": "weibo"}},
            "scraping": {"timeout": 5, "max_retries": 1},
        }
        server = HotNewsServer(config)
        
        # 模拟过期缓存
        old_time = datetime.now() - timedelta(seconds=400)
        server._cache["weibo"] = (old_time, [{"rank": 1, "title": "test"}])
        assert server._is_cache_valid("weibo") is False
    
    def test_empty_result_not_cached(self):
        """空结果不应被缓存 — 验证修复 #1"""
        from server import HotNewsServer
        config = {
            "platforms": {"weibo": {"name": "微博", "enabled": True, "method": "http", "parser": "weibo"}},
            "scraping": {"timeout": 5, "max_retries": 1},
        }
        server = HotNewsServer(config)
        
        # 模拟 fetch 返回空列表
        async def mock_fetch():
            return []
        
        with patch.object(server, '_get_scraper') as mock_get:
            mock_scraper = MagicMock()
            mock_scraper.fetch = mock_fetch
            mock_get.return_value = mock_scraper
            
            result = asyncio.get_event_loop().run_until_complete(
                server.fetch_platform("weibo", use_cache=False)
            )
        
        assert result == []
        assert "weibo" not in server._cache  # 空结果未被缓存
