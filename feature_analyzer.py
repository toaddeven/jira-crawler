"""
Feature 分析模块
支持分析 Epic/Feature 下的所有子 JIRA
"""
import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class FeatureAnalyzer:
    """Feature 分析器"""
    
    def __init__(self, jira_client):
        self.jira_client = jira_client
    
    def analyze_feature(self, feature_key: str, max_issues: int = 100) -> Dict:
        """
        分析一个 Feature/Epic
        
        Args:
            feature_key: Feature 或 Epic 的 Issue Key
            max_issues: 最大子 Issue 数量
            
        Returns:
            Feature 分析结果
        """
        result = {
            'feature_key': feature_key,
            'feature_info': None,
            'child_issues': [],
            'statistics': {},
            'analysis_summary': None
        }
        
        # 1. 获取 Feature 信息
        try:
            feature_info = self.jira_client.get_issue_detail(feature_key)
            result['feature_info'] = self._parse_feature_info(feature_info)
        except Exception as e:
            logger.error(f"Failed to get feature info: {e}")
            result['error'] = str(e)
            return result
        
        # 2. 获取子 Issue
        child_issues = self._get_child_issues(feature_key, max_issues)
        result['child_issues'] = child_issues
        
        # 3. 统计分析
        result['statistics'] = self._calculate_statistics(child_issues)
        
        return result
    
    def _parse_feature_info(self, issue: Dict) -> Dict:
        """解析 Feature 信息"""
        return {
            'key': issue.get('key'),
            'summary': issue.get('summary'),
            'status': issue.get('status'),
            'issue_type': issue.get('issue_type'),
            'labels': issue.get('labels', []),
            'components': issue.get('components', []),
            'priority': issue.get('priority'),
            'created': issue.get('created'),
            'updated': issue.get('updated'),
        }
    
    def _get_child_issues(self, feature_key: str, max_issues: int) -> List[Dict]:
        """获取子 Issue"""
        # JQL 查询：获取该 Feature 下的所有子 Issue
        jql = f'"Feature Link" = {feature_key} ORDER BY created DESC'
        
        try:
            issues = self.jira_client.search_issues(jql=jql, max_results=max_issues)
            return issues
        except Exception as e:
            logger.error(f"Failed to get child issues: {e}")
            return []
    
    def _calculate_statistics(self, issues: List[Dict]) -> Dict:
        """计算统计信息"""
        if not issues:
            return {}
        
        # 按状态统计
        status_count = {}
        for issue in issues:
            status = issue.get('status', 'Unknown')
            status_count[status] = status_count.get(status, 0) + 1
        
        # 按优先级统计
        priority_count = {}
        for issue in issues:
            priority = issue.get('priority', 'Unknown')
            priority_count[priority] = priority_count.get(priority, 0) + 1
        
        # 按类型统计
        type_count = {}
        for issue in issues:
            issue_type = issue.get('issue_type', 'Unknown')
            type_count[issue_type] = type_count.get(issue_type, 0) + 1
        
        # 按标签统计
        label_count = {}
        for issue in issues:
            for label in issue.get('labels', []):
                label_count[label] = label_count.get(label, 0) + 1
        
        # 按组件统计
        component_count = {}
        for issue in issues:
            for comp in issue.get('components', []):
                component_count[comp] = component_count.get(comp, 0) + 1
        
        return {
            'total_issues': len(issues),
            'by_status': status_count,
            'by_priority': priority_count,
            'by_type': type_count,
            'by_label': label_count,
            'by_component': component_count,
        }
    
    def analyze_and_process(self, feature_key: str, config: dict, 
                           analyzers: dict, storage) -> Dict:
        """
        完整分析 Feature：获取所有子 Issue 并逐一分析
        
        Args:
            feature_key: Feature Key
            config: 配置
            analyzers: 分析器字典
            storage: 存储
            
        Returns:
            完整分析结果
        """
        logger.info(f"Analyzing feature: {feature_key}")
        
        # 1. 获取 Feature 信息
        feature_info = self.jira_client.get_issue_detail(feature_key)
        result = {
            'feature_key': feature_key,
            'feature_summary': feature_info.get('summary'),
            'issues': []
        }
        
        # 2. 获取所有子 Issue
        child_issues = self._get_child_issues(feature_key, max_issues=200)
        logger.info(f"Found {len(child_issues)} child issues")
        
        # 3. 遍历每个 Issue 并分析
        success = 0
        failed = 0
        
        for issue in child_issues:
            issue_key = issue.get('key')
            
            try:
                logger.info(f"Processing: {issue_key}")
                
                # 保存 Issue
                from parser import IssueParser
                parser = IssueParser()
                parsed = parser.parse(issue)
                storage.save_issue(parsed)
                
                # 下载附件
                from downloader import AttachmentDownloader
                downloader = AttachmentDownloader(config)
                if issue.get('attachments'):
                    results = downloader.download(
                        issue_key,
                        issue['attachments'],
                        config['output']['base_dir']
                    )
                    storage.save_attachments_result(issue_key, results)
                
                # 分析附件
                issue_analysis = self._analyze_attachments(
                    issue_key, issue, analyzers, storage, config
                )
                
                result['issues'].append({
                    'key': issue_key,
                    'summary': issue.get('summary'),
                    'status': issue.get('status'),
                    'analysis': issue_analysis
                })
                
                success += 1
                
            except Exception as e:
                logger.error(f"Failed to process {issue_key}: {e}")
                result['issues'].append({
                    'key': issue_key,
                    'error': str(e)
                })
                failed += 1
        
        # 4. 统计
        result['statistics'] = {
            'total': len(child_issues),
            'success': success,
            'failed': failed
        }
        
        return result
    
    def _analyze_attachments(self, issue_key: str, issue: Dict, 
                           analyzers: dict, storage, config) -> Dict:
        """分析 Issue 的附件"""
        import os
        
        issue_dir = storage.get_issue_dir(issue_key)
        attachments_dir = os.path.join(issue_dir, 'attachments')
        
        analysis = {
            'images': [],
            'videos': [],
            'bug_reports': [],
            'traces': []
        }
        
        if not os.path.exists(attachments_dir):
            return analysis
        
        for f in os.listdir(attachments_dir):
            filepath = os.path.join(attachments_dir, f)
            ext = os.path.splitext(f)[1].lower()
            
            if ext in ['.png', '.jpg', '.jpeg', '.gif']:
                result = analyzers['image'].analyze(filepath)
                analysis['images'].append(result)
            
            elif ext in ['.mp4', '.mkv', '.webm']:
                result = analyzers['video'].analyze(filepath)
                analysis['videos'].append(result)
            
            elif ext in ['.txt', '.log']:
                result = analyzers['bug'].analyze_file(filepath)
                analysis['bug_reports'].append(result)
            
            elif ext in ['.perfetto', '.trace', '.traces']:
                result = analyzers['trace'].analyze(filepath)
                analysis['traces'].append(result)
        
        return analysis


def analyze_feature(feature_key: str, jira_client, config: dict = None) -> Dict:
    """便捷函数：分析 Feature"""
    analyzer = FeatureAnalyzer(jira_client)
    return analyzer.analyze_feature(feature_key)
