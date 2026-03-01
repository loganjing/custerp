"""
CustERP Backend - Flask应用工厂
"""

import os
import warnings

warnings.filterwarnings("ignore", message=".*resource_tracker.*")

from flask import Flask, request
from flask_cors import CORS

from .config import Config
from .utils.logger import setup_logger, get_logger


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    if hasattr(app, 'json') and hasattr(app.json, 'ensure_ascii'):
        app.json.ensure_ascii = False

    logger = setup_logger('custerp')

    is_reloader_process = os.environ.get('WERKZEUG_RUN_MAIN') == 'true'
    debug_mode = app.config.get('DEBUG', False)
    should_log_startup = not debug_mode or is_reloader_process

    if should_log_startup:
        logger.info("=" * 50)
        logger.info("CustERP Backend 启动中...")
        logger.info("=" * 50)

    CORS(app, resources={r"/api/*": {"origins": "*"}})

    @app.before_request
    def log_request():
        log = get_logger('custerp.request')
        log.debug(f"请求: {request.method} {request.path}")

    @app.after_request
    def log_response(response):
        log = get_logger('custerp.request')
        log.debug(f"响应: {response.status_code}")
        return response

    # 注册蓝图
    from .api import project_bp, task_bp, daily_report_bp, dashboard_bp, async_task_bp
    app.register_blueprint(project_bp, url_prefix='/api/project')
    app.register_blueprint(task_bp, url_prefix='/api/task')
    app.register_blueprint(daily_report_bp, url_prefix='/api/daily-report')
    app.register_blueprint(dashboard_bp, url_prefix='/api/dashboard')
    app.register_blueprint(async_task_bp, url_prefix='/api/async-task')

    @app.route('/health')
    def health():
        return {'status': 'ok', 'service': 'CustERP Backend'}

    if should_log_startup:
        logger.info("CustERP Backend 启动完成")

    return app
