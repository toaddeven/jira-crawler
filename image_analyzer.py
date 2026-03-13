"""
图片分析模块
支持 UI 截图识别、异常检测、OCR
支持 OpenAI GPT-4V 和 Google Gemini
"""
import os
import json
import logging
import base64
import yaml
from typing import Dict, Optional, List
from pathlib import Path

logger = logging.getLogger(__name__)

# 可选的 AI 客户端
AI_CLIENTS = {
    'openai': None,
    'gemini': None,
}

# 默认 Prompt
DEFAULT_PROMPTS = {
    'image': {
        'default': """分析这张手机截图，识别以下内容：
1. UI 是否正常显示（正常/白屏/黑屏/花屏）
2. 是否有报错弹窗或错误信息
3. 是否有性能问题的视觉表现（卡顿动画/掉帧）
4. 截图显示的是什么场景（桌面/应用内/设置等）
5. 关键信息提取（应用名称、页面标题等）

请以 JSON 格式返回分析结果。"""
    },
    'video': {
        'default': """分析这段手机录屏（共有 {frame_count} 张关键帧），识别：
1. 场景类型：桌面滑动 / 应用启动 / 页面切换 / 动画 / 视频播放 / 其他
2. 卡顿点：找出帧间明显卡顿的位置
3. 性能表现：流畅 / 轻微卡顿 / 明显卡顿 / 严重卡顿
4. 问题描述：具体描述你观察到的性能问题
请以 JSON 格式返回。"""
    },
    'bug_report': {
        'default': """你是 Android 性能分析专家。请分析以下 Bug Report，提取：
1. 问题核心原因
2. 影响范围
3. 建议的排查方向
请用简洁的中文回答。"""
    },
    'gerrit': {
        'default': """你是代码审查专家。请分析以下 Gerrit Commit，给出专业的审查意见：
1. 这个 Commit 修复了什么问题？
2. 代码变更是否合理？
3. 是否有潜在的性能问题？（因为这是性能相关的 Bug）
4. 建议的审查意见
请用简洁的中文回答。"""
    },
    'perfetto': {
        'default': """你是 Android 性能分析专家。请根据以下 Perfetto trace 分析结果，给出专业的诊断结论：
1. 帧率表现
2. CPU 调度情况
3. GPU 负载
4. 存在的问题
5. 改进建议
请用简洁的中文回答。"""
    }
}


def get_ai_client(provider: str, api_key: str):
    """获取 AI 客户端"""
    if provider == 'openai':
        try:
            from openai import OpenAI
            return OpenAI(api_key=api_key)
        except ImportError:
            logger.warning("OpenAI not installed: pip install openai")
            return None
    
    elif provider == 'gemini':
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            return genai
        except ImportError:
            logger.warning("Google Generative AI not installed: pip install google-generativeai")
            return None
    
    return None


def load_prompts(config: dict) -> dict:
    """加载 Prompt 配置"""
    prompts = DEFAULT_PROMPTS.copy()
    
    # 检查是否有自定义 prompt 文件
    prompt_file = config.get('prompts_file')
    if prompt_file and os.path.exists(prompt_file):
        try:
            with open(prompt_file, 'r', encoding='utf-8') as f:
                custom = yaml.safe_load(f)
                if custom:
                    # 合并自定义配置
                    for category, values in custom.items():
                        if category in prompts:
                            prompts[category].update(values)
                    logger.info(f"Loaded custom prompts from: {prompt_file}")
        except Exception as e:
            logger.warning(f"Failed to load prompts: {e}")
    
    return prompts


