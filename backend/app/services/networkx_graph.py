"""
NetworkX 图谱服务
使用 NetworkX + JSON 文件存储替代 Zep Cloud
"""

import os
import json
import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime

import networkx as nx

from ..config import Config
from ..utils.logger import get_logger

logger = get_logger(__name__)


class NetworkXGraphService:
    """基于 NetworkX 的本地图谱服务"""

    def __init__(self, project_id: str):
        self.project_id = project_id
        self.graph = nx.DiGraph()
        self.graph_path = self._get_graph_path()

    def _get_graph_path(self) -> str:
        """获取图谱文件路径"""
        project_dir = os.path.join(Config.DATA_DIR, 'projects', self.project_id)
        os.makedirs(project_dir, exist_ok=True)
        return os.path.join(project_dir, 'graph.json')

    def load(self) -> bool:
        """从文件加载图谱"""
        if not os.path.exists(self.graph_path):
            return False
        try:
            with open(self.graph_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.graph = nx.node_link_graph(data, directed=True)
            logger.info(f"图谱加载成功: {self.project_id}, 节点数: {self.graph.number_of_nodes()}, 边数: {self.graph.number_of_edges()}")
            return True
        except Exception as e:
            logger.error(f"图谱加载失败: {e}")
            return False

    def save(self):
        """保存图谱到文件"""
        try:
            data = nx.node_link_data(self.graph)
            with open(self.graph_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"图谱保存成功: {self.project_id}, 节点数: {self.graph.number_of_nodes()}, 边数: {self.graph.number_of_edges()}")
        except Exception as e:
            logger.error(f"图谱保存失败: {e}")
            raise

    def add_node(self, node_id: str, node_type: str, name: str, **attrs):
        """添加节点"""
        self.graph.add_node(
            node_id,
            type=node_type,
            name=name,
            created_at=datetime.now().isoformat(),
            **attrs
        )
        logger.debug(f"添加节点: {node_id} ({node_type})")

    def add_edge(self, source: str, target: str, edge_type: str, **attrs):
        """添加边"""
        self.graph.add_edge(
            source,
            target,
            type=edge_type,
            created_at=datetime.now().isoformat(),
            **attrs
        )
        logger.debug(f"添加边: {source} -> {target} ({edge_type})")

    def get_node(self, node_id: str) -> Optional[Dict[str, Any]]:
        """获取节点"""
        if node_id not in self.graph:
            return None
        return dict(self.graph.nodes[node_id])

    def get_nodes_by_type(self, node_type: str) -> List[Dict[str, Any]]:
        """获取指定类型的所有节点"""
        nodes = []
        for node_id, attrs in self.graph.nodes(data=True):
            if attrs.get('type') == node_type:
                nodes.append({'id': node_id, **attrs})
        return nodes

    def get_edges_by_type(self, edge_type: str) -> List[Dict[str, Any]]:
        """获取指定类型的所有边"""
        edges = []
        for source, target, attrs in self.graph.edges(data=True):
            if attrs.get('type') == edge_type:
                edges.append({
                    'source': source,
                    'target': target,
                    **attrs
                })
        return edges

    def get_neighbors(self, node_id: str, direction: str = 'out') -> List[str]:
        """获取邻居节点"""
        if node_id not in self.graph:
            return []
        if direction == 'out':
            return list(self.graph.successors(node_id))
        elif direction == 'in':
            return list(self.graph.predecessors(node_id))
        else:  # both
            return list(self.graph.successors(node_id)) + list(self.graph.predecessors(node_id))

    def search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """搜索节点（简单文本匹配）"""
        results = []
        query_lower = query.lower()

        for node_id, attrs in self.graph.nodes(data=True):
            name = attrs.get('name', '').lower()
            node_type = attrs.get('type', '').lower()

            # 搜索节点名称和类型
            if query_lower in name or query_lower in node_type:
                results.append({'id': node_id, **attrs})
                if len(results) >= limit:
                    break

        return results

    def get_graph_data(self) -> Dict[str, Any]:
        """获取图谱数据（D3.js 格式）"""
        nodes = []
        for node_id, attrs in self.graph.nodes(data=True):
            nodes.append({
                'id': node_id,
                'uuid': node_id,
                'name': attrs.get('name', ''),
                'labels': [attrs.get('type', 'Unknown')],
                'type': attrs.get('type', ''),
                'attributes': {k: v for k, v in attrs.items() if k not in ['name', 'type', 'created_at', 'goal']},
                'created_at': attrs.get('created_at'),
            })

        edges = []
        for source, target, attrs in self.graph.edges(data=True):
            source_name = self.graph.nodes[source].get('name', '')
            target_name = self.graph.nodes[target].get('name', '')
            edges.append({
                'uuid': f"{source}_{target}_{attrs.get('type', '')}",
                'source_node_uuid': source,
                'target_node_uuid': target,
                'source_node_name': source_name,
                'target_node_name': target_name,
                'name': attrs.get('type', ''),
                'fact_type': attrs.get('type', ''),
                'fact': f"{source_name} {attrs.get('type', '')} {target_name}",
                'attributes': {k: v for k, v in attrs.items() if k not in ['type', 'created_at']},
                'created_at': attrs.get('created_at'),
            })

        return {
            'graph_id': self.project_id,
            'nodes': nodes,
            'edges': edges,
            'node_count': len(nodes),
            'edge_count': len(edges),
        }

    def get_stats(self) -> Dict[str, Any]:
        """获取图谱统计信息"""
        node_types = {}
        for _, attrs in self.graph.nodes(data=True):
            node_type = attrs.get('type', 'Unknown')
            node_types[node_type] = node_types.get(node_type, 0) + 1

        edge_types = {}
        for _, _, attrs in self.graph.edges(data=True):
            edge_type = attrs.get('type', 'Unknown')
            edge_types[edge_type] = edge_types.get(edge_type, 0) + 1

        return {
            'node_count': self.graph.number_of_nodes(),
            'edge_count': self.graph.number_of_edges(),
            'node_types': node_types,
            'edge_types': edge_types,
        }

    def clear(self):
        """清空图谱"""
        self.graph.clear()
        logger.info(f"图谱已清空: {self.project_id}")

    def delete(self):
        """删除图谱文件"""
        if os.path.exists(self.graph_path):
            os.remove(self.graph_path)
            logger.info(f"图谱文件已删除: {self.graph_path}")


def build_project_graph(project) -> NetworkXGraphService:
    """
    构建项目初始图谱（完整版，使用所有节点和关系类型）

    Args:
        project: ERPProject 实例

    Returns:
        NetworkXGraphService 实例
    """
    graph = NetworkXGraphService(project.project_id)

    # 1. 添加 Project 节点
    graph.add_node(
        node_id=f"project_{project.project_id}",
        node_type="Project",
        name=project.name,
        project_code=project.project_code,
        status=project.status.value if hasattr(project.status, 'value') else project.status,
        contract_amount=project.contract_amount,
        goal=project.project_goal,
    )

    # 2. 添加 Customer 节点和 BELONGS_TO 关系
    if project.customer_name:
        customer_id = f"customer_{project.customer_name}"
        graph.add_node(
            node_id=customer_id,
            node_type="Customer",
            name=project.customer_name,
            contact=project.customer_contact,
            phone=project.customer_phone,
        )
        graph.add_edge(
            source=f"project_{project.project_id}",
            target=customer_id,
            edge_type="BELONGS_TO",
        )

    # 3. 添加 Person 节点（项目经理）和 MANAGED_BY 关系
    if project.project_manager:
        manager_id = f"person_{project.project_manager}"
        graph.add_node(
            node_id=manager_id,
            node_type="Person",
            name=project.project_manager,
            role="项目经理",
        )
        graph.add_edge(
            source=f"project_{project.project_id}",
            target=manager_id,
            edge_type="MANAGED_BY",
        )

    # 4. 添加 Person 节点（成员）和 HAS_MEMBER 关系
    for member in project.members:
        name = member.get('name', '')
        if not name:
            continue
        person_id = f"person_{name}"
        graph.add_node(
            node_id=person_id,
            node_type="Person",
            name=name,
            role=member.get('role', ''),
            daily_rate=member.get('daily_rate', 0),
        )
        graph.add_edge(
            source=f"project_{project.project_id}",
            target=person_id,
            edge_type="HAS_MEMBER",
        )

    # 5. 添加 Product 节点和 USES_PRODUCT 关系
    for product in project.products:
        product_id = f"product_{product}"
        graph.add_node(
            node_id=product_id,
            node_type="Product",
            name=product,
            description=product,
        )
        graph.add_edge(
            source=f"project_{project.project_id}",
            target=product_id,
            edge_type="USES_PRODUCT",
        )

    # 6. 添加 ProfitModel 节点和 BOUND_MODEL 关系
    if project.profit_model:
        model_id = f"profitmodel_{project.project_id}"
        graph.add_node(
            node_id=model_id,
            node_type="ProfitModel",
            name=project.profit_model,
            formula=project.profit_model,
            model_type="formula",
        )
        graph.add_edge(
            source=f"project_{project.project_id}",
            target=model_id,
            edge_type="BOUND_MODEL",
        )

    # 7. 添加 Task 节点和关系
    for task in project.tasks:
        task_id = task.get('task_id', '')
        if not task_id:
            continue
        task_node_id = f"task_{task_id}"
        graph.add_node(
            node_id=task_node_id,
            node_type="Task",
            name=task.get('name', ''),
            task_type=task.get('task_type', ''),
            status=task.get('status', ''),
            progress=task.get('progress', 0),
        )
        # HAS_TASK 关系
        graph.add_edge(
            source=f"project_{project.project_id}",
            target=task_node_id,
            edge_type="HAS_TASK",
        )

        # ASSIGNED_TO 关系
        for assignee in task.get('assignees', []):
            person_id = f"person_{assignee}"
            graph.add_edge(
                source=task_node_id,
                target=person_id,
                edge_type="ASSIGNED_TO",
            )

        # DEPENDS_ON 关系
        for dep_task_id in task.get('dependencies', []):
            graph.add_edge(
                source=task_node_id,
                target=f"task_{dep_task_id}",
                edge_type="DEPENDS_ON",
            )

    # 注意：风险项不在项目创建时添加到图谱，而是在任务分解时作为任务处理

    graph.save()
    logger.info(f"项目图谱构建完成: {project.project_id}")
    return graph


def update_graph_with_report(project, report) -> None:
    """
    更新图谱（添加日报节点）

    Args:
        project: ERPProject 实例
        report: DailyReport 实例
    """
    try:
        graph = NetworkXGraphService(project.project_id)
        graph.load()

        # 添加 DailyReport 节点
        report_node_id = f"report_{report.report_id}"
        graph.add_node(
            node_id=report_node_id,
            node_type="DailyReport",
            name=f"{report.submitter}的日报-{report.date}",
            date=report.date,
            work_content=';'.join(report.work_content),
            daily_cost=report.daily_cost,
            progress=report.progress,
        )

        # 添加 SUBMITTED_BY 关系（日报 -> 人员）
        person_id = f"person_{report.submitter}"

        # 如果人员节点不存在（新成员），先创建节点和 HAS_MEMBER 关系
        if person_id not in graph.graph:
            # 从项目成员中查找角色和日费率
            member_info = {}
            for m in project.members:
                if m.get("name") == report.submitter:
                    member_info = m
                    break
            graph.add_node(
                node_id=person_id,
                node_type="Person",
                name=report.submitter,
                role=member_info.get("role", "开发"),
                daily_rate=member_info.get("daily_rate", 0),
            )
            graph.add_edge(
                source=f"project_{project.project_id}",
                target=person_id,
                edge_type="HAS_MEMBER",
            )
            logger.info(f"图谱新增成员节点: {report.submitter}")

        graph.add_edge(
            source=report_node_id,
            target=person_id,
            edge_type="SUBMITTED_BY",
        )

        # 添加 REPORT_FOR 关系（日报 -> 任务）
        if report.task_id:
            task_node_id = f"task_{report.task_id}"
            graph.add_edge(
                source=report_node_id,
                target=task_node_id,
                edge_type="REPORT_FOR",
            )

        graph.save()
        logger.info(f"图谱更新成功: 添加日报 {report.report_id}")
    except Exception as e:
        logger.error(f"图谱更新失败: {e}")
