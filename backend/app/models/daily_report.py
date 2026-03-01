"""
日报模型
"""

from typing import Dict, Any, List
from dataclasses import dataclass, field


@dataclass
class DailyReport:
    report_id: str
    project_id: str
    date: str
    submitter: str
    task_id: str
    task_name: str
    progress: int
    work_content: List[str]
    risks: List[str]
    tomorrow_plan: List[str]
    notes: str = ""
    hours: float = 1.0
    daily_cost: float = 0.0
    token_consumed: int = 0
    created_at: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "report_id": self.report_id,
            "project_id": self.project_id,
            "date": self.date,
            "submitter": self.submitter,
            "task_id": self.task_id,
            "task_name": self.task_name,
            "progress": self.progress,
            "work_content": self.work_content,
            "risks": self.risks,
            "tomorrow_plan": self.tomorrow_plan,
            "notes": self.notes,
            "hours": self.hours,
            "daily_cost": self.daily_cost,
            "token_consumed": self.token_consumed,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DailyReport':
        return cls(
            report_id=data["report_id"],
            project_id=data["project_id"],
            date=data.get("date", ""),
            submitter=data.get("submitter", ""),
            task_id=data.get("task_id", ""),
            task_name=data.get("task_name", ""),
            progress=int(data.get("progress", 0)),
            work_content=data.get("work_content", []),
            risks=data.get("risks", []),
            tomorrow_plan=data.get("tomorrow_plan", []),
            notes=data.get("notes", ""),
            hours=float(data.get("hours", 1.0)),
            daily_cost=float(data.get("daily_cost", 0)),
            token_consumed=int(data.get("token_consumed", 0)),
            created_at=data.get("created_at", ""),
        )
