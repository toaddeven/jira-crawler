#!/usr/bin/env python3
"""
开发工具命令
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def check_dependencies():
    """检查依赖是否安装"""
    print("检查依赖...\n")
    
    deps = [
        ('jira', 'JIRA API'),
        ('requests', 'HTTP 请求'),
        ('yaml', 'YAML 配置'),
        ('openai', 'OpenAI'),
        ('google.generativeai', 'Google Gemini'),
        ('cv2', 'OpenCV'),
        ('numpy', 'NumPy'),
    ]
    
    all_ok = True
    for module, name in deps:
        try:
            __import__(module)
            print(f"✅ {name}")
        except ImportError:
            print(f"❌ {name} - pip install {module}")
            all_ok = False
    
    print()
    if all_ok:
        print("✅ 所有依赖已安装!")
    else:
        print("⚠️ 部分依赖未安装，请运行: pip install -r requirements.txt")
    
    return all_ok


def check_config():
    """检查配置"""
    print("\n检查配置...\n")
    
    config_file = 'config.yaml'
    
    if not os.path.exists(config_file):
        print(f"❌ 配置文件不存在: {config_file}")
        print("   请复制: cp config.yaml.example config.yaml")
        return False
    
    # 检查必要配置
    import yaml
    with open(config_file, 'r') as f:
        config = yaml.safe_load(f)
    
    checks = [
        ('jira.url', 'JIRA URL'),
        ('jira.api_token', 'JIRA API Token'),
        ('ai.api_key', 'AI API Key'),
    ]
    
    all_ok = True
    for path, name in checks:
        keys = path.split('.')
        value = config
        for k in keys:
            value = value.get(k, {})
        
        if value:
            print(f"✅ {name}")
        else:
            print(f"⚠️ {name} 未配置")
            all_ok = False
    
    print()
    if all_ok:
        print("✅ 配置完整!")
    else:
        print("⚠️ 请完善配置文件")
    
    return all_ok


def test_imports():
    """测试模块导入"""
    print("\n测试模块导入...\n")
    
    modules = [
        'jira_client',
        'downloader',
        'parser',
        'storage',
        'knowledge_base',
        'image_analyzer',
        'video_analyzer',
        'bug_report_analyzer',
        'perfetto_analyzer',
        'gerrit_analyzer',
        'feature_analyzer',
        'knowledge_output',
    ]
    
    all_ok = True
    for name in modules:
        try:
            __import__(name)
            print(f"✅ {name}")
        except Exception as e:
            print(f"❌ {name}: {e}")
            all_ok = False
    
    print()
    if all_ok:
        print("✅ 所有模块导入成功!")
    
    return all_ok


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='开发工具')
    parser.add_argument('command', choices=['check', 'test', 'config', 'all'], 
                       help='命令')
    
    args = parser.parse_args(sys.argv[2:] if len(sys.argv) > 2 else ['all'])
    
    if args.command == 'check' or args.command == 'all':
        check_dependencies()
    
    if args.command == 'config' or args.command == 'all':
        check_config()
    
    if args.command == 'test' or args.command == 'all':
        test_imports()


if __name__ == '__main__':
    main()
