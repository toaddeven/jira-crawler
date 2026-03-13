"""
可配置的 AI 分析器基类
支持自定义 prompt
"""
import os
import yaml
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class ConfigurableAnalyzer:
    """可配置的 AI 分析器"""
    
    def __init__(self, config: dict = None, prompts_config: dict = None):
        self.config = config or {}
        self.prompts_config = prompts_config or {}
        
        # 加载默认 prompt 配置
        self._load_default_prompts()
    
    def _load_default_prompts(self):
        """加载默认 prompt 配置"""
        # 查找 prompt 配置文件
        possible_paths = [
            'analysis_prompts.yaml',
            'analysis_prompts.yaml.example',
            os.path.expanduser('~/.jira-crawler/prompts.yaml'),
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                try:
                    with open(path, 'r', encoding='utf-8') as f:
                        self.prompts_config = yaml.safe_load(f)
                    logger.info(f"Loaded prompts from: {path}")
                    break
                except Exception as e:
                    logger.warning(f"Failed to load prompts from {path}: {e}")
    
    def get_prompt(self, category: str, key: str = 'default') -> str:
        """
        获取 prompt
        
        Args:
            category: 类别 (image, video, bug_report, gerrit, perfetto)
            key: prompt 键 (default, custom 等)
            
        Returns:
            prompt 文本
        """
        # 先从配置文件获取
        if category in self.prompts_config:
            category_config = self.prompts_config[category]
            if key in category_config:
                return category_config[key]
        
        # 返回子类默认实现
        return self._get_default_prompt(category, key)
    
    def _get_default_prompt(self, category: str, key: str) -> str:
        """子类实现默认 prompt"""
        raise NotImplementedError
    
    def load_custom_prompts(self, prompts_file: str):
        """加载自定义 prompt 文件"""
        if os.path.exists(prompts_file):
            with open(prompts_file, 'r', encoding='utf-8') as f:
                self.prompts_config = yaml.safe_load(f)
            logger.info(f"Loaded custom prompts from: {prompts_file}")


# 示例：使用自定义 prompt
# 
# 1. 创建 analysis_prompts.yaml
# 2. 填入自定义 prompt
# 3. 在代码中：
#
# from configurable_analyzer import ConfigurableAnalyzer
#
# analyzer = ImageAnalyzer(config)
# prompt = analyzer.get_prompt('image', 'default')
# result = analyzer.analyze_with_prompt(image_path, prompt)
