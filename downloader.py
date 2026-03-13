"""附件下载器 - 增强版"""
import os
import logging
import hashlib
from pathlib import Path
from typing import List, Dict, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
import time

logger = logging.getLogger(__name__)


class AttachmentType:
    """附件类型枚举"""
    PERFETTO = 'perfetto'
    VIDEO = 'video'
    IMAGE = 'image'
    LOG = 'log'
    SYSTRACE = 'systrace'
    OTHER = 'other'


class AttachmentDownloader:
    """附件下载器 - 增强版"""
    
    # 附件类型映射
    TYPE_MAPPING = {
        # Perfetto / Trace
        '.perfetto': AttachmentType.PERFETTO,
        '.traces': AttachmentType.PERFETTO,
        '.trace': AttachmentType.PERFETTO,
        
        # 视频
        '.mp4': AttachmentType.VIDEO,
        '.mkv': AttachmentType.VIDEO,
        '.webm': AttachmentType.VIDEO,
        '.avi': AttachmentType.VIDEO,
        
        # 图片
        '.png': AttachmentType.IMAGE,
        '.jpg': AttachmentType.IMAGE,
        '.jpeg': AttachmentType.IMAGE,
        '.gif': AttachmentType.IMAGE,
        
        # 日志
        '.txt': AttachmentType.LOG,
        '.log': AttachmentType.LOG,
        
        # Systrace
        '.html': AttachmentType.SYSTRACE,
        '.zip': AttachmentType.SYSTRACE,
    }
    
    def __init__(self, config: dict):
        self.config = config
        self.download_config = config.get('download', {})
        self.extensions = self.download_config.get('extensions', [])
        self.max_size = self.download_config.get('max_size', 500) * 1024 * 1024
        self.concurrent = self.download_config.get('concurrent', 3)
        
        # 创建 Session
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'JIRA-Crawler/1.0'
        })
        
        # 统计
        self.stats = {
            'success': 0,
            'skipped': 0,
            'failed': 0,
        }
    
    def get_attachment_type(self, filename: str) -> str:
        """获取附件类型"""
        ext = Path(filename).suffix.lower()
        return self.TYPE_MAPPING.get(ext, AttachmentType.OTHER)
    
    def should_download(self, filename: str, size: int) -> bool:
        """判断是否应该下载"""
        # 检查扩展名
        ext = Path(filename).suffix.lower()
        if ext not in self.extensions:
            logger.debug(f"Skipping {filename} - unsupported extension")
            return False
        
        # 检查大小
        if size > self.max_size:
            logger.warning(f"Skipping {filename} - too large ({size} bytes)")
            return False
        
        return True
    
    def verify_download(self, filepath: str, expected_size: int) -> bool:
        """验证下载的文件"""
        if not os.path.exists(filepath):
            return False
        
        actual_size = os.path.getsize(filepath)
        if actual_size < expected_size * 0.9:  # 允许10%误差
            logger.warning(f"File size mismatch: {filepath} ({actual_size} vs {expected_size})")
            return False
        
        return True
    
    def download(self, issue_key: str, attachments: List[Dict], output_dir: str) -> List[Dict]:
        """
        下载 Issue 的所有附件
        """
        # 创建 Issue 目录
        issue_dir = os.path.join(output_dir, issue_key, 'attachments')
        os.makedirs(issue_dir, exist_ok=True)
        
        # 筛选需要下载的附件
        to_download = []
        for att in attachments:
            if self.should_download(att['filename'], att['size']):
                to_download.append(att)
        
        logger.info(f"[{issue_key}] {len(to_download)} attachments to download (total: {len(attachments)})")
        
        # 重置统计
        self.stats = {'success': 0, 'skipped': 0, 'failed': 0}
        
        # 并发下载
        results = []
        with ThreadPoolExecutor(max_workers=self.concurrent) as executor:
            futures = {}
            
            for att in to_download:
                filename = self._safe_filename(att['filename'])
                filepath = os.path.join(issue_dir, filename)
                
                # 断点续传：检查文件是否已存在且完整
                if os.path.exists(filepath):
                    if self.verify_download(filepath, att['size']):
                        logger.info(f"[{issue_key}] Skip existing: {filename}")
                        self.stats['skipped'] += 1
                        results.append({
                            'filename': filename,
                            'path': filepath,
                            'type': self.get_attachment_type(filename),
                            'skipped': True
                        })
                        continue
                    else:
                        # 文件不完整，删除后重新下载
                        logger.info(f"[{issue_key}] Incomplete file, redownloading: {filename}")
                        os.remove(filepath)
                
                future = executor.submit(
                    self._download_with_retry,
                    att,
                    filepath,
                    issue_key,
                    max_retries=3
                )
                futures[future] = att
            
            # 等待完成
            for future in as_completed(futures):
                att = futures[future]
                try:
                    result = future.result()
                    if result:
                        results.append(result)
                        self.stats['success'] += 1
                    else:
                        self.stats['failed'] += 1
                except Exception as e:
                    logger.error(f"[{issue_key}] Failed to download {att['filename']}: {e}")
                    self.stats['failed'] += 1
        
        logger.info(f"[{issue_key}] Download complete: {self.stats['success']} success, {self.stats['skipped']} skipped, {self.stats['failed']} failed")
        
        return results
    
    def _download_with_retry(self, att: Dict, filepath: str, issue_key: str, max_retries: int = 3) -> Optional[Dict]:
        """带重试的下载"""
        filename = att['filename']
        
        for attempt in range(max_retries):
            try:
                # 获取下载 URL
                content_url = att['content']
                
                # 下载
                response = self.session.get(
                    content_url,
                    auth=(self.config['jira']['user'], self.config['jira']['api_token']),
                    stream=True,
                    timeout=300
                )
                response.raise_for_status()
                
                # 写入文件
                downloaded = 0
                with open(filepath, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                        downloaded += len(chunk)
                
                logger.info(f"[{issue_key}] Downloaded: {filename} ({downloaded} bytes)")
                
                return {
                    'filename': filename,
                    'path': filepath,
                    'type': self.get_attachment_type(filename),
                    'size': downloaded,
                    'skipped': False
                }
                
            except requests.exceptions.RequestException as e:
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    logger.warning(f"[{issue_key}] Retry {attempt+1}/{max_retries} for {filename}: {e}")
                    time.sleep(wait_time)
                else:
                    logger.error(f"[{issue_key}] Failed after {max_retries} attempts: {filename}: {e}")
                    # 删除失败的文件
                    if os.path.exists(filepath):
                        os.remove(filepath)
                    return None
    
    def _safe_filename(self, filename: str) -> str:
        """安全文件名"""
        # 替换非法字符
        safe = filename.replace('/', '_').replace('\\', '_').replace(':', '_')
        # 限制长度
        if len(safe) > 200:
            ext = Path(safe).suffix
            safe = safe[:200-len(ext)] + ext
        return safe
