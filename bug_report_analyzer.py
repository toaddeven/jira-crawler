"""
Bug Report 分析模块
支持日志解析、环境提取、错误识别
"""
import re
import os
import json
import logging
from typing import Dict, List, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

# 可选的 AI 分析
try:
    from openai import OpenAI
    AI_AVAILABLE = True
except ImportError:
    AI_AVAILABLE = False


class BugReportAnalyzer:
    """Bug Report 分析器"""
    
    # 错误类型正则匹配
    ERROR_PATTERNS = {
        'ANR': [
            r'ANR in',
            r'Application Not Responding',
            r'Reason:.*Input dispatching timed out',
        ],
        'CRASH': [
            r'FATAL EXCEPTION',
            r'java\.lang\.RuntimeException',
            r'Process.*has died',
            r'Native crash',
        ],
        'NATIVE_CRASH': [
            r'Native crash of',
            r'SEGV',
            r'Signal 11',
        ],
        'LOW_MEMORY': [
            r'low memory',
            r'OOM',
            r'OutOfMemoryError',
            r'memady kill',
        ],
        'WATCHDOG': [
            r'WATCHDOG',
            r'Watchdog timeout',
        ],
        'PERFORMANCE': [
            r'slow',
            r'jank',
            r'drop frame',
            r'fps',
            r'卡顿',
            r'掉帧',
        ],
    }
    
    # 环境信息正则
    ENV_PATTERNS = {
        'device': [
            r'Device[:\s]+(.+)',
            r'Model[:\s]+(.+)',
            r'设备[:\s]+(.+)',
            r'机型[:\s]+(.+)',
        ],
        'os': [
            r'Android[:\s]+(\d+\.\d+)',
            r'OS[:\s]+(\d+\.\d+)',
            r'SDK[:\s]+(\d+)',
        ],
        'memory': [
            r'Memory[:\s]+(\d+\s*[MG]B)',
            r'RAM[:\s]+(\d+\s*[MG]B)',
            r'内存[:\s]+(\d+\s*[MG]B)',
        ],
        'app_version': [
            r'Version[:\s]+(\d+\.\d+\.\d+)',
            r'Pkg Ver[:\s]+(\d+\.\d+\.\d+)',
        ],
        'cpu': [
            r'CPU[:\s]+(.+)',
            r'Processor[:\s]+(.+)',
        ],
    }
    
    def __init__(self, config: dict = None):
        self.config = config or {}
        self.ai_client = None
        
        if AI_AVAILABLE:
            api_key = self.config.get('ai', {}).get('api_key')
            if api_key:
                self.ai_client = OpenAI(api_key=api_key)
    
    def analyze(self, text: str, file_path: str = None) -> Dict:
        """
        分析 Bug Report
        
        Args:
            text: Bug report 文本内容
            file_path: 文件路径（可选，用于提取文件名）
            
        Returns:
            分析结果
        """
        result = {
            'source_file': file_path,
            'error_type': None,
            'error_summary': None,
            'environment': {},
            'key_logs': [],
            'stack_traces': [],
            'performance_info': {},
            'ai_summary': None,
            'severity': 'unknown'
        }
        
        # 1. 识别错误类型
        result['error_type'] = self._identify_error_type(text)
        
        # 2. 提取环境信息
        result['environment'] = self._extract_environment(text)
        
        # 3. 提取关键日志
        result['key_logs'] = self._extract_key_logs(text, result['error_type'])
        
        # 4. 提取堆栈
        result['stack_traces'] = self._extract_stack_traces(text)
        
        # 5. 提取性能相关信息
        result['performance_info'] = self._extract_performance_info(text)
        
        # 6. AI 摘要（如果可用）
        if self.ai_client and len(text) > 500:
            try:
                result['ai_summary'] = self._ai_summarize(text)
            except Exception as e:
                logger.error(f"AI summary failed: {e}")
        
        # 7. 判断严重程度
        result['severity'] = self._assess_severity(result)
        
        return result
    
    def _identify_error_type(self, text: str) -> List[str]:
        """识别错误类型"""
        error_types = []
        
        for error_type, patterns in self.ERROR_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    if error_type not in error_types:
                        error_types.append(error_type)
        
        return error_types if error_types else ['UNKNOWN']
    
    def _extract_environment(self, text: str) -> Dict:
        """提取环境信息"""
        env = {}
        
        for key, patterns in self.ENV_PATTERNS.items():
            for pattern in patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    env[key] = match.group(1).strip()
                    break
        
        return env
    
    def _extract_key_logs(self, text: str, error_types: List[str]) -> List[Dict]:
        """提取关键日志"""
        key_logs = []
        
        lines = text.split('\n')
        
        # 提取与错误类型相关的日志
        for i, line in enumerate(lines):
            for error_type in error_types:
                if error_type in ['ANR', 'CRASH', 'NATIVE_CRASH']:
                    # 提取堆栈附近的日志
                    if any(p in line for p in ['Exception', 'Error', 'FATAL', 'ANR']):
                        key_logs.append({
                            'line': i,
                            'content': line.strip(),
                            'type': 'error'
                        })
                elif error_type == 'PERFORMANCE':
                    if any(k in line.lower() for k in ['fps', 'jank', 'slow', 'frame', '卡顿']):
                        key_logs.append({
                            'line': i,
                            'content': line.strip(),
                            'type': 'performance'
                        })
        
        # 去重，返回前20条
        seen = set()
        unique_logs = []
        for log in key_logs:
            if log['content'] not in seen:
                seen.add(log['content'])
                unique_logs.append(log)
        
        return unique_logs[:20]
    
    def _extract_stack_traces(self, text: str) -> List[str]:
        """提取堆栈跟踪"""
        stack_traces = []
        
        # 匹配 Java 堆栈
        java_pattern = r'(at\s+[\w.$]+\([\w.]+:\d+\))'
        java_stacks = re.findall(java_pattern, text)
        
        if java_stacks:
            stack_traces.extend(java_stacks[:10])  # 限制数量
        
        return stack_traces
    
    def _extract_performance_info(self, text: str) -> Dict:
        """提取性能相关信息"""
        perf = {}
        
        # 帧率相关
        fps_matches = re.findall(r'(\d+)\s*fps', text, re.IGNORECASE)
        if fps_matches:
            perf['fps_values'] = [int(f) for f in fps_matches[:5]]
        
        # 丢帧相关
        jank_matches = re.findall(r'jank|drop frame|掉帧', text, re.IGNORECASE)
        perf['jank_mentions'] = len(jank_matches)
        
        # 内存相关
        mem_matches = re.findall(r'(\d+)\s*MB\s*(?:used|free|total)', text, re.IGNORECASE)
        if mem_matches:
            perf['memory_mentions'] = mem_matches[:5]
        
        # CPU 相关
        cpu_matches = re.findall(r'CPU[:\s]+(\d+)%', text)
        if cpu_matches:
            perf['cpu_usage'] = [int(c) for c in cpu_matches[:5]]
        
        return perf
    
    def _ai_summarize(self, text: str) -> str:
        """使用 AI 生成摘要"""
        # 只发送前 4000 字符
        prompt = text[:4000]
        
        response = self.ai_client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "user",
                    "content": f"""你是 Android 性能分析专家。请分析以下 Bug Report，提取：
1. 问题核心原因
2. 影响范围
3. 建议的排查方向

Bug Report 内容：
---
{prompt}
---

请用简洁的中文回答。"""
                }
            ],
            max_tokens=500
        )
        
        return response.choices[0].message.content
    
    def _assess_severity(self, result: Dict) -> str:
        """评估严重程度"""
        error_type = result.get('error_type', [])
        
        # 严重错误
        if 'NATIVE_CRASH' in error_type or 'CRASH' in error_type:
            if 'FATAL EXCEPTION' in str(result.get('key_logs', [])):
                return 'critical'
        
        # ANR
        if 'ANR' in error_type:
            return 'high'
        
        # 性能问题
        if 'PERFORMANCE' in error_type:
            perf = result.get('performance_info', {})
            if perf.get('jank_mentions', 0) > 5:
                return 'medium'
            return 'low'
        
        # 内存问题
        if 'LOW_MEMORY' in error_type:
            return 'medium'
        
        return 'unknown'
    
    def analyze_file(self, file_path: str) -> Dict:
        """分析文件"""
        if not os.path.exists(file_path):
            return {'error': 'File not found'}
        
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            text = f.read()
        
        return self.analyze(text, file_path)


def analyze_bug_report(text: str = None, file_path: str = None, config: dict = None) -> Dict:
    """便捷函数：分析 Bug Report"""
    analyzer = BugReportAnalyzer(config)
    
    if file_path:
        return analyzer.analyze_file(file_path)
    elif text:
        return analyzer.analyze(text)
    else:
        return {'error': 'Need text or file_path'}


# 测试
if __name__ == '__main__':
    result = analyze_bug_report(text="ANR in com.example.app\nAndroid 12\nFPS: 30")
    print(json.dumps(result, indent=2, ensure_ascii=False))
