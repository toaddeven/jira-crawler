"""
Gerrit 分析模块
支持获取 commit 详情、分析代码变更
"""
import os
import json
import logging
import base64
from typing import Dict, List, Optional
from urllib.parse import urljoin

logger = logging.getLogger(__name__)

# 可选的 AI 分析
try:
    from openai import OpenAI
    AI_AVAILABLE = True
except ImportError:
    AI_AVAILABLE = False


def get_ai_client(provider: str, api_key: str):
    """获取 AI 客户端"""
    if provider == 'openai':
        try:
            from openai import OpenAI
            return OpenAI(api_key=api_key)
        except ImportError:
            return None
    
    elif provider == 'gemini':
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            return genai
        except ImportError:
            return None
    
    return None


class GerritAnalyzer:
    """Gerrit 分析器"""
    
    def __init__(self, config: dict = None):
        self.config = config or {}
        self.gerrit_config = self.config.get('gerrit', {})
        self.ai_config = self.config.get('ai', {})
        
        # Gerrit 配置
        self.gerrit_url = self.gerrit_config.get('url', '')
        self.gerrit_user = self.gerrit_config.get('user', '')
        self.gerrit_token = self.gerrit_config.get('token', '')
        
        # AI 配置
        self.provider = self.ai_config.get('provider', 'gemini')
        self.api_key = self.ai_config.get('api_key', '')
        
        self.ai_client = get_ai_client(self.provider, self.api_key)
    
    def analyze_commit(self, change_id: str) -> Dict:
        """
        分析 Gerrit Change
        
        Args:
            change_id: Gerrit Change-ID (如: I1234567890abcdef...)
            
        Returns:
            分析结果
        """
        result = {
            'change_id': change_id,
            'change_info': None,
            'commit_info': None,
            'files_changed': [],
            'diff_stats': {},
            'ai_analysis': None
        }
        
        # 1. 获取 Change 信息
        try:
            change_info = self._get_change(change_id)
            result['change_info'] = change_info
        except Exception as e:
            logger.error(f"Failed to get change info: {e}")
            result['error'] = str(e)
            return result
        
        # 2. 获取 Commit 信息
        if change_info:
            try:
                commit_info = self._get_commit(change_info['_number'])
                result['commit_info'] = commit_info
                
                # 3. 获取变更的文件列表
                files = self._get_files_changed(change_info['_number'])
                result['files_changed'] = files
                
                # 4. 统计
                result['diff_stats'] = self._calculate_diff_stats(files)
                
            except Exception as e:
                logger.error(f"Failed to get commit info: {e}")
        
        # 5. AI 分析
        if self.ai_client and result.get('commit_info'):
            try:
                result['ai_analysis'] = self._ai_analyze(result)
            except Exception as e:
                logger.error(f"AI analysis failed: {e}")
        
        return result
    
    def _get_change(self, change_id: str) -> Dict:
        """获取 Change 信息"""
        import requests
        
        url = f"{self.gerrit_url}/changes/{change_id}/detail"
        
        params = {
            'o': ['CURRENT_REVISION', 'CURRENT_COMMIT', 'ALL_REVISIONS']
        }
        
        auth = (self.gerrit_user, self.gerrit_token) if self.gerrit_token else None
        
        response = requests.get(url, params=params, auth=auth)
        response.raise_for_status()
        
        # Gerrit 返回的是 JSONP 格式
        text = response.text
        # 去掉 )];  前缀和 suffix
        if text.startswith(")]}'"):
            text = text[4:]
        
        return json.loads(text)
    
    def _get_commit(self, change_number: int) -> Dict:
        """获取 Commit 信息"""
        import requests
        
        url = f"{self.gerrit_url}/changes/{change_number}/revisions/current/commit"
        
        auth = (self.gerrit_user, self.gerrit_token) if self.gerrit_token else None
        
        response = requests.get(url, auth=auth)
        response.raise_for_status()
        
        text = response.text
        if text.startswith(")]}'"):
            text = text[4:]
        
        return json.loads(text)
    
    def _get_files_changed(self, change_number: int) -> List[Dict]:
        """获取变更的文件列表"""
        import requests
        
        url = f"{self.gerrit_url}/changes/{change_number}/revisions/current/files"
        
        auth = (self.gerrit_user, self.gerrit_token) if self.gerrit_token else None
        
        response = requests.get(url, auth=auth)
        response.raise_for_status()
        
        text = response.text
        if text.startswith(")]}'"):
            text = text[4:]
        
        data = json.loads(text)
        
        # 转换为列表
        files = []
        for filename, info in data.items():
            if filename == '/COMMIT_MSG':
                continue
            files.append({
                'filename': filename,
                'lines_inserted': info.get('lines_inserted', 0),
                'lines_deleted': info.get('lines_deleted', 0),
                'size_delta': info.get('size_delta', 0),
            })
        
        return files
    
    def _calculate_diff_stats(self, files: List[Dict]) -> Dict:
        """计算变更统计"""
        total_inserted = sum(f.get('lines_inserted', 0) for f in files)
        total_deleted = sum(f.get('lines_deleted', 0) for f in files)
        
        return {
            'total_files': len(files),
            'total_inserted': total_inserted,
            'total_deleted': total_deleted,
            'net_changes': total_inserted - total_deleted,
        }
    
    def _ai_analyze(self, result: Dict) -> Dict:
        """使用 AI 分析代码变更"""
        
        change_info = result.get('change_info', {})
        commit_info = result.get('commit_info', {})
        files = result.get('files_changed', [])
        stats = result.get('diff_stats', {})
        
        # 构建 prompt
        commit_message = commit_info.get('message', '')[:500]
        
        # 文件变更摘要
        files_summary = '\n'.join([
            f"- {f['filename']}: +{f['lines_inserted']} -{f['lines_deleted']}"
            for f in files[:20]  # 限制数量
        ])
        
        prompt = f"""你是代码审查专家。请分析以下 Gerrit Commit，给出专业的审查意见：

## Commit 信息
- **项目**: {change_info.get('project', 'N/A')}
- **分支**: {change_info.get('branch', 'N/A')}
- **提交信息**: 
```
{commit_message}
```

## 变更统计
- 文件数: {stats.get('total_files', 0)}
- 新增行: {stats.get('total_inserted', 0)}
- 删除行: {stats.get('total_deleted', 0)}

## 变更的文件
{files_summary}

请分析：
1. 这个 Commit 修复了什么问题？
2. 代码变更是否合理？
3. 是否有潜在的性能问题？（因为这是性能相关的 Bug）
4. 建议的审查意见

请用简洁的中文回答。"""
        
        if self.provider == 'openai':
            response = self.ai_client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=800
            )
            analysis = response.choices[0].message.content
        elif self.provider == 'gemini':
            model = self.ai_client.GenerativeModel('gemini-1.5-flash')
            response = model.generate_content(prompt)
            analysis = response.text
        else:
            return {'error': 'No AI client available'}
        
        return {
            'provider': self.provider,
            'analysis': analysis
        }
    
    def find_gerrit_in_jira(self, jira_text: str) -> List[str]:
        """
        从 JIRA 文本中提取 Gerrit Change-ID
        
        Args:
            jira_text: JIRA 的 description 或 comments
            
        Returns:
            Change-ID 列表
        """
        import re
        
        # 匹配 Gerrit Change-ID 格式
        # I + 40个十六进制字符
        pattern = r'I[0-9a-fA-F]{40}'
        
        change_ids = re.findall(pattern, jira_text)
        
        # 也匹配常见的 URL 格式
        # gerrit.googlesource.com/.../+/commit/xxx
        # 或 /commit/xxx
        url_patterns = [
            r'gerrit[^\s]*/\+/([0-9a-fA-F]{40})',
            r'/commit/([0-9a-fA-F]{40})',
            r'commit/([0-9a-fA-F]{40})',
        ]
        
        for pattern in url_patterns:
            matches = re.findall(pattern, jira_text)
            change_ids.extend(matches)
        
        # 去重
        return list(set(change_ids))


def analyze_gerrit(change_id: str, config: dict = None) -> Dict:
    """便捷函数：分析 Gerrit Change"""
    analyzer = GerritAnalyzer(config)
    return analyzer.analyze_commit(change_id)


# 测试
if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1:
        result = analyze_gerrit(sys.argv[1])
    else:
        result = analyze_gerrit('I1234567890abcdef')
    
    print(json.dumps(result, indent=2, ensure_ascii=False))
