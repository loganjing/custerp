"""
风险分析服务
"""

import uuid
from datetime import datetime
from typing import List, Dict, Any
from ..models.risk import RiskItem
from ..utils.logger import get_logger

logger = get_logger('custerp.risk_analyzer')


class RiskAnalyzer:
    @staticmethod
    def extract_risks_from_report(report_data: Dict[str, Any], report_id: str) -> List[RiskItem]:
        """从日报中提取风险项"""
        risks = []
        for risk_desc in report_data.get("risks", []):
            if risk_desc and risk_desc.strip() and risk_desc.strip() != "暂无":
                risk = RiskItem(
                    risk_id=f"risk_{uuid.uuid4().hex[:8]}",
                    description=risk_desc,
                    source=report_id,
                    created_at=datetime.now().isoformat(),
                )
                risks.append(risk)
        return risks

    @staticmethod
    def create_initial_risks(risk_descriptions: List[str]) -> List[RiskItem]:
        """创建立项时的初始风险"""
        risks = []
        for desc in risk_descriptions:
            if desc and desc.strip():
                risk = RiskItem(
                    risk_id=f"risk_{uuid.uuid4().hex[:8]}",
                    description=desc,
                    source="立项",
                    created_at=datetime.now().isoformat(),
                )
                risks.append(risk)
        return risks
