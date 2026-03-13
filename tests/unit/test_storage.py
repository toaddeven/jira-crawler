"""
Storage 单元测试
"""
import pytest
import os
import sys
import json
import tempfile
import shutil

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from storage import Storage


class TestStorage:
    """存储测试"""
    
    @pytest.fixture
    def temp_dir(self):
        """创建临时目录"""
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp)
    
    @pytest.fixture
    def storage(self, temp_dir):
        return Storage(temp_dir)
    
    def test_init(self, temp_dir):
        """测试初始化"""
        storage = Storage(temp_dir)
        assert storage.base_dir == temp_dir
        assert os.path.exists(temp_dir)
    
    def test_get_issue_dir(self, storage):
        """测试获取 Issue 目录"""
        issue_dir = storage.get_issue_dir('PERF-123')
        
        # 应该包含日期和 issue key
        assert 'PERF-123' in issue_dir
        assert os.path.exists(issue_dir)
    
    def test_get_issue_dir_with_date(self, storage):
        """测试带日期的 Issue 目录"""
        issue_dir = storage.get_issue_dir('PERF-123', '2024-01')
        
        assert 'PERF-123' in issue_dir
        assert '2024-01' in issue_dir
    
    def test_save_issue(self, storage):
        """测试保存 Issue"""
        issue = {
            'key': 'PERF-123',
            'title': 'Test issue',
            'summary': 'Test summary',
            'description': 'Test description',
            'labels': ['performance', 'fps'],
            'components': ['UX'],
            'priority': 'High',
            'status': 'Open',
            'created': '2024-01-01',
            'updated': '2024-01-02'
        }
        
        path = storage.save_issue(issue)
        
        assert os.path.exists(path)
        assert os.path.exists(os.path.join(path, 'issue.json'))
    
    def test_load_index(self, storage):
        """测试加载索引"""
        index = storage.load_index()
        
        assert 'issues' in index
        assert index['issues'] == []
    
    def test_save_and_load_index(self, storage):
        """测试保存和加载索引"""
        issues = [
            {'key': 'PERF-1', 'title': 'Issue 1'},
            {'key': 'PERF-2', 'title': 'Issue 2'}
        ]
        
        storage.save_index(issues)
        loaded = storage.load_index()
        
        assert len(loaded['issues']) == 2
    
    def test_add_to_index(self, storage):
        """测试添加到索引"""
        issue = {
            'key': 'PERF-123',
            'title': 'Test issue',
            'severity': 'high',
            'components': ['UX'],
            'created': '2024-01-01',
            'attachment_count': 0
        }
        
        storage.add_to_index(issue)
        
        index = storage.load_index()
        assert len(index['issues']) == 1
        assert index['issues'][0]['key'] == 'PERF-123'
    
    def test_add_duplicate_to_index(self, storage):
        """测试添加重复 Issue"""
        issue = {
            'key': 'PERF-123',
            'title': 'Test issue',
            'severity': 'high',
            'components': ['UX'],
            'created': '2024-01-01',
            'attachment_count': 0
        }
        
        storage.add_to_index(issue)
        storage.add_to_index(issue)  # 重复添加
        
        index = storage.load_index()
        # 应该只有一个
        assert len([i for i in index['issues'] if i['key'] == 'PERF-123']) == 1
    
    def test_list_issues(self, storage):
        """测试列出 Issues"""
        # 添加一些 issues
        for i in range(5):
            issue = {
                'key': f'PERF-{i}',
                'title': f'Issue {i}',
                'severity': 'high',
                'components': ['UX'],
                'created': '2024-01-01',
                'attachment_count': 0
            }
            storage.add_to_index(issue)
        
        issues = storage.list_issues()
        assert len(issues) == 5
    
    def test_list_issues_by_project(self, storage):
        """测试按项目列出 Issues"""
        # 添加不同项目的 issues
        for i in range(3):
            issue = {
                'key': f'PERF-{i}',
                'title': f'Issue {i}',
                'severity': 'high',
                'components': ['UX'],
                'created': '2024-01-01',
                'attachment_count': 0
            }
            storage.add_to_index(issue)
        
        for i in range(2):
            issue = {
                'key': f'BUG-{i}',
                'title': f'Bug {i}',
                'severity': 'high',
                'components': ['UX'],
                'created': '2024-01-01',
                'attachment_count': 0
            }
            storage.add_to_index(issue)
        
        # 列出 PERF 项目
        perf_issues = storage.list_issues('PERF')
        assert len(perf_issues) == 3
        
        # 列出 BUG 项目
        bug_issues = storage.list_issues('BUG')
        assert len(bug_issues) == 2
    
    def test_search_issues(self, storage):
        """测试搜索 Issues"""
        # 添加 issues
        issues_data = [
            {'key': 'PERF-1', 'title': '桌面滑动掉帧', 'severity': 'high', 'components': ['SurfaceFlinger'], 'created': '2024-01-01', 'attachment_count': 0},
            {'key': 'PERF-2', 'title': '应用启动慢', 'severity': 'medium', 'components': ['Launcher'], 'created': '2024-01-01', 'attachment_count': 0},
            {'key': 'PERF-3', 'title': '内存泄漏', 'severity': 'high', 'components': ['Memory'], 'created': '2024-01-01', 'attachment_count': 0},
        ]
        
        for issue in issues_data:
            storage.add_to_index(issue)
        
        # 搜索
        results = storage.search_issues('掉帧')
        assert len(results) == 1
        assert results[0]['key'] == 'PERF-1'
        
        results = storage.search_issues('SurfaceFlinger')
        assert len(results) == 1


class TestStorageEdgeCases:
    """存储边界情况测试"""
    
    @pytest.fixture
    def temp_dir(self):
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp)
    
    def test_nonexistent_issue(self, temp_dir):
        """测试不存在的 Issue"""
        storage = Storage(temp_dir)
        
        issues = storage.list_issues()
        assert len(issues) == 0
    
    def test_empty_search(self, temp_dir):
        """测试空搜索"""
        storage = Storage(temp_dir)
        
        results = storage.search_issues('nonexistent')
        assert len(results) == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
