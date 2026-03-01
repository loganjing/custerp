"""
API蓝图注册
"""

from flask import Blueprint

project_bp = Blueprint('project', __name__)
task_bp = Blueprint('task', __name__)
daily_report_bp = Blueprint('daily_report', __name__)
dashboard_bp = Blueprint('dashboard', __name__)
async_task_bp = Blueprint('async_task', __name__)

# 导入路由模块以注册路由
from . import project, task, daily_report, dashboard, async_task_api

__all__ = ['project_bp', 'task_bp', 'daily_report_bp', 'dashboard_bp', 'async_task_bp']
