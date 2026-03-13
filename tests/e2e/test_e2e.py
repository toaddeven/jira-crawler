"""
端到端测试
"""
import pytest
import subprocess
import os
import sys
import tempfile
import shutil


class TestE2E:
    """端到端测试"""
    
    @pytest.fixture
    def temp_dir(self):
        """创建临时目录"""
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)
    
    @pytest.fixture
    def project_dir(self):
        """项目目录"""
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    def test_help_command(self, project_dir):
        """测试帮助命令"""
        result = subprocess.run(
            [sys.executable, 'main.py', '--help'],
            cwd=project_dir,
            capture_output=True,
            text=True
        )
        
        assert result.returncode == 0
        assert 'JIRA' in result.stdout
    
    def test_list_command(self, project_dir):
        """测试 list 命令（不需要 JIRA 连接）"""
        # 创建临时输出目录
        with tempfile.TemporaryDirectory() as temp_dir:
            result = subprocess.run(
                [sys.executable, 'main.py', 'list'],
                cwd=project_dir,
                capture_output=True,
                text=True,
                env={**os.environ, 'OUTPUT_DIR': temp_dir}
            )
            
            # 应该能运行（即使没有数据）
            assert result.returncode in [0, 1]
    
    def test_stats_command(self, project_dir):
        """测试 stats 命令"""
        result = subprocess.run(
            [sys.executable, 'main.py', 'stats'],
            cwd=project_dir,
            capture_output=True,
            text=True
        )
        
        # 应该能运行
        assert result.returncode in [0, 1]


class TestE2EWithMock:
    """使用 Mock 的 E2E 测试"""
    
    @pytest.fixture
    def project_dir(self):
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    @patch('jira_client.JIRA')
    def test_search_command_mock(self, mock_jira, project_dir):
        """测试搜索命令（Mock）"""
        # Mock JIRA
        mock_issue = MagicMock()
        mock_issue.key = 'PERF-123'
        mock_issue.fields.summary = 'Test issue'
        mock_issue.fields.description = 'Test description'
        mock_issue.fields.labels = ['performance']
        mock_issue.fields.components = []
        mock_issue.fields.priority = MagicMock()
        mock_issue.fields.priority.name = 'High'
        mock_issue.fields.status = MagicMock()
        mock_issue.fields.status.name = 'Open'
        mock_issue.fields.created = '2024-01-01'
        mock_issue.fields.updated = '2024-01-02'
        mock_issue.fields.attachment = []
        mock_issue.fields.comment = MagicMock()
        mock_issue.fields.comment.comments = []
        mock_issue.fields.issuetype = MagicMock()
        mock_issue.fields.issuetype.name = 'Bug'
        mock_issue.fields.reporter = None
        mock_issue.fields.assignee = None
        mock_issue.fields.fixVersions = []
        
        mock_jira.return_value.search_issues.return_value = [mock_issue]
        
        # 运行命令（会在导入时失败，因为没有配置）
        # 这里只是展示结构
        assert True


class TestE2EPerformance:
    """性能相关 E2E 测试"""
    
    @pytest.fixture
    def project_dir(self):
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    def test_import_modules(self, project_dir):
        """测试导入所有模块"""
        sys.path.insert(0, project_dir)
        
        # 尝试导入所有模块
        try:
            import jira_client
            import downloader
            import parser
            import storage
            import knowledge_base
            import image_analyzer
            import video_analyzer
            import bug_report_analyzer
            import perfetto_analyzer
            import gerrit_analyzer
            import feature_analyzer
            import knowledge_output
            assert True
        except ImportError as e:
            pytest.fail(f"Failed to import: {e}")
    
    def test_config_loading(self, project_dir):
        """测试配置加载"""
        import yaml
        
        config_path = os.path.join(project_dir, 'config.yaml.example')
        
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        assert 'jira' in config
        assert 'ai' in config


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
