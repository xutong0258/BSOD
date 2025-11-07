# -*- coding: utf-8 -*-
# @Date     : 2025/9/26 11:51
# @Author   : q275343119
# @File     : base.py
# @Description:
import uuid

from pydantic import BaseModel, Field
from typing import ClassVar, List, Any, Dict


def get_uuid():
    return str(uuid.uuid4())


# 节点（实体）基类
class Entity(BaseModel):
    id: str = Field(
        default_factory=get_uuid, description="Unique identifier for the entity"
    )

    # 子类必须定义
    label: ClassVar[str]
    unique_fields: ClassVar[List[str]] = ["id"]  # 默认 id 唯一

    def to_cypher_dict(self) -> dict:
        return self.dict()

    @classmethod
    def create_constraints(cls) -> List[str]:
        """生成该实体的约束语句"""
        queries = []
        for field in cls.unique_fields:
            q = f"""
            CREATE CONSTRAINT {cls.label.lower()}_{field}_unique IF NOT EXISTS
            FOR (n:{cls.label})
            REQUIRE n.{field} IS UNIQUE
            """
            queries.append(q.strip())
        return queries


# 关系基类
class Relation(BaseModel):
    """
    Relation 基类
    - 支持自定义节点唯一标识字段
    - 自动生成 MERGE Cypher 语句批量入库
    """

    from_id: Any
    to_id: Any

    # 节点类型和关系类型
    from_label: ClassVar[str]
    to_label: ClassVar[str]
    rel_type: ClassVar[str]

    # 节点唯一标识字段名
    from_id_field: ClassVar[str] = "id"
    to_id_field: ClassVar[str] = "id"

    def to_cypher_dict(self) -> dict:
        """返回节点标识对应的字典，用于 UNWIND 参数"""
        return {
            "from_id": self.from_id,
            "to_id": self.to_id,
            "from_label": self.from_label,
            "to_label": self.to_label,
            "rel_type": self.rel_type,
        }

    @classmethod
    def merge_cypher(cls) -> str:
        """
        生成批量 MERGE 关系的 Cypher 模板
        使用 UNWIND $relationships 传入字典列表
        """
        query = f"""
        UNWIND $relationships as rel
        MATCH (a:{cls.from_label} {{{cls.from_id_field}: rel.from_id}})
        MATCH (b:{cls.to_label} {{{cls.to_id_field}: rel.to_id}})
        MERGE (a)-[r:{cls.rel_type}]->(b)
        """
        return query.strip()

    @classmethod
    def batch_data(cls, relations: List["Relation"]) -> List[Dict[str, Any]]:
        """
        将 Relation 对象列表转换为 Cypher UNWIND 需要的字典列表
        """
        return [r.to_cypher_dict() for r in relations]
