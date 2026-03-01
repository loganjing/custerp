"""
固定本体注册表
完整版：8种节点类型 + 11种关系类型（使用 NetworkX，无限制）
"""


def get_erp_ontology():
    """返回ERP项目管理的固定本体定义（完整版）"""
    return {
        "entity_types": [
            {
                "name": "Project",
                "description": "项目实体，代表一个ERP管理项目",
                "attributes": [
                    {"name": "project_code", "description": "项目编号"},
                    {"name": "status", "description": "项目状态"},
                    {"name": "contract_amount", "description": "合同金额"},
                    {"name": "goal", "description": "项目目标"},
                ]
            },
            {
                "name": "Person",
                "description": "人员实体，项目参与者",
                "attributes": [
                    {"name": "role", "description": "角色"},
                    {"name": "daily_rate", "description": "人天单价"},
                ]
            },
            {
                "name": "Product",
                "description": "产品/模块实体",
                "attributes": [
                    {"name": "description", "description": "产品描述"},
                ]
            },
            {
                "name": "Task",
                "description": "任务实体",
                "attributes": [
                    {"name": "task_type", "description": "任务类型（人工/自动化）"},
                    {"name": "status", "description": "任务状态"},
                    {"name": "progress", "description": "完成进度"},
                ]
            },
            {
                "name": "DailyReport",
                "description": "日报实体",
                "attributes": [
                    {"name": "date", "description": "日报日期"},
                    {"name": "work_content", "description": "工作内容"},
                    {"name": "daily_cost", "description": "当日花费"},
                ]
            },
            {
                "name": "Risk",
                "description": "风险实体",
                "attributes": [
                    {"name": "status", "description": "风险状态（open/resolved）"},
                    {"name": "source", "description": "风险来源"},
                ]
            },
            {
                "name": "Customer",
                "description": "客户实体",
                "attributes": [
                    {"name": "contact", "description": "联系人"},
                    {"name": "phone", "description": "联系方式"},
                ]
            },
            {
                "name": "ProfitModel",
                "description": "利润率模型实体",
                "attributes": [
                    {"name": "formula", "description": "计算公式"},
                    {"name": "model_type", "description": "模型类型（formula/rule）"},
                ]
            },
        ],
        "edge_types": [
            {
                "name": "MANAGED_BY",
                "description": "项目由某人管理",
            },
            {
                "name": "HAS_MEMBER",
                "description": "项目包含成员",
            },
            {
                "name": "USES_PRODUCT",
                "description": "项目使用产品/模块",
            },
            {
                "name": "HAS_TASK",
                "description": "项目包含任务",
            },
            {
                "name": "HAS_RISK",
                "description": "项目存在风险",
            },
            {
                "name": "BELONGS_TO",
                "description": "项目属于客户",
            },
            {
                "name": "BOUND_MODEL",
                "description": "项目绑定利润率模型",
            },
            {
                "name": "ASSIGNED_TO",
                "description": "任务分配给人员",
            },
            {
                "name": "SUBMITTED_BY",
                "description": "日报由人员提交",
            },
            {
                "name": "REPORT_FOR",
                "description": "日报关联任务",
            },
            {
                "name": "DEPENDS_ON",
                "description": "任务依赖另一个任务",
            },
        ]
    }
