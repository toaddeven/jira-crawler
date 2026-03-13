# 详细设计文档
# AI 性能问题知识学习系统

---

**版本**: 1.0
**日期**: 2024-01
**状态**: 详细设计

---

## 1. 系统架构

### 1.1 整体架构

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           CLI 入口 (main.py)                         │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │   JIRA       │  │   Gerrit     │  │   下载器     │          │
│  │   Client     │  │   API        │  │   Downloader │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
│         │                │                 │                         │
│         └────────────────┴─────────────────┘                         │
│                          │                                          │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │                    分析引擎 (Analyzers)                       │   │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐         │   │
│  │  │   图片     │  │   视频     │  │   Trace    │         │   │
│  │  │  分析器    │  │  分析器    │  │   分析器    │         │   │
│  │  └────────────┘  └────────────┘  └────────────┘         │   │
│  │  ┌────────────┐  ┌────────────┐                          │   │
│  │  │    Bug     │  │  Gerrit    │                          │   │
│  │  │  Report    │  │  分析器    │                          │   │
│  │  └────────────┘  └────────────┘                          │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                          │                                          │
│                          ▼                                          │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │                    存储层 (Storage)                         │   │
│  │         ┌─────────────┐        ┌─────────────┐            │   │
│  │         │  文件系统   │        │   索引     │            │   │
│  │         └─────────────┘        └─────────────┘            │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                      │
└──────────────────────────────────────────────────────────────────┘
```

### 1.2 数据流图

```
用户输入
    │
    ▼
┌─────────────────┐
│   CLI 命令解析   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐     ┌─────────────────┐
│   JIRA Client  │────▶│  获取 Issue   │
└────────┬────────┘     └─────────────────┘
         │
         ▼
┌─────────────────┐     ┌─────────────────┐
│   下载器       │────▶│  下载附件    │
└────────┬────────┘     └─────────────────┘
         │
         ▼
┌─────────────────┐     ┌─────────────────┐
│   分析器       │────▶│  AI 分析      │
└────────┬────────┘     └─────────────────┘
         │
         ▼
┌─────────────────┐     ┌─────────────────┐
│   Storage      │────▶│  保存结果    │
└────────┬────────┘     └─────────────────┘
         │
         ▼
┌─────────────────┐
│  导出知识库    │
└─────────────────┘
```

---

## 2. 模块设计

### 2.1 JIRA Client 模块

```python
# 文件: jira_client.py
class JIRAClient:
    """JIRA API 客户端"""
    
    def __init__(self, config: dict):
        """初始化"""
        pass
    
    # ===== 搜索 =====
    def search_by_labels(
        self, 
        labels: List[str],
        project: str = None,
        issue_type: str = 'Bug',
        max_results: int = 100
    ) -> List[Dict]:
        """根据 Label 搜索 Issue"""
        pass
    
    def search_by_project(
        self,
        project: str,
        labels: List[str] = None,
        issue_type: str = 'Bug',
        max_results: int = 100
    ) -> List[Dict]:
        """根据项目搜索"""
        pass
    
    def search_by_text(
        self,
        text: str,
        project: str = None,
        max_results: int = 100
    ) -> List[Dict]:
        """全文搜索"""
        pass
    
    # ===== 详情获取 =====
    def get_issue_detail(self, issue_key: str) -> Dict:
        """获取 Issue 详情"""
        pass
    
    def get_issue_comments(self, issue_key: str) -> List[Dict]:
        """获取 Issue 评论"""
        pass
    
    def get_issue_changes(self, issue_key: str) -> List[Dict]:
        """获取 Issue 变更历史"""
        pass
    
    def get_issue_attachments(self, issue_key: str) -> List[Dict]:
        """获取 Issue 附件列表"""
        pass
    
    # ===== 下载 =====
    def download_attachment(
        self,
        url: str,
        filename: str,
        session: requests.Session
    ) -> bool:
        """下载附件"""
        pass
```

### 2.2 Downloader 模块

```python
# 文件: downloader.py

class AttachmentType:
    """附件类型常量"""
    PERFETTO = 'perfetto'
    VIDEO = 'video'
    IMAGE = 'image'
    LOG = 'log'
    SYSTRACE = 'systrace'
    OTHER = 'other'


