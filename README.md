# HotNews MCP Server

符合 MCP 协议的热搜榜单抓取服务器，支持多平台热搜抓取。

## 支持平台

| 平台 | ID | 抓取方式 | 数据量 |
|------|-----|---------|--------|
| 微博热搜 | weibo | browser | ~50 条 |
| 知乎热搜 | zhihu | API | ~10 条 |
| 百度热搜 | baidu | http | ~50 条 |
| 抖音热点 | douyin | API | ~50 条 |
| B站排行榜 | bilibili | API | 100 条 |
| 豆瓣热榜 | douban | http | ~10 条 |

## 安装

```bash
pip install -r requirements.txt
playwright install chromium
```

## 使用方式

### 作为 MCP 服务器运行

```bash
python server.py
```

在 Hermes 配置文件 (`~/.hermes/config.yaml`) 中添加：

```yaml
mcp:
  servers:
    hotnews:
      command: python
      args: ["F:/project/hotnews-mcp/server.py"]
```

### 独立测试

```bash
# 抓取所有平台
python test.py

# 只抓取微博
python test.py weibo

# 抓取多个平台
python test.py weibo baidu bilibili

# 列出支持的平台
python test.py --list

# 不使用缓存
python test.py --no-cache weibo
```

## MCP 工具

### list_hotspots
获取热搜列表，支持多平台并发抓取。

参数：
- `platforms`: 平台列表（可选，默认全部）
- `limit`: 每平台最大条数（默认 30）
- `use_cache`: 是否使用缓存（默认 true）

### fetch_platform
抓取单个平台热搜。

参数：
- `platform`: 平台标识（必填）
- `limit`: 最大条数（默认 50）

### list_platforms
列出所有支持的平台及状态。

## 配置说明

编辑 `config.yaml`：

- `scraping.request_interval`: 请求间隔范围（秒）
- `scraping.max_retries`: 最大重试次数
- `scraping.use_browser_fallback`: 是否启用浏览器降级
- `platforms.<id>.enabled`: 是否启用该平台
- `platforms.<id>.method`: 抓取方式（http/browser）

## 项目结构

```
hotnews-mcp/
├── server.py          # MCP 服务器主入口
├── test.py            # 独立测试脚本
├── config.yaml        # 配置文件
├── requirements.txt   # 依赖
├── scrapers/          # 平台解析器
│   ├── __init__.py    # 解析器注册表
│   ├── base.py        # 基类
│   ├── weibo.py       # 微博
│   ├── zhihu.py       # 知乎
│   ├── baidu.py       # 百度
│   ├── douyin.py      # 抖音
│   ├── bilibili.py    # B站
│   └── douban.py      # 豆瓣
└── utils/             # 工具模块
    ├── ua_pool.py     # UA池
    ├── http_client.py # HTTP客户端
    └── logger.py      # 日志工具
```

## 新增平台

1. 在 `config.yaml` 的 `platforms` 中添加配置
2. 在 `scrapers/` 中创建解析器，继承 `BaseScraper`
3. 在 `scrapers/__init__.py` 的 `SCRAPER_REGISTRY` 中注册

## 输出格式

统一返回 JSON，每条热搜包含：

```json
{
  "platform": "weibo",
  "rank": 1,
  "title": "热搜标题",
  "url": "https://...",
  "heat": "12345",
  "heat_value": 12345,
  "tag": "热",
  "timestamp": "2026-05-19T12:00:00"
}
```

## 反爬处理

- 随机 User-Agent
- 请求间隔 [1, 3] 秒
- 指数退避重试（最多 3 次）
- Playwright 浏览器降级
- 验证码页面检测与报警
