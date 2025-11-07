from abc import ABC, abstractmethod
from typing import Dict, List, Any

from app.models.base import Entity, Relation


class DbClient(ABC):
    """
    数据库客户端基类
    定义了图数据库和关系数据库的统一接口
    """

    @abstractmethod
    def close(self) -> None:
        """关闭数据库连接"""
        pass

    @abstractmethod
    def create_node(self, entity: Entity) -> None:
        """创建节点"""
        pass

    @abstractmethod
    def create_relation(self, relation: Relation) -> None:
        """创建关系"""
        pass

    @abstractmethod
    def update_node(self, entity: Entity, fields: List[str] = None) -> bool:
        """
        基于 Entity 对象更新节点（类型安全）

        Args:
            entity: Entity 对象（用于定位节点和提供新值）
            fields: 要更新的字段列表。None 表示全量更新，传入字段列表表示只更新指定字段

        Returns:
            bool: 更新成功返回 True，节点不存在返回 False
        """
        pass

    @abstractmethod
    def update_node_by_fields(
        self, node_id: str, label: str, updates: Dict[str, Any]
    ) -> bool:
        """
        基于字典更新节点的特定字段（灵活方便）

        Args:
            node_id: 节点业务ID（如 bsod_id 的值 "BSOD_xxx"）
            label: 节点标签（如 "BSOD", "Module" 等）
            updates: 要更新的字段字典，如 {"status": "resolved", "description": "已解决"}

        Returns:
            bool: 更新成功返回 True，节点不存在或字段验证失败返回 False
        """
        pass

    @abstractmethod
    def fetch_subgraph_by_bsod(self, bsod_id: str) -> Dict[str, List[Dict[str, Any]]]:
        """
        根据 bsod_id 获取完整子图

        返回格式:
        {
            "nodes": [{"id": node_id, "labels": [label], "properties": {...}}, ...],
            "relationships": [{"id": rel_id, "type": type, "start_node_id": from, "end_node_id": to, "properties": {...}}, ...]
        }
        """
        pass