class AttachmentDownloader:
    """附件下载器"""
    
    def __init__(self, config: dict):
        pass
    
    def get_attachment_type(self, filename: str) -> str:
        """获取附件类型"""
        pass
    
    def should_download(self, filename: str, size: int) -> bool:
        """判断是否应该下载"""
        pass
    
    def verify_download(self, filepath: str, expected_size: int) -> bool:
        """验证下载的文件"""
        pass
    
    def download(
        self,
        issue_key: str,
        attachments: List[Dict],
        output_dir: str
    ) -> List[Dict]:
        """下载 Issue 的所有附件"""
        pass
    
    def _download_single(
        self,
        att: Dict,
        filepath: str,
        issue_key: str,
        max_retries: int = 3
    ) -> Optional[Dict]:
        """下载单个附件"""
        pass
```

### 2.3 Image Analyzer 模块

```python
# 文件: image_analyzer.py

class ImageAnalyzer:
    """图片分析器"""
    
    def __init__(self, config: dict = None):
        self.provider = config.get('ai', {}).get('provider', 'openai')
        self.model = config.get('ai', {}).get('image_model')
        self.ai_client = None  # AI 客户端
    
    def analyze(self, image_path: str) -> Dict:
        """
        分析图片
        
        Returns:
            {
                'path': str,
                'filename': str,
                'size': int,
                'provider': str,
                'model': str,
                'analysis': Dict,
                'issues': List[str],
                'quick_detection': Dict
            }
        """
        pass
    
    def _ai_analyze(self, image_path: str) -> Dict:
        """使用 AI 分析"""
        if self.provider == 'openai':
            return self._openai_analyze(image_path)
        elif self.provider == 'gemini':
            return self._gemini_analyze(image_path)
        else:
            raise ValueError(f"Unsupported provider: {self.provider}")
    
    def _quick_detect(self, image_path: str) -> Dict:
        """快速检测（无需 AI）"""
        pass
```

### 2.4 Video Analyzer 模块

```python
# 文件: video_analyzer.py

class VideoAnalyzer:
    """视频分析器"""
    
    def __init__(self, config: dict = None):
        pass
    
    def analyze(
        self,
        video_path: str,
        extract_frames: bool = True
    ) -> Dict:
        """
        分析视频
        
        Returns:
            {
                'path': str,
                'filename': str,
                'video_info': {
                    'duration': float,
                    'codec': str,
                    'width': int,
                    'height': int,
                    'fps': float
                },
                'frame_analysis': Dict,
                'scenarios': List[str],
                'jank_points': List[Dict],
                'conclusion': str
            }
        """
        pass
    
    def _get_video_info(self, video_path: str) -> Dict:
        """获取视频信息"""
        pass
    
    def _extract_frames(
        self,
        video_path: str,
        max_frames: int = 10
    ) -> List[str]:
        """提取关键帧"""
        pass
    
    def _ai_analyze_frames(self, frame_paths: List[str]) -> Dict:
        """使用 AI 分析帧"""
        pass
```

### 2.5 Bug Report Analyzer 模块

```python
# 文件: bug_report_analyzer.py

class BugReportAnalyzer:
    """Bug Report 分析器"""
    
    # 错误类型正则
    ERROR_PATTERNS = {
        'ANR': [...],
        'CRASH': [...],
        'NATIVE_CRASH': [...],
        'LOW_MEMORY': [...],
        'WATCHDOG': [...],
        'PERFORMANCE': [...],
    }
    
    def __init__(self, config: dict = None):
        pass
    
    def analyze(self, text: str, file_path: str = None) -> Dict:
        """
        分析 Bug Report
        
        Returns:
            {
                'error_type': List[str],
                'environment': {
                    'device': str,
                    'os': str,
                    'memory': str,
                    ...
                },
                'key_logs': List[Dict],
                'stack_traces': List[str],
                'performance_info': Dict,
                'ai_summary': str,
                'severity': str
            }
        """
        pass
    
    def analyze_file(self, file_path: str) -> Dict:
        """分析文件"""
        pass
    
    def _identify_error_type(self, text: str) -> List[str]:
        """识别错误类型"""
        pass
    
    def _extract_environment(self, text: str) -> Dict:
        """提取环境信息"""
        pass
    
    def _ai_summarize(self, text: str) -> str:
        """AI 摘要"""
        pass
```

### 2.6 Perfetto Analyzer 模块

```python
# 文件: perfetto_analyzer.py

