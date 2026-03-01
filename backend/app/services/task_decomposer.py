"""
LLM任务分解服务
"""

from typing import Dict, Any, List
from ..utils.llm_client import LLMClient
from ..utils.logger import get_logger

logger = get_logger('custerp.task_decomposer')


class TaskDecomposer:
    def __init__(self):
        self.llm = LLMClient()

    def decompose_tasks(self, project_goal: str, existing_conditions: str, products: List[str], members: List[Dict]) -> List[Dict[str, Any]]:
        member_info = "\n".join([f"- {m.get('name', '')}（{m.get('role', '')}，日费率 {m.get('daily_rate', 0)} 元）" for m in members])
        product_info = "、".join(products) if products else "无"

        prompt = f"""你是一个ERP项目管理专家。请根据以下项目信息进行任务分解。

项目目标：{project_goal}
现有条件：{existing_conditions}
涉及产品/模块：{product_info}
项目成员：
{member_info}

请将项目目标分解为具体可执行的任务列表。每个任务需要包含：
- name: 任务名称
- type: "人工任务" 或 "自动化任务"
- assignees: 建议分配的人员列表
- dependencies: 依赖的其他任务名称列表

重要要求：
1. 任务数量不超过5个
2. 任务应该是高层次的关键任务，不要过于细化
3. 合理安排任务依赖关系

请返回JSON格式：
{{
  "tasks": [
    {{"name": "任务名称", "type": "人工任务", "assignees": ["姓名"], "dependencies": []}}
  ]
}}
"""
        messages = [
            {"role": "system", "content": "你是ERP项目管理专家，擅长任务分解。只返回JSON。"},
            {"role": "user", "content": prompt}
        ]

        result = self.llm.chat_json(messages=messages, temperature=0.3, max_tokens=4096)
        tasks = result.get("tasks", [])

        # 限制任务数量不超过5个
        if len(tasks) > 5:
            logger.warning(f"任务数量超过5个（{len(tasks)}），截取前5个")
            tasks = tasks[:5]

        logger.info(f"任务分解完成，共 {len(tasks)} 个任务")
        return tasks
