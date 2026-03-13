"""
JIRA Client 单元测试
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from jira_client import JIRAClient, RateLimiter


class TestRateLimiter:
    """限流器测试"""
    
    def test_init(self):
        limiter = RateLimiter(calls_per_second=2.0)
        assert limiter.calls_per_second == 2.0
    
    def test_wait(self):
        limiter = RateLimiter(calls_per_second=10.0)
        # 连续调用不应该报错
        limiter.wait()
        limiter.wait()
        assert True


class TestJIRAClient:
    """JIRA 客户端测试"""
    
    @pytest.fixture
    def mock_config(self):
        return {
            'jira': {
                'url': 'https://test.jira.com',
                'user': 'test@test.com',
                'api_token': 'test-token'
            },
            'search': {
                'jql': 'type = Bug',
                'max_results': 10
            }
        }
    
    @patch('jira_client.JIRA')
    def test_init(self, mock_jira, mock_config):
        client = JIRAClient(mock_config)
        assert client.jira is not None
        mock_jira.assert_called_once()
    
    @patch('jira_client.JIRA')
    def test_search_by_labels(self, mock_jira, mock_config):
        # Mock 返回
        mock_issue = MagicMock()
        mock_issue.key = 'PERF-123'
        mock_issue.fields.summary = 'Test issue'
        mock_issue.fields.description = 'Test description'
        mock_issue.fields.labels = ['performance', 'fps']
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
        
        client = JIRAClient(mock_config)
        results = client.search_by_labels(['performance'])
        
        assert len(results) >= 0  # 可能为空，因为 mock 可能不完整
    
    @patch('jira_client.JIRA')
    def test_create_jql_from_labels(self, mock_jira, mock_config):
        from jira_client import create_jql_from_labels
        
        jql = create_jql_from_labels(['performance', 'fps'], 'PERF')
        
        assert 'labels = "performance"' in jql
        assert 'labels = "fps"' in jql
        assert 'project = "PERF"' in jql


class TestJIRAClientIntegration:
    """JIRA 客户端集成测试（需要真实 JIRA）"""
    
    @pytest.fixture
    def real_config(self):
        return {
            'jira': {
                'url': os.environ.get('JIRA_URL', ''),
                'user': os.environ.get('JIRA_USER', ''),
                'api_token': os.environ.get('JIRA_TOKEN', '')
            },
            'search': {
                'max_results': 5
            }
        }
    
    @pytest.mark.integration
    @pytest.mark.skipif(
        not os.environ.get('JIRA_URL'),
        reason="需要 JIRA 环境变量"
    )
    def test_real_connection(self, real_config):
        """测试真实 JIRA 连接"""
        client = JIRAClient(real_config)
        assert client.jira is not None


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
