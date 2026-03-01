"""
风险模型
"""

from typing import Dict, Any
from dataclasses import dataclass


@dataclass
class RiskItem:
    risk_id: str
    description: str
    source: str  # "立项" or report_id
    status: str = "open"
    created_at: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "risk_id": self.risk_id,
            "description": self.description,
            "source": self.source,
            "status": self.status,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'RiskItem':
        return cls(
            risk_id=data["risk_id"],
            description=data.get("description", ""),
            source=data.get("source", ""),
            status=data.get("status", "open"),
            created_at=data.get("created_at", ""),
        )
