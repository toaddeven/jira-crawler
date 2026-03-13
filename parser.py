"""内容解析器"""
import re
import logging
from typing import Dict, List, Optional
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class IssueParser:
    """Issue 内容解析器"""
    
    # 环境信息正则
    ENV_PATTERNS = {
        'device': re.compile(r'(?:设备|Device|机型|Phone)[:：]\s*(.+?)(?:\n|$)', re.IGNORECASE),
        'os': re.compile(r'(?:OS|系统|Android)[:：]\s*(.+?)(?:\n|$)', re.IGNORECASE),
        'fps': re.compile(r'(\d+)\s*(?:fps|帧率|Hz)', re.IGNORECASE),
        'memory': re.compile(r'(\d+)\s*(?:GB|MB)\s*(?:RAM|内存)', re.IGNORECASE),
    }
    
    def __init__(self):
        pass
    
    def parse(self, issue: Dict) -> Dict:
        """
        解析 Issue
        
        Args:
            issue: 原始 Issue 数据
            
        Returns:
            解析后的结构化数据
        """
        # 解析描述
        description = self._parse_description(issue.get('description', ''))
        
        # 解析环境信息
        environment = self._parse_environment(issue.get('description', ''))
        
        # 解析复现步骤
        reproduction_steps = self._parse_reproduction_steps(issue.get('description', ''))
        
        # 提取标签中的关键信息
        labels = issue.get('labels', [])
        severity = self._extract_severity(labels)
        
        return {
            'key': issue.get('key'),
            'title': issue.get('summary', ''),
            'severity': severity,
            'labels': labels,
            'components': issue.get('components', []),
            'priority': issue.get('priority', ''),
            'status': issue.get('status', ''),
            'created': issue.get('created'),
            'updated': issue.get('updated'),
            'description': description,
            'environment': environment,
            'reproduction_steps': reproduction_steps,
            'comments': issue.get('comments', []),
            'attachment_count': len(issue.get('attachments', [])),
        }
    
    def _parse_description(self, description: str) -> str:
        """解析描述（提取纯文本）"""
        if not description:
            return ''
        
        # 如果是 HTML，转换为纯文本
        if '<' in description:
            soup = BeautifulSoup(description, 'html.parser')
            text = soup.get_text(separator='\n', strip=True)
        else:
            text = description
        
        # 清理多余空白
        lines = [line.strip() for line in text.split('\n')]
        return '\n'.join(line for line in lines if line)
    
    def _parse_environment(self, text: str) -> Dict:
        """解析环境信息"""
        env = {}
        
        for key, pattern in self.ENV_PATTERNS.items():
            match = pattern.search(text)
            if match:
                env[key] = match.group(1).strip()
        
        return env
    
    def _parse_reproduction_steps(self, text: str) -> List[str]:
        """解析复现步骤"""
        steps = []
        
        # 常见的复现步骤模式
        patterns = [
            r'复现步骤[:：]\s*\n((?:\d+\..+?)+)',
            r'Reproduction steps?[:：]\s*\n((?:\d+\..+?)+)',
            r'Steps to reproduce[:：]\s*\n((?:\d+\..+?)+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                steps_text = match.group(1)
                # 提取每一步
                step_pattern = re.compile(r'(\d+)\.\s*(.+?)(?=\n\d+\.|$)', re.DOTALL)
                for step_match in step_pattern.finditer(steps_text):
                    steps.append(step_match.group(2).strip())
                break
        
        return steps
    
    def _extract_severity(self, labels: List[str]) -> str:
        """从标签提取严重程度"""
        severity_keywords = {
            'critical': ['critical', 'P0', '阻断'],
            'high': ['high', 'P1', '严重'],
            'medium': ['medium', 'P2', '一般'],
            'low': ['low', 'P3', '轻微'],
        }
        
        for label in labels:
            label_lower = label.lower()
            for severity, keywords in severity_keywords.items():
                if any(kw.lower() in label_lower for kw in keywords):
                    return severity
        
        return 'unknown'
    
    def format_markdown(self, issue: Dict) -> str:
        """格式化为 Markdown"""
        lines = []
        
        # 标题
        lines.append(f"# {issue['key']}: {issue['title']}")
        lines.append("")
        
        # 元信息
        lines.append("## 基本信息")
        lines.append(f"- **严重程度**: {issue['severity']}")
        lines.append(f"- **状态**: {issue['status']}")
        lines.append(f"- **优先级**: {issue['priority']}")
        lines.append(f"- **组件**: {', '.join(issue['components'])}")
        lines.append(f"- **标签**: {', '.join(issue['labels'])}")
        lines.append(f"- **创建时间**: {issue['created']}")
        lines.append("")
        
        # 环境信息
        if issue.get('environment'):
            lines.append("## 环境信息")
            for key, value in issue['environment'].items():
                lines.append(f"- **{key}**: {value}")
            lines.append("")
        
        # 描述
        if issue.get('description'):
            lines.append("## 问题描述")
            lines.append(issue['description'])
            lines.append("")
        
        # 复现步骤
        if issue.get('reproduction_steps'):
            lines.append("## 复现步骤")
            for i, step in enumerate(issue['reproduction_steps'], 1):
                lines.append(f"{i}. {step}")
            lines.append("")
        
        # 附件
        if issue.get('attachment_count', 0) > 0:
            lines.append(f"## 附件（共 {issue['attachment_count']} 个）")
            lines.append("")
        
        return '\n'.join(lines)