class PerfettoAnalyzer:
    """Perfetto Trace 分析器"""
    
    def __init__(self, config: dict = None):
        pass
    
    def analyze(self, trace_path: str) -> Dict:
        """
        分析 Perfetto Trace
        
        Returns:
            {
                'frame_stats': {
                    'total_frames': int,
                    'dropped_frames': int,
                    'frame_rate': float,
                    'avg_frame_time': float,
                    'max_frame_time': float,
                    'janky_frames': int,
                    'conclusions': List[str]
                },
                'cpu_stats': {
                    'total_sched': int,
                    'context_switches': int,
                    'avg_latency_ms': float,
                    'max_latency_ms': float
                },
                'gpu_stats': Dict,
                'conclusions': List[str],
                'ai_analysis': str
            }
        """
        pass
    
    def _analyze_frames(self, trace_processor: str, trace_path: str) -> Dict:
        """分析帧数据"""
        pass
    
    def _analyze_cpu(self, trace_processor: str, trace_path: str) -> Dict:
        """分析 CPU 调度"""
        pass
```

### 2.7 Gerrit Analyzer 模块

```python
# 文件: gerrit_analyzer.py

class GerritAnalyzer:
    """Gerrit 分析器"""
    
    def __init__(self, config: dict = None):
        pass
    
    def analyze_commit(self, change_id: str) -> Dict:
        """
        分析 Gerrit Change
        
        Returns:
            {
                'change_id': str,
                'change_info': {
                    'project': str,
                    'branch': str,
                    'status': str,
                    ...
                },
                'commit_info': {
                    'message': str,
                    'author': str,
                    ...
                },
                'files_changed': List[Dict],
                'diff_stats': {
                    'total_files': int,
                    'total_inserted': int,
                    'total_deleted': int
                },
                'ai_analysis': str
            }
        """
        pass
    
    def find_gerrit_in_jira(self, jira_text: str) -> List[str]:
        """从 JIRA 文本中提取 Change-ID"""
        pass
```

### 2.8 Storage 模块

```python
# 文件: storage.py

class Storage:
    """本地存储"""
    
    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        self.index_file = os.path.join(base_dir, 'index.json')
    
    def get_issue_dir(self, issue_key: str, date: str = None) -> str:
        """获取 Issue 目录"""
        pass
    
    def save_issue(self, issue: Dict) -> str:
        """保存 Issue"""
        pass
    
    def save_attachments_result(
        self,
        issue_key: str,
        results: List[Dict]
    ) -> None:
        """保存附件下载结果"""
        pass
    
    def load_index(self) -> Dict:
        """加载索引"""
        pass
    
    def save_index(self, issues: List[Dict]) -> None:
        """保存索引"""
        pass
    
    def list_issues(self, project: str = None) -> List[Dict]:
        """列出所有 Issue"""
        pass
    
    def search_issues(self, keyword: str) -> List[Dict]:
        """搜索 Issue"""
        pass
```

### 2.9 Knowledge Output 模块

```python
# 文件: knowledge_output.py

class KnowledgeOutput:
    """知识库输出"""
    
    @staticmethod
    def format_issue(
        issue_data: Dict,
        analysis_data: Dict = None
    ) -> Dict:
        """
        格式化单个 Issue
        
        Returns:
            {
                'knowledge_type': 'JIRA_ISSUE',
                'id': str,
                'title': str,
                'tags': List[str],
                'severity': {
                    'priority': str,
                    'status': str
                },
                'environment': Dict,
                'problem': {
                    'description': str,
                    'reproduction': List[str]
                },
                'analysis': {
                    'error_type': List[str],
                    'root_cause': str,
                    'conclusions': List[str]
                },
                'attachments': Dict,
                'code_change': Dict,
                'metadata': Dict
            }
        """
        pass
    
    @staticmethod
    def export_knowledge_base(
        issues: List[Dict],
        output_file: str = None
    ) -> Dict:
        """导出知识库"""
        pass
    
    @staticmethod
    def query_knowledge(kb: Dict, query: Dict) -> List[Dict]:
        """查询知识库"""
        pass
