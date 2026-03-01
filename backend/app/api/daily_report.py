"""
日报API
"""

import re
import copy
from flask import request, jsonify

from . import daily_report_bp
from ..models.project import ERPProjectManager
from ..services.daily_report_parser import DailyReportParser
from ..services.daily_report_processor import DailyReportProcessor
from ..utils.logger import get_logger

logger = get_logger('custerp.api.daily_report')


def _split_submitters(parsed_data: dict) -> list:
    """如果提交人包含多人（顿号、逗号、斜杠分隔），拆成多份数据，工时不变"""
    submitter = parsed_data.get("submitter", "")
    names = [n.strip() for n in re.split(r'[、，,/]', submitter) if n.strip()]
    if len(names) <= 1:
        return [parsed_data]

    results = []
    for name in names:
        d = copy.deepcopy(parsed_data)
        d["submitter"] = name
        results.append(d)

    logger.info(f"拆分多人日报: {submitter} -> {names}")
    return results


@daily_report_bp.route('/<project_id>/submit', methods=['POST'])
def submit_report(project_id: str):
    """提交日报 — 支持文本解析 + 触发完整处理链"""
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404

    data = request.get_json() or {}

    # 支持两种模式：文本模式和结构化模式
    report_text = data.get("report_text")

    try:
        if report_text:
            # 文本模式：使用LLM解析，传入任务列表以便匹配
            logger.info(f"使用文本模式提交日报，项目: {project_id}")
            parser = DailyReportParser()
            parsed_data = parser.parse_report_text(report_text, project_id, tasks=project.tasks)
        else:
            # 结构化模式：直接使用传入的数据
            logger.info(f"使用结构化模式提交日报，项目: {project_id}")
            parsed_data = data

        # 验证必填字段
        if not parsed_data.get("submitter"):
            return jsonify({"success": False, "error": "无法识别提交人"}), 400
        if not parsed_data.get("task_name") and not parsed_data.get("task_id"):
            return jsonify({"success": False, "error": "无法识别所属任务"}), 400

        # 拆分多人提交
        data_list = _split_submitters(parsed_data)

        processor = DailyReportProcessor()
        reports = []
        for d in data_list:
            # 每次处理前重新加载项目，确保累加正确
            if reports:
                project = ERPProjectManager.get(project_id)
            report = processor.process(project, d)
            reports.append(report.to_dict())

        if len(reports) == 1:
            return jsonify({
                "success": True,
                "data": reports[0],
                "message": "日报提交成功"
            })
        else:
            return jsonify({
                "success": True,
                "data": reports,
                "message": f"日报提交成功（已拆分为 {len(reports)} 人）"
            })
    except Exception as e:
        logger.error(f"日报提交失败: {e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)}), 500


@daily_report_bp.route('/<project_id>/list', methods=['GET'])
def list_reports(project_id: str):
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404

    return jsonify({
        "success": True,
        "data": project.daily_reports,
        "count": len(project.daily_reports)
    })


@daily_report_bp.route('/<project_id>/<report_id>', methods=['GET'])
def get_report(project_id: str, report_id: str):
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404

    for r in project.daily_reports:
        if r.get("report_id") == report_id:
            return jsonify({"success": True, "data": r})

    return jsonify({"success": False, "error": "日报不存在"}), 404
