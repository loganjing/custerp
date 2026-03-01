"""
成本计算引擎
"""

from typing import Dict, Any, List
from ..utils.logger import get_logger
from ..utils.llm_client import LLMClient

logger = get_logger('custerp.cost_calculator')


class CostCalculator:
    @staticmethod
    def extract_external_personnel(report_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """使用 LLM 从日报内容中提取外部人员信息"""
        work_content = report_data.get("work_content", [])
        notes = report_data.get("notes", "")

        if not work_content and not notes:
            return []

        content_text = "\n".join(work_content) if isinstance(work_content, list) else str(work_content)
        combined_text = f"{content_text}\n{notes}"

        prompt = f"""请从以下日报内容中提取外部协调人员的信息。

日报内容：
{combined_text}

请识别是否有外部人员参与，如果有，提取以下信息：
- name: 人员姓名
- daily_rate: 人天单价（元）
- days: 工作天数

如果没有外部人员信息，返回空列表。

返回JSON格式：
{{
  "external_personnel": [
    {{"name": "张三", "daily_rate": 1500, "days": 0.5}}
  ]
}}
"""

        try:
            llm = LLMClient()
            messages = [
                {"role": "system", "content": "你是成本分析专家，擅长从文本中提取人员成本信息。只返回JSON。"},
                {"role": "user", "content": prompt}
            ]
            result = llm.chat_json(messages=messages, temperature=0.1, max_tokens=1024)
            personnel = result.get("external_personnel", [])
            logger.info(f"提取到 {len(personnel)} 个外部人员")
            return personnel
        except Exception as e:
            logger.error(f"提取外部人员信息失败: {e}")
            return []

    @staticmethod
    def calculate_daily_cost(report_data: Dict[str, Any], members: list, task_name: str = "") -> float:
        """计算日报的当日花费，包括外部人员成本

        成本计算规则：
        - 自动化任务：token数 / 1,000,000 × ¥1
        - 人工任务：投入天数 × 人天单价
        - 风险处理任务：内部人员成本 + 外部人员成本（从日报内容提取）
        """
        is_auto = report_data.get("is_auto", False)
        total_cost = 0.0

        if is_auto:
            tokens = int(report_data.get("token_consumed", 0))
            total_cost = round(tokens / 1_000_000 * 1, 2)  # 1元/百万token
        else:
            # 投入工时单位是天
            days = float(report_data.get("hours", 1.0))
            submitter = report_data.get("submitter", "")

            # 优先从日报中获取人天单价
            if "daily_rate" in report_data:
                daily_rate = float(report_data.get("daily_rate"))
                logger.info(f"使用日报中的人天单价: {daily_rate}")
            else:
                # 从成员列表中查找
                daily_rate = 10000  # 默认人天单价10000元
                for m in members:
                    if m.get("name") == submitter:
                        daily_rate = float(m.get("daily_rate", 10000))
                        break

            total_cost = round(days * daily_rate, 2)
            logger.info(f"内部人员成本: {submitter}, 人天单价: {daily_rate}, 投入天数: {days}, 成本: {total_cost}")

        # 如果是风险处理任务，提取外部人员成本
        if task_name and task_name.startswith("风险处理:"):
            external_personnel = CostCalculator.extract_external_personnel(report_data)
            external_cost = 0.0
            for person in external_personnel:
                name = person.get("name", "")
                daily_rate = float(person.get("daily_rate", 0))
                days = float(person.get("days", 0))
                person_cost = daily_rate * days
                external_cost += person_cost
                logger.info(f"外部人员成本: {name}, 人天单价: {daily_rate}, 投入天数: {days}, 成本: {person_cost}")

            if external_cost > 0:
                internal_cost = total_cost
                total_cost = round(total_cost + external_cost, 2)
                logger.info(f"风险处理任务总成本: {total_cost} (内部: {internal_cost}, 外部: {external_cost})")

        return total_cost

    @staticmethod
    def accumulate_cost(project, daily_cost: float, is_auto: bool):
        """累加成本到项目"""
        project.actual_cost = round(project.actual_cost + daily_cost, 2)
        if is_auto:
            project.auto_cost = round(project.auto_cost + daily_cost, 2)
        else:
            project.manual_cost = round(project.manual_cost + daily_cost, 2)
