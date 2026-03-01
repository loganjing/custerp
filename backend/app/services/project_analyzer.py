"""
LLM项目文件解析服务
"""

from typing import Dict, Any
from ..utils.llm_client import LLMClient
from ..utils.logger import get_logger

logger = get_logger('custerp.project_analyzer')


class ProjectAnalyzer:
    def __init__(self):
        self.llm = LLMClient()

    def parse_project_file(self, text: str) -> Dict[str, Any]:
        prompt = """你是一个ERP项目管理专家。请从以下项目信息文本中提取结构化数据。

请严格按照以下JSON格式返回（所有字段必须存在，缺失的用空字符串或空数组）：

{
  "project_name": "项目名称",
  "project_code": "项目编号",
  "customer_name": "客户名称",
  "customer_contact": "联系人",
  "customer_phone": "联系方式",
  "project_manager": "项目经理姓名",
  "contract_amount": 0,
  "estimated_cost": 0,
  "planned_start": "YYYY-MM-DD",
  "planned_end": "YYYY-MM-DD",
  "actual_start": "",
  "project_goal": "项目目标描述",
  "existing_conditions": "现有条件描述",
  "products": ["产品/模块1", "产品/模块2"],
  "members": [
    {"name": "姓名", "role": "角色", "daily_rate": 0}
  ],
  "profit_model": "利润率计算模型描述/公式",
  "initial_risks": ["风险项1", "风险项2"],
  "suggested_tasks": [
    {"name": "任务名称", "type": "人工任务", "assignees": ["姓名"]}
  ]
}

注意：
- contract_amount 和 estimated_cost 必须是数字
- daily_rate 必须是数字（人天单价）
- 日期格式为 YYYY-MM-DD
- type 只能是 "人工任务" 或 "自动化任务"
- 如果文本中没有明确的利润率模型，使用默认公式："利润率 = (合同金额 - 实际成本) / 合同金额 × 100%"
- 根据项目目标和现有条件，智能推荐需要的任务拆解

项目信息文本：
"""
        messages = [
            {"role": "system", "content": "你是ERP项目管理专家，擅长从文本中提取结构化项目信息。只返回JSON，不要其他内容。"},
            {"role": "user", "content": prompt + text}
        ]

        result = self.llm.chat_json(messages=messages, temperature=0.2, max_tokens=4096)
        logger.info(f"项目文件解析完成: {result.get('project_name', 'Unknown')}")
        return result
