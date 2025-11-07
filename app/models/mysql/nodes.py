# -*- coding: utf-8 -*-
# @Date     : 2025/10/19
# @File     : nodes.py
# @Description: 通用图结构表 ORM 模型 (nodes, relations, relation_properties)

from sqlalchemy import (
    Column,
    String,
    BigInteger,
    Boolean,
    JSON,
    ForeignKey,
    Index,
    text,
)
from sqlalchemy.orm import relationship
from .base import Base, TimestampMixin


class Node(Base, TimestampMixin):
    """节点表 - 存储所有类型的实体"""

    __tablename__ = "nodes"

    id = Column(BigInteger, primary_key=True, autoincrement=True, comment="自增主键")
    node_id = Column(
        String(255), unique=True, nullable=False, index=True, comment="实体id"
    )
    label = Column(String(100), nullable=False, index=True, comment="实体标签")
    properties = Column(JSON, nullable=True, comment="属性")

    # 定义索引
    __table_args__ = (
        Index("ux_nodes_external_id", "node_id", unique=True),
        Index("idx_nodes_label", "label"),
    )

    # 关联关系（作为来源节点）
    outgoing_relations = relationship(
        "Relation",
        foreign_keys="Relation.from_node",
        back_populates="from_node_obj",
        cascade="all, delete-orphan",
    )

    # 关联关系（作为目标节点）
    incoming_relations = relationship(
        "Relation",
        foreign_keys="Relation.to_node",
        back_populates="to_node_obj",
        cascade="all, delete-orphan",
    )

    def __repr__(self):
        return f"<Node(node_id={self.node_id}, label={self.label})>"


class Relation(Base, TimestampMixin):
    """关系表 - 存储节点之间的关系"""

    __tablename__ = "relations"

    id = Column(BigInteger, primary_key=True, autoincrement=True, comment="自增主键")
    type = Column(String(100), nullable=False, index=True, comment="关系类型")
    from_node = Column(
        String(255),
        ForeignKey("nodes.node_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="来源节点ID",
    )
    to_node = Column(
        String(255),
        ForeignKey("nodes.node_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="去向节点ID",
    )
    directed = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("1"),
        comment="是否有向:1-有向(默认) 0-无向",
    )
    properties = Column(JSON, nullable=True, comment="属性")

    # 定义索引
    __table_args__ = (
        Index("idx_rel_from", "from_node"),
        Index("idx_rel_to", "to_node"),
        Index("idx_rel_type", "type"),
    )

    # 关联到节点对象
    from_node_obj = relationship(
        "Node", foreign_keys=[from_node], back_populates="outgoing_relations"
    )
    to_node_obj = relationship(
        "Node", foreign_keys=[to_node], back_populates="incoming_relations"
    )

    # 关联到关系属性
    relation_properties = relationship(
        "RelationProperty", back_populates="relation", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Relation(type={self.type}, from={self.from_node}, to={self.to_node})>"


class RelationProperty(Base):
    """关系属性表 - 存储关系的额外属性（可选，如果 properties JSON 不够用）"""

    __tablename__ = "relation_properties"

    relation_id = Column(
        BigInteger,
        ForeignKey("relations.id", ondelete="CASCADE"),
        primary_key=True,
        comment="关系id",
    )
    prop_key = Column(String(100), primary_key=True, comment="属性Key")
    prop_value = Column(
        String(1000), nullable=True, comment="属性Value"
    )  # 使用 String 而不是 text

    # 定义索引
    __table_args__ = (Index("idx_rel_prop_key_value", "prop_key", "prop_value"),)

    # 关联到关系对象
    relation = relationship("Relation", back_populates="relation_properties")

    def __repr__(self):
        return (
            f"<RelationProperty(relation_id={self.relation_id}, key={self.prop_key})>"
        )
