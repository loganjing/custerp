"""
看板/仪表盘API
"""

import json
from flask import request, jsonify

from . import dashboard_bp
from ..config import Config
from ..models.project import ERPProjectManager
from ..models.erp_task import ERPTaskStatus
from ..utils.logger import get_logger
from ..utils.llm_client import LLMClient

logger = get_logger('custerp.api.dashboard')


@dashboard_bp.route('/<project_id>/overview', methods=['GET'])
def get_overview(project_id: str):
    """项目概览"""
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404

    total_tasks = len(project.tasks)
    completed = sum(1 for t in project.tasks if t.get("status") == ERPTaskStatus.COMPLETED.value)
    in_progress = sum(1 for t in project.tasks if t.get("status") == ERPTaskStatus.IN_PROGRESS.value)
    pending = sum(1 for t in project.tasks if t.get("status") == ERPTaskStatus.PENDING.value)

    overview = {
        "project": {
            "project_id": project.project_id,
            "name": project.name,
            "project_code": project.project_code,
            "status": project.status.value if hasattr(project.status, 'value') else project.status,
            "project_manager": project.project_manager,
            "customer_name": project.customer_name,
            "contract_amount": project.contract_amount,
            "planned_start": project.planned_start,
            "planned_end": project.planned_end,
        },
        "task_summary": {
            "total": total_tasks,
            "completed": completed,
            "in_progress": in_progress,
            "pending": pending,
            "completion_rate": round(completed / total_tasks * 100, 1) if total_tasks > 0 else 0,
        },
        "cost_summary": {
            "estimated_cost": project.estimated_cost,
            "actual_cost": project.actual_cost,
            "manual_cost": project.manual_cost,
            "auto_cost": project.auto_cost,
            "budget_usage": round(project.actual_cost / project.estimated_cost * 100, 1) if project.estimated_cost > 0 else 0,
        },
        "profit_summary": {
            "estimated_profit_rate": project.estimated_profit_rate,
            "actual_profit_rate": project.actual_profit_rate,
            "profit_model": project.profit_model,
            "calculations_count": len(project.profit_calculations),
        },
        "risk_summary": {
            "total": len(project.risks),
            "open": sum(1 for r in project.risks if r.get("status") == "open"),
            "resolved": sum(1 for r in project.risks if r.get("status") == "resolved"),
        },
        "report_count": len(project.daily_reports),
        "member_count": len(project.members),
    }

    return jsonify({"success": True, "data": overview})


@dashboard_bp.route('/<project_id>/cost-analysis', methods=['GET'])
def get_cost_analysis(project_id: str):
    """成本分析"""
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404

    # 按任务统计成本
    task_costs = []
    for t in project.tasks:
        task_costs.append({
            "task_id": t.get("task_id"),
            "name": t.get("name"),
            "task_type": t.get("task_type"),
            "actual_cost": t.get("actual_cost", 0),
            "progress": t.get("progress", 0),
        })

    # 按人员统计成本
    person_costs = {}
    for r in project.daily_reports:
        submitter = r.get("submitter", "")
        cost = float(r.get("daily_cost", 0))
        if submitter not in person_costs:
            person_costs[submitter] = 0
        person_costs[submitter] += cost

    # 按日期统计成本
    daily_costs = {}
    for r in project.daily_reports:
        date = r.get("date", "")
        cost = float(r.get("daily_cost", 0))
        if date not in daily_costs:
            daily_costs[date] = 0
        daily_costs[date] += cost

    return jsonify({
        "success": True,
        "data": {
            "total_cost": project.actual_cost,
            "manual_cost": project.manual_cost,
            "auto_cost": project.auto_cost,
            "task_costs": task_costs,
            "person_costs": [{"name": k, "cost": round(v, 2)} for k, v in person_costs.items()],
            "daily_costs": [{"date": k, "cost": round(v, 2)} for k, v in sorted(daily_costs.items())],
        }
    })