class ImageAnalyzer:
    """图片分析器"""
    
    # 支持的模型
    SUPPORTED_MODELS = {
        'openai': ['gpt-4o', 'gpt-4o-mini', 'gpt-4-turbo'],
        'gemini': ['gemini-1.5-pro', 'gemini-1.5-flash', 'gemini-2.0-flash'],
    }
    
    def __init__(self, config: dict = None, prompts: dict = None):
        self.config = config or {}
        self.ai_config = self.config.get('ai', {})
        
        # 获取 AI 配置
        self.provider = self.ai_config.get('provider', 'openai')
        self.api_key = self.ai_config.get('api_key', '')
        self.model = self.ai_config.get('image_model', 'gpt-4o' if self.provider == 'openai' else 'gemini-1.5-flash')
        
        # 初始化客户端
        self.ai_client = get_ai_client(self.provider, self.api_key)
        
        # 加载 prompt
        self.prompts = prompts or load_prompts(config)
        self.prompt = self.prompts.get('image', {}).get('default', DEFAULT_PROMPTS['image']['default'])
        
        if not self.ai_client:
            logger.warning(f"AI client ({self.provider}) not available, will use basic analysis only")
    
    def analyze(self, image_path: str) -> Dict:
        """
        分析图片
        
        Args:
            image_path: 图片路径
            
        Returns:
            分析结果
        """
        if not os.path.exists(image_path):
            logger.error(f"Image not found: {image_path}")
            return {'error': 'File not found'}
        
        result = {
            'path': image_path,
            'filename': os.path.basename(image_path),
            'size': os.path.getsize(image_path),
            'provider': self.provider,
            'model': self.model,
            'analysis': None,
            'issues': []
        }
        
        # 1. AI 分析
        if self.ai_client:
            try:
                ai_result = self._ai_analyze(image_path)
                result['analysis'] = ai_result
                result['issues'] = self._extract_issues(ai_result)
            except Exception as e:
                logger.error(f"AI analysis failed: {e}")
                result['analysis'] = {'error': str(e)}
        
        # 2. 快速检测（OpenCV）
        try:
            quick_result = self._quick_detect(image_path)
            result['quick_detection'] = quick_result
        except Exception as e:
            logger.error(f"Quick detection failed: {e}")
        
        return result
    
    def _ai_analyze(self, image_path: str) -> Dict:
        """使用 AI 分析图片"""
        
        if self.provider == 'openai':
            return self._openai_analyze(image_path)
        elif self.provider == 'gemini':
            return self._gemini_analyze(image_path)
        else:
            raise ValueError(f"Unsupported provider: {self.provider}")
    
    def _openai_analyze(self, image_path: str) -> Dict:
        """使用 OpenAI GPT-4V 分析"""
        with open(image_path, 'rb') as f:
            image_data = f.read()
        
        response = self.ai_client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": self.prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_data.hex()}"}}
                    ]
                }
            ],
            max_tokens=1000
        )
        
        return {
            'provider': 'openai',
            'model': self.model,
            'result': response.choices[0].message.content
        }
    
    def _gemini_analyze(self, image_path: str) -> Dict:
        """使用 Google Gemini 分析"""
        with open(image_path, 'rb') as f:
            image_data = f.read()
        
        model = self.ai_client.GenerativeModel(self.model)
        
        response = model.generate_content([
            self.prompt,
            {"mime_type": "image/png", "data": base64.b64encode(image_data).decode('utf-8')}
        ])
        
        return {
            'provider': 'gemini',
            'model': self.model,
            'result': response.text
        }
    
    def _quick_detect(self, image_path: str) -> Dict:
        """快速检测（基础图像分析）"""
        try:
            import cv2
            import numpy as np
            
            img = cv2.imread(image_path)
            if img is None:
                return {'error': 'Cannot read image'}
            
            height, width, channels = img.shape
            avg_color = img.mean(axis=0).mean(axis=0)
            
            return {
                'resolution': f'{width}x{height}',
                'avg_color': avg_color.tolist(),
                'is_white_screen': all(c > 240 for c in avg_color),
                'is_black_screen': all(c < 15 for c in avg_color),
                'color_variance': float(img.std()),
                'is_abnormal': all(c > 240 for c in avg_color) or all(c < 15 for c in avg_color) or img.std() < 5
            }
        except ImportError:
            return {'error': 'OpenCV not available'}
        except Exception as e:
            return {'error': str(e)}
    
    def _extract_issues(self, ai_result: Dict) -> List[str]:
        """从 AI 结果中提取问题"""
        issues = []
        content = ai_result.get('result', '')
        
        if isinstance(content, dict):
            content = json.dumps(content)
        
        keywords = {
            '白屏': 'white_screen', '黑屏': 'black_screen', '花屏': 'garbled',
            '异常': 'error', '卡顿': 'jank', '掉帧': 'drop_frame',
            '报错': 'error_message', '崩溃': 'crash', 'ANR': 'anr',
            'white screen': 'white_screen', 'black screen': 'black_screen', 'blank': 'blank_screen'
        }
        
        content_lower = content.lower()
        for keyword, issue in keywords.items():
            if keyword.lower() in content_lower:
                issues.append(issue)
        
        return list(set(issues))


def analyze_image(image_path: str, config: dict = None) -> Dict:
    """便捷函数：分析图片"""
    analyzer = ImageAnalyzer(config)
    return analyzer.analyze(image_path)


# 测试
if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1:
        result = analyze_image(sys.argv[1])
    else:
        result = analyze_image('test.png')
    
    print(json.dumps(result, indent=2, ensure_ascii=False))
