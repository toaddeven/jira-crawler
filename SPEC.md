# JIRA Performance Issue Crawler

## Project Overview

从 JIRA 抓取性能相关的 Bug/Issue，并下载附件（Perfetto trace、视频等），供 AI 学习分析用。

## 功能列表

### 1. JIRA API 集成
- [x] OAuth / API Token 认证
- [x] JQL 搜索查询
- [x] 获取 Issue 详情、评论、附件列表
- [x] 分页处理

### 2. 附件下载
- [x] Perfetto trace 文件 (.perfetto, .traces)
- [x] 视频文件 (.mp4, .mkv)
- [x] 截图 (.png, .jpg, .jpeg)
- [x] Log 文件 (.txt, .log)
- [x] Systrace 文件 (.html, .zip)
- [x] 断点续传（跳过已下载）

### 3. 内容解析
- [x] Issue 标题、描述、标签
- [x] 评论提取
- [x] 环境信息（设备、OS版本）
- [x] 复现步骤提取

### 4. 存储
- [x] 按项目/日期组织目录
- [x] JSON 索引文件
- [x] Markdown 格式化输出

## 项目结构

```
jira-crawler/
├── config.yaml          # 配置文件
├── jira_client.py      # JIRA API 客户端
├── downloader.py       # 附件下载器
├── parser.py           # 内容解析
├── storage.py          # 本地存储
├── knowledge_base.py   # 知识库管理
├── main.py             # CLI 入口
├── requirements.txt    # 依赖
└── README.md           # 使用说明
```

## 配置 (config.yaml)

```yaml
jira:
  url: "https://jira.yourcompany.com"
  user: "your.email@company.com"
  api_token: "your_api_token"  # JIRA API Token
  
search:
  # 默认 JQL 查询
  jql: "type = Bug AND (labels = performance OR labels = fps OR labels = jank OR labels = 功耗 OR component = Performance) ORDER BY created DESC"
  max_results: 100
  
download:
  # 要下载的附件类型
  extensions:
    - .perfetto
    - .traces
    - .mp4
    - .mkv
    - .png
    - .jpg
    - .jpeg
    - .txt
    - .log
    - .html
    - .zip
  # 最大文件大小 (MB)
  max_size: 500
  # 并发下载数
  concurrent: 3
  
output:
  base_dir: "./jira-knowledge-base"
```

## 使用方法

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 配置
编辑 `config.yaml`，填入 JIRA 信息

### 3. 运行
```bash
# 抓取所有性能相关问题
python main.py fetch

# 列出已抓取的问题
python main.py list

# 搜索问题
python main.py search "帧率"

# 导出为知识库
python main.py export

# 交互式学习（启动 Web 服务）
python main.py serve
```

## 输出结构

```
jira-knowledge-base/
├── index.json                    # 全局索引
├── projects/
│   └── PERFORMANCE/
│       └── 2024/
│           └── 01/
│               ├── PERF-123/
│               │   ├── issue.json
│               │   ├── description.md
│               │   ├── comments.md
│               │   └── attachments/
│               │       ├── trace.perfetto
│               │       ├── video.mp4
│               │       └── screenshot.png
│               └── PERF-456/
│                   └── ...
└── export/
    └── knowledge.json
```

## 知识库格式

```json
{
  "issues": [
    {
      "key": "PERF-123",
      "title": "[性能] 桌面滑动掉帧",
      "severity": "high",
      "components": ["SurfaceFlinger", "UX"],
      "environment": {
        "device": "MT6895",
        "os": "Android 13",
        "fps": 120
      },
      "description": "...",
      "reproduction_steps": ["1. 打开桌面", "2. 快速滑动"],
      "attachments": [
        {"type": "trace", "name": "trace.perfetto", "size": 123456},
        {"type": "video", "name": "video.mp4", "size": 567890}
      ],
      "created": "2024-01-15T10:30:00Z"
    }
  ]
}
```

## API

```python
from jira_client import JIRAClient
from knowledge_base import KnowledgeBase

# 初始化
client = JIRAClient(config)
kb = KnowledgeBase("output_dir")

# 抓取问题
issues = client.search_issues(jql="type = Bug")

# 下载附件
for issue in issues:
    client.download_attachments(issue, "output_dir")

# 构建知识库
kb.add_issue(issue)
kb.save_index()
```

## 注意事项

1. **API 限流**: JIRA 有请求频率限制，需要处理 429 错误
2. **大文件**: Perfetto trace 可能很大，需要支持断点续传
3. **认证**: 需要生成 JIRA API Token
4. **安全**: 凭据不要提交到代码仓库

## 参考

- JIRA REST API: https://developer.atlassian.com/cloud/jira/platform/rest/v3/
- jira-python: https://jira.readthedocs.io/
