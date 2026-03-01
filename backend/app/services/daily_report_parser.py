"""
LLM日报文本解析服务
"""

from typing import Dict, Any, List
from ..utils.llm_client import LLMClient
from ..utils.logger import get_logger

logger = get_logger('custerp.daily_report_parser')


class DailyReportParser:
    def __init__(self):
        self.llm = LLMClient()

    def parse_report_text(self, text: str, project_id: str, tasks: List[Dict] = None) -> Dict[str, Any]:
        """
        解析日报文本，提取结构化字段

        Args:
            text: 日报文本内容
            project_id: 所属项目ID
            tasks: 项目任务列表，用于匹配 task_id

        Returns:
            结构化日报数据
        """
        # Build task reference for LLM
        task_ref = ""
        if tasks:
            task_lines = []
            for t in tasks:
                task_lines.append(f"  - task_id: {t.get('task_id', '')}, name: {t.get('name', '')}")
            task_ref = "\n\n项目现有任务列表（请从中匹配 task_id 和 task_name）：\n" + "\n".join(task_lines)

        prompt = f"""你是一个ERP项目管理专家。请从以下日报文本中提取结构化数据。
{task_ref}

请严格按照以下JSON格式返回（所有字段必须存在，缺失的用空字符串、0或空数组）：

{{
  "date": "YYYY-MM-DD",
  "submitter": "提交人姓名",
  "task_id": "从上方任务列表中匹配最相关的 task_id，如果无法匹配则返回空字符串",
  "task_name": "从上方任务列表中匹配的任务名称，必须使用列表中的原始名称",
  "progress": 0,
  "work_content": ["今日工作内容1", "今日工作内容2"],
  "risks": ["风险或阻塞项1", "风险或阻塞项2"],
  "tomorrow_plan": ["明日计划1", "明日计划2"],
  "notes": "备注信息",
  "hours": 1.0,
  "token_consumed": 0,
  "is_auto": false
}}

注意：
- date 格式为 YYYY-MM-DD，如果文本中没有日期，使用今天的日期
- submitter 是提交日报的人员姓名
- task_id 和 task_name 必须从项目任务列表中匹配，根据日报内容语义匹配最相关的任务
- progress 是任务进度百分比（0-100的整数）
- work_content、risks、tomorrow_plan 都是字符串数组
- hours 是工时（单位：天），默认1.0，适用于人工任务
- token_consumed 是token消耗量，适用于自动化任务，默认0
- is_auto 表示是否为自动化任务，根据文本内容判断（如果提交人是"机器人"或明确提到自动化，则为true）
- 如果文本中提到"暂无风险"或类似表述，risks 返回空数组

日报文本：
"""
        messages = [
            {"role": "system", "content": "你是ERP项目管理专家，擅长从自然语言日报中提取结构化信息。只返回JSON，不要其他内容。"},
            {"role": "user", "content": prompt + text}
        ]

        result = self.llm.chat_json(messages=messages, temperature=0.2, max_tokens=2048)

        # 添加 project_id
        result["project_id"] = project_id

        # 确保数据类型正确
        result["progress"] = int(result.get("progress", 0))
        result["hours"] = float(result.get("hours", 1.0))
        result["token_consumed"] = int(result.get("token_consumed", 0))
        result["is_auto"] = bool(result.get("is_auto", False))

        logger.info(f"日报文本解析完成: {result.get('submitter', 'Unknown')} - {result.get('date', 'Unknown')} - task_id: {result.get('task_id', '')}")
        return result
