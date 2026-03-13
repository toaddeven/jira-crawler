# 测试方案
# AI 性能问题知识学习系统

---

**版本**: 1.0
**日期**: 2024-01
**状态**: 测试方案

---

## 1. 测试策略

### 1.1 测试分层

```
┌─────────────────────────────────────────┐
│           端到端测试 (E2E)                │
│  • 完整流程测试                          │
│  • 性能/功耗测试                         │
├─────────────────────────────────────────┤
│           集成测试                        │
│  • 模块交互测试                          │
│  • API 接口测试                          │
├─────────────────────────────────────────┤
│           单元测试                        │
│  • 独立模块测试                          │
│  • 边界条件测试                          │
└─────────────────────────────────────────┘
```

### 1.2 测试工具选型

| 测试类型 | 工具 | 理由 |
|----------|------|------|
| 单元测试 | pytest | Python 主流 |
| E2E 测试 | pytest + requests | 简单易用 |
| 性能测试 | locust | 分布式压测 |
| Mock | unittest.mock | 内置库 |
| 覆盖率 | pytest-cov | 覆盖率报告 |

---

## 2. 单元测试

### 2.1 测试覆盖范围

| 模块 | 测试类 | 测试方法 |
|------|--------|----------|
| JIRA Client | `TestJIRAClient` | test_search, test_get_issue, test_download |
| Downloader | `TestDownloader` | test_download_file, test断点续传 |
| Parser | `TestParser` | test_parse_issue, test环境提取 |
| Storage | `TestStorage` | test_save_issue, test_load_index |
| KnowledgeOutput | `TestKnowledgeOutput` | test_format_issue, test_export |

### 2.2 测试用例示例

```python
# test_jira_client.py

class TestJIRAClient:
    """JIRA 客户端单元测试"""
    
    def test_search_by_labels(self, mock_jira):
        """测试按标签搜索"""
        client = JIRAClient(config)
        results = client.search_by_labels(['performance', 'fps'])
        
        assert len(results) > 0
        assert results[0]['key'].startswith(('PERF', 'JIRA'))
    
    def test_get_issue_detail(self, mock_jira):
        """测试获取 Issue 详情"""
        client = JIRAClient(config)
        issue = client.get_issue_detail('PERF-123')
        
        assert issue['key'] == 'PERF-123'
        assert 'summary' in issue
        assert 'description' in issue
    
    @pytest.mark.parametrize("labels,expected", [
        (['performance'], True),
        (['fps', 'jank'], True),
        (['random'], False),
    ])
    def test_label_filter(self, labels, expected):
        """测试标签过滤"""
        client = JIRAClient(config)
        results = client.search_by_labels(labels)
        
        if expected:
            assert len(results) > 0
        # 验证返回结果包含相关标签


# test_downloader.py

class TestDownloader:
    """下载器单元测试"""
    
    def test_download_small_file(self, tmp_path):
        """测试下载小文件"""
        downloader = Downloader(config)
        result = downloader.download('url', tmp_path / 'file.txt')
        
        assert result is True
        assert (tmp_path / 'file.txt').exists()
    
    def test断点续传(self, tmp_path):
        """测试断点续传"""
        # 模拟部分下载
        partial_file = tmp_path / 'partial.txt'
        partial_file.write_text('half')
        
        downloader = Downloader(config)
        result = downloader.download('url', partial_file)
        
        # 验证跳过已存在文件
        assert result.get('skipped') is True
    
    def test文件大小过滤(self):
        """测试文件大小过滤"""
        downloader = Downloader(config)
        
        # 小文件应该下载
        assert downloader.should_download('file.txt', 1000) is True
        
        # 超过限制不应下载
        assert downloader.should_download('large.zip', 1000*1000*1000) is False
```

### 2.3 运行单元测试

```bash
# 运行所有单元测试
pytest tests/unit/ -v

# 运行并生成覆盖率
pytest tests/unit/ --cov=jira_crawler --cov-report=html

# 运行特定模块
pytest tests/unit/test_jira_client.py -v

# 运行带标记的测试
pytest -m "not slow"
```

---

## 3. 集成测试

### 3.1 模块交互测试

| 测试场景 | 验证点 |
|----------|----------|
| JIRA → Storage | 搜索结果正确保存 |
| Storage → Knowledge | 索引正确更新 |
| Downloader → Analyzer | 附件正确传递给分析器 |

### 3.2 测试用例

