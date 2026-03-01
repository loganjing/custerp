"""
利润率计算模型
"""

from typing import Dict, Any, List
from dataclasses import dataclass


@dataclass
class ProfitCalculation:
    timestamp: str
    formula: str
    inputs: Dict[str, Any]
    steps: List[str]
    result: float
    trigger: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "formula": self.formula,
            "inputs": self.inputs,
            "steps": self.steps,
            "result": self.result,
            "trigger": self.trigger,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ProfitCalculation':
        return cls(
            timestamp=data.get("timestamp", ""),
            formula=data.get("formula", ""),
            inputs=data.get("inputs", {}),
            steps=data.get("steps", []),
            result=float(data.get("result", 0)),
            trigger=data.get("trigger", ""),
        )
