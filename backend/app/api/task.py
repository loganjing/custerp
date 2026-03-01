"""
任务管理API
"""

import uuid
import threading
from flask import request, jsonify

from . import task_bp
from ..models.project import ERPProjectManager
from ..models.erp_task import ERPTask, ERPTaskType, ERPTaskStatus
from ..models.async_task import TaskManager, TaskStatus
from ..services.task_decomposer import TaskDecomposer
from ..utils.logger import get_logger

logger = get_logger('custerp.api.task')
task_manager = TaskManager()


@task_bp.route('/<project_id>/list', methods=['GET'])
def list_tasks(project_id: str):
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404
    return jsonify({"success": True, "data": project.tasks, "count": len(project.tasks)})


@task_bp.route('/<project_id>/add', methods=['POST'])
def add_task(project_id: str):
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404

    data = request.get_json() or {}
    task = ERPTask(
        task_id=f"task_{uuid.uuid4().hex[:8]}",
        name=data.get("name", ""),
        task_type=ERPTaskType(data.get("task_type", "人工任务")),
        assignees=data.get("assignees", []),
        dependencies=data.get("dependencies", []),
    )
    project.tasks.append(task.to_dict())
    ERPProjectManager.save(project)
    return jsonify({"success": True, "data": task.to_dict()})


@task_bp.route('/<project_id>/<task_id>', methods=['PUT'])
def update_task(project_id: str, task_id: str):
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404

    data = request.get_json() or {}
    for t in project.tasks:
        if t.get("task_id") == task_id:
            for key in ["name", "status", "assignees", "start_time", "end_time", "dependencies", "task_type"]:
                if key in data:
                    t[key] = data[key]
            ERPProjectManager.save(project)
            return jsonify({"success": True, "data": t})

    return jsonify({"success": False, "error": "任务不存在"}), 404


@task_bp.route('/<project_id>/<task_id>', methods=['DELETE'])
def delete_task(project_id: str, task_id: str):
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404

    project.tasks = [t for t in project.tasks if t.get("task_id") != task_id]
    ERPProjectManager.save(project)
    return jsonify({"success": True, "message": "任务已删除"})


@task_bp.route('/<project_id>/<task_id>', methods=['GET'])
def get_task(project_id: str, task_id: str):
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404

    for t in project.tasks:
        if t.get("task_id") == task_id:
            return jsonify({"success": True, "data": t})

    return jsonify({"success": False, "error": "任务不存在"}), 404


@task_bp.route('/<project_id>/decompose', methods=['POST'])
def decompose_tasks(project_id: str):
    """LLM任务分解（异步）"""
    project = ERPProjectManager.get(project_id)
    if not project:
        return jsonify({"success": False, "error": "项目不存在"}), 404

    async_task_id = task_manager.create_task(
        task_type="task_decompose",
        metadata={"project_id": project_id}
    )

    def do_decompose():
        try:
            task_manager.update_task(async_task_id, status=TaskStatus.PROCESSING, progress=10, message="正在分解任务...")

            decomposer = TaskDecomposer()
            task_list = decomposer.decompose_tasks(
                project_goal=project.project_goal,
                existing_conditions=project.existing_conditions,
                products=project.products,
                members=project.members,
            )

            task_manager.update_task(async_task_id, progress=70, message="保存任务...")

            # 创建任务并建立依赖
            task_name_to_id = {}
            new_tasks = []
            for t in task_list:
                task = ERPTask(
                    task_id=f"task_{uuid.uuid4().hex[:8]}",
                    name=t.get("name", ""),
                    task_type=ERPTaskType(t.get("type", "人工任务")),
                    assignees=t.get("assignees", []),
                )
                task_name_to_id[task.name] = task.task_id
                new_tasks.append(task)

            # 设置依赖
            for i, t in enumerate(task_list):
                deps = t.get("dependencies", [])
                for dep_name in deps:
                    if dep_name in task_name_to_id:
                        new_tasks[i].dependencies.append(task_name_to_id[dep_name])

            # 将风险项转换为任务，分配给项目经理
            project_manager = project.project_manager
            if project_manager and project.risks:
                for risk in project.risks:
                    if risk.get('status') == 'open':  # 只处理待处理的风险
                        risk_task = ERPTask(
                            task_id=f"task_{uuid.uuid4().hex[:8]}",
                            name=f"风险处理: {risk.get('description', '')}",
                            task_type=ERPTaskType.MANUAL,
                            assignees=[project_manager],
                        )
                        new_tasks.append(risk_task)
                logger.info(f"将 {len([r for r in project.risks if r.get('status') == 'open'])} 个风险项转换为任务")

            # 重新读取最新项目数据
            latest = ERPProjectManager.get(project_id)
            if latest:
                for task in new_tasks:
                    latest.tasks.append(task.to_dict())
                ERPProjectManager.save(latest)

            task_manager.update_task(async_task_id, progress=90, message="更新知识图谱...")

            # 更新知识图谱
            try:
                from ..services.networkx_graph import NetworkXGraphService
                graph = NetworkXGraphService(project_id)
                graph.load()

                # 添加任务节点和关系
                for task in new_tasks:
                    task_node_id = f"task_{task.task_id}"
                    graph.add_node(
                        node_id=task_node_id,
                        node_type="Task",
                        name=task.name,
                        task_type=task.task_type.value if hasattr(task.task_type, 'value') else task.task_type,
                        status=task.status.value if hasattr(task.status, 'value') else task.status,
                        progress=task.progress,
                    )

                    # HAS_TASK 关系
                    graph.add_edge(
                        source=f"project_{project_id}",
                        target=task_node_id,
                        edge_type="HAS_TASK",
                    )

                    # ASSIGNED_TO 关系
                    for assignee in task.assignees:
                        person_id = f"person_{assignee}"
                        # 如果人员节点不存在，先创建
                        if person_id not in graph.graph:
                            graph.add_node(
                                node_id=person_id,
                                node_type="Person",
                                name=assignee,
                                role="",
                                daily_rate=0,
                            )
                            graph.add_edge(
                                source=f"project_{project_id}",
                                target=person_id,
                                edge_type="HAS_MEMBER",
                            )
                        graph.add_edge(
                            source=task_node_id,
                            target=person_id,
                            edge_type="ASSIGNED_TO",
                        )

                    # DEPENDS_ON 关系
                    for dep_task_id in task.dependencies:
                        graph.add_edge(
                            source=task_node_id,
                            target=f"task_{dep_task_id}",
                            edge_type="DEPENDS_ON",
                        )

                graph.save()
                logger.info(f"知识图谱更新完成: 添加 {len(new_tasks)} 个任务节点")
            except Exception as e:
                logger.error(f"知识图谱更新失败: {e}")

            task_manager.complete_task(async_task_id, {
                "tasks": [t.to_dict() for t in new_tasks],
                "count": len(new_tasks),
            })

        except Exception as e:
            logger.error(f"任务分解失败: {e}")
            task_manager.fail_task(async_task_id, str(e))

    thread = threading.Thread(target=do_decompose, daemon=True)
    thread.start()

    return jsonify({"success": True, "data": {"task_id": async_task_id}, "message": "任务分解已提交"})
