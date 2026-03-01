"""
项目管理API
"""

import os
import uuid
import tempfile
import threading
import traceback
from datetime import datetime
from flask import request, jsonify

from . import project_bp
from ..config import Config
from ..models.project import ERPProject, ERPProjectManager, ERPProjectStatus, PersonInfo
from ..models.erp_task import ERPTask, ERPTaskType
from ..models.async_task import TaskManager, TaskStatus
from ..services.project_analyzer import ProjectAnalyzer
from ..services.profit_calculator import ProfitCalculator
from ..services.risk_analyzer import RiskAnalyzer
from ..services.graph_builder import GraphBuilderService
from ..services.ontology_registry import get_erp_ontology
from ..services.text_processor import TextProcessor
from ..utils.file_parser import FileParser
from ..utils.logger import get_logger

logger = get_logger('custerp.api.project')
task_manager = TaskManager()


@project_bp.route('/create', methods=['POST'])
def create_project():
    """上传项目信息文件，异步解析并创建ERP项目"""
    try:
        uploaded = request.files.get('file')
        if not uploaded or not uploaded.filename:
            return jsonify({"success": False, "error": "请上传项目信息文件"}), 400

        ext = os.path.splitext(uploaded.filename)[1].lower().lstrip('.')
        if ext not in Config.ALLOWED_EXTENSIONS:
            return jsonify({"success": False, "error": f"不支持的文件格式: {ext}"}), 400

        with tempfile.NamedTemporaryFile(delete=False, suffix=f'.{ext}') as tmp:
            uploaded.save(tmp.name)
            tmp_path = tmp.name

        try:
            text = FileParser.extract_text(tmp_path)
        finally:
            os.unlink(tmp_path)

        if not text or not text.strip():
            return jsonify({"success": False, "error": "文件内容为空"}), 400

        # 创建异步任务
        async_task_id = task_manager.create_task(
            task_type="project_analyze",
            metadata={"text_length": len(text)}
        )

        def analyze_and_create():
            try:
                task_manager.update_task(async_task_id, status=TaskStatus.PROCESSING, progress=10, message="解析项目文件...")

                analyzer = ProjectAnalyzer()
                parsed = analyzer.parse_project_file(text)
                task_manager.update_task(async_task_id, progress=40, message="创建项目...")

                # 创建项目
                project = ERPProjectManager.create(
                    name=parsed.get("project_name", "未命名项目"),
                    project_code=parsed.get("project_code", ""),
                )

                # 填充信息
                project.customer_name = parsed.get("customer_name", "")
                project.customer_contact = parsed.get("customer_contact", "")
                project.customer_phone = parsed.get("customer_phone", "")
                project.project_manager = parsed.get("project_manager", "")
                project.contract_amount = float(parsed.get("contract_amount", 0))
                project.estimated_cost = float(parsed.get("estimated_cost", 0))
                project.planned_start = parsed.get("planned_start", "")
                project.planned_end = parsed.get("planned_end", "")
                project.actual_start = parsed.get("actual_start", "")
                project.project_goal = parsed.get("project_goal", "")
                project.existing_conditions = parsed.get("existing_conditions", "")
                project.products = parsed.get("products", [])
                project.raw_text = text

                # 人员
                members = parsed.get("members", [])
                project.members = [PersonInfo.from_dict(m).to_dict() for m in members]

                # 利润率模型
                project.profit_model = parsed.get("profit_model", "利润率 = (合同金额 - 实际成本) / 合同金额 × 100%")

                # 任务 - 不自动生成，留空
                project.tasks = []

                # 风险
                risk_items = RiskAnalyzer.create_initial_risks(parsed.get("initial_risks", []))
                project.risks = [r.to_dict() for r in risk_items]

                # 利润率
                task_manager.update_task(async_task_id, progress=60, message="计算利润率...")
                calc = ProfitCalculator.calculate(project, trigger="立项")
                project.estimated_profit_rate = calc.result
                project.profit_calculations.append(calc.to_dict())

                project.status = ERPProjectStatus.ACTIVE
                ERPProjectManager.save(project)

                task_manager.update_task(async_task_id, progress=70, message="构建知识图谱...")

                # 构建图谱（使用 NetworkX）
                try:
                    from ..services.networkx_graph import build_project_graph
                    graph = build_project_graph(project)
                    project.graph_id = project.project_id  # 使用 project_id 作为 graph_id
                    ERPProjectManager.save(project)
                    task_manager.update_task(async_task_id, progress=90, message="图谱构建完成")
                except Exception as e:
                    logger.error(f"图谱构建失败: {e}")
                    task_manager.update_task(async_task_id, progress=90, message=f"图谱构建失败: {str(e)}")

                task_manager.complete_task(async_task_id, {"project": project.to_dict()})

            except Exception as e:
                logger.error(f"项目创建失败: {e}")
                task_manager.fail_task(async_task_id, str(e))

        thread = threading.Thread(target=analyze_and_create, daemon=True)
        thread.start()

        return jsonify({"success": True, "data": {"task_id": async_task_id}, "message": "项目创建任务已提交"})

    except Exception as e:
        logger.error(f"创建项目失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@project_bp.route('/list', methods=['GET'])
def list_projects():
    limit = request.args.get('limit', 50, type=int)
    projects = ERPProjectManager.list_all(limit=limit)
    return jsonify({"success": True, "data": [p.to_dict() for p in projects], "count": len(projects)})


@project_bp.route('/<project_id>', methods=['GET'])
def get_project(project_id: str):
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404
    return jsonify({"success": True, "data": project.to_dict()})


@project_bp.route('/<project_id>', methods=['DELETE'])
def delete_project(project_id: str):
    if ERPProjectManager.delete(project_id):
        return jsonify({"success": True, "message": "项目已删除"})
    return jsonify({"success": False, "error": "项目不存在"}), 404


@project_bp.route('/<project_id>', methods=['PUT'])
def update_project(project_id: str):
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404

    data = request.get_json() or {}
    for key in ["name", "project_manager", "contract_amount", "estimated_cost",
                 "planned_start", "planned_end", "project_goal", "profit_model"]:
        if key in data:
            setattr(project, key, data[key])

    ERPProjectManager.save(project)
    return jsonify({"success": True, "data": project.to_dict()})


@project_bp.route('/<project_id>/member', methods=['POST'])
def add_member(project_id: str):
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404

    data = request.get_json() or {}
    member = {"name": data.get("name", ""), "role": data.get("role", ""), "daily_rate": float(data.get("daily_rate", 0))}
    project.members.append(member)
    ERPProjectManager.save(project)
    return jsonify({"success": True, "data": member})


@project_bp.route('/<project_id>/summary', methods=['POST'])
def generate_summary(project_id: str):
    """生成项目总结（异步）"""
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404

    # 检查是否所有任务都已完成
    if not project.tasks or len(project.tasks) == 0:
        return jsonify({"success": False, "error": "项目尚未分解任务"}), 400

    incomplete_tasks = [t for t in project.tasks if t.get("status") != "已完成"]
    if incomplete_tasks:
        return jsonify({"success": False, "error": f"还有 {len(incomplete_tasks)} 个任务未完成"}), 400

    async_task_id = task_manager.create_task(
        task_type="project_summary",
        metadata={"project_id": project_id}
    )

    def do_summary():
        try:
            task_manager.update_task(async_task_id, status=TaskStatus.PROCESSING, progress=10, message="正在生成项目总结...")

            from ..services.project_summarizer import ProjectSummarizer
            summarizer = ProjectSummarizer()
            summary = summarizer.generate_summary(project)

            logger.info(f"生成的总结内容: strengths={len(summary.get('strengths', []))}, improvements={len(summary.get('improvements', []))}, assets={len(summary.get('assets', []))}")
            logger.debug(f"总结详情: {summary}")

            task_manager.update_task(async_task_id, progress=50, message="保存总结...")

            # 保存总结到项目
            project.summary = summary
            ERPProjectManager.save(project)

            task_manager.update_task(async_task_id, progress=70, message="更新知识图谱...")

            # 将总结内容更新到知识图谱
            try:
                from ..services.networkx_graph import NetworkXGraphService
                graph = NetworkXGraphService(project_id)
                loaded = graph.load()
                logger.info(f"图谱加载结果: {loaded}, 节点数: {graph.graph.number_of_nodes()}")

                # 添加优点节点
                strengths_count = len(summary.get("strengths", []))
                logger.info(f"准备添加 {strengths_count} 个优点节点")
                for strength in summary.get("strengths", []):
                    node_id = f"strength_{uuid.uuid4().hex[:8]}"
                    logger.info(f"添加优点节点: {node_id}, title: {strength.get('title', '')}")
                    graph.add_node(
                        node_id,
                        "Strength",
                        strength.get("title", ""),
                        description=strength.get("description", ""),
                        category=strength.get("category", ""),
                    )
                    graph.add_edge(
                        f"project_{project_id}",
                        node_id,
                        "HAS_STRENGTH",
                    )

                # 添加改进点节点
                improvements_count = len(summary.get("improvements", []))
                logger.info(f"准备添加 {improvements_count} 个改进点节点")
                for improvement in summary.get("improvements", []):
                    node_id = f"improvement_{uuid.uuid4().hex[:8]}"
                    logger.info(f"添加改进点节点: {node_id}, issue: {improvement.get('issue', '')}")
                    graph.add_node(
                        node_id,
                        "Improvement",
                        improvement.get("issue", ""),
                        suggestion=improvement.get("suggestion", ""),
                        category=improvement.get("category", ""),
                    )
                    graph.add_edge(
                        f"project_{project_id}",
                        node_id,
                        "NEEDS_IMPROVEMENT",
                    )

                # 添加资产节点
                assets_count = len(summary.get("assets", []))
                logger.info(f"准备添加 {assets_count} 个资产节点")
                for asset in summary.get("assets", []):
                    node_id = f"asset_{uuid.uuid4().hex[:8]}"
                    logger.info(f"添加资产节点: {node_id}, name: {asset.get('name', '')}")
                    graph.add_node(
                        node_id,
                        "Asset",
                        asset.get("name", ""),
                        asset_type=asset.get("type", ""),
                        description=asset.get("description", ""),
                        reusability=asset.get("reusability", ""),
                    )
                    graph.add_edge(
                        f"project_{project_id}",
                        node_id,
                        "PRODUCES_ASSET",
                    )

                graph.save()
                logger.info(f"项目总结已更新到知识图谱: {project_id}, 最终节点数: {graph.graph.number_of_nodes()}")
            except Exception as e:
                logger.error(f"知识图谱更新失败: {e}", exc_info=True)

            # 更新项目状态为已完成
            from ..models.project import ERPProjectStatus
            project.status = ERPProjectStatus.COMPLETED
            project.updated_at = datetime.now().isoformat()
            ERPProjectManager.save(project)
            logger.info(f"项目状态已更新为已完成: {project_id}")

            task_manager.complete_task(async_task_id, {"summary": summary})

        except Exception as e:
            logger.error(f"项目总结失败: {e}")
            task_manager.fail_task(async_task_id, str(e))

    thread = threading.Thread(target=do_summary, daemon=True)
    thread.start()

    return jsonify({"success": True, "data": {"task_id": async_task_id}, "message": "项目总结已提交"})


def _build_graph_text(project: ERPProject) -> str:
    """将项目信息转为自然语言描述用于图谱构建（简化版）"""
    parts = [
        f"项目「{project.name}」（编号 {project.project_code}）由 {project.project_manager} 管理。",
        f"客户为 {project.customer_name}。",
        f"合同金额 {project.contract_amount} 元，预估成本 {project.estimated_cost} 元。",
        f"项目目标：{project.project_goal}",
        f"现有条件：{project.existing_conditions}",
    ]

    if project.products:
        parts.append(f"涉及产品/模块：{'、'.join(project.products)}。")

    for m in project.members:
        parts.append(f"成员 {m.get('name', '')} 担任 {m.get('role', '')}，日费率 {m.get('daily_rate', 0)} 元。")

    for t in project.tasks:
        parts.append(f"任务「{t.get('name', '')}」类型为{t.get('task_type', '')}，分配给{'、'.join(t.get('assignees', []))}。")

    for r in project.risks:
        parts.append(f"风险：{r.get('description', '')}（来源：{r.get('source', '')}）。")

    parts.append(f"利润率模型：{project.profit_model}")

    return "\n".join(parts)


def _build_complete_graph_text(project: ERPProject) -> str:
    """
    构建完整的图谱描述文本，明确包含所有节点和关系
    优化版：使用新本体结构（6节点 + 4关系）
    - 节点：Project、Person、Task、DailyReport、Risk、Customer
    - 关系：RELATES_TO（通用关联）、ASSIGNED_TO、SUBMITTED_BY、DEPENDS_ON
    """
    parts = []

    # 1. Project 节点
    parts.append(f"项目节点：项目名称为「{project.name}」，项目编号为 {project.project_code}。")
    parts.append(f"项目目标是：{project.project_goal}。")
    parts.append(f"项目现有条件：{project.existing_conditions}。")
    parts.append(f"项目合同金额为 {project.contract_amount} 元，预估成本为 {project.estimated_cost} 元。")
    parts.append(f"项目计划开始时间为 {project.planned_start}，计划结束时间为 {project.planned_end}。")

    # 产品和利润模型作为项目属性
    if project.products:
        parts.append(f"项目使用的产品/模块包括：{', '.join(project.products)}。")
    if project.profit_model:
        parts.append(f"项目的利润率计算模型为：{project.profit_model}。")

    # 2. Customer 节点 + RELATES_TO 关系
    if project.customer_name:
        parts.append(f"客户节点：客户名称为 {project.customer_name}，联系人为 {project.customer_contact}，联系方式为 {project.customer_phone}。")
        parts.append(f"项目「{project.name}」关联到客户 {project.customer_name}（RELATES_TO 关系，类型：belongs_to）。")

    # 3. Person 节点（项目经理）+ RELATES_TO 关系
    if project.project_manager:
        parts.append(f"人员节点：{project.project_manager} 是项目经理。")
        parts.append(f"项目「{project.name}」关联到项目经理 {project.project_manager}（RELATES_TO 关系，类型：managed_by）。")

    # 4. Person 节点（成员）+ RELATES_TO 关系
    for m in project.members:
        name = m.get('name', '')
        role = m.get('role', '')
        rate = m.get('daily_rate', 0)
        parts.append(f"人员节点：{name} 担任 {role}，每日标准费用为 {rate} 元。")
        parts.append(f"项目「{project.name}」关联到成员 {name}（RELATES_TO 关系，类型：has_member）。")

    # 5. Task 节点 + RELATES_TO 关系 + ASSIGNED_TO 关系
    for t in project.tasks:
        task_name = t.get('name', '')
        task_type = t.get('task_type', '')
        assignees = t.get('assignees', [])
        parts.append(f"任务节点：任务名称为「{task_name}」，任务类型为 {task_type}。")
        parts.append(f"项目「{project.name}」关联到任务「{task_name}」（RELATES_TO 关系，类型：has_task）。")
        for assignee in assignees:
            parts.append(f"任务「{task_name}」分配给 {assignee}（ASSIGNED_TO 关系）。")

    # 6. Risk 节点 + RELATES_TO 关系
    for r in project.risks:
        risk_desc = r.get('description', '')
        risk_source = r.get('source', '')
        parts.append(f"风险节点：风险描述为「{risk_desc}」，来源为 {risk_source}。")
        parts.append(f"项目「{project.name}」关联到风险「{risk_desc}」（RELATES_TO 关系，类型：has_risk）。")

    return "\n".join(parts)
