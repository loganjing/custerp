"""
日报处理链
submit → save → cost → profit → graph → risk → return
"""

import uuid
import threading
from datetime import datetime
from typing import Dict, Any

from ..config import Config
from ..utils.logger import get_logger
from ..models.project import ERPProject, ERPProjectManager, PersonInfo
from ..models.erp_task import ERPTaskStatus
from ..models.daily_report import DailyReport
from .cost_calculator import CostCalculator
from .profit_calculator import ProfitCalculator
from .risk_analyzer import RiskAnalyzer

logger = get_logger('custerp.daily_report_processor')


class DailyReportProcessor:
    def process(self, project: ERPProject, report_data: Dict[str, Any]) -> DailyReport:
        """
        处理日报提交 — 完整链路：
        1. 检查/添加提交人
        2. 计算当日花费
        3. 创建日报记录
        4. 累加成本到任务和项目
        5. 更新任务进度
        6. 提取风险项
        7. 重算利润率
        8. 保存项目
        9. 异步更新图谱
        """
        submitter = report_data.get("submitter", "")
        task_id = report_data.get("task_id", "")
        task_name = report_data.get("task_name", "")
        is_auto = report_data.get("is_auto", False)

        # Resolve task_id from task_name if not provided
        if not task_id and task_name:
            # Exact match first
            for t in project.tasks:
                if t.get("name") == task_name:
                    task_id = t.get("task_id", "")
                    report_data["task_id"] = task_id
                    break
            # Fuzzy fallback: substring or character overlap
            if not task_id:
                best_match = None
                best_score = 0
                for t in project.tasks:
                    t_name = t.get("name", "")
                    # Substring match
                    if task_name in t_name or t_name in task_name:
                        score = len(set(task_name) & set(t_name))
                        if score > best_score:
                            best_score = score
                            best_match = t
                        continue
                    # Character overlap ratio
                    common = len(set(task_name) & set(t_name))
                    total = len(set(task_name) | set(t_name))
                    if total > 0 and common / total > 0.5:
                        if common > best_score:
                            best_score = common
                            best_match = t
                if best_match:
                    task_id = best_match.get("task_id", "")
                    report_data["task_id"] = task_id
                    logger.info(f"模糊匹配任务: '{task_name}' -> '{best_match.get('name')}' ({task_id})")

        # 1. 检查提交人
        member_names = [m.get("name") for m in project.members]
        if submitter not in member_names and submitter != "机器人":
            # 优先从日报中获取人天单价，如果没有则默认10000
            default_rate = float(report_data.get("daily_rate", 10000))
            new_member = PersonInfo(name=submitter, role=report_data.get("role", "开发"), daily_rate=default_rate)
            project.members.append(new_member.to_dict())
            logger.info(f"自动添加新成员: {submitter}, 日费率: {default_rate}")

        # 2. 计算当日花费（如果是风险处理任务，会自动提取外部人员成本）
        daily_cost = CostCalculator.calculate_daily_cost(report_data, project.members, task_name=task_name)

        # 3. 创建日报
        report = DailyReport(
            report_id=f"rpt_{uuid.uuid4().hex[:8]}",
            project_id=project.project_id,
            date=report_data.get("date", datetime.now().strftime("%Y-%m-%d")),
            submitter=submitter,
            task_id=task_id,
            task_name=report_data.get("task_name", ""),
            progress=int(report_data.get("progress", 0)),
            work_content=report_data.get("work_content", []),
            risks=report_data.get("risks", []),
            tomorrow_plan=report_data.get("tomorrow_plan", []),
            notes=report_data.get("notes", ""),
            hours=float(report_data.get("hours", 1.0)),
            daily_cost=daily_cost,
            token_consumed=int(report_data.get("token_consumed", 0)),
            created_at=datetime.now().isoformat(),
        )

        # 4. 累加成本
        CostCalculator.accumulate_cost(project, daily_cost, is_auto)

        # 5. 更新任务进度
        for t in project.tasks:
            if t.get("task_id") == task_id:
                t["progress"] = report.progress
                t["actual_cost"] = round(float(t.get("actual_cost", 0)) + daily_cost, 2)
                if report.progress > 0 and t.get("status") == ERPTaskStatus.PENDING.value:
                    t["status"] = ERPTaskStatus.IN_PROGRESS.value
                    t["start_time"] = report.date
                if report.progress >= 100:
                    t["status"] = ERPTaskStatus.COMPLETED.value
                    t["end_time"] = report.date

                    # 如果是风险处理任务且进度100%，自动标记对应风险为已解决
                    if task_name and task_name.startswith("风险处理:"):
                        risk_description = task_name.replace("风险处理:", "").strip()
                        for risk in project.risks:
                            if risk.get("status") == "open" and risk.get("description", "").strip() == risk_description:
                                risk["status"] = "resolved"
                                risk["resolved_at"] = datetime.now().isoformat()
                                risk["resolved_by"] = report.submitter
                                logger.info(f"风险处理任务完成，自动标记风险为已解决: {risk.get('risk_id')} - {risk_description}")
                                break

                if submitter not in t.get("assignees", []):
                    t.setdefault("assignees", []).append(submitter)
                break

        # 6. 添加日报
        project.daily_reports.append(report.to_dict())

        # 7. 提取风险并检查已解决的风险
        risk_items = RiskAnalyzer.extract_risks_from_report(report_data, report.report_id)
        for risk in risk_items:
            project.risks.append(risk.to_dict())

        # 检查日报中是否提到风险已解决
        work_content_text = " ".join(report_data.get("work_content", [])).lower()
        notes_text = report_data.get("notes", "").lower()
        combined_text = work_content_text + " " + notes_text

        # 关键词：解决、完成、处理完、已解决、已处理、消除等
        resolved_keywords = ["解决", "完成", "处理完", "已解决", "已处理", "消除", "修复"]

        # 遍历所有待处理的风险，检查是否在日报中被提及并标记为已解决
        for risk in project.risks:
            if risk.get("status") == "open":
                risk_desc = risk.get("description", "").lower()
                # 检查风险描述是否在日报内容中出现，并且伴随解决关键词
                if risk_desc and len(risk_desc) > 2:  # 至少3个字符才匹配
                    if risk_desc in combined_text:
                        # 检查风险描述附近是否有解决关键词
                        for keyword in resolved_keywords:
                            if keyword in combined_text:
                                # 简单判断：如果日报中同时出现风险描述和解决关键词，标记为已解决
                                risk["status"] = "resolved"
                                risk["resolved_at"] = datetime.now().isoformat()
                                risk["resolved_by"] = report.submitter
                                logger.info(f"自动标记风险为已解决: {risk.get('risk_id')} - {risk_desc}")
                                break

        # 8. 重算利润率（每次提交日报都重新计算）
        # 规则：实际成本 <= 预估成本时使用预估成本，实际成本 > 预估成本时使用实际成本（需记录超支原因）
        calc = ProfitCalculator.calculate(project, trigger=report.report_id)
        project.actual_profit_rate = calc.result
        project.profit_calculations.append(calc.to_dict())

        # 9. 保存
        ERPProjectManager.save(project)
        logger.info(f"日报处理完成: {report.report_id}, 花费: {daily_cost}, 累计成本: {project.actual_cost}")

        # 10. 异步更新图谱
        self._async_update_graph(project.project_id, report)

        return report

    def _async_update_graph(self, project_id: str, report: DailyReport):
        """异步将日报更新到图谱"""
        def update():
            try:
                project = ERPProjectManager.get(project_id)
                if not project:
                    return

                # 使用 NetworkX 更新图谱
                from .networkx_graph import update_graph_with_report
                update_graph_with_report(project, report)
                logger.info(f"图谱更新成功: 添加日报 {report.report_id}")
            except Exception as e:
                logger.error(f"图谱更新失败: {e}")

        thread = threading.Thread(target=update, daemon=True)
        thread.start()
