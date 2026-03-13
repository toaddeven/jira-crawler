"""知识库管理"""
import json
import os
import logging
from typing import Dict, List
from storage import Storage

logger = logging.getLogger(__name__)


class KnowledgeBase:
    """知识库管理"""
    
    def __init__(self, base_dir: str):
        self.storage = Storage(base_dir)
        self.base_dir = base_dir
    
    def build_from_issues(self, issues: List[Dict]) -> Dict:
        """从 Issue 列表构建知识库"""
        knowledge = {
            'version': '1.0',
            'total_issues': len(issues),
            'issues': []
        }
        
        for issue in issues:
            # 提取关键信息
            kb_entry = {
                'key': issue.get('key'),
                'title': issue.get('title', ''),
                'severity': issue.get('severity', ''),
                'components': issue.get('components', []),
                'labels': issue.get('labels', []),
                'environment': issue.get('environment', {}),
                'reproduction_steps': issue.get('reproduction_steps', []),
                'description': issue.get('description', '')[:5000],  # 限制长度
                'created': issue.get('created'),
                'attachment_types': self._count_attachment_types(issue),
            }
            
            knowledge['issues'].append(kb_entry)
        
        return knowledge
    
    def _count_attachment_types(self, issue: Dict) -> Dict:
        """统计附件类型"""
        # 从 issue.json 读取附件信息
        issue_dir = self.storage.get_issue_dir(issue['key'])
        att_file = os.path.join(issue_dir, 'attachments.json')
        
        if os.path.exists(att_file):
            with open(att_file, 'r') as f:
                attachments = json.load(f)
            
            counts = {}
            for att in attachments:
                att_type = att.get('type', 'other')
                counts[att_type] = counts.get(att_type, 0) + 1
            
            return counts
        
        return {}
    
    def export(self, output_file: str = None) -> str:
        """导出知识库"""
        # 加载所有 issues
        all_issues = []
        index = self.storage.load_index()
        
        for idx in index['issues']:
            issue_dir = self.storage.get_issue_dir(idx['key'])
            json_file = os.path.join(issue_dir, 'issue.json')
            
            if os.path.exists(json_file):
                with open(json_file, 'r', encoding='utf-8') as f:
                    issue = json.load(f)
                    all_issues.append(issue)
        
        # 构建知识库
        knowledge = self.build_from_issues(all_issues)
        
        # 保存
        if output_file is None:
            output_file = os.path.join(self.base_dir, 'export', 'knowledge.json')
        
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(knowledge, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Exported knowledge base to {output_file}")
        
        return output_file
    
    def get_stats(self) -> Dict:
        """获取统计信息"""
        index = self.storage.load_index()
        
        stats = {
            'total_issues': len(index['issues']),
            'by_severity': {},
            'by_component': {},
            'by_project': {},
        }
        
        for issue in index['issues']:
            # 按严重程度统计
            severity = issue.get('severity', 'unknown')
            stats['by_severity'][severity] = stats['by_severity'].get(severity, 0) + 1
            
            # 按组件统计
            for comp in issue.get('components', []):
                stats['by_component'][comp] = stats['by_component'].get(comp, 0) + 1
            
            # 按项目统计
            project = issue['key'].split('-')[0] if '-' in issue['key'] else 'UNKNOWN'
            stats['by_project'][project] = stats['by_project'].get(project, 0) + 1
        
        return stats
