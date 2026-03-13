"""
JIRA API 客户端 - 增强版
支持 label 搜索、评论分析、变更历史
"""
import logging
import time
import requests
from typing import List, Dict, Optional
from jira import JIRA
from jira.exceptions import JIRAError
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)


class RateLimiter:
    """简单的限流器"""
    
    def __init__(self, calls_per_second: float = 2.0):
        self.calls_per_second = calls_per_second
        self.last_call = 0
    
    def wait(self):
        """等待直到可以发起请求"""
        elapsed = time.time() - self.last_call
        min_interval = 1.0 / self.calls_per_second
        if elapsed < min_interval:
            time.sleep(min_interval - elapsed)
        self.last_call = time.time()


class JIRAClient:
    """JIRA API 客户端 - 增强版"""
    
    def __init__(self, config: dict):
        self.config = config
        self.jira = None
        self.rate_limiter = RateLimiter(calls_per_second=2.0)
        self._connect()
    
    def _connect(self):
        """连接 JIRA"""
        jira_config = self.config['jira']
        options = {
            'server': jira_config['url'],
            'verify': True,
        }
        
        # 创建带重试的 session
        session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        self.jira = JIRA(
            options=options,
            basic_auth=(jira_config['user'], jira_config['api_token']),
            session=session
        )
        logger.info(f"Connected to JIRA: {jira_config['url']}")
    
    def _retry_with_backoff(self, func, max_retries: int = 3):
        """带退避的重试"""
        for attempt in range(max_retries):
            try:
                self.rate_limiter.wait()
                return func()
            except JIRAError as e:
                if e.status_code == 429 and attempt < max_retries - 1:
                    wait_time = int(e.headers.get('Retry-After', 60))
                    logger.warning(f"Rate limited, waiting {wait_time}s (attempt {attempt+1}/{max_retries})")
                    time.sleep(wait_time)
                elif e.status_code == 500 and attempt < max_retries - 1:
                    logger.warning(f"Server error, retrying in 5s (attempt {attempt+1}/{max_retries})")
                    time.sleep(5)
                else:
                    logger.error(f"JIRA Error: {e}")
                    raise
            except requests.exceptions.RequestException as e:
                if attempt < max_retries - 1:
                    logger.warning(f"Request error: {e}, retrying (attempt {attempt+1}/{max_retries})")
                    time.sleep(2 ** attempt)
                else:
                    logger.error(f"Request failed after {max_retries} attempts: {e}")
                    raise
    
    # ==================== 搜索功能 ====================
    
    def search_by_labels(self, labels: List[str], project: str = None, 
                        issue_type: str = 'Bug', max_results: int = 100) -> List[Dict]:
        """
        根据 Label 搜索 Issue
        
        Args:
            labels: 标签列表
            project: 项目过滤（可选）
            issue_type: Issue 类型（默认 Bug）
            max_results: 最大结果数
            
        Returns:
            Issue 列表
        """
        # 构建 JQL
        label_query = ' OR '.join([f'labels = "{label}"' for label in labels])
        jql_parts = [f'type = "{issue_type}"', f'({label_query})']
        
        if project:
            jql_parts.append(f'project = "{project}"')
        
        jql = ' AND '.join(jql_parts) + ' ORDER BY created DESC'
        
        logger.info(f"Searching with JQL: {jql}")
        
        return self.search_issues(jql=jql, max_results=max_results)
    
    def search_by_project(self, project: str, labels: List[str] = None,
                          issue_type: str = 'Bug', max_results: int = 100) -> List[Dict]:
        """根据项目搜索"""
        jql_parts = [f'project = "{project}"', f'type = "{issue_type}"']
        
        if labels:
            label_query = ' OR '.join([f'labels = "{label}"' for label in labels])
            jql_parts.append(f'({label_query})')
        
        jql = ' AND '.join(jql_parts) + ' ORDER BY created DESC'
        
        return self.search_issues(jql=jql, max_results=max_results)
    
    def search_by_text(self, text: str, project: str = None,
                       max_results: int = 100) -> List[Dict]:
        """全文搜索"""
        jql_parts = [f'text ~ "{text}"']
        
        if project:
            jql_parts.append(f'project = "{project}"')
        
        jql = ' AND '.join(jql_parts) + ' ORDER BY created DESC'
        
        return self.search_issues(jql=jql, max_results=max_results)
    
    def search_issues(self, jql: str = None, max_results: int = 100) -> List[Dict]:
        """搜索 Issue"""
        if jql is None:
            jql = self.config['search']['jql']
        
        max_results = max_results or self.config['search']['max_results']
        
        issues = []
        start_at = 0
        chunk_size = 50
        
        while start_at < max_results:
            try:
                results = self._retry_with_backoff(lambda: self.jira.search_issues(
                    jql,
                    startAt=start_at,
                    maxResults=min(chunk_size, max_results - start_at),
                    fields='summary,description,created,updated,labels,'
                           'components,priority,status,attachment,comment,'
                           'issuetype,reporter,assignee,fixVersions'
                ))
                
                if not results:
                    break
                
                for issue in results:
                    issues.append(self._parse_issue(issue))
                
                start_at += len(results)
                logger.info(f"Fetched {start_at}/{max_results} issues")
                
                if len(results) < chunk_size:
                    break
                    
            except Exception as e:
                logger.error(f"Failed to fetch issues: {e}")
                break
        
        return issues
    
    # ==================== 详情获取 ====================
    
    def get_issue_detail(self, issue_key: str) -> Dict:
        """获取 Issue 完整详情"""
        
        def _fetch():
            return self.jira.issue(
                issue_key,
                fields='summary,description,created,updated,labels,components,'
                       'priority,status,attachment,comment,issuetype,'
                       'reporter,assignee,fixVersions,versions,'
                       'customfield_.*'
            )
        
        issue = self._retry_with_backoff(_fetch)
        return self._parse_issue(issue)
    
    def get_issue_comments(self, issue_key: str) -> List[Dict]:
        """获取 Issue 的所有评论"""
        
        def _fetch():
            return self.jira.comments(issue_key)
        
        comments = self._retry_with_backoff(_fetch)
        
        result = []
        for comment in comments:
            result.append({
                'id': comment.id,
                'author': comment.author.displayName if comment.author else 'Unknown',
                'body': self._extract_text_from_content(comment.body),
                'created': str(comment.created) if comment.created else None,
                'updated': str(comment.updated) if hasattr(comment, 'updated') and comment.updated else None,
            })
        
        return result
    
    def get_issue_changes(self, issue_key: str) -> List[Dict]:
        """获取 Issue 的变更历史"""
        
        def _fetch():
            return self.jira.editmeta(issue_key)
        
        # 获取 changelog
        def _fetch_changelog():
            issue = self.jira.issue(issue_key, fields='created', expand='changelog')
            return issue.fields.changelog if hasattr(issue.fields, 'changelog') else None
        
        changelog = self._retry_with_backoff(_fetch_changelog)
        
        if not changelog:
            return []
        
        changes = []
        for change in changelog.histories:
            for item in change.items:
                changes.append({
                    'id': change.id,
                    'author': change.author.displayName if change.author else 'Unknown',
                    'created': str(change.created),
                    'field': item.field,
                    'from_string': item.fromString,
                    'to_string': item.toString,
                })
        
        return changes
    
    def get_issue_attachments(self, issue_key: str) -> List[Dict]:
        """获取 Issue 的附件列表"""
        issue = self.get_issue_detail(issue_key)
        return issue.get('attachments', [])
    
    # ==================== 解析 ====================
    
    def _parse_issue(self, issue) -> Dict:
        """解析 Issue 对象"""
        # 获取附件信息
        attachments = []
        if hasattr(issue.fields, 'attachment'):
            for att in issue.fields.attachment:
                attachments.append({
                    'id': att.id,
                    'filename': att.filename,
                    'size': att.size,
                    'mimeType': att.mimeType,
                    'content': att.content,
                    'created': str(att.created) if att.created else None,
                })
        
        # 获取评论
        comments = []
        if hasattr(issue.fields, 'comment'):
            for comment in issue.fields.comment.comments:
                body = ''
                if hasattr(comment, 'body'):
                    if hasattr(comment.body, 'get_text'):
                        body = comment.body.get_text()
                    else:
                        body = str(comment.body)
                
                comments.append({
                    'id': comment.id,
                    'author': comment.author.displayName if comment.author else 'Unknown',
                    'body': body,
                    'created': str(comment.created) if hasattr(comment, 'created') and comment.created else None,
                })
        
        # 获取组件
        components = []
        if hasattr(issue.fields, 'components'):
            components = [c.name for c in issue.fields.components]
        
        # 获取标签
        labels = []
        if hasattr(issue.fields, 'labels'):
            labels = issue.fields.labels or []
        
        # 获取修复版本
        fix_versions = []
        if hasattr(issue.fields, 'fixVersions'):
            fix_versions = [v.name for v in issue.fields.fixVersions]
        
        # 获取类型
        issue_type = ''
        if hasattr(issue.fields, 'issuetype'):
            issue_type = issue.fields.issuetype.name
        
        # 获取优先级
        priority = ''
        if hasattr(issue.fields, 'priority'):
            priority = issue.fields.priority.name if issue.fields.priority else ''
        
        # 获取状态
        status = ''
        if hasattr(issue.fields, 'status'):
            status = issue.fields.status.name if issue.fields.status else ''
        
        # 获取报告人
        reporter = ''
        if hasattr(issue.fields, 'reporter') and issue.fields.reporter:
            reporter = issue.fields.reporter.displayName
        
        # 获取负责人
        assignee = ''
        if hasattr(issue.fields, 'assignee') and issue.fields.assignee:
            assignee = issue.fields.assignee.displayName
        
        return {
            'key': issue.key,
            'summary': issue.fields.summary if hasattr(issue.fields, 'summary') else '',
            'description': self._extract_text_from_content(issue.fields.description) if hasattr(issue.fields, 'description') and issue.fields.description else '',
            'labels': labels,
            'components': components,
            'priority': priority,
            'status': status,
            'issue_type': issue_type,
            'reporter': reporter,
            'assignee': assignee,
            'fix_versions': fix_versions,
            'created': str(issue.fields.created) if hasattr(issue.fields, 'created') and issue.fields.created else None,
            'updated': str(issue.fields.updated) if hasattr(issue.fields, 'updated') and issue.fields.updated else None,
            'attachments': attachments,
            'comments': comments,
        }
    
    def _extract_text_from_content(self, content) -> str:
        """从 JIRA 内容中提取纯文本"""
        if not content:
            return ''
        
        # 如果是对象（有 get_text 方法）
        if hasattr(content, 'get_text'):
            return content.get_text()
        
        # 如果是字符串
        return str(content)
    
    def download_attachment(self, url: str, filename: str, session: requests.Session) -> bool:
        """下载附件"""
        try:
            self.rate_limiter.wait()
            
            response = session.get(
                url, 
                auth=(self.config['jira']['user'], self.config['jira']['api_token']), 
                stream=True,
                timeout=300
            )
            response.raise_for_status()
            
            with open(filename, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            logger.info(f"Downloaded: {filename}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to download {filename}: {e}")
            return False


# 便捷函数
def create_jql_from_labels(labels: List[str], project: str = None, 
                           issue_type: str = 'Bug') -> str:
    """根据标签生成 JQL"""
    label_query = ' OR '.join([f'labels = "{label}"' for label in labels])
    jql_parts = [f'type = "{issue_type}"', f'({label_query})']
    
    if project:
        jql_parts.append(f'project = "{project}"')
    
    return ' AND '.join(jql_parts) + ' ORDER BY created DESC'
