#!/usr/bin/env python3
"""
HotNews MCP Server
符合 MCP 协议的热搜榜单抓取服务器
支持平台：微博、知乎、百度、抖音、B站、豆瓣
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from typing import Any

import yaml
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    TextContent,
    Tool,
)

# 添加项目根目录到 path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scrapers import SCRAPER_REGISTRY, HotItem
from utils import HttpClient, UAPool, get_logger

logger = get_logger("server")


def load_config(config_path: str = None) -> dict:
    """加载配置文件"""
    if config_path is None:
        config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.yaml")
    
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


class HotNewsServer:
    """HotNews MCP 服务器"""
    
    def __init__(self, config: dict):
        self.config = config
        self.ua_pool = UAPool(config.get("user_agents", []))
        
        scraping_cfg = config.get("scraping", {})
        self.http = HttpClient(
            timeout=scraping_cfg.get("timeout", 15),
            max_retries=scraping_cfg.get("max_retries", 3),
            retry_base_delay=scraping_cfg.get("retry_base_delay", 2),
            request_interval=tuple(scraping_cfg.get("request_interval", [1, 3])),
            ua_pool=self.ua_pool,
        )
        
        self.platforms = config.get("platforms", {})
        self._cache = {}       # platform -> (timestamp, items)
        self._cache_ttl = 300  # 缓存 5 分钟
    
    def _get_scraper(self, platform: str):
        """获取指定平台的爬虫实例"""
        if platform not in self.platforms:
            raise ValueError(f"不支持的平台: {platform}，可选: {list(self.platforms.keys())}")
        
        platform_cfg = self.platforms[platform]
        parser_name = platform_cfg.get("parser", platform)
        
        if parser_name not in SCRAPER_REGISTRY:
            raise ValueError(f"未找到解析器: {parser_name}")
        
        return SCRAPER_REGISTRY[parser_name](platform_cfg, self.http)
    
    def _is_cache_valid(self, platform: str) -> bool:
        """检查缓存是否有效"""
        if platform not in self._cache:
            return False
        ts, _ = self._cache[platform]
        return (datetime.now() - ts).total_seconds() < self._cache_ttl
    
    async def fetch_platform(self, platform: str, use_cache: bool = True) -> list[dict]:
        """抓取指定平台热搜"""
        # 检查缓存
        if use_cache and self._is_cache_valid(platform):
            logger.info(f"使用缓存: {platform}")
            return self._cache[platform][1]
        
        scraper = self._get_scraper(platform)
        items = await scraper.fetch()
        result = [item.to_dict() for item in items]
        
        # 只缓存有效结果，避免空列表或错误结果污染缓存
        if result:
            self._cache[platform] = (datetime.now(), result)
        return result
    
    async def fetch_multiple(self, platforms: list[str] = None) -> dict:
        """并发抓取多个平台"""
        if platforms is None:
            platforms = [k for k, v in self.platforms.items() if v.get("enabled", True)]
        
        results = {}
        tasks = []
        
        for platform in platforms:
            if platform not in self.platforms:
                results[platform] = {"error": f"不支持的平台: {platform}"}
                continue
            tasks.append(self._fetch_one(platform))
        
        if tasks:
            done = await asyncio.gather(*tasks, return_exceptions=True)
            for platform, result in zip(platforms, done):
                if isinstance(result, BaseException):
                    logger.error(f"平台 {platform} 协程异常: {type(result).__name__}: {result}")
                    results[platform] = []
                else:
                    results[platform] = result
        
        return results
    
    async def _fetch_one(self, platform: str) -> list[dict]:
        """单平台抓取（异常隔离）"""
        try:
            return await self.fetch_platform(platform)
        except Exception as e:
            logger.error(f"平台 {platform} 抓取失败: {type(e).__name__}: {e}")
            return []
    
    def list_platforms(self) -> list[dict]:
        """列出所有支持的平台"""
        result = []
        for key, cfg in self.platforms.items():
            result.append({
                "id": key,
                "name": cfg.get("name", key),
                "enabled": cfg.get("enabled", True),
                "method": cfg.get("method", "http"),
                "url": cfg.get("url", ""),
            })
        return result


# ============ MCP Server 定义 ============

config = load_config()
hotnews = HotNewsServer(config)
server = Server(config.get("server", {}).get("name", "hotnews"))


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="list_hotspots",
            description="获取所有平台的热搜榜单列表，或指定平台的热搜。支持的平台：weibo(微博), zhihu(知乎), baidu(百度), douyin(抖音), bilibili(B站), douban(豆瓣)",
            inputSchema={
                "type": "object",
                "properties": {
                    "platforms": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "要抓取的平台列表，如 ['weibo', 'baidu']。留空则抓取所有已启用的平台。",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "每个平台返回的最大条目数，默认 30",
                        "default": 30,
                    },
                    "use_cache": {
                        "type": "boolean",
                        "description": "是否使用缓存（5分钟有效），默认 true",
                        "default": True,
                    },
                },
            },
        ),
        Tool(
            name="fetch_platform",
            description="抓取单个平台的热搜详情。支持的平台：weibo, zhihu, baidu, douyin, bilibili, douban",
            inputSchema={
                "type": "object",
                "properties": {
                    "platform": {
                        "type": "string",
                        "description": "平台标识：weibo | zhihu | baidu | douyin | bilibili | douban",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "返回条目数量，默认 50",
                        "default": 50,
                    },
                },
                "required": ["platform"],
            },
        ),
        Tool(
            name="list_platforms",
            description="列出所有支持的热搜平台及其状态",
            inputSchema={"type": "object", "properties": {}},
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    if name == "list_hotspots":
        platforms = arguments.get("platforms")
        limit = arguments.get("limit", 30)
        use_cache = arguments.get("use_cache", True)
        
        results = await hotnews.fetch_multiple(platforms)
        
        # 截断到 limit
        for key in results:
            if isinstance(results[key], list):
                results[key] = results[key][:limit]
        
        return [TextContent(
            type="text",
            text=json.dumps(results, ensure_ascii=False, indent=2),
        )]
    
    elif name == "fetch_platform":
        platform = arguments["platform"]
        limit = arguments.get("limit", 50)
        
        items = await hotnews.fetch_platform(platform)
        items = items[:limit]
        
        return [TextContent(
            type="text",
            text=json.dumps(items, ensure_ascii=False, indent=2),
        )]
    
    elif name == "list_platforms":
        platforms = hotnews.list_platforms()
        return [TextContent(
            type="text",
            text=json.dumps(platforms, ensure_ascii=False, indent=2),
        )]
    
    else:
        return [TextContent(type="text", text=f"未知工具: {name}")]


async def main():
    """启动 MCP 服务器"""
    logger.info("HotNews MCP Server 启动中...")
    logger.info(f"已加载平台: {list(hotnews.platforms.keys())}")
    
    async with stdio_server() as (read_stream, write_stream):
        try:
            await server.run(
                read_stream,
                write_stream,
                server.create_initialization_options(),
            )
        finally:
            await hotnews.http.close()
            from scrapers.base import _browser_manager
            await _browser_manager.release()


if __name__ == "__main__":
    asyncio.run(main())
