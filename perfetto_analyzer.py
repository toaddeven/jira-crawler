"""
Perfetto Trace 分析模块
支持帧分析、CPU 调度分析、GPU 分析
"""
import os
import json
import logging
import subprocess
from typing import Dict, List, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

# 可选的 AI 分析
try:
    from openai import OpenAI
    AI_AVAILABLE = True
except ImportError:
    AI_AVAILABLE = False


class PerfettoAnalyzer:
    """Perfetto Trace 分析器"""
    
    def __init__(self, config: dict = None):
        self.config = config or {}
        self.ai_client = None
        
        if AI_AVAILABLE:
            api_key = self.config.get('ai', {}).get('api_key')
            if api_key:
                self.ai_client = OpenAI(api_key=api_key)
    
    def analyze(self, trace_path: str) -> Dict:
        """
        分析 Perfetto Trace
        
        Args:
            trace_path: trace 文件路径
            
        Returns:
            分析结果
        """
        if not os.path.exists(trace_path):
            logger.error(f"Trace file not found: {trace_path}")
            return {'error': 'File not found'}
        
        result = {
            'path': trace_path,
            'filename': os.path.basename(trace_path),
            'size': os.path.getsize(trace_path),
            'frame_stats': None,
            'cpu_stats': None,
            'gpu_stats': None,
            'memory_stats': None,
            'conclusions': [],
            'ai_analysis': None
        }
        
        # 1. 检查 trace_processor 是否可用
        trace_processor = self._find_trace_processor()
        
        if trace_processor:
            try:
                # 帧统计
                result['frame_stats'] = self._analyze_frames(trace_processor, trace_path)
                
                # CPU 统计
                result['cpu_stats'] = self._analyze_cpu(trace_processor, trace_path)
                
                # GPU 统计
                result['gpu_stats'] = self._analyze_gpu(trace_processor, trace_path)
                
                # 生成结论
                result['conclusions'] = self._generate_conclusions(result)
                
            except Exception as e:
                logger.error(f"Trace analysis failed: {e}")
                result['analysis_error'] = str(e)
        else:
            result['warning'] = 'trace_processor not found, using basic analysis'
            result['basic_analysis'] = self._basic_analysis(trace_path)
        
        # 2. AI 分析（如果可用）
        if self.ai_client:
            try:
                result['ai_analysis'] = self._ai_analyze(trace_path)
            except Exception as e:
                logger.error(f"AI analysis failed: {e}")
        
        return result
    
    def _find_trace_processor(self) -> str:
        """查找 trace_processor 工具"""
        # 常见位置
        candidates = [
            'trace_processor',
            'trace_processor_shell',
            '/usr/local/bin/trace_processor',
            os.path.expanduser('~/perfetto/trace_processor'),
        ]
        
        for candidate in candidates:
            try:
                result = subprocess.run(
                    [candidate, '--version'],
                    capture_output=True,
                    timeout=5
                )
                if result.returncode == 0:
                    return candidate
            except:
                continue
        
        return None
    
    def _run_query(self, trace_processor: str, trace_path: str, query: str) -> List[Dict]:
        """运行 SQL 查询"""
        cmd = [
            trace_processor,
            trace_path,
            '--query', query
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        
        if result.returncode != 0:
            logger.warning(f"Query failed: {result.stderr}")
            return []
        
        # 解析 CSV 结果
        lines = result.stdout.strip().split('\n')
        if len(lines) < 2:
            return []
        
        headers = lines[0].split(',')
        data = []
        
        for line in lines[1:]:
            values = line.split(',')
            if len(values) == len(headers):
                row = {headers[i]: values[i] for i in range(len(headers))}
                data.append(row)
        
        return data
    
    def _analyze_frames(self, trace_processor: str, trace_path: str) -> Dict:
        """分析帧数据"""
        stats = {
            'total_frames': 0,
            'dropped_frames': 0,
            'frame_rate': 0,
            'avg_frame_time': 0,
            'max_frame_time': 0,
            'janky_frames': 0
        }
        
        try:
            # 查询 SurfaceFlinger 帧
            query = """
            SELECT 
                count(*) as total_frames,
                sum(CASE WHEN is_dropped = 1 THEN 1 ELSE 0 END) as dropped_frames,
                avg(frame_time_ns) / 1000000.0 as avg_frame_time_ms,
                max(frame_time_ns) / 1000000.0 as max_frame_time_ms
            FROM surfaceflinger_frames
            """
            
            data = self._run_query(trace_processor, trace_path, query)
            
            if data:
                stats['total_frames'] = int(data[0].get('total_frames', 0))
                stats['dropped_frames'] = int(data[0].get('dropped_frames', 0))
                stats['avg_frame_time'] = float(data[0].get('avg_frame_time_ms', 0))
                stats['max_frame_time'] = float(data[0].get('max_frame_time_ms', 0))
                
                # 计算丢帧率
                if stats['total_frames'] > 0:
                    stats['drop_rate'] = stats['dropped_frames'] / stats['total_frames'] * 100
                
                # 计算卡顿帧（超过 16.67ms = 60fps）
                if stats['avg_frame_time'] > 16.67:
                    stats['janky_frames'] = stats['total_frames'] - stats['dropped_frames']
                    stats['jank_rate'] = stats['janky_frames'] / stats['total_frames'] * 100
                
                # 估算帧率
                if stats['avg_frame_time'] > 0:
                    stats['estimated_fps'] = 1000 / stats['avg_frame_time']
        
        except Exception as e:
            logger.error(f"Frame analysis failed: {e}")
        
        return stats
    
    def _analyze_cpu(self, trace_processor: str, trace_path: str) -> Dict:
        """分析 CPU 调度"""
        stats = {
            'total_sched': 0,
            'context_switches': 0,
            'cpu_utilization': {},
            'avg_latency_ms': 0,
            'max_latency_ms': 0,
        }
        
        try:
            # 查询调度延迟
            query = """
            SELECT 
                count(*) as total_sched,
                avg(sched_latency_ns) / 1000000.0 as avg_latency_ms,
                max(sched_latency_ns) / 1000000.0 as max_latency_ms
            FROM sched
            WHERE sched_latency_ns > 0
            """
            
            data = self._run_query(trace_processor, trace_path, query)
            
            if data:
                stats['total_sched'] = int(data[0].get('total_sched', 0))
                stats['avg_latency_ms'] = float(data[0].get('avg_latency_ms', 0))
                stats['max_latency_ms'] = float(data[0].get('max_latency_ms', 0))
        
        except Exception as e:
            logger.error(f"CPU analysis failed: {e}")
        
        return stats
    
    def _analyze_gpu(self, trace_processor: str, trace_path: str) -> Dict:
        """分析 GPU 数据"""
        stats = {
            'gpu_freq_mhz': 0,
            'gpu_utilization': 0,
        }
        
        # 注意：GPU 数据可能不在 trace 中
        # 这里返回基本信息
        
        return stats
    
    def _generate_conclusions(self, result: Dict) -> List[str]:
        """生成分析结论"""
        conclusions = []
        
        # 帧率分析
        frame_stats = result.get('frame_stats', {})
        if frame_stats.get('drop_rate', 0) > 10:
            conclusions.append(f"⚠️ 丢帧率较高: {frame_stats.get('drop_rate', 0):.1f}%")
        
        if frame_stats.get('jank_rate', 0) > 10:
            conclusions.append(f"⚠️ 卡顿帧较多: {frame_stats.get('jank_rate', 0):.1f}%")
        
        if frame_stats.get('max_frame_time', 0) > 33:
            conclusions.append(f"⚠️ 最大帧耗时过高: {frame_stats.get('max_frame_time', 0):.1f}ms")
        
        # CPU 调度分析
        cpu_stats = result.get('cpu_stats', {})
        if cpu_stats.get('max_latency_ms', 0) > 20:
            conclusions.append(f"⚠️ 调度延迟过高: {cpu_stats.get('max_latency_ms', 0):.1f}ms")
        
        if not conclusions:
            conclusions.append("✅ 未发现明显性能问题")
        
        return conclusions
    
    def _basic_analysis(self, trace_path: str) -> Dict:
        """基础分析（无 trace_processor 时）"""
        return {
            'note': 'Please install Perfetto trace_processor for detailed analysis',
            'install': 'https://perfetto.dev/docs/quickstart/trace-analysis'
        }
    
    def _ai_analyze(self, trace_path: str) -> str:
        """使用 AI 分析 trace"""
        # 注意：直接发送大文件会超限，所以发送分析请求
        # 实际应该提取关键数据后再发送
        
        prompt = """你是 Android 性能分析专家。请根据以下 Perfetto trace 分析结果，给出专业的诊断结论和改进建议：

分析数据：
- 帧统计信息
- CPU 调度信息
- GPU 信息

请分析并给出结论。"""
        
        # 这里只是示例，实际应该先提取数据
        if not self.ai_client:
            return None
        
        response = self.ai_client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500
        )
        
        return response.choices[0].message.content


def analyze_trace(trace_path: str, config: dict = None) -> Dict:
    """便捷函数：分析 Perfetto Trace"""
    analyzer = PerfettoAnalyzer(config)
    return analyzer.analyze(trace_path)


# 测试
if __name__ == '__main__':
    result = analyze_trace('test.perfetto')
    print(json.dumps(result, indent=2, ensure_ascii=False))
