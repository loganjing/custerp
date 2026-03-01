"""
利润率计算引擎
"""

from datetime import datetime
from ..models.profit_model import ProfitCalculation
from ..utils.logger import get_logger

logger = get_logger('custerp.profit_calculator')


class ProfitCalculator:
    @staticmethod
    def calculate(project, trigger: str = "") -> ProfitCalculation:
        """计算利润率，返回透明的计算过程

        规则：
        - 如果实际成本 <= 预估成本：使用预估成本计算利润率（利润率保持稳定）
        - 如果实际成本 > 预估成本：使用实际成本计算利润率（反映超支情况，需要记录原因）

        这样确保：
        1. 项目进展顺利时（实际成本未超预估），利润率保持基于预估成本的稳定值
        2. 项目成本超支时（实际成本超预估），利润率会实时反映真实情况，触发警示
        """
        contract = project.contract_amount
        estimated = project.estimated_cost
        actual = project.actual_cost

        # 决定使用哪个成本
        if actual > 0 and actual > estimated:
            # 实际成本超过预估，使用实际成本（利润率会降低，需要记录超支原因）
            cost = actual
            cost_type = "实际成本（已超预估）"
        else:
            # 实际成本未超预估或为0，使用预估成本（利润率保持稳定）
            cost = estimated
            cost_type = "预估成本"

        if contract > 0:
            rate = (contract - cost) / contract * 100
        else:
            rate = 0.0

        steps = [
            f"合同金额 = {contract}",
            f"预估成本 = {estimated}",
            f"实际成本 = {actual}",
            f"使用成本 = {cost} ({cost_type})",
            f"利润 = {contract} - {cost} = {contract - cost}",
            f"利润率 = ({contract} - {cost}) / {contract} × 100% = {rate:.2f}%",
        ]

        return ProfitCalculation(
            timestamp=datetime.now().isoformat(),
            formula=project.profit_model or "利润率 = (合同金额 - 成本) / 合同金额 × 100%",
            inputs={
                "contract_amount": contract,
                "estimated_cost": estimated,
                "actual_cost": actual,
                "cost_used": cost,
                "cost_type": cost_type
            },
            steps=steps,
            result=round(rate, 2),
            trigger=trigger,
        )
