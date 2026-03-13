#!/usr/bin/env python3
"""
JIRA Performance Issue Crawler + Analysis - 完整版
支持 Label 搜索、评论分析、变更历史
"""
import argparse
import logging
import sys
import json
import yaml
import os
from pathlib import Path

from jira_client import JIRAClient, create_jql_from_labels
from downloader import AttachmentDownloader
from parser import IssueParser
from storage import Storage
from knowledge_base import KnowledgeBase
from image_analyzer import ImageAnalyzer
from video_analyzer import VideoAnalyzer
from bug_report_analyzer import BugReportAnalyzer
from perfetto_analyzer import PerfettoAnalyzer
from gerrit_analyzer import GerritAnalyzer
from feature_analyzer import FeatureAnalyzer
from knowledge_output import KnowledgeOutput

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('crawler.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)


def load_config(config_file: str = 'config.yaml') -> dict:
    """加载配置"""
    config_path = Path(__file__).parent / config_file
    
    if not config_path.exists():
        logger.error(f"Config file not found: {config_path}")
        sys.exit(1)
    
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    return config


# ==================== JIRA 搜索命令 ====================

def cmd_search_by_labels(args, config):
    """根据 Label 搜索"""
    logger.info(f"Searching JIRA by labels: {args.labels}")
    
    client = JIRAClient(config)
    issues = client.search_by_labels(
        labels=args.labels.split(','),
        project=args.project,
        issue_type=args.type or 'Bug',
        max_results=args.max_results
    )
    
    print(f"\n📋 Found {len(issues)} issues:\n")
    for issue in issues:
        print(f"  {issue['key']}: {issue['summary'][:60]}")
        print(f"    Status: {issue['status']} | Priority: {issue['priority']}")
        print(f"    Labels: {', '.join(issue.get('labels', []))}")
        print()


def cmd_search_by_project(args, config):
    """根据项目搜索"""
    logger.info(f"Searching JIRA by project: {args.project}")
    
    client = JIRAClient(config)
    labels = args.labels.split(',') if args.labels else None
    
    issues = client.search_by_project(
        project=args.project,
        labels=labels,
        issue_type=args.type or 'Bug',
        max_results=args.max_results
    )
    
    print(f"\n📋 Found {len(issues)} issues:\n")
    for issue in issues:
        print(f"  {issue['key']}: {issue['summary'][:60]}")


def cmd_search_text(args, config):
    """全文搜索"""
    logger.info(f"Searching JIRA by text: {args.text}")
    
    client = JIRAClient(config)
    issues = client.search_by_text(
        text=args.text,
        project=args.project,
        max_results=args.max_results
    )
    
    print(f"\n🔍 Found {len(issues)} issues:\n")
    for issue in issues:
        print(f"  {issue['key']}: {issue['summary'][:60]}")


# ==================== JIRA 分析命令 ====================

def cmd_analyze_issue_full(args, config):
    """完整分析单个 Issue"""
    print(f"\n🔍 完整分析 Issue: {args.issue_key}")
    print("=" * 60)
    
    # 初始化
    client = JIRAClient(config)
    storage = Storage(config['output']['base_dir'])
    image_analyzer = ImageAnalyzer(config)
    video_analyzer = VideoAnalyzer(config)
    bug_analyzer = BugReportAnalyzer(config)
    trace_analyzer = PerfettoAnalyzer(config)
    
    # 1. 获取 Issue 详情
    print("\n📋 获取 Issue 详情...")
    issue = client.get_issue_detail(args.issue_key)
    
    # 2. 获取评论
    print("💬 获取评论...")
    comments = client.get_issue_comments(args.issue_key)
    issue['comments_detail'] = comments
    
    # 3. 获取变更历史
    print("📝 获取变更历史...")
    changes = client.get_issue_changes(args.issue_key)
    issue['changes'] = changes
    
    # 4. 保存 Issue
    parser = IssueParser()
    parsed_issue = parser.parse(issue)
    storage.save_issue(parsed_issue)
    
    # 5. 下载附件
    if issue.get('attachments'):
        print(f"\n📥 下载 {len(issue['attachments'])} 个附件...")
        downloader = AttachmentDownloader(config)
        results = downloader.download(
            args.issue_key,
            issue['attachments'],
            config['output']['base_dir']
        )
        storage.save_attachments_result(args.issue_key, results)
        
        # 6. 分析附件
        print("\n🔬 分析附件...")
        issue_dir = storage.get_issue_dir(args.issue_key)
        attachments_dir = os.path.join(issue_dir, 'attachments')
        
        analysis_results = {
            'issue_key': args.issue_key,
            'images': [],
            'videos': [],
            'bug_reports': [],
            'traces': []
        }
        
        if os.path.exists(attachments_dir):
            for f in os.listdir(attachments_dir):
                filepath = os.path.join(attachments_dir, f)
                ext = os.path.splitext(f)[1].lower()
                
                # 图片
                if ext in ['.png', '.jpg', '.jpeg', '.gif']:
                    print(f"  🖼️ 分析图片: {f}")
                    result = image_analyzer.analyze(filepath)
                    analysis_results['images'].append(result)
                
                # 视频
                elif ext in ['.mp4', '.mkv', '.webm']:
                    print(f"  🎬 分析视频: {f}")
                    result = video_analyzer.analyze(filepath)
                    analysis_results['videos'].append(result)
                
                # Bug Report
                elif ext in ['.txt', '.log']:
                    print(f"  🐛 分析日志: {f}")
                    result = bug_analyzer.analyze_file(filepath)
                    analysis_results['bug_reports'].append(result)
                
                # Trace
                elif ext in ['.perfetto', '.trace', '.traces']:
                    print(f"  📊 分析 Trace: {f}")
                    result = trace_analyzer.analyze(filepath)
                    analysis_results['traces'].append(result)
        
        # 保存分析结果
        analysis_file = os.path.join(issue_dir, 'analysis.json')
        with open(analysis_file, 'w', encoding='utf-8') as f:
            json.dump(analysis_results, f, ensure_ascii=False, indent=2)
        
        print(f"\n✅ 分析完成！结果保存到: {analysis_file}")
    
    # 输出摘要
    print("\n" + "=" * 60)
    print("📊 Issue 摘要")
    print("=" * 60)
    print(f"标题: {issue['summary']}")
    print(f"状态: {issue['status']}")
    print(f"优先级: {issue['priority']}")
    print(f"类型: {issue['issue_type']}")
    print(f"标签: {', '.join(issue.get('labels', []))}")
    print(f"组件: {', '.join(issue.get('components', []))}")
    print(f"报告人: {issue.get('reporter', 'N/A')}")
    print(f"负责人: {issue.get('assignee', 'N/A')}")
    print(f"附件数: {len(issue.get('attachments', []))}")
    print(f"评论数: {len(comments)}")
    print(f"变更历史: {len(changes)} 条")
    print()


# ==================== 分析命令 ====================

def cmd_analyze_image(args, config):
    """分析图片"""
    print(f"\n📷 分析图片: {args.file}")
    
    analyzer = ImageAnalyzer(config)
    result = analyzer.analyze(args.file)
    
    print(json.dumps(result, indent=2, ensure_ascii=False))
    
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"\n✅ 结果已保存到: {args.output}")