```python
# test_integration.py

class TestJIRAToStorage:
    """JIRA 到存储的集成测试"""
    
    def test_search_and_save(self, jira_client, storage):
        """测试搜索并保存"""
        issues = jira_client.search_by_labels(['performance'])
        
        for issue in issues:
            storage.save_issue(issue)
        
        saved = storage.list_issues()
        assert len(saved) >= len(issues)


class TestDownloadToAnalyze:
    """下载到分析的集成测试"""
    
    def test_download_and_analyze(self, downloader, image_analyzer, tmp_path):
        """测试下载并分析图片"""
        # 下载测试图片
        downloader.download(TEST_IMAGE_URL, tmp_path / 'test.png')
        
        # 分析
        result = image_analyzer.analyze(tmp_path / 'test.png')
        
        assert 'analysis' in result
        assert 'issues' in result['analysis']
```

---

## 4. 端到端测试 (E2E)

### 4.1 E2E 测试场景

| 场景 | 测试步骤 | 验证点 |
|------|----------|----------|
| 搜索 JIRA | search-labels | 返回结果 |
| 完整分析 | analyze-issue | 生成完整报告 |
| Feature 分析 | analyze-feature | 生成统计 |
| 导出知识库 | export-knowledge | 生成 JSON |

### 4.2 E2E 测试用例

```python
# test_e2e.py

class TestE2E:
    """端到端测试"""
    
    @pytest.fixture
    def clean_output(self, tmp_path):
        """清理输出目录"""
        output = tmp_path / 'output'
        output.mkdir()
        return output
    
    def test_search_flow(self, clean_output):
        """测试搜索流程"""
        result = subprocess.run([
            'python', 'main.py',
            'search-labels', 'performance',
            '--max-results', '10'
        ], capture_output=True)
        
        assert result.returncode == 0
        assert 'Found' in result.stdout
    
    def test_full_analysis_flow(self, clean_output):
        """测试完整分析流程"""
        # 使用模拟 JIRA
        os.environ['MOCK_JIRA'] = '1'
        
        result = subprocess.run([
            'python', 'main.py',
            'analyze-issue', 'PERF-TEST-001',
            '-o', str(clean_output / 'result.json')
        ], capture_output=True)
        
        assert result.returncode == 0
        assert (clean_output / 'result.json').exists()
    
    def test_feature_batch_flow(self, clean_output):
        """测试 Feature 批量分析"""
        result = subprocess.run([
            'python', 'main.py',
            'analyze-feature', 'FEATURE-TEST',
            '--max-issues', '5',
            '--no-analysis'
        ], capture_output=True)
        
        assert result.returncode == 0
        assert '统计' in result.stdout
    
    def test_knowledge_export(self, clean_output):
        """测试知识库导出"""
        # 先有数据
        subprocess.run(['python', 'main.py', 'fetch', '--max-results', '5'])
        
        # 导出
        result = subprocess.run([
            'python', 'main.py',
            'export-knowledge',
            '-o', str(clean_output / 'kb.json')
        ], capture_output=True)
        
        assert result.returncode == 0
        assert (clean_output / 'kb.json').exists()
```

### 4.3 运行 E2E 测试

```bash
# 运行所有 E2E 测试
pytest tests/e2e/ -v

# 运行特定场景
pytest tests/e2e/test_e2e.py::TestE2E::test_full_analysis_flow -v

# 使用 pytest-xdist 并行运行
pytest tests/e2e/ -n auto
```

---

## 5. 性能测试

### 5.1 性能指标

| 指标 | 目标值 | 测试方法 |
|------|--------|----------|
| JIRA 搜索响应 | < 5s | time.time() |
| 单 Issue 分析 | < 30s | time.time() |
| 附件下载速度 | > 1MB/s | 计算带宽 |
| 知识库导出 | < 10s | time.time() |

### 5.2 性能测试用例