@dashboard_bp.route('/<project_id>/graph-data', methods=['GET'])
def get_graph_data(project_id: str):
    """获取图谱数据"""
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404

    try:
        from ..services.networkx_graph import NetworkXGraphService
        graph = NetworkXGraphService(project_id)
        if not graph.load():
            return jsonify({"success": True, "data": None, "message": "图谱尚未构建"})
        graph_data = graph.get_graph_data()
        return jsonify({"success": True, "data": graph_data})
    except Exception as e:
        logger.error(f"获取图谱数据失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@dashboard_bp.route('/<project_id>/graph-search', methods=['POST'])
def search_graph(project_id: str):
    """图谱搜索"""
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404

    data = request.get_json() or {}
    query = data.get("query", "")
    if not query:
        return jsonify({"success": False, "error": "请输入搜索关键词"}), 400

    try:
        from ..services.networkx_graph import NetworkXGraphService
        graph = NetworkXGraphService(project_id)
        if not graph.load():
            return jsonify({"success": True, "data": {"results": [], "count": 0}, "message": "图谱尚未构建"})
        results = graph.search(query, limit=data.get("limit", 10))
        return jsonify({"success": True, "data": {"query": query, "results": results, "count": len(results)}})
    except Exception as e:
        logger.error(f"图谱搜索失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@dashboard_bp.route('/<project_id>/risks', methods=['GET'])
def get_risks(project_id: str):
    """获取风险列表"""
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404

    return jsonify({"success": True, "data": project.risks, "count": len(project.risks)})


@dashboard_bp.route('/<project_id>/risk/<risk_id>/resolve', methods=['POST'])
def resolve_risk(project_id: str, risk_id: str):
    """标记风险为已解决"""
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404

    for r in project.risks:
        if r.get("risk_id") == risk_id:
            r["status"] = "resolved"
            ERPProjectManager.save(project)
            return jsonify({"success": True, "data": r})

    return jsonify({"success": False, "error": "风险项不存在"}), 404


@dashboard_bp.route('/<project_id>/profit-history', methods=['GET'])
def get_profit_history(project_id: str):
    """获取利润率计算历史"""
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404

    return jsonify({
        "success": True,
        "data": project.profit_calculations,
        "count": len(project.profit_calculations)
    })


@dashboard_bp.route('/<project_id>/members', methods=['GET'])
def get_member_stats(project_id: str):
    """获取人员参与统计"""
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404

    # 统计每个人员的参与情况
    member_stats = {}

    # 初始化所有成员
    for m in project.members:
        name = m.get('name', '')
        if name:
            member_stats[name] = {
                "name": name,
                "role": m.get('role', ''),
                "daily_rate": m.get('daily_rate', 0),
                "total_hours": 0.0,
                "total_cost": 0.0,
                "report_count": 0,
                "tasks": set(),
                "work_summary": [],
            }

    # 从日报中统计
    for r in project.daily_reports:
        submitter = r.get("submitter", "")
        if not submitter or submitter == "机器人":
            continue

        # 如果是新成员（日报中出现但不在members中）
        if submitter not in member_stats:
            member_stats[submitter] = {
                "name": submitter,
                "role": "未知",
                "daily_rate": 0,
                "total_hours": 0.0,
                "total_cost": 0.0,
                "report_count": 0,
                "tasks": set(),
                "work_summary": [],
            }

        hours = float(r.get("hours", 0))
        cost = float(r.get("daily_cost", 0))
        task_name = r.get("task_name", "")
        work_content = r.get("work_content", [])

        member_stats[submitter]["total_hours"] += hours
        member_stats[submitter]["total_cost"] += cost
        member_stats[submitter]["report_count"] += 1

        if task_name:
            member_stats[submitter]["tasks"].add(task_name)

        # 收集工作内容用于后续LLM分析
        if work_content:
            member_stats[submitter]["work_summary"].extend(work_content[:3])  # 只取前3条

    # 转换为列表并格式化
    result = []
    for name, stats in member_stats.items():
        # 生成主要作用描述（简化版，可以后续用LLM增强）
        tasks_list = list(stats["tasks"])
        if tasks_list:
            main_contribution = f"参与了 {len(tasks_list)} 个任务：{'、'.join(tasks_list[:3])}"
            if len(tasks_list) > 3:
                main_contribution += f" 等"
        else:
            main_contribution = "暂无任务记录"

        result.append({
            "name": name,
            "role": stats["role"],
            "daily_rate": stats["daily_rate"],
            "total_hours": round(stats["total_hours"], 2),
            "total_days": round(stats["total_hours"], 2),  # 假设hours就是天数
            "total_cost": round(stats["total_cost"], 2),
            "report_count": stats["report_count"],
            "tasks": tasks_list,
            "task_count": len(tasks_list),
            "main_contribution": main_contribution,
        })

    # 按成本降序排序
    result.sort(key=lambda x: x["total_cost"], reverse=True)

    return jsonify({
        "success": True,
        "data": result,
        "count": len(result)
    })


@dashboard_bp.route('/<project_id>/ask', methods=['POST'])
def ask_project(project_id: str):
    """AI问答 — 基于项目数据回答用户问题"""
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404

    data = request.get_json() or {}
    question = data.get("question", "").strip()
    if not question:
        return jsonify({"success": False, "error": "请输入问题"}), 400

    # 构建项目上下文摘要
    proj = project.to_dict()
    context = {
        "项目名称": proj["name"],
        "项目编号": proj["project_code"],
        "项目经理": proj["project_manager"],
        "客户": proj["customer_name"],
        "合同金额": proj["contract_amount"],
        "预估成本": proj["estimated_cost"],
        "实际成本": proj["actual_cost"],
        "人工成本": proj["manual_cost"],
        "自动化成本": proj["auto_cost"],
        "预估利润率": proj["estimated_profit_rate"],
        "实际利润率": proj["actual_profit_rate"],
        "利润模型": proj["profit_model"],
        "计划开始": proj["planned_start"],
        "计划结束": proj["planned_end"],
        "项目目标": proj.get("project_goal", ""),
        "成员": proj["members"],
        "任务": [{
            "task_id": t.get("task_id"),
            "name": t.get("name"),
            "task_type": t.get("task_type"),
            "status": t.get("status"),
            "progress": t.get("progress"),
            "assignees": t.get("assignees"),
            "actual_cost": t.get("actual_cost"),
        } for t in proj.get("tasks", [])],
        "日报数量": len(proj.get("daily_reports", [])),
        "最近日报": proj.get("daily_reports", [])[-5:] if proj.get("daily_reports") else [],
        "风险": proj.get("risks", []),
        "利润计算历史": proj.get("profit_calculations", [])[-3:] if proj.get("profit_calculations") else [],
    }

    context_str = json.dumps(context, ensure_ascii=False, indent=2)

    messages = [
        {"role": "system", "content": f"""你是一个ERP项目管理助手。根据以下项目数据回答用户的问题。
请用简洁、准确的中文回答。如果数据中没有相关信息，请如实说明。

项目数据：
{context_str}"""},
        {"role": "user", "content": question}
    ]

    try:
        llm = LLMClient()
        answer = llm.chat(messages=messages, temperature=0.3, max_tokens=2048)
        return jsonify({"success": True, "data": {"question": question, "answer": answer}})
    except Exception as e:
        logger.error(f"AI问答失败: {e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)}), 500
