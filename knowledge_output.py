"""
知识库格式定义
输出 AI Agent 可识别的结构化知识
"""
import json
from typing import Dict, List, Any


class KnowledgeOutput:
    """知识库输出格式"""
    
    @staticmethod
    def format_issue(issue_data: Dict, analysis_data: Dict = None) -> Dict:
        """
        格式化单个 Issue 为知识库格式
        
        Args:
            issue_data: Issue 原始数据
            analysis_data: AI 分析结果
            
        Returns:
            结构化知识
        """
        knowledge = {
            # 基本信息
            "knowledge_type": "JIRA_ISSUE",
            "id": issue_data.get("key"),
            "title": issue_data.get("summary"),
            
            # 分类标签
            "tags": issue_data.get("labels", []) + issue_data.get("components", []),
            
            # 严重程度
            "severity": {
                "priority": issue_data.get("priority"),
                "status": issue_data.get("status"),
            },
            
            # 环境信息
            "environment": {
                "device": analysis_data.get("environment", {}).get("device") if analysis_data else None,
                "os": analysis_data.get("environment", {}).get("os") if analysis_data else None,
                "memory": analysis_data.get("environment", {}).get("memory") if analysis_data else None,
            },
            
            # 问题描述
            "problem": {
                "description": issue_data.get("description", "")[:2000],  # 限制长度
                "reproduction": analysis_data.get("reproduction_steps") if analysis_data else None,
            },
            
            # 分析结果
            "analysis": {
                "error_type": analysis_data.get("error_type") if analysis_data else None,
                "root_cause": analysis_data.get("ai_summary") if analysis_data else None,
                "conclusions": analysis_data.get("conclusions") if analysis_data else None,
            },
            
            # 附件分析
            "attachments": {
                "images": analysis_data.get("images", []) if analysis_data else [],
                "videos": analysis_data.get("videos", []) if analysis_data else [],
                "traces": analysis_data.get("traces", []) if analysis_data else [],
                "logs": analysis_data.get("bug_reports", []) if analysis_data else [],
            },
            
            # 代码变更
            "code_change": {
                "gerrit": analysis_data.get("gerrit_analysis", {}).get("ai_analysis") if analysis_data else None,
            },
            
            # 元数据
            "metadata": {
                "created": issue_data.get("created"),
                "updated": issue_data.get("updated"),
                "reporter": issue_data.get("reporter"),
                "assignee": issue_data.get("assignee"),
            }
        }
        
        return knowledge
    
    @staticmethod
    def format_feature(feature_data: Dict, issues: List[Dict]) -> Dict:
        """格式化 Feature 为知识库格式"""
        return {
            "knowledge_type": "JIRA_FEATURE",
            "id": feature_data.get("feature_key"),
            "title": feature_data.get("feature_summary"),
            "tags": feature_data.get("feature_info", {}).get("labels", []),
            
            "statistics": {
                "total_issues": feature_data.get("statistics", {}).get("total", 0),
                "by_status": feature_data.get("statistics", {}).get("by_status", {}),
                "by_priority": feature_data.get("statistics", {}).get("by_priority", {}),
                "by_label": feature_data.get("statistics", {}).get("by_label", {}),
            },
            
            "issues": [issue.get("key") for issue in issues],
            
            "knowledge_graph": {
                "related_issues": [k.get("key") for k in issues[:10]],
                "common_tags": feature_data.get("statistics", {}).get("by_label", {}),
                "performance_issues": len([i for i in issues if "performance" in i.get("labels", [])]),
            }
        }
    
    @staticmethod
    def export_knowledge_base(issues: List[Dict], output_file: str = None) -> Dict:
        """
        导出完整知识库
        
        Args:
            issues: Issue 列表
            output_file: 输出文件路径
            
        Returns:
            知识库
        """
        kb = {
            "version": "1.0",
            "generated_at": "2024-01-01T00:00:00Z",
            "total_issues": len(issues),
            
            # 索引
            "index": {
                "by_id": {},
                "by_tag": {},
                "by_severity": {},
            },
            
            # 知识条目
            "knowledge": []
        }
        
        for issue in issues:
            issue_key = issue.get("key")
            knowledge = KnowledgeOutput.format_issue(issue, issue.get("analysis"))
            
            kb["knowledge"].append(knowledge)
            
            # 构建索引
            kb["index"]["by_id"][issue_key] = len(kb["knowledge"]) - 1
            
            for tag in knowledge.get("tags", []):
                if tag not in kb["index"]["by_tag"]:
                    kb["index"]["by_tag"][tag] = []
                kb["index"]["by_tag"][tag].append(issue_key)
            
            severity = knowledge.get("severity", {}).get("priority")
            if severity:
                if severity not in kb["index"]["by_severity"]:
                    kb["index"]["by_severity"][severity] = []
                kb["index"]["by_severity"][severity].append(issue_key)
        
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(kb, f, ensure_ascii=False, indent=2)
        
        return kb
    
    @staticmethod
    def query_knowledge(kb: Dict, query: Dict) -> List[Dict]:
        """
        查询知识库
        
        Args:
            kb: 知识库
            query: 查询条件
            
        Returns:
            匹配的 Issue
        """
        results = []
        
        # 按 ID 查询
        if "id" in query:
            idx = kb.get("index", {}).get("by_id", {}).get(query["id"])
            if idx is not None:
                results.append(kb["knowledge"][idx])
            return results
        
        # 按标签查询
        if "tag" in query:
            ids = kb.get("index", {}).get("by_tag", {}).get(query["tag"], [])
            for id in ids:
                idx = kb.get("index", {}).get("by_id", {}).get(id)
                if idx is not None:
                    results.append(kb["knowledge"][idx])
            return results
        
        # 按严重程度
        if "severity" in query:
            ids = kb.get("index", {}).get("by_severity", {}).get(query["severity"], [])
            for id in ids:
                idx = kb.get("index", {}).get("by_id", {}).get(id)
                if idx is not None:
                    results.append(kb["knowledge"][idx])
            return results
        
        # 全文搜索
        if "keyword" in query:
            keyword = query["keyword"].lower()
            for item in kb.get("knowledge", []):
                if (keyword in item.get("title", "").lower() or
                    keyword in item.get("problem", {}).get("description", "").lower() or
                    any(keyword in tag.lower() for tag in item.get("tags", []))):
                    results.append(item)
        
        return results


