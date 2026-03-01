"""
项目总结服务
"""

from typing import Dict, Any
from ..utils.llm_client import LLMClient
from ..utils.logger import get_logger

logger = get_logger('custerp.project_summarizer')


class ProjectSummarizer:
    def __init__(self):
        self.llm = LLMClient()

    def generate_summary(self, project) -> Dict[str, Any]:
        """生成项目总结

        分析内容：
        1. 做得好的点
        2. 需要改进的点及改进方式
        3. 可沉淀的资产
        """
        # 准备项目数据
        project_info = self._prepare_project_info(project)

        prompt = f"""请对以下项目进行全面总结分析。

项目信息：
{project_info}

请从以下三个维度进行分析：

1. **做得好的点**：
   - 项目执行过程中的亮点
   - 成本控制、进度管理、团队协作等方面的优秀表现
   - 值得在后续项目中继续保持的做法

2. **需要改进的点及改进方式**：
   - 项目执行中遇到的问题和挑战
   - 成本超支、进度延误、风险处理等方面的不足
   - 具体的改进建议和措施

3. **可沉淀的资产**：
   - 可复用的技术方案、工具、流程
   - 经验教训和最佳实践
   - 可形成标准化的工作模板

请返回JSON格式：
{{
  "strengths": [
    {{"title": "标题", "description": "详细描述", "category": "成本控制/进度管理/团队协作/技术实现"}}
  ],
  "improvements": [
    {{"issue": "问题描述", "suggestion": "改进建议", "category": "成本/进度/风险/质量"}}
  ],
  "assets": [
    {{"name": "资产名称", "type": "技术方案/工具/流程/模板", "description": "详细说明", "reusability": "复用场景"}}
  ],
  "overall_summary": "项目整体总结（200字以内）"
}}
"""

        try:
            messages = [
                {"role": "system", "content": "你是资深项目管理专家，擅长项目复盘和经验总结。只返回JSON。"},
                {"role": "user", "content": prompt}
            ]
            result = self.llm.chat_json(messages=messages, temperature=0.3, max_tokens=4096)
            logger.info(f"项目总结生成完成: {project.project_id}")
            return result
        except Exception as e:
            logger.error(f"生成项目总结失败: {e}")
            raise

    def _prepare_project_info(self, project) -> str:
        """准备项目信息文本"""
        # 任务统计
        total_tasks = len(project.tasks)
        completed_tasks = len([t for t in project.tasks if t.get("status") == "已完成"])

        # 成本分析
        contract_amount = project.contract_amount
        estimated_cost = project.estimated_cost
        actual_cost = project.actual_cost
        cost_overrun = actual_cost - estimated_cost if actual_cost > estimated_cost else 0

        # 风险统计
        total_risks = len(project.risks)
        resolved_risks = len([r for r in project.risks if r.get("status") == "resolved"])
        open_risks = total_risks - resolved_risks

        # 日报统计
        total_reports = len(project.daily_reports)

        # 人员统计
        members = [m.get("name") for m in project.members]

        info = f"""
项目名称: {project.name}
项目目标: {project.project_goal}
项目经理: {project.project_manager}

财务数据:
- 合同金额: ¥{contract_amount:,.2f}
- 预估成本: ¥{estimated_cost:,.2f}
- 实际成本: ¥{actual_cost:,.2f}
- 成本超支: ¥{cost_overrun:,.2f} ({(cost_overrun/estimated_cost*100):.1f}% 超预估)
- 利润率: {project.actual_profit_rate:.1f}%

任务执行:
- 总任务数: {total_tasks}
- 已完成: {completed_tasks}
- 完成率: {(completed_tasks/total_tasks*100):.1f}%

风险管理:
- 总风险数: {total_risks}
- 已解决: {resolved_risks}
- 待处理: {open_risks}

团队协作:
- 项目成员: {', '.join(members)}
- 日报提交: {total_reports} 份

任务详情:
"""
        for task in project.tasks:
            info += f"\n- {task.get('name')}: {task.get('status')}, 实际成本 ¥{task.get('actual_cost', 0):,.2f}"

        if project.risks:
            info += "\n\n风险记录:"
            for risk in project.risks[:5]:  # 只显示前5个风险
                info += f"\n- {risk.get('description')}: {risk.get('status')}"

        return info
