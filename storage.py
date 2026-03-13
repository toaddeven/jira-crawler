"""本地存储"""
import os
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class Storage:
    """本地存储"""
    
    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        self.index_file = os.path.join(base_dir, 'index.json')
        os.makedirs(base_dir, exist_ok=True)
    
    def get_issue_dir(self, issue_key: str, date: str = None) -> str:
        """获取 Issue 目录"""
        if date is None:
            date = datetime.now().strftime('%Y-%m')
        
        # 从 issue key 提取项目名
        project = issue_key.split('-')[0] if '-' in issue_key else 'UNKNOWN'
        
        issue_dir = os.path.join(self.base_dir, 'projects', project, date, issue_key)
        os.makedirs(issue_dir, exist_ok=True)
        
        return issue_dir
    
    def save_issue(self, issue: Dict) -> str:
        """
        保存 Issue
        
        Args:
            issue: Issue 数据
            
        Returns:
            保存路径
        """
        issue_key = issue['key']
        
        # 从创建时间提取日期
        date = None
        if issue.get('created'):
            try:
                dt = datetime.fromisoformat(issue['created'].replace('Z', '+00:00'))
                date = dt.strftime('%Y-%m')
            except:
                pass
        
        issue_dir = self.get_issue_dir(issue_key, date)
        
        # 保存 JSON
        json_path = os.path.join(issue_dir, 'issue.json')
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(issue, f, ensure_ascii=False, indent=2)
        
        # 保存 Markdown
        from parser import IssueParser
        parser = IssueParser()
        md_path = os.path.join(issue_dir, 'description.md')
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(parser.format_markdown(issue))
        
        # 保存评论
        if issue.get('comments'):
            comments_path = os.path.join(issue_dir, 'comments.md')
            with open(comments_path, 'w', encoding='utf-8') as f:
                f.write("# 评论\n\n")
                for i, comment in enumerate(issue['comments'], 1):
                    f.write(f"## 评论 {i}\n")
                    f.write(f"- 作者: {comment.get('author', 'Unknown')}\n")
                    f.write(f"- 时间: {comment.get('created', '')}\n\n")
                    body = comment.get('body', '')
                    if hasattr(body, 'get_text'):
                        body = body.get_text()
                    f.write(f"{body}\n\n")
        
        logger.info(f"Saved issue {issue_key} to {issue_dir}")
        
        return issue_dir
    
    def save_attachments_result(self, issue_key: str, results: List[Dict]) -> None:
        """保存附件下载结果"""
        issue_dir = self.get_issue_dir(issue_key)
        
        result_path = os.path.join(issue_dir, 'attachments.json')
        with open(result_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
    
    def load_index(self) -> Dict:
        """加载索引"""
        if os.path.exists(self.index_file):
            with open(self.index_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {'issues': [], 'last_update': None}
    
    def save_index(self, issues: List[Dict]) -> None:
        """保存索引"""
        index = {
            'issues': issues,
            'last_update': datetime.now().isoformat(),
            'total': len(issues)
        }
        
        with open(self.index_file, 'w', encoding='utf-8') as f:
            json.dump(index, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Saved index with {len(issues)} issues")
    
    def add_to_index(self, issue: Dict) -> None:
        """添加 Issue 到索引"""
        index = self.load_index()
        
        # 检查是否已存在
        existing_keys = {i['key'] for i in index['issues']}
        if issue['key'] not in existing_keys:
            index['issues'].append({
                'key': issue['key'],
                'title': issue.get('title', ''),
                'severity': issue.get('severity', ''),
                'components': issue.get('components', []),
                'created': issue.get('created', ''),
                'attachment_count': issue.get('attachment_count', 0),
            })
            self.save_index(index['issues'])
    
    def list_issues(self, project: str = None) -> List[Dict]:
        """列出所有 Issue"""
        index = self.load_index()
        
        if project:
            return [i for i in index['issues'] if i['key'].startswith(project)]
        
        return index['issues']
    
    def search_issues(self, keyword: str) -> List[Dict]:
        """搜索 Issue"""
        index = self.load_index()
        keyword = keyword.lower()
        
        results = []
        for issue in index['issues']:
            if (keyword in issue.get('title', '').lower() or
                keyword in issue.get('key', '').lower() or
                any(keyword in c.lower() for c in issue.get('components', []))):
                results.append(issue)
        
        return results