# 示例输出
EXAMPLE_KNOWLEDGE = {
    "knowledge_type": "JIRA_ISSUE",
    "id": "PERF-123",
    "title": "[性能] 桌面滑动掉帧",
    "tags": ["performance", "fps", "jank", "SurfaceFlinger", "桌面"],
    
    "severity": {
        "priority": "High",
        "status": "Open"
    },
    
    "environment": {
        "device": "MT6895",
        "os": "Android 13",
        "memory": "8GB"
    },
    
    "problem": {
        "description": "桌面滑动时出现明显掉帧...",
        "reproduction": ["1. 打开桌面", "2. 快速滑动"]
    },
    
    "analysis": {
        "error_type": ["PERFORMANCE"],
        "root_cause": "RenderThread 跑到小核，CPU频率未拉起",
        "conclusions": [
            "CPU Boost 结束过早",
            "调度延迟超过 20ms"
        ]
    },
    
    "attachments": {
        "images": [{"filename": "screenshot.png", "issues": ["white_screen"]}],
        "videos": [{"filename": "record.mp4", "jank_points": ["1.2s", "2.5s"]}],
        "traces": [{"filename": "trace.perfetto", "drop_rate": "15%"}],
    },
    
    "code_change": {
        "gerrit": "建议优化调度策略..."
    }
}


if __name__ == '__main__':
    # 示例
    print(json.dumps(EXAMPLE_KNOWLEDGE, indent=2, ensure_ascii=False))