def cmd_analyze_video(args, config):
    """分析视频"""
    print(f"\n🎬 分析视频: {args.file}")
    
    analyzer = VideoAnalyzer(config)
    result = analyzer.analyze(args.file, extract_frames=not args.no_frames)
    
    print(json.dumps(result, indent=2, ensure_ascii=False))
    
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"\n✅ 结果已保存到: {args.output}")


def cmd_analyze_bugreport(args, config):
    """分析 Bug Report"""
    print(f"\n🐛 分析 Bug Report: {args.file}")
    
    analyzer = BugReportAnalyzer(config)
    result = analyzer.analyze_file(args.file)
    
    print(json.dumps(result, indent=2, ensure_ascii=False))
    
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"\n✅ 结果已保存到: {args.output}")


def cmd_analyze_trace(args, config):
    """分析 Perfetto Trace"""
    print(f"\n📊 分析 Perfetto Trace: {args.file}")
    
    analyzer = PerfettoAnalyzer(config)
    result = analyzer.analyze(args.file)
    
    print(json.dumps(result, indent=2, ensure_ascii=False))
    
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"\n✅ 结果已保存到: {args.output}")


def cmd_analyze_gerrit(args, config):
    """分析 Gerrit Change"""
    print(f"\n🔍 分析 Gerrit Change: {args.change_id}")
    print("=" * 60)
    
    analyzer = GerritAnalyzer(config)
    result = analyzer.analyze_commit(args.change_id)
    
    print(json.dumps(result, indent=2, ensure_ascii=False))
    
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"\n✅ 结果已保存到: {args.output}")