```python
# test_performance.py

class TestPerformance:
    """性能测试"""
    
    def test_jira_search_performance(self):
        """测试 JIRA 搜索性能"""
        client = JIRAClient(config)
        
        start = time.time()
        results = client.search_by_labels(['performance'], max_results=100)
        elapsed = time.time() - start
        
        assert elapsed < 5.0, f"Search took {elapsed}s, should be < 5s"
        print(f"Search completed in {elapsed:.2f}s")
    
    def test_attachment_download_speed(self, tmp_path):
        """测试附件下载速度"""
        downloader = Downloader(config)
        
        start = time.time()
        downloader.download(TEST_FILE_URL, tmp_path / 'test.zip')
        elapsed = time.time() - start
        
        file_size = (tmp_path / 'test.zip').stat().st_size
        speed_mbps = (file_size / 1024 / 1024) / elapsed
        
        assert speed_mbps > 1.0, f"Speed {speed_mbps:.2f} MB/s < 1 MB/s"
        print(f"Download speed: {speed_mbps:.2f} MB/s")
    
    @pytest.mark.benchmark
    def test_knowledge_export_performance(self):
        """测试知识库导出性能"""
        # 准备数据
        issues = [create_mock_issue() for _ in range(100)]
        
        start = time.time()
        kb = KnowledgeOutput.export_knowledge_base(issues)
        elapsed = time.time() - start
        
        assert elapsed < 10.0
        print(f"Export 100 issues in {elapsed:.2f}s")
```

### 5.3 压力测试 (可选)

```bash
# 使用 locust 进行压力测试
locust -f tests/performance/locustfile.py --host=http://localhost:8000
```

---

## 6. 功耗测试

### 6.1 功耗相关指标

| 场景 | 预期功耗 |
|------|----------|
| 空闲 (无操作) | < 1W |
| JIRA 搜索 | < 5W |
| 批量下载 | < 10W |
| AI 分析 | < 20W (GPU) |

### 6.2 功耗测试用例

```python
# test_power.py

class TestPowerConsumption:
    """功耗测试（需要硬件支持）"""
    
    @pytest.mark.skipif(not HAS_POWER_MONITOR, reason="需要功耗监控设备")
    def test_idle_power(self):
        """测试空闲功耗"""
        # 记录初始功耗
        power_before = get_power_usage()
        
        # 等待
        time.sleep(10)
        
        power_after = get_power_usage()
        
        assert power_after - power_before < 1.0
    
    @pytest.mark.skipif(not HAS_POWER_MONITOR, reason="需要功耗监控设备")
    def test_analysis_power(self):
        """测试分析功耗"""
        analyzer = ImageAnalyzer(config)
        
        power_start = get_power_usage()
        
        # 运行分析
        for _ in range(10):
            analyzer.analyze(TEST_IMAGE)
        
        power_peak = get_peak_power_usage()
        
        # GPU 分析时功耗应 < 50W
        assert power_peak < 50.0
```

---

## 7. 测试数据

### 7.1 Mock 数据

```python
# tests/fixtures/mock_data.py

MOCK_ISSUE = {
    'key': 'PERF-123',
    'summary': '[性能] 桌面滑动掉帧',
    'description': '测试描述...',
    'labels': ['performance', 'fps', 'jank'],
    'priority': 'High',
    'status': 'Open',
    'attachments': [
        {'filename': 'trace.perfetto', 'size': 1024*1024}
    ]
}

MOCK_CHANGE_ID = 'I1234567890abcdef1234567890abcdef12345678'
```

### 7.2 测试数据文件

```
tests/
├── fixtures/
│   ├── mock_issue.json
│   ├── mock_trace.perfetto
│   ├── mock_screenshot.png
│   └── mock_video.mp4
└── data/
    └── sample_jira_export.json
```

---

## 8. 测试执行

### 8.1 CI/CD 集成

```yaml
# .github/workflows/test.yml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-cov pytest-xdist
      
      - name: Run unit tests
        run: pytest tests/unit/ -v --cov
      
      - name: Run E2E tests
        run: pytest tests/e2e/ -v
        
      - name: Run performance tests
        run: pytest tests/performance/ -v --benchmark-only
```

### 8.2 本地运行

```bash
# 运行所有测试
make test

# 运行单元测试
make unit-test

# 运行 E2E 测试
make e2e-test

# 运行性能测试
make perf-test

# 生成覆盖率报告
make coverage
```

---

## 9. 测试矩阵

| 功能 | 单元测试 | 集成测试 | E2E | 性能 |
|------|----------|----------|-----|------|
| JIRA 搜索 | ✅ | ✅ | ✅ | ✅ |
| 附件下载 | ✅ | ✅ | ✅ | ✅ |
| 图片分析 | ✅ | ✅ | ✅ | ✅ |
| 视频分析 | ✅ | ✅ | ✅ | ✅ |
| Bug Report | ✅ | ✅ | ✅ | - |
| Trace 分析 | ✅ | ✅ | ✅ | - |
| Gerrit 分析 | ✅ | ✅ | ✅ | - |
| 知识库导出 | ✅ | ✅ | ✅ | ✅ |

---

**文档结束**