```

---

## 3. 数据模型

### 3.1 Issue 数据结构

```python
{
    'key': 'PERF-123',
    'summary': '[性能] 桌面滑动掉帧',
    'description': '问题描述...',
    'labels': ['performance', 'fps', 'jank'],
    'components': ['SurfaceFlinger', 'UX'],
    'priority': 'High',
    'status': 'Open',
    'issue_type': 'Bug',
    'reporter': 'zhangsan',
    'assignee': 'lisi',
    'fix_versions': ['v1.0', 'v1.1'],
    'created': '2024-01-01T00:00:00Z',
    'updated': '2024-01-02T00:00:00Z',
    'attachments': [
        {
            'id': '12345',
            'filename': 'trace.perfetto',
            'size': 1024000,
            'mimeType': 'application/octet-stream',
            'content': 'https://jira.com/attachment/12345'
        }
    ],
    'comments': [
        {
            'id': 'comment-1',
            'author': 'zhangsan',
            'body': '复现步骤：1. 打开桌面 2. 快速滑动',
            'created': '2024-01-01T10:00:00Z'
        }
    ]
}
```

### 3.2 分析结果数据结构

```python
{
    'issue_key': 'PERF-123',
    'images': [
        {
            'filename': 'screenshot.png',
            'analysis': {
                'result': 'UI 正常，无异常',
                'issues': []
            },
            'quick_detection': {
                'is_white_screen': False,
                'is_black_screen': False
            }
        }
    ],
    'videos': [
        {
            'filename': 'record.mp4',
            'video_info': {
                'fps': 60.0,
                'duration': 5.0
            },
            'scenarios': ['桌面滑动'],
            'jank_points': [
                {'time': '1.2s', 'description': '明显卡顿'}
            ]
        }
    ],
    'traces': [
        {
            'filename': 'trace.perfetto',
            'frame_stats': {
                'drop_rate': 15.5,
                'jank_rate': 20.0
            },
            'conclusions': [
                'CPU Boost 结束过早',
                '调度延迟超过 20ms'
            ]
        }
    ]
}
```

---

## 4. 接口定义

### 4.1 CLI 命令接口

| 命令 | 参数 | 说明 |
|------|------|------|
| `search-labels` | `<labels> [--project] [--type] [--max-results]` | 按 Label 搜索 |
| `search-project` | `<project> [--labels] [--type] [--max-results]` | 按项目搜索 |
| `search-text` | `<text> [--project] [--max-results]` | 全文搜索 |
| `analyze-issue` | `<issue_key> [-o]` | 完整分析 Issue |
| `analyze-feature` | `<feature_key> [--max-issues] [--no-analysis] [-o]` | 分析 Feature |
| `analyze-image` | `<file> [-o]` | 分析图片 |
| `analyze-video` | `<file> [--no-frames] [-o]` | 分析视频 |
| `analyze-bugreport` | `<file> [-o]` | 分析 Bug Report |
| `analyze-trace` | `<file> [-o]` | 分析 Trace |
| `analyze-gerrit` | `<change_id> [-o]` | 分析 Gerrit |
| `fetch` | [--jql] [--max-results]` | 批量抓取 |
| `list` | [--project]` | 列出 Issue |
| `export-knowledge` | [-o] [--project]` | 导出知识库 |
| `query-knowledge` | [--id/--tag/--severity/--keyword]` | 查询知识库 |

### 4.2 配置接口

```python
config = {
    'jira': {
        'url': str,
        'user': str,
        'api_token': str
    },
    'gerrit': {
        'url': str,
        'user': str,
        'token': str
    },
    'ai': {
        'provider': 'openai' | 'gemini',
        'api_key': str,
        'image_model': str,
        'video_model': str
    },
    'search': {
        'jql': str,
        'max_results': int
    },
    'download': {
        'extensions': List[str],
        'max_size': int,
        'concurrent': int
    },
    'output': {
        'base_dir': str
    }
}
```

---

## 5. 错误处理

### 5.1 错误码

| 错误码 | 说明 |
|--------|------|
| 1001 | JIRA 连接失败 |
| 1002 | JIRA 认证失败 |
| 1003 | JIRA 搜索超时 |
| 2001 | 下载失败 |
| 2002 | 文件不存在 |
| 3001 | AI 分析失败 |
| 3002 | AI API 限流 |
| 4001 | 存储失败 |
| 4002 | 知识库导出失败 |

### 5.2 异常处理

```python
try:
    issue = client.get_issue_detail(issue_key)
except JIRAError as e:
    if e.status_code == 401:
        raise AuthenticationError("JIRA 认证失败，请检查凭据")
    elif e.status_code == 404:
        raise NotFoundError(f"Issue {issue_key} 不存在")
    else:
        raise JIRAError(f"JIRA 错误: {e}")
```

---

## 6. 安全设计

### 6.1 凭据管理

- 配置文件中的凭据使用环境变量或 .env 文件
- 不提交到代码仓库
- 支持密钥管理系统集成

### 6.2 API 限流

- JIRA API: 每秒最多 2 次请求
- AI API: 自动重试 + 退避

---

## 7. 性能优化

### 7.1 并发下载

- 使用 ThreadPoolExecutor 并发下载
- 默认 3 个并发

### 7.2 缓存

- 索引缓存到内存
- 支持断点续传

### 7.3 大文件处理

- 流式下载
- 分块写入

---

**文档结束**
