"""
异步任务轮询API
"""

from flask import jsonify

from . import async_task_bp
from ..models.async_task import TaskManager
from ..utils.logger import get_logger

logger = get_logger('custerp.api.async_task')
task_manager = TaskManager()


@async_task_bp.route('/<task_id>', methods=['GET'])
def get_task_status(task_id: str):
    """查询异步任务进度"""
    task = task_manager.get_task(task_id)
    if not task:
        return jsonify({"success": False, "error": "任务不存在"}), 404
    return jsonify({"success": True, "data": task.to_dict()})


@async_task_bp.route('/list', methods=['GET'])
def list_tasks():
    """列出所有异步任务"""
    tasks = task_manager.list_tasks()
    return jsonify({"success": True, "data": tasks, "count": len(tasks)})
