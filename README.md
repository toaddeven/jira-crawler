# 🎯 JIRA 性能问题知识学习系统

一个 AI 驱动的工具，从 JIRA 爬取性能相关问题，并智能分析附件（图片、视频、Trace、Log），生成可供 AI 学习使用的知识库。

## ✨ 功能特性

| 功能 | 说明 |
|------|------|
| 🔍 **JIRA 搜索** | 按 Label/项目/关键词搜索 |
| 📥 **附件下载** | 自动下载 Trace/视频/截图/Log |
| 🖼️ **图片分析** | AI 识别 UI 异常（白屏/黑屏/报错） |
| 🎬 **视频分析** | AI 识别卡顿点、场景分类 |
| 🐛 **Bug Report** | 错误类型识别、日志解析 |
| 📊 **Trace 分析** | Perfetto 帧分析、CPU 调度 |
| 📝 **Gerrit 分析** | 代码变更分析、AI 审查意见 |
| 🎯 **Feature 批量** | 批量分析 Epic 下的所有 Issue |
| 📦 **知识库导出** | AI 可识别的 JSON 格式 |

## 🚀 快速开始

### 1. 克隆项目

```bash
git clone <your-repo>/jira-crawler.git
cd jira-crawler
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置

```bash
# 复制配置模板
cp config.yaml.example config.yaml
```

编辑 `config.yaml`，填入：

```yaml
jira:
  url: "https://jira.yourcompany.com"
  user: "your.email@company.com"
  api_token: "YOUR_JIRA_API_TOKEN"

gerrit:
  url: "https://gerrit.yourcompany.com"
  user: "your-username"
  token: "YOUR_GERRIT_TOKEN"

ai:
  provider: "gemini"  # 或 "openai"
  api_key: "YOUR_AI_API_KEY"
```

### 4. 使用

#### 搜索 JIRA

```bash
# 按 Label 搜索
python main.py search-labels "performance,fps,jank"

# 按项目搜索
python main.py search-project PERF --labels "jank"

# 全文搜索
python main.py search-text "桌面卡顿"
```

#### 分析

```bash
# 分析单个 Issue（包括附件）
python main.py analyze-issue PERF-123

# 分析 Feature/Epic（批量）
python main.py analyze-feature FEATURE-123
python main.py analyze-feature FEATURE-123 --no-analysis  # 只统计

# 分析附件
python main.py analyze-image screenshot.png
python main.py analyze-video recording.mp4
python main.py analyze-bugreport log.txt
python main.py analyze-trace trace.perfetto
python main.py analyze-gerrit I1234567890abcdef...
```

#### 知识库

```bash
# 导出知识库
python main.py export-knowledge -o knowledge.json

# 查询
python main.py query-knowledge --tag performance
python main.py query-knowledge --severity High
python main.py query-knowledge --keyword 掉帧
```

## 📋 命令列表

| 命令 | 说明 |
|------|------|
| `search-labels` | 按 Label 搜索 |
| `search-project` | 按项目搜索 |
| `search-text` | 全文搜索 |
| `analyze-feature` | 批量分析 Feature |
| `analyze-issue` | 完整分析单个 Issue |
| `analyze-image` | 分析图片 |
| `analyze-video` | 分析视频 |
| `analyze-bugreport` | 分析 Bug Report |
| `analyze-trace` | 分析 Trace |
| `analyze-gerrit` | 分析 Gerrit |
| `export-knowledge` | 导出知识库 |
| `query-knowledge` | 查询知识库 |

## ⚙️ 配置说明

```yaml
jira:
  url: JIRA 地址
  user: 用户名/邮箱
  api_token: API Token（在 JIRA 设置中生成）

gerrit:
  url: Gerrit 地址
  user: 用户名
  token: HTTP Password

ai:
  provider: "gemini" | "openai"
  api_key: API Key
  image_model: "gemini-1.5-flash"
  video_model: "gemini-1.5-flash"

search:
  jql: 默认搜索语句
  max_results: 最大结果数

download:
  extensions: 下载的附件类型
  max_size: 最大文件大小(MB)
  concurrent: 并发数
```

## 🧪 测试

```bash
# 运行测试
make test

# 单元测试
make unit-test

# E2E 测试
make e2e-test

# 覆盖率
make coverage
```

## 📁 输出结构

```
jira-knowledge-base/
├── index.json
└── projects/
    └── PERF/
        └── 2024-01/
            └── PERF-123/
                ├── issue.json          # Issue + 评论 + 变更
                ├── description.md
                ├── comments.md
                ├── changes.md
                ├── attachments.json
                ├── analysis.json       # AI 分析结果
                └── attachments/
                    ├── screenshot.png
                    ├── video.mp4
                    └── trace.perfetto
```

## 📦 知识库格式

导出的知识库为 JSON 格式：

```json
{
  "knowledge_type": "JIRA_ISSUE",
  "id": "PERF-123",
  "title": "[性能] 桌面滑动掉帧",
  "tags": ["performance", "fps", "jank", "SurfaceFlinger"],
  "severity": {"priority": "High", "status": "Open"},
  "environment": {"device": "MT6895", "os": "Android 13"},
  "problem": {
    "description": "...",
    "reproduction": ["1. 打开桌面", "2. 快速滑动"]
  },
  "analysis": {
    "error_type": ["PERFORMANCE"],
    "root_cause": "RenderThread 跑到小核...",
    "conclusions": ["CPU Boost 结束过早"]
  }
}
```

## 🔧 自定义 AI Prompt

创建 `analysis_prompts.yaml` 自定义分析维度：

```yaml
image_prompts:
  default: |
    分析这张截图...
  
  performance: |
    专门分析性能问题...

video_prompts:
  default: |
    分析这段视频...
```

## 📚 文档

- [PRD](PRD.md) - 产品需求文档
- [详细设计](DESIGN.md) - 技术设计
- [测试方案](TEST_PLAN.md) - 测试计划

## License

MIT
