# JIRA Performance Issue Crawler + Analysis

从 JIRA 抓取性能相关的 Bug/Issue，并进行全方位分析（图片、视频、Bug Report、Perfetto Trace、Gerrit 代码）。

## 功能特性

- ✅ JIRA API 集成（支持 Label/项目/全文搜索）
- ✅ Feature/Epic 批量分析
- ✅ 自动下载附件（Perfetto、Trace、视频、截图、log）
- ✅ 内容解析（环境信息、复现步骤）
- ✅ **图片分析**（AI 识别 UI 异常，支持 OpenAI/Gemini）
- ✅ **视频分析**（AI 识别卡顿点、场景分类）
- ✅ **Bug Report 分析**（日志解析、错误识别）
- ✅ **Perfetto Trace 分析**（帧分析、CPU 调度）
- ✅ **Gerrit 代码分析**（AI 分析代码变更）

## 快速开始

### 1. 安装依赖

```bash
cd jira-crawler
pip install -r requirements.txt
```

### 2. 配置

复制配置模板并编辑：

```bash
cp config.yaml.example config.yaml
```

填入以下配置：

```yaml
jira:
  url: "https://jira.yourcompany.com"
  user: "your.email@company.com"
  api_token: "YOUR_JIRA_API_TOKEN"

gerrit:
  url: "https://your-gerrit.com"
  user: "your-username"
  token: "YOUR-GERRIT-TOKEN"

ai:
  provider: "gemini"  # 或 "openai"
  api_key: "YOUR-AI-API-KEY"
```

### 3. (可选) 自定义分析 Prompt

如果需要自定义 AI 分析维度，创建 `analysis_prompts.yaml`：

```yaml
image_prompts:
  default: |
    分析这张手机截图，识别：
    1. UI 是否正常
    2. 是否有报错
    请返回 JSON 格式。
  
  # 可以添加更多自定义分析维度
  performance: |
    专门分析性能问题...

video_prompts:
  default: |
    分析这段视频...
```

### 3. 运行

```bash
# 搜索 JIRA
python main.py search-labels "performance,fps,jank"
python main.py search-project PERF --labels "jank"
python main.py search-text "桌面卡顿"

# 分析 Feature/Epic（批量分析所有子 Issue）
python main.py analyze-feature FEATURE-123
python main.py analyze-feature FEATURE-123 --max-issues 200
python main.py analyze-feature FEATURE-123 --no-analysis  # 只统计不分析附件

# 分析单个 Issue（包括附件）
python main.py analyze-issue PERF-123

# 分析附件
python main.py analyze-image screenshot.png
python main.py analyze-video recording.mp4
python main.py analyze-bugreport bugreport.txt
python main.py analyze-trace trace.perfetto

# 分析 Gerrit 代码变更
python main.py analyze-gerrit I1234567890abcdef1234567890abcdef

# 抓取并导出知识库
python main.py fetch
python main.py export
```

## 命令列表

| 命令 | 功能 |
|------|------|
| `search-labels` | 根据 Label 搜索 |
| `search-project` | 根据项目搜索 |
| `search-text` | 全文搜索 |
| `analyze-feature` | **分析 Feature/Epic 及所有子 Issue** |
| `analyze-issue` | 完整分析单个 Issue（包含所有附件） |
| `analyze-image` | 分析图片（AI 识别 UI 异常） |
| `analyze-video` | 分析视频（AI 识别卡顿） |
| `analyze-bugreport` | 分析 Bug Report |
| `analyze-trace` | 分析 Perfetto Trace |
| `analyze-gerrit` | 分析 Gerrit 代码变更 |
| `fetch` | 批量抓取 |
| `list` | 列出已抓取 |
| `export` | 导出知识库 |
| `export-knowledge` | **导出 AI 知识库格式** |
| `query-knowledge` | **查询知识库** |

## 输出结构

```
jira-knowledge-base/
├── index.json
└── projects/
    └── PERF/
        └── 2024-01/
            └── PERF-123/
                ├── issue.json          # Issue + Comments + Changes
                ├── description.md
                ├── comments.md
                ├── changes.md
                ├── attachments.json
                ├── analysis.json       # AI 分析结果
                ├── gerrit_analysis.json # Gerrit AI 分析
                └── attachments/
                    ├── screenshot.png
                    ├── recording.mp4
                    └── trace.perfetto
```

## 技术栈

| 模块 | 技术 |
|------|------|
| JIRA | jira-python |
| 图片分析 | OpenAI GPT-4V / Google Gemini |
| 视频分析 | FFmpeg + AI Vision |
| Bug Report | 正则 + NLP |
| Trace | Perfetto CLI |
| 代码分析 | Gerrit REST API + AI |

## 许可证

MIT