def cmd_analyze_feature(args, config):
    """分析 Feature/Epic 及其所有子 Issue"""
    print(f"\n🎯 分析 Feature: {args.feature_key}")
    print("=" * 60)
    
    # 初始化
    client = JIRAClient(config)
    feature_analyzer = FeatureAnalyzer(client)
    storage = Storage(config['output']['base_dir'])
    
    if args.no_analysis:
        # 只统计，不分析附件
        print("\n📊 只进行统计分析...")
        result = feature_analyzer.analyze_feature(args.feature_key, args.max_issues)
        
        print(f"\n📈 Feature: {result['feature_info']['summary']}")
        print(f"\n统计:")
        print(f"  总 Issue 数: {result['statistics']['total_issues']}")
        
        stats = result['statistics']
        if stats.get('by_status'):
            print(f"\n按状态:")
            for k, v in stats['by_status'].items():
                print(f"  {k}: {v}")
        
        if stats.get('by_priority'):
            print(f"\n按优先级:")
            for k, v in stats['by_priority'].items():
                print(f"  {k}: {v}")
        
    else:
        # 完整分析
        print("\n🔬 完整分析中（包括附件）...")
        
        # 初始化分析器
        image_analyzer = ImageAnalyzer(config)
        video_analyzer = VideoAnalyzer(config)
        bug_analyzer = BugReportAnalyzer(config)
        trace_analyzer = PerfettoAnalyzer(config)
        
        analyzers = {
            'image': image_analyzer,
            'video': video_analyzer,
            'bug': bug_analyzer,
            'trace': trace_analyzer
        }
        
        result = feature_analyzer.analyze_and_process(
            args.feature_key, config, analyzers, storage
        )
        
        print(f"\n✅ 分析完成!")
        print(f"  总 Issue: {result['statistics']['total']}")
        print(f"  成功: {result['statistics']['success']}")
        print(f"  失败: {result['statistics']['failed']}")
    
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"\n✅ 结果已保存到: {args.output}")


# ==================== 抓取命令 ====================

def cmd_fetch(args, config):
    """抓取 Issue"""
    logger.info("=" * 50)
    logger.info("Starting JIRA Performance Issue Crawler...")
    logger.info("=" * 50)
    
    # 初始化
    client = JIRAClient(config)
    downloader = AttachmentDownloader(config)
    parser = IssueParser()
    storage = Storage(config['output']['base_dir'])
    
    # 搜索 Issue
    jql = args.jql or config.get('search', {}).get('jql')
    max_results = args.max_results or config.get('search', {}).get('max_results', 100)
    
    logger.info(f"JQL: {jql}")
    logger.info(f"Max results: {max_results}")
    
    try:
        issues = client.search_issues(jql=jql, max_results=max_results)
    except Exception as e:
        logger.error(f"Failed to fetch issues: {e}")
        sys.exit(1)
    
    logger.info(f"Found {len(issues)} issues")
    
    if len(issues) == 0:
        logger.warning("No issues found. Please check your JQL query.")
        return
    
    # 处理每个 Issue
    success_count = 0
    error_count = 0
    
    for i, raw_issue in enumerate(issues):
        issue_key = raw_issue['key']
        logger.info(f"[{i+1}/{len(issues)}] Processing {issue_key}...")
        
        try:
            # 解析
            issue = parser.parse(raw_issue)
            
            # 保存 Issue
            storage.save_issue(issue)
            
            # 下载附件
            if raw_issue.get('attachments'):
                results = downloader.download(
                    issue_key,
                    raw_issue['attachments'],
                    config['output']['base_dir']
                )
                storage.save_attachments_result(issue_key, results)
            
            # 添加到索引
            storage.add_to_index(issue)
            success_count += 1
            
        except Exception as e:
            logger.error(f"[{issue_key}] Error: {e}")
            error_count += 1
    
    logger.info("=" * 50)
    logger.info(f"Done! Processed: {success_count} success, {error_count} errors")
    logger.info(f"Data saved to: {config['output']['base_dir']}")
    logger.info("=" * 50)


