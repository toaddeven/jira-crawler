"""
知识库输出单元测试
"""
import pytest
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from knowledge_output import KnowledgeOutput


class TestKnowledgeOutput:
    """知识输出测试"""
    
    def test_format_issue_minimal(self):
        """测试最小 Issue 格式化"""
        issue_data = {
            'key': 'PERF-123',
            'summary': 'Test issue',
            'labels': ['performance'],
            'priority': 'High',
            'status': 'Open'
        }
        
        result = KnowledgeOutput.format_issue(issue_data)
        
        assert result['knowledge_type'] == 'JIRA_ISSUE'
        assert result['id'] == 'PERF-123'
        assert result['title'] == 'Test issue'
    
    def test_format_issue_full(self):
        """测试完整 Issue 格式化"""
        issue_data = {
            'key': 'PERF-123',
            'summary': '桌面滑动掉帧',
            'labels': ['performance', 'fps'],
            'components': ['SurfaceFlinger'],
            'priority': 'High',
            'status': 'Open',
            'description': '桌面滑动时出现明显掉帧',
            'created': '2024-01-01',
            'updated': '2024-01-02',
            'reporter': 'zhangsan',
            'assignee': 'lisi'
        }
        
        analysis_data = {
            'error_type': ['PERFORMANCE'],
            'ai_summary': 'RenderThread 跑到小核',
            'environment': {
                'device': 'MT6895',
                'os': 'Android 13'
            }
        }
        
        result = KnowledgeOutput.format_issue(issue_data, analysis_data)
        
        assert result['tags'] == ['performance', 'fps', 'SurfaceFlinger']
        assert result['severity']['priority'] == 'High'
        assert result['environment']['device'] == 'MT6895'
    
    def test_format_issue_with_attachments(self):
        """测试带附件的 Issue"""
        issue_data = {
            'key': 'PERF-123',
            'summary': 'Test',
            'labels': []
        }
        
        analysis_data = {
            'images': [{'filename': 'screenshot.png'}],
            'videos': [{'filename': 'record.mp4'}],
            'traces': [{'filename': 'trace.perfetto'}],
            'bug_reports': [{'filename': 'log.txt'}]
        }
        
        result = KnowledgeOutput.format_issue(issue_data, analysis_data)
        
        assert len(result['attachments']['images']) == 1
        assert len(result['attachments']['videos']) == 1


class TestKnowledgeQuery:
    """知识查询测试"""
    
    @pytest.fixture
    def sample_kb(self):
        """示例知识库"""
        return {
            "knowledge": [
                {
                    "knowledge_type": "JIRA_ISSUE",
                    "id": "PERF-1",
                    "title": "桌面掉帧",
                    "tags": ["performance", "fps"],
                    "severity": {"priority": "High"},
                    "problem": {"description": "..."}
                },
                {
                    "knowledge_type": "JIRA_ISSUE",
                    "id": "PERF-2", 
                    "title": "内存泄漏",
                    "tags": ["memory", "oom"],
                    "severity": {"priority": "Critical"},
                    "problem": {"description": "..."}
                },
                {
                    "knowledge_type": "JIRA_ISSUE",
                    "id": "PERF-3",
                    "title": "启动慢",
                    "tags": ["performance", "startup"],
                    "severity": {"priority": "Medium"},
                    "problem": {"description": "..."}
                }
            ],
            "index": {
                "by_id": {"PERF-1": 0, "PERF-2": 1, "PERF-3": 2},
                "by_tag": {
                    "performance": ["PERF-1", "PERF-3"],
                    "fps": ["PERF-1"],
                    "memory": ["PERF-2"]
                },
                "by_severity": {
                    "High": ["PERF-1"],
                    "Critical": ["PERF-2"],
                    "Medium": ["PERF-3"]
                }
            }
        }
    
    def test_query_by_id(self, sample_kb):
        """测试按 ID 查询"""
        results = KnowledgeOutput.query_knowledge(sample_kb, {"id": "PERF-1"})
        
        assert len(results) == 1
        assert results[0]['id'] == 'PERF-1'
    
    def test_query_by_tag(self, sample_kb):
        """测试按标签查询"""
        results = KnowledgeOutput.query_knowledge(sample_kb, {"tag": "performance"})
        
        assert len(results) == 2
    
    def test_query_by_severity(self, sample_kb):
        """测试按严重程度查询"""
        results = KnowledgeOutput.query_knowledge(sample_kb, {"severity": "High"})
        
        assert len(results) == 1
        assert results[0]['severity']['priority'] == "High"
    
    def test_query_by_keyword(self, sample_kb):
        """测试关键词搜索"""
        results = KnowledgeOutput.query_knowledge(sample_kb, {"keyword": "掉帧"})
        
        assert len(results) == 1
        assert results[0]['id'] == "PERF-1"


class TestKnowledgeExport:
    """知识导出测试"""
    
    def test_export_knowledge_base(self):
        """测试知识库导出"""
        issues = [
            {'key': 'PERF-1', 'summary': 'Test 1', 'labels': ['performance']},
            {'key': 'PERF-2', 'summary': 'Test 2', 'labels': ['fps']}
        ]
        
        kb = KnowledgeOutput.export_knowledge_base(issues)
        
        assert kb['total_issues'] == 2
        assert len(kb['knowledge']) == 2
        assert 'index' in kb


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
