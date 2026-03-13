"""
Downloader 单元测试
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from downloader import AttachmentDownloader, AttachmentType


class TestAttachmentType:
    """附件类型常量测试"""
    
    def test_perfetto(self):
        assert AttachmentType.PERFETTO == 'perfetto'
    
    def test_video(self):
        assert AttachmentType.VIDEO == 'video'
    
    def test_image(self):
        assert AttachmentType.IMAGE == 'image'
    
    def test_log(self):
        assert AttachmentType.LOG == 'log'


class TestAttachmentDownloader:
    """下载器测试"""
    
    @pytest.fixture
    def mock_config(self):
        return {
            'jira': {
                'url': 'https://test.jira.com',
                'user': 'test@test.com',
                'api_token': 'test-token'
            },
            'download': {
                'extensions': ['.perfetto', '.mp4', '.png', '.txt'],
                'max_size': 500,
                'concurrent': 3
            }
        }
    
    @pytest.fixture
    def downloader(self, mock_config):
        return AttachmentDownloader(mock_config)
    
    def test_init(self, mock_config):
        downloader = AttachmentDownloader(mock_config)
        assert downloader.config == mock_config
        assert downloader.concurrent == 3
    
    def test_get_attachment_type_perfetto(self, downloader):
        assert downloader.get_attachment_type('trace.perfetto') == 'perfetto'
        assert downloader.get_attachment_type('trace.traces') == 'perfetto'
    
    def test_get_attachment_type_video(self, downloader):
        assert downloader.get_attachment_type('video.mp4') == 'video'
        assert downloader.get_attachment_type('video.mkv') == 'video'
    
    def test_get_attachment_type_image(self, downloader):
        assert downloader.get_attachment_type('screenshot.png') == 'image'
        assert downloader.get_attachment_type('screenshot.jpg') == 'image'
        assert downloader.get_attachment_type('screenshot.jpeg') == 'image'
    
    def test_get_attachment_type_log(self, downloader):
        assert downloader.get_attachment_type('log.txt') == 'log'
        assert downloader.get_attachment_type('log.log') == 'log'
    
    def test_get_attachment_type_other(self, downloader):
        assert downloader.get_attachment_type('file.pdf') == 'other'
        assert downloader.get_attachment_type('file.unknown') == 'other'
    
    def test_should_download_allowed_extension(self, downloader):
        """测试允许的扩展名"""
        assert downloader.should_download('file.mp4', 1000) is True
        assert downloader.should_download('file.perfetto', 1000) is True
        assert downloader.should_download('file.png', 1000) is True
    
    def test_should_download_disallowed_extension(self, downloader):
        """测试不允许的扩展名"""
        assert downloader.should_download('file.pdf', 1000) is False
        assert downloader.should_download('file.doc', 1000) is False
    
    def test_should_download_size_limit(self, downloader):
        """测试文件大小限制"""
        # 500MB = 500 * 1024 * 1024 bytes
        max_size = 500 * 1024 * 1024
        
        # 小文件应该下载
        assert downloader.should_download('file.mp4', 1000) is True
        
        # 超过限制不应该下载
        assert downloader.should_download('file.mp4', max_size + 1) is False
    
    @patch('downloader.requests.Session')
    def test_download_success(self, mock_session, downloader, tmp_path):
        """测试成功下载"""
        # Mock session
        mock_session_instance = MagicMock()
        mock_session.return_value = mock_session_instance
        
        # Mock response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.iter_content = lambda chunk_size: [b'test content']
        mock_session_instance.get.return_value = mock_response
        
        # Test
        result = downloader.download_single(
            {'content': 'http://test.com/file', 'filename': 'test.txt'},
            str(tmp_path / 'test.txt'),
            'TEST-1'
        )
        
        # Assert
        assert result is not None
        mock_session_instance.get.assert_called_once()
    
    def test_safe_filename(self, downloader):
        """测试安全文件名"""
        # 正常文件名
        assert downloader._safe_filename('test.txt') == 'test.txt'
        
        # 包含非法字符
        assert '/' not in downloader._safe_filename('test/file.txt')
        assert ':' not in downloader._safe_filename('c:\\test.txt')
        
        # 超长文件名
        long_name = 'a' * 300 + '.txt'
        safe = downloader._safe_filename(long_name)
        assert len(safe) <= 200


class TestDownloaderEdgeCases:
    """下载器边界情况测试"""
    
    @pytest.fixture
    def config(self):
        return {
            'jira': {'url': 'test', 'user': 'test', 'api_token': 'test'},
            'download': {
                'extensions': ['.mp4'],
                'max_size': 1,  # 1 byte for testing
                'concurrent': 1
            }
        }
    
    def test_zero_size_file(self, config):
        """测试零字节文件"""
        downloader = AttachmentDownloader(config)
        # 零字节文件应该可以下载
        assert downloader.should_download('file.mp4', 0) is True


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