def cmd_list(args, config):
    """列出 Issue"""
    storage = Storage(config['output']['base_dir'])
    
    if args.project:
        issues = storage.list_issues(args.project)
    else:
        issues = storage.list_issues()
    
    print(f"\nTotal: {len(issues)} issues\n")
    
    for issue in issues:
        print(f"📋 {issue['key']}: {issue['title']}")
        print(f"   Severity: {issue.get('severity', 'N/A')}")
        print(f"   Components: {', '.join(issue.get('components', []))}")
        print(f"   Created: {issue.get('created', 'N/A')}")
        print()


def cmd_search(args, config):
    """搜索 Issue"""
    storage = Storage(config['output']['base_dir'])
    
    results = storage.search_issues(args.keyword)
    
    print(f"\n🔍 Found {len(results)} issues for '{args.keyword}':\n")
    
    for issue in results:
        print(f"📋 {issue['key']}: {issue['title']}")


def cmd_export(args, config):
    """导出知识库"""
    output_file = args.output or None
    
    kb = KnowledgeBase(config['output']['base_dir'])
    
    try:
        output_path = kb.export(output_file)
        stats = kb.get_stats()
        
        print(f"\n✅ Knowledge base exported to: {output_path}")
        print(f"\n📊 Statistics:")
        print(f"   Total issues: {stats['total_issues']}")
        print(f"   By severity: {stats['by_severity']}")
        print(f"   By component: {stats['by_component']}")
    except Exception as e:
        logger.error(f"Export failed: {e}")
        sys.exit(1)


def cmd_stats(config):
    """显示统计信息"""
    kb = KnowledgeBase(config['output']['base_dir'])
    
    stats = kb.get_stats()
    
    print("\n" + "=" * 40)
    print("   Knowledge Base Statistics")
    print("=" * 40)
    print(f"\nTotal issues: {stats['total_issues']}\n")
    
    print("By severity:")
    for k, v in stats['by_severity'].items():
        print(f"  🔴 {k}: {v}")
    print()
    
    print("By component (Top 10):")
    for k, v in sorted(stats['by_component'].items(), key=lambda x: -x[1])[:10]:
        print(f"  📦 {k}: {v}")
    print()
    
    print("By project:")
    for k, v in stats['by_project'].items():
        print(f"  📁 {k}: {v}")
    print()


