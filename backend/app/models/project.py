"""
ERP项目模型与持久化管理
"""

import os
import json
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
from enum import Enum
from dataclasses import dataclass, field
from ..config import Config


class ERPProjectStatus(str, Enum):
    CREATED = "created"
    GRAPH_BUILDING = "graph_building"
    ACTIVE = "active"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class PersonInfo:
    name: str
    role: str
    daily_rate: float

    def to_dict(self) -> Dict[str, Any]:
        return {"name": self.name, "role": self.role, "daily_rate": self.daily_rate}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PersonInfo':
        return cls(
            name=data.get("name", ""),
            role=data.get("role", ""),
            daily_rate=float(data.get("daily_rate", 0))
        )


@dataclass
class ERPProject:
    project_id: str
    name: str
    project_code: str
    status: ERPProjectStatus
    created_at: str
    updated_at: str

    customer_name: str = ""
    customer_contact: str = ""
    customer_phone: str = ""

    project_manager: str = ""
    contract_amount: float = 0.0
    estimated_cost: float = 0.0
    planned_start: str = ""
    planned_end: str = ""
    actual_start: str = ""
    project_goal: str = ""
    existing_conditions: str = ""
    products: List[str] = field(default_factory=list)

    members: List[Dict[str, Any]] = field(default_factory=list)

    profit_model: str = ""
    estimated_profit_rate: float = 0.0
    actual_profit_rate: float = 0.0
    profit_calculations: List[Dict[str, Any]] = field(default_factory=list)

    tasks: List[Dict[str, Any]] = field(default_factory=list)
    daily_reports: List[Dict[str, Any]] = field(default_factory=list)
    risks: List[Dict[str, Any]] = field(default_factory=list)

    actual_cost: float = 0.0
    manual_cost: float = 0.0
    auto_cost: float = 0.0

    summary: Optional[Dict[str, Any]] = None

    graph_id: Optional[str] = None
    error: Optional[str] = None
    raw_text: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "name": self.name,
            "project_code": self.project_code,
            "status": self.status.value if isinstance(self.status, ERPProjectStatus) else self.status,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "customer_name": self.customer_name,
            "customer_contact": self.customer_contact,
            "customer_phone": self.customer_phone,
            "project_manager": self.project_manager,
            "contract_amount": self.contract_amount,
            "estimated_cost": self.estimated_cost,
            "planned_start": self.planned_start,
            "planned_end": self.planned_end,
            "actual_start": self.actual_start,
            "project_goal": self.project_goal,
            "existing_conditions": self.existing_conditions,
            "products": self.products,
            "members": self.members,
            "profit_model": self.profit_model,
            "estimated_profit_rate": self.estimated_profit_rate,
            "actual_profit_rate": self.actual_profit_rate,
            "profit_calculations": self.profit_calculations,
            "tasks": self.tasks,
            "daily_reports": self.daily_reports,
            "risks": self.risks,
            "actual_cost": self.actual_cost,
            "manual_cost": self.manual_cost,
            "auto_cost": self.auto_cost,
            "summary": self.summary,
            "graph_id": self.graph_id,
            "error": self.error,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ERPProject':
        status = data.get('status', 'created')
        if isinstance(status, str):
            status = ERPProjectStatus(status)
        return cls(
            project_id=data['project_id'],
            name=data.get('name', ''),
            project_code=data.get('project_code', ''),
            status=status,
            created_at=data.get('created_at', ''),
            updated_at=data.get('updated_at', ''),
            customer_name=data.get('customer_name', ''),
            customer_contact=data.get('customer_contact', ''),
            customer_phone=data.get('customer_phone', ''),
            project_manager=data.get('project_manager', ''),
            contract_amount=float(data.get('contract_amount', 0)),
            estimated_cost=float(data.get('estimated_cost', 0)),
            planned_start=data.get('planned_start', ''),
            planned_end=data.get('planned_end', ''),
            actual_start=data.get('actual_start', ''),
            project_goal=data.get('project_goal', ''),
            existing_conditions=data.get('existing_conditions', ''),
            products=data.get('products', []),
            members=data.get('members', []),
            profit_model=data.get('profit_model', ''),
            estimated_profit_rate=float(data.get('estimated_profit_rate', 0)),
            actual_profit_rate=float(data.get('actual_profit_rate', 0)),
            profit_calculations=data.get('profit_calculations', []),
            tasks=data.get('tasks', []),
            daily_reports=data.get('daily_reports', []),
            risks=data.get('risks', []),
            actual_cost=float(data.get('actual_cost', 0)),
            manual_cost=float(data.get('manual_cost', 0)),
            auto_cost=float(data.get('auto_cost', 0)),
            summary=data.get('summary'),
            graph_id=data.get('graph_id'),
            error=data.get('error'),
            raw_text=data.get('raw_text', ''),
        )


class ERPProjectManager:
    PROJECTS_DIR = os.path.join(Config.DATA_DIR, 'projects')

    @classmethod
    def _ensure_dir(cls):
        os.makedirs(cls.PROJECTS_DIR, exist_ok=True)

    @classmethod
    def _project_dir(cls, project_id: str) -> str:
        return os.path.join(cls.PROJECTS_DIR, project_id)

    @classmethod
    def _meta_path(cls, project_id: str) -> str:
        return os.path.join(cls._project_dir(project_id), 'project.json')

    @classmethod
    def save(cls, project: ERPProject) -> None:
        project.updated_at = datetime.now().isoformat()
        project_dir = cls._project_dir(project.project_id)
        os.makedirs(project_dir, exist_ok=True)
        with open(cls._meta_path(project.project_id), 'w', encoding='utf-8') as f:
            json.dump(project.to_dict(), f, ensure_ascii=False, indent=2)

    @classmethod
    def get(cls, project_id: str) -> Optional[ERPProject]:
        path = cls._meta_path(project_id)
        if not os.path.exists(path):
            return None
        with open(path, 'r', encoding='utf-8') as f:
            return ERPProject.from_dict(json.load(f))

    @classmethod
    def list_all(cls, limit: int = 50) -> List[ERPProject]:
        cls._ensure_dir()
        projects = []
        for pid in os.listdir(cls.PROJECTS_DIR):
            p = cls.get(pid)
            if p:
                projects.append(p)
        projects.sort(key=lambda p: p.created_at, reverse=True)
        return projects[:limit]

    @classmethod
    def delete(cls, project_id: str) -> bool:
        import shutil
        d = cls._project_dir(project_id)
        if not os.path.exists(d):
            return False
        shutil.rmtree(d)
        return True

    @classmethod
    def create(cls, name: str, project_code: str = "") -> ERPProject:
        cls._ensure_dir()
        project_id = f"erp_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()
        if not project_code:
            project_code = f"PRJ-{uuid.uuid4().hex[:6].upper()}"
        project = ERPProject(
            project_id=project_id,
            name=name,
            project_code=project_code,
            status=ERPProjectStatus.CREATED,
            created_at=now,
            updated_at=now,
        )
        os.makedirs(cls._project_dir(project_id), exist_ok=True)
        cls.save(project)
        return project
