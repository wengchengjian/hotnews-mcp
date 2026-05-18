#!/usr/bin/env python3
"""
HotNews 独立测试脚本
可手动执行查看各平台热搜抓取结果

用法:
  python test.py                    # 抓取所有平台
  python test.py weibo              # 只抓取微博
  python test.py weibo baidu bilibili  # 抓取指定平台
  python test.py --list             # 列出支持的平台
  python test.py --no-cache weibo   # 不使用缓存
"""

import asyncio
import json
import sys
import os

# 添加项目根目录到 path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from server import load_config, HotNewsServer


def print_items(platform_name: str, items: list):
    """美化输出热搜列表"""
    print("")
    print("=" * 60)
    print(f"  {platform_name}")
    print("=" * 60)
    
    if not items:
        print("  (无数据)")
        return
    
    for item in items:
        if "error" in item:
            print(f"  ❌ 错误: {item['error']}")
            continue
        
        rank = item.get("rank", "?")
        title = item.get("title", "")
        heat = item.get("heat", "")
        tag = item.get("tag", "")
        url = item.get("url", "")
        
        # 格式化输出
        rank_str = f"{rank:>3}" if rank else "  ·"
        tag_str = f" [{tag}]" if tag else ""
        heat_str = f"  {heat}" if heat else ""
        
        line = f"  {rank_str}. {title}{tag_str}{heat_str}"
        print(line)
    
    print(f"  共 {len(items)} 条")


async def main():
    config = load_config()
    hotnews = HotNewsServer(config)
    
    # 解析参数
    args = sys.argv[1:]
    
    if "--list" in args:
        platforms = hotnews.list_platforms()
        print("\n支持的平台:")
        for p in platforms:
            status = "✓" if p["enabled"] else "✗"
            print(f"  {status} {p['id']:12s} {p['name']:10s} [{p['method']}] {p['url']}")
        return
    
    use_cache = "--no-cache" not in args
    args = [a for a in args if not a.startswith("--")]
    
    if args:
        platforms = args
    else:
        platforms = [k for k, v in config.get("platforms", {}).items() if v.get("enabled", True)]
    
    # 验证平台
    valid = list(config.get("platforms", {}).keys())
    for p in platforms:
        if p not in valid:
            print(f"未知平台: {p}，可选: {valid}")
            return
    
    print(f"\n开始抓取: {', '.join(platforms)}")
    print(f"缓存: {'启用' if use_cache else '禁用'}")
    
    results = await hotnews.fetch_multiple(platforms)
    
    for platform_id, items in results.items():
        platform_cfg = config.get("platforms", {}).get(platform_id, {})
        platform_name = platform_cfg.get("name", platform_id)
        print_items(platform_name, items)
    
    # 统计
    total = sum(len(v) for v in results.values() if isinstance(v, list))
    errors = sum(1 for v in results.values() if isinstance(v, dict) and "error" in v)
    print(f"\n{'='*60}")
    print(f"  总计: {total} 条热搜，{errors} 个平台失败")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    asyncio.run(main())