def cmd_export_knowledge(args, config):
    """导出 AI 可识别的知识库"""
    print("\n📦 导出 AI 知识库...")
    
    storage = Storage(config['output']['base_dir'])
    
    # 获取所有 Issue
    if args.project:
        issues = storage.list_issues(args.project)
    else:
        issues = storage.list_issues()
    
    print(f"共 {len(issues)} 个 Issue")
    
    # 加载每个 Issue 的详细数据
    knowledge_issues = []
    for issue in issues:
        issue_dir = storage.get_issue_dir(issue['key'])
        json_file = os.path.join(issue_dir, 'issue.json')
        analysis_file = os.path.join(issue_dir, 'analysis.json')
        
        issue_data = {}
        analysis_data = {}
        
        if os.path.exists(json_file):
            with open(json_file, 'r', encoding='utf-8') as f:
                issue_data = json.load(f)
        
        if os.path.exists(analysis_file):
            with open(analysis_file, 'r', encoding='utf-8') as f:
                analysis_data = json.load(f)
        
        # 格式化
        knowledge = KnowledgeOutput.format_issue(issue_data, analysis_data)
        knowledge_issues.append(knowledge)
    
    # 导出
    output_file = args.output or 'knowledge.json'
    
    # 导入 KnowledgeOutput
    from datetime import datetime
    kb_data = {
        "version": "1.0",
        "generated_at": datetime.now().isoformat(),
        "total_issues": len(knowledge_issues),
        "knowledge": knowledge_issues
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(kb_data, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ 知识库已导出到: {output_file}")
    print(f"   包含 {len(knowledge_issues)} 个知识条目")


def cmd_query_knowledge(args, config):
    """查询知识库"""
    print("\n🔍 查询知识库...")
    
    storage = Storage(config['output']['base_dir'])
    issues = storage.list_issues()
    
    # 加载所有 Issue
    knowledge_issues = []
    for issue in issues:
        issue_dir = storage.get_issue_dir(issue['key'])
        json_file = os.path.join(issue_dir, 'issue.json')
        
        if os.path.exists(json_file):
            with open(json_file, 'r', encoding='utf-8') as f:
                issue_data = json.load(f)
                knowledge = KnowledgeOutput.format_issue(issue_data)
                knowledge_issues.append(knowledge)
    
    # 构建临时知识库
    kb_data = {"knowledge": knowledge_issues}
    
    # 查询
    query = {}
    if args.id:
        query["id"] = args.id
    if args.tag:
        query["tag"] = args.tag
    if args.severity:
        query["severity"] = args.severity
    if args.keyword:
        query["keyword"] = args.keyword
    
    results = KnowledgeOutput.query_knowledge(kb_data, query)
    
    print(f"\n找到 {len(results)} 条结果:\n")
    for item in results:
        print(f"📋 {item['id']}: {item['title']}")
        print(f"   标签: {', '.join(item.get('tags', []))}")
        print(f"   严重程度: {item.get('severity', {}).get('priority')}")
        if item.get('analysis', {}).get('root_cause'):
            print(f"   根因: {item['analysis']['root_cause'][:100]}...")
        print()


def main():
    parser = argparse.ArgumentParser(
        description='📊 JIRA Performance Issue Crawler + Analysis',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # 搜索
  python main.py search-labels "performance,fps,jank"
  python main.py search-project PERF --labels "jank"
  python main.py search-text "桌面卡顿"
  
  # 分析
  python main.py analyze-issue PERF-123
  python main.py analyze-image screenshot.png
  python main.py analyze-video recording.mp4
  python main.py analyze-bugreport bugreport.txt
  python main.py analyze-trace trace.perfetto
  
  # 抓取
  python main.py fetch
  
  # 知识库
  python main.py list
  python main.py export
        """
    )
    parser.add_argument('-c', '--config', default='config.yaml', help='Config file path')
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # ===== 搜索命令 =====
    
    search_labels_parser = subparsers.add_parser('search-labels', help='根据 Label 搜索')
    search_labels_parser.add_argument('labels', help='标签列表（逗号分隔）')
    search_labels_parser.add_argument('--project', help='项目过滤')
    search_labels_parser.add_argument('--type', default='Bug', help='Issue 类型')
    search_labels_parser.add_argument('--max-results', type=int, default=100)
    
    search_project_parser = subparsers.add_parser('search-project', help='根据项目搜索')
    search_project_parser.add_argument('project', help='项目名称')
    search_project_parser.add_argument('--labels', help='标签过滤（逗号分隔）')
    search_project_parser.add_argument('--type', default='Bug', help='Issue 类型')
    search_project_parser.add_argument('--max-results', type=int, default=100)
    
    search_text_parser = subparsers.add_parser('search-text', help='全文搜索')
    search_text_parser.add_argument('text', help='搜索关键词')
    search_text_parser.add_argument('--project', help='项目过滤')
    search_text_parser.add_argument('--max-results', type=int, default=100)
    
    # ===== 分析命令 =====
    
    analyze_issue_parser = subparsers.add_parser('analyze-issue', help='完整分析 Issue（包括附件）')
    analyze_issue_parser.add_argument('issue_key', help='Issue Key')
    analyze_issue_parser.add_argument('-o', '--output', help='输出文件路径')
    
    img_parser = subparsers.add_parser('analyze-image', help='分析图片')
    img_parser.add_argument('file', help='图片文件路径')
    img_parser.add_argument('-o', '--output', help='输出文件路径')
    
    vid_parser = subparsers.add_parser('analyze-video', help='分析视频')
    vid_parser.add_argument('file', help='视频文件路径')
    vid_parser.add_argument('-o', '--output', help='输出文件路径')
    vid_parser.add_argument('--no-frames', action='store_true', help='不提取帧进行分析')
    
    bug_parser = subparsers.add_parser('analyze-bugreport', help='分析 Bug Report')
    bug_parser.add_argument('file', help='Bug Report 文件路径')
    bug_parser.add_argument('-o', '--output', help='输出文件路径')
    
    trace_parser = subparsers.add_parser('analyze-trace', help='分析 Perfetto Trace')
    trace_parser.add_argument('file', help='Trace 文件路径')
    trace_parser.add_argument('-o', '--output', help='输出文件路径')
    
    # Gerrit 分析
    gerrit_parser = subparsers.add_parser('analyze-gerrit', help='分析 Gerrit Change')
    gerrit_parser.add_argument('change_id', help='Gerrit Change-ID')
    gerrit_parser.add_argument('-o', '--output', help='输出文件路径')
    
    # Feature 分析
    feature_parser = subparsers.add_parser('analyze-feature', help='分析 Feature/Epic 及其所有子 Issue')
    feature_parser.add_argument('feature_key', help='Feature 或 Epic 的 Issue Key')
    feature_parser.add_argument('--max-issues', type=int, default=100, help='最大子 Issue 数量')
    feature_parser.add_argument('-o', '--output', help='输出文件路径')
    feature_parser.add_argument('--no-analysis', action='store_true', help='只统计不分析附件')
    
    # ===== 抓取命令 =====
    
    fetch_parser = subparsers.add_parser('fetch', help='Fetch issues from JIRA')
    fetch_parser.add_argument('--jql', default=None, help='JQL query')
    fetch_parser.add_argument('--max-results', type=int, default=None)
    
    # list
    list_parser = subparsers.add_parser('list', help='List fetched issues')
    list_parser.add_argument('--project', help='Filter by project')
    
    # export-knowledge
    export_kb_parser = subparsers.add_parser('export-knowledge', help='导出 AI 知识库格式')
    export_kb_parser.add_argument('-o', '--output', default='knowledge.json', help='输出文件')
    export_kb_parser.add_argument('--project', help='按项目过滤')
    
    # query-knowledge
    query_parser = subparsers.add_parser('query-knowledge', help='查询知识库')
    query_parser.add_argument('--id', help='Issue ID')
    query_parser.add_argument('--tag', help='按标签查询')
    query_parser.add_argument('--severity', help='按严重程度查询')
    query_parser.add_argument('--keyword', help='关键词搜索')
    
    # search
    search_parser = subparsers.add_parser('search', help='Search issues')
    search_parser.add_argument('keyword', help='Search keyword')
    
    # export
    export_parser = subparsers.add_parser('export', help='Export knowledge base')
    export_parser.add_argument('-o', '--output', default=None)
    
    # stats
    subparsers.add_parser('stats', help='Show statistics')
    
    args = parser.parse_args()
    
    # 加载配置
    config = load_config(args.config)
    
    # 执行命令
    if args.command == 'search-labels':
        cmd_search_by_labels(args, config)
    elif args.command == 'search-project':
        cmd_search_by_project(args, config)
    elif args.command == 'search-text':
        cmd_search_text(args, config)
    elif args.command == 'analyze-issue':
        cmd_analyze_issue_full(args, config)
    elif args.command == 'analyze-image':
        cmd_analyze_image(args, config)
    elif args.command == 'analyze-video':
        cmd_analyze_video(args, config)
    elif args.command == 'analyze-bugreport':
        cmd_analyze_bugreport(args, config)
    elif args.command == 'analyze-trace':
        cmd_analyze_trace(args, config)
    elif args.command == 'analyze-gerrit':
        cmd_analyze_gerrit(args, config)
    elif args.command == 'analyze-feature':
        cmd_analyze_feature(args, config)
    elif args.command == 'fetch':
        cmd_fetch(args, config)
    elif args.command == 'list':
        cmd_list(args, config)
    elif args.command == 'search':
        cmd_search(args, config)
    elif args.command == 'export':
        cmd_export(args, config)
    elif args.command == 'export-knowledge':
        cmd_export_knowledge(args, config)
    elif args.command == 'query-knowledge':
        cmd_query_knowledge(args, config)
    elif args.command == 'stats':
        cmd_stats(config)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
