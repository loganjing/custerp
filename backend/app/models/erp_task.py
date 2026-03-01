"""
ERP任务模型
"""

import uuid
from enum import Enum
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field


class ERPTaskStatus(str, Enum):
    PENDING = "待开始"
    IN_PROGRESS = "进行中"
    COMPLETED = "已完成"


class ERPTaskType(str, Enum):
    MANUAL = "人工任务"
    AUTOMATED = "自动化任务"


@dataclass
class ERPTask:
    task_id: str
    name: str
    task_type: ERPTaskType
    status: ERPTaskStatus = ERPTaskStatus.PENDING
    assignees: List[str] = field(default_factory=list)
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    actual_cost: float = 0.0
    progress: int = 0
    dependencies: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "name": self.name,
            "task_type": self.task_type.value,
            "status": self.status.value,
            "assignees": self.assignees,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "actual_cost": self.actual_cost,
            "progress": self.progress,
            "dependencies": self.dependencies,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ERPTask':
        return cls(
            task_id=data["task_id"],
            name=data["name"],
            task_type=ERPTaskType(data.get("task_type", "人工任务")),
            status=ERPTaskStatus(data.get("status", "待开始")),
            assignees=data.get("assignees", []),
            start_time=data.get("start_time"),
            end_time=data.get("end_time"),
            actual_cost=float(data.get("actual_cost", 0)),
            progress=int(data.get("progress", 0)),
            dependencies=data.get("dependencies", []),
        )
