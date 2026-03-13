"""
视频分析模块
支持录屏分析、卡顿识别、场景分类
支持 OpenAI GPT-4V 和 Google Gemini
"""
import os
import json
import logging
import subprocess
import base64
from typing import Dict, List, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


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


class VideoAnalyzer:
    """视频分析器"""
    
    def __init__(self, config: dict = None):
        self.config = config or {}
        self.ai_config = self.config.get('ai', {})
        
        # 获取 AI 配置
        self.provider = self.ai_config.get('provider', 'openai')
        self.api_key = self.ai_config.get('api_key', '')
        self.model = self.ai_config.get('video_model', 'gpt-4o' if self.provider == 'openai' else 'gemini-1.5-flash')
        
        # 初始化客户端
        self.ai_client = get_ai_client(self.provider, self.api_key)
        
        if not self.ai_client:
            logger.warning(f"AI client ({self.provider}) not available")
    
    def analyze(self, video_path: str, extract_frames: bool = True) -> Dict:
        """
        分析视频
        
        Args:
            video_path: 视频路径
            extract_frames: 是否提取关键帧用于 AI 分析
            
        Returns:
            分析结果
        """
        if not os.path.exists(video_path):
            logger.error(f"Video not found: {video_path}")
            return {'error': 'File not found'}
        
        result = {
            'path': video_path,
            'filename': os.path.basename(video_path),
            'size': os.path.getsize(video_path),
            'provider': self.provider,
            'model': self.model,
            'video_info': None,
            'frame_analysis': None,
            'scenarios': [],
            'jank_points': [],
            'conclusion': None
        }
        
        # 1. 获取视频信息
        try:
            video_info = self._get_video_info(video_path)
            result['video_info'] = video_info
        except Exception as e:
            logger.error(f"Failed to get video info: {e}")
        
        # 2. 提取关键帧并分析
        if extract_frames and self.ai_client:
            try:
                frames = self._extract_frames(video_path, max_frames=10)
                if frames:
                    frame_analysis = self._ai_analyze_frames(frames)
                    result['frame_analysis'] = frame_analysis
                    result['scenarios'] = frame_analysis.get('scenarios', [])
                    result['jank_points'] = frame_analysis.get('jank_points', [])
                    result['conclusion'] = frame_analysis.get('conclusion', '')
            except Exception as e:
                logger.error(f"Frame analysis failed: {e}")
        
        return result
    
    def _get_video_info(self, video_path: str) -> Dict:
        """获取视频信息（使用 ffprobe）"""
        cmd = [
            'ffprobe',
            '-v', 'quiet',
            '-print_format', 'json',
            '-show_format',
            '-show_streams',
            video_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            raise Exception(f"ffprobe failed: {result.stderr}")
        
        data = json.loads(result.stdout)
        
        info = {
            'duration': float(data.get('format', {}).get('duration', 0)),
            'size': int(data.get('format', {}).get('size', 0)),
            'bit_rate': int(data.get('format', {}).get('bit_rate', 0)),
        }
        
        for stream in data.get('streams', []):
            if stream.get('codec_type') == 'video':
                info.update({
                    'codec': stream.get('codec_name'),
                    'width': stream.get('width'),
                    'height': stream.get('height'),
                    'fps': self._parse_fps(stream.get('r_frame_rate', '0/1')),
                    'duration': float(stream.get('duration', 0)),
                })
                break
        
        return info
    
    def _parse_fps(self, fps_str: str) -> float:
        """解析帧率字符串"""
        try:
            if '/' in fps_str:
                num, den = fps_str.split('/')
                return float(num) / float(den)
            return float(fps_str)
        except:
            return 0.0
    
    def _extract_frames(self, video_path: str, max_frames: int = 10) -> List[str]:
        """提取关键帧"""
        info = self._get_video_info(video_path)
        duration = info.get('duration', 0)
        
        if duration == 0:
            return []
        
        interval = duration / (max_frames + 1)
        timestamps = [interval * i for i in range(1, max_frames + 1)]
        
        temp_dir = os.path.join(os.path.dirname(video_path), '.temp_frames')
        os.makedirs(temp_dir, exist_ok=True)
        
        frames = []
        for i, ts in enumerate(timestamps):
            output_path = os.path.join(temp_dir, f'frame_{i:03d}.jpg')
            
            cmd = [
                'ffmpeg', '-y', '-ss', str(ts), '-i', video_path,
                '-vframes', '1', '-q:v', '2', output_path
            ]
            
            result = subprocess.run(cmd, capture_output=True)
            if result.returncode == 0 and os.path.exists(output_path):
                frames.append(output_path)
        
        return frames
    
    def _ai_analyze_frames(self, frame_paths: List[str]) -> Dict:
        """使用 AI 分析视频帧"""
        
        if self.provider == 'openai':
            return self._openai_analyze_frames(frame_paths)
        elif self.provider == 'gemini':
            return self._gemini_analyze_frames(frame_paths)
        else:
            raise ValueError(f"Unsupported provider: {self.provider}")
    
    def _openai_analyze_frames(self, frame_paths: List[str]) -> Dict:
        """使用 OpenAI GPT-4V 分析"""
        # 读取第一帧作为场景识别
        with open(frame_paths[0], 'rb') as f:
            first_frame = f.read()
        
        content = [
            {
                "type": "text",
                "text": f"""分析这段手机录屏（共有 {len(frame_paths)} 张关键帧），识别：

1. **场景类型**：桌面滑动 / 应用启动 / 页面切换 / 动画 / 视频播放 / 其他
2. **卡顿点**：找出帧间明显卡顿的位置
3. **性能表现**：流畅 / 轻微卡顿 / 明显卡顿 / 严重卡顿
4. **问题描述**：具体描述你观察到的性能问题

请以 JSON 格式返回：
{{
  "scenarios": ["场景1", "场景2"],
  "jank_points": [{{"time": "时间点", "description": "描述"}}],
  "performance": "流畅/轻微卡顿/明显卡顿/严重卡顿",
  "conclusion": "总结"
}}"""
            }
        ]
        
        # 添加帧（限制数量）
        for frame_path in frame_paths[:5]:
            with open(frame_path, 'rb') as f:
                frame_data = f.read()
            content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{frame_data.hex()}"
                }
            })
        
        response = self.ai_client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": content}],
            max_tokens=1500
        )
        
        result_text = response.choices[0].message.content
        
        return self._parse_json_result(result_text)
    
    def _gemini_analyze_frames(self, frame_paths: List[str]) -> Dict:
        """使用 Google Gemini 分析"""
        # 读取帧并转换为 base64
        images = []
        for frame_path in frame_paths[:5]:  # 限制数量
            with open(frame_path, 'rb') as f:
                images.append({
                    "mime_type": "image/jpeg",
                    "data": base64.b64encode(f.read()).decode('utf-8')
                })
        
        prompt = f"""分析这段手机录屏（共有 {len(frame_paths)} 张关键帧），识别：

1. **场景类型**：桌面滑动 / 应用启动 / 页面切换 / 动画 / 视频播放 / 其他
2. **卡顿点**：找出帧间明显卡顿的位置
3. **性能表现**：流畅 / 轻微卡顿 / 明显卡顿 / 严重卡顿
4. **问题描述**：具体描述你观察到的性能问题

请以 JSON 格式返回：
{{
  "scenarios": ["场景1", "场景2"],
  "jank_points": [{{"time": "时间点", "description": "描述"}}],
  "performance": "流畅/轻微卡顿/明显卡顿/严重卡顿",
  "conclusion": "总结"
}}"""
        
        model = self.ai_client.GenerativeModel(self.model)
        
        # Gemini 2.0 使用多模态
        response = model.generate_content([prompt] + images)
        
        return self._parse_json_result(response.text)
    
    def _parse_json_result(self, result_text: str) -> Dict:
        """解析 JSON 结果"""
        try:
            import re
            json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        except:
            pass
        
        return {
            'raw_result': result_text,
            'scenarios': [],
            'jank_points': [],
            'performance': 'unknown',
            'conclusion': result_text
        }


def analyze_video(video_path: str, config: dict = None) -> Dict:
    """便捷函数：分析视频"""
    analyzer = VideoAnalyzer(config)
    return analyzer.analyze(video_path)


# 测试
if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1:
        result = analyze_video(sys.argv[1])
    else:
        result = analyze_video('test.mp4')
    
    print(json.dumps(result, indent=2, ensure_ascii=False))
