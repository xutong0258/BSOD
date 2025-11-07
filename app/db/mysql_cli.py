# -*- coding: utf-8 -*-
# @Date     : 2025/10/19
# @File     : mysql_cli.py
# @Description: MySQL 客户端，提供与 Neo4j 客户端类似的接口
from typing import Dict, Type, List, Any
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.dialects.mysql import insert

from app.db.base import DbClient
from app.models.base import Entity, Relation
from app.models.mysql.base import Base
from app.models.mysql.nodes import Node, Relation as RelationORM
from app.models.mysql.entities import (
    EntityBSOD,
    EntityModule,
    EntityCommand,
    EntityResult,
    EntityClue,
    EntityContext,
    EntityAnalysis,
    EntityRootCause,
    EntityNextStep,
    EntitySolution,
)
from app.utils.logger_util import logger


class MySQLClient(DbClient):
    """
    MySQL 客户端类
    提供与 Neo4j 客户端相似的接口，用于管理关系型数据库
    """

    # Label 到专用实体表的映射
    ENTITY_TABLE_MAP: Dict[str, Type[Base]] = {
        "BSOD": EntityBSOD,
        "Module": EntityModule,
        "Command": EntityCommand,
        "Result": EntityResult,
        "Clue": EntityClue,
        "Context": EntityContext,
        "Analysis": EntityAnalysis,
        "RootCause": EntityRootCause,
        "NextStep": EntityNextStep,
        "Solution": EntitySolution,
    }

    # Label 到业务 ID 字段的映射
    ENTITY_ID_FIELD_MAP: Dict[str, str] = {
        "BSOD": "bsod_id",
        "Module": "module_id",
        "Command": "cmd_id",
        "Result": "result_id",
        "Clue": "clue_id",
        "Context": "ctx_id",
        "Analysis": "analysis_id",
        "RootCause": "rc_id",
        "NextStep": "step_id",
        "Solution": "sol_id",
    }

    def __init__(self, url: str, echo: bool = False):
        """
        初始化 MySQL 客户端

        Args:
            url: 数据库连接字符串，格式如：mysql+pymysql://user:password@host:port/database
            echo: 是否打印 SQL 语句
        """
        self.engine = create_engine(url, echo=echo, pool_pre_ping=True)
        self.SessionLocal = sessionmaker(
            autocommit=False, autoflush=False, bind=self.engine
        )

    def close(self):
        """关闭数据库连接"""
        self.engine.dispose()

    def _get_session(self) -> Session:
        """获取数据库会话"""
        return self.SessionLocal()

    def create_node(self, entity: Entity):
        """
        创建节点（双写：nodes 表 + 专用 entity_* 表）

        Args:
            entity: Entity 对象，来自 app.models.base 或其子类
        """
        session = self._get_session()
        try:
            label = entity.label
            # 使用 mode='json' 确保所有数据都是 JSON 可序列化的（包括 datetime）
            entity_dict = entity.model_dump(mode="json")

            # 1. 写入 nodes 通用表
            node_id = self._get_entity_business_id(entity)
            node_data = {
                "node_id": node_id,
                "label": label,
                "properties": entity_dict,
            }

            # 使用 INSERT ... ON DUPLICATE KEY UPDATE 实现 UPSERT
            stmt = insert(Node).values(**node_data)
            stmt = stmt.on_duplicate_key_update(
                label=stmt.inserted.label,
                properties=stmt.inserted.properties,
                updated_at=stmt.inserted.updated_at,
            )
            session.execute(stmt)

            # 2. 写入专用 entity_* 表
            if label in self.ENTITY_TABLE_MAP:
                entity_table = self.ENTITY_TABLE_MAP[label]
                entity_data = self._convert_entity_to_table_data(entity, label)

                stmt_entity = insert(entity_table).values(**entity_data)
                # 动态生成更新字段（排除主键）
                update_dict = {
                    k: v
                    for k, v in entity_data.items()
                    if k != self.ENTITY_ID_FIELD_MAP.get(label)
                }
                if update_dict:
                    stmt_entity = stmt_entity.on_duplicate_key_update(**update_dict)
                session.execute(stmt_entity)
            else:
                logger.warning(
                    f"未找到 label={label} 对应的专用实体表，仅写入 nodes 表"
                )

            session.commit()
            logger.info(f"成功创建节点: label={label}, node_id={node_id}")

        except Exception as e:
            session.rollback()
            logger.error(f"创建节点失败: {e}")
            raise
        finally:
            session.close()

    def create_relation(self, relation: Relation):
        """
        创建关系（写入 relations 表）

        Args:
            relation: Relation 对象，来自 app.models.base 或其子类
        """
        session = self._get_session()
        try:
            rel_dict = relation.to_cypher_dict()

            relation_data = {
                "type": rel_dict["rel_type"],
                "from_node": rel_dict["from_id"],
                "to_node": rel_dict["to_id"],
                "directed": True,  # 默认为有向关系
                "properties": {},  # 如果 Relation 有其他属性，可以添加到这里
            }

            # 使用 INSERT ... ON DUPLICATE KEY UPDATE 避免重复
            # 注意：这里没有唯一约束，可能会产生重复关系，根据业务需求调整
            stmt = insert(RelationORM).values(**relation_data)
            session.execute(stmt)

            session.commit()
            logger.info(
                f"成功创建关系: {rel_dict['rel_type']} "
                f"from {rel_dict['from_id']} to {rel_dict['to_id']}"
            )

        except Exception as e:
            session.rollback()
            logger.error(f"创建关系失败: {e}")
            raise
        finally:
            session.close()

    def update_node(self, entity: Entity, fields: List[str] = None) -> bool:
        """
        基于 Entity 对象更新节点（双表更新：nodes + entity_* 表）

        Args:
            entity: Entity 对象
            fields: 要更新的字段列表，None 表示全量更新

        Returns:
            bool: 更新成功返回 True，节点不存在返回 False
        """
        session = self._get_session()
        try:
            label = entity.label
            node_id = self._get_entity_business_id(entity)

            # 1. 检查节点是否存在
            existing_node = (
                session.query(Node)
                .filter(Node.node_id == node_id, Node.label == label)
                .first()
            )

            if not existing_node:
                logger.warning(
                    f"节点不存在，无法更新: label={label}, node_id={node_id}"
                )
                return False

            # 2. 准备更新数据
            if fields is None:
                # 全量更新
                entity_dict = entity.model_dump(mode="json")
            else:
                # 部分字段更新
                entity_dict = entity.model_dump(mode="json")
                entity_dict = {k: v for k, v in entity_dict.items() if k in fields}

            # 3. 更新 nodes 通用表
            existing_node.properties = entity_dict

            # 4. 更新专用 entity_* 表
            if label in self.ENTITY_TABLE_MAP:
                entity_table = self.ENTITY_TABLE_MAP[label]
                id_field = self.ENTITY_ID_FIELD_MAP.get(label)

                # 查询专用表中的记录
                existing_entity = (
                    session.query(entity_table)
                    .filter(getattr(entity_table, id_field) == node_id)
                    .first()
                )

                if existing_entity:
                    # 更新专用表
                    entity_data = self._convert_entity_to_table_data(entity, label)

                    # 根据 fields 参数过滤要更新的字段
                    if fields is not None:
                        entity_data = {
                            k: v for k, v in entity_data.items() if k in fields
                        }

                    # 更新字段
                    for key, value in entity_data.items():
                        if hasattr(existing_entity, key):
                            setattr(existing_entity, key, value)
                else:
                    logger.warning(
                        f"专用表中未找到记录: label={label}, {id_field}={node_id}"
                    )

            session.commit()
            logger.info(
                f"成功更新节点: label={label}, node_id={node_id}, "
                f"更新字段={'全部' if fields is None else fields}"
            )
            return True

        except Exception as e:
            session.rollback()
            logger.error(f"更新节点失败: {e}")
            return False
        finally:
            session.close()

    def update_node_by_fields(
        self, node_id: str, label: str, updates: Dict[str, Any]
    ) -> bool:
        """
        基于字典更新节点的特定字段（双表更新）

        Args:
            node_id: 节点业务ID
            label: 节点标签
            updates: 要更新的字段字典

        Returns:
            bool: 更新成功返回 True，节点不存在或字段验证失败返回 False
        """
        session = self._get_session()
        try:
            # 1. 验证字段是否有效
            if not self._validate_fields(label, updates):
                logger.warning(f"字段验证失败: label={label}, updates={updates}")
                return False

            # 2. 检查节点是否存在
            existing_node = (
                session.query(Node)
                .filter(Node.node_id == node_id, Node.label == label)
                .first()
            )

            if not existing_node:
                logger.warning(
                    f"节点不存在，无法更新: label={label}, node_id={node_id}"
                )
                return False

            # 3. 更新 nodes 通用表的 properties（JSON 字段）
            current_props = existing_node.properties or {}
            current_props.update(updates)
            existing_node.properties = current_props

            # 4. 更新专用 entity_* 表
            if label in self.ENTITY_TABLE_MAP:
                entity_table = self.ENTITY_TABLE_MAP[label]
                id_field = self.ENTITY_ID_FIELD_MAP.get(label)

                # 查询专用表中的记录
                existing_entity = (
                    session.query(entity_table)
                    .filter(getattr(entity_table, id_field) == node_id)
                    .first()
                )

                if existing_entity:
                    # 更新专用表字段
                    for key, value in updates.items():
                        if hasattr(existing_entity, key):
                            setattr(existing_entity, key, value)
                        else:
                            logger.warning(
                                f"专用表不存在字段 {key}: label={label}, table={entity_table.__tablename__}"
                            )
                else:
                    logger.warning(
                        f"专用表中未找到记录: label={label}, {id_field}={node_id}"
                    )

            session.commit()
            logger.info(
                f"成功更新节点: label={label}, node_id={node_id}, "
                f"更新字段={list(updates.keys())}"
            )
            return True

        except Exception as e:
            session.rollback()
            logger.error(f"更新节点失败: {e}")
            return False
        finally:
            session.close()

    def _validate_fields(self, label: str, updates: Dict[str, Any]) -> bool:
        """
        验证更新字段是否在对应的 Entity 模型中定义

        Args:
            label: 节点标签
            updates: 要更新的字段字典

        Returns:
            bool: 所有字段都有效返回 True，否则返回 False
        """
        # 导入所有 Entity 类型（延迟导入避免循环依赖）
        try:
            from app.models.entities import (
                EntityBSOD,
                EntityModule,
                EntityCommand,
                EntityResult,
                EntityClue,
                EntityContext,
                EntityAnalysis,
                EntityRootCause,
                EntityNextStep,
                EntitySolution,
            )

            entity_class_map = {
                "BSOD": EntityBSOD,
                "Module": EntityModule,
                "Command": EntityCommand,
                "Result": EntityResult,
                "Clue": EntityClue,
                "Context": EntityContext,
                "Analysis": EntityAnalysis,
                "RootCause": EntityRootCause,
                "NextStep": EntityNextStep,
                "Solution": EntitySolution,
            }

            entity_class = entity_class_map.get(label)
            if not entity_class:
                logger.warning(f"未知的 label: {label}")
                return False

            # 获取 Entity 类的所有字段
            valid_fields = set(entity_class.model_fields.keys())

            # 检查所有更新字段是否都在模型中定义
            invalid_fields = set(updates.keys()) - valid_fields
            if invalid_fields:
                logger.warning(
                    f"包含无效字段: label={label}, invalid_fields={invalid_fields}, "
                    f"valid_fields={valid_fields}"
                )
                return False

            return True

        except ImportError as e:
            logger.error(f"导入 Entity 类失败: {e}")
            return False

    def fetch_subgraph_by_bsod(self, bsod_id: str) -> Dict[str, List[Dict[str, Any]]]:
        """
        根据 bsod_id 获取完整子图（所有相关节点和关系）

        使用 BFS 遍历从 BSOD 节点开始的所有连接节点
        返回格式与 Neo4j 版本保持一致

        Args:
            bsod_id: BSOD 业务 ID

        Returns:
            {
                "nodes": [{"id": node_id, "labels": [label], "properties": {...}}, ...],
                "relationships": [{"id": rel_id, "type": type, "start_node_id": from, "end_node_id": to, "properties": {...}}, ...]
            }
        """
        from collections import deque
        from sqlalchemy import or_

        session = self._get_session()
        try:
            # 1. 查找 BSOD 根节点
            # 使用 JSON 字段查询：properties->>'$.bsod_id' = bsod_id
            root_node = (
                session.query(Node)
                .filter(Node.label == "BSOD", Node.properties["bsod_id"] == bsod_id)
                .first()
            )

            if not root_node:
                logger.warning(f"未找到 bsod_id={bsod_id} 的根节点")
                return {"nodes": [], "relationships": []}

            # 2. BFS 遍历收集所有相关节点和关系
            visited_node_ids = set()  # 已访问的 node_id
            visited_relation_ids = set()  # 已访问的关系 id（避免重复）
            nodes_dict = {}  # node_id -> Node ORM 对象
            relationships_list = []  # Relation ORM 对象列表

            queue = deque([root_node.node_id])
            visited_node_ids.add(root_node.node_id)
            nodes_dict[root_node.node_id] = root_node

            # BFS 遍历
            while queue:
                current_node_id = queue.popleft()

                # 查询与当前节点相关的所有关系（作为起点或终点）
                relations = (
                    session.query(RelationORM)
                    .filter(
                        or_(
                            RelationORM.from_node == current_node_id,
                            RelationORM.to_node == current_node_id,
                        )
                    )
                    .all()
                )

                for rel in relations:
                    # 避免重复处理同一关系
                    if rel.id in visited_relation_ids:
                        continue
                    visited_relation_ids.add(rel.id)
                    relationships_list.append(rel)

                    # 找到关系的另一端节点
                    other_node_id = None
                    if rel.from_node == current_node_id:
                        other_node_id = rel.to_node
                    else:
                        other_node_id = rel.from_node

                    # 如果该节点未访问过，加入队列和已访问集合
                    if other_node_id not in visited_node_ids:
                        visited_node_ids.add(other_node_id)

                        # 查询该节点的详细信息
                        other_node = (
                            session.query(Node)
                            .filter(Node.node_id == other_node_id)
                            .first()
                        )

                        if other_node:
                            nodes_dict[other_node_id] = other_node
                            queue.append(other_node_id)

            # 3. 格式转换：将 ORM 对象转换为与 Neo4j 一致的字典格式
            nodes_result = []
            for node in nodes_dict.values():
                nodes_result.append(
                    {
                        "id": node.node_id,  # 使用 node_id 作为唯一标识
                        "labels": [node.label],  # Neo4j 是列表，MySQL 单标签转列表
                        "properties": node.properties or {},  # JSON 字段，可能为 None
                    }
                )

            relationships_result = []
            for rel in relationships_list:
                relationships_result.append(
                    {
                        "id": rel.id,  # 使用关系表的自增主键
                        "type": rel.type,
                        "start_node_id": rel.from_node,  # 对应 Neo4j 的 start_node_id
                        "end_node_id": rel.to_node,  # 对应 Neo4j 的 end_node_id
                        "properties": rel.properties or {},
                    }
                )

            logger.info(
                f"成功获取子图: bsod_id={bsod_id}, "
                f"节点数={len(nodes_result)}, 关系数={len(relationships_result)}"
            )

            return {"nodes": nodes_result, "relationships": relationships_result}

        except Exception as e:
            logger.error(f"获取子图失败: bsod_id={bsod_id}, 错误={e}")
            raise
        finally:
            session.close()

    def _get_entity_business_id(self, entity: Entity) -> str:
        """
        获取实体的业务 ID（根据 label 确定使用哪个字段）

        Args:
            entity: Entity 对象

        Returns:
            业务 ID 字符串
        """
        label = entity.label
        id_field = self.ENTITY_ID_FIELD_MAP.get(label)

        if id_field and hasattr(entity, id_field):
            return getattr(entity, id_field)

        # 如果没有专用业务 ID 字段，使用通用 id
        return entity.id

    def _convert_entity_to_table_data(self, entity: Entity, label: str) -> dict:
        """
        将 Entity 对象转换为专用表的数据格式

        Args:
            entity: Entity 对象
            label: 实体标签

        Returns:
            可直接插入数据库的字典
        """
        # 注意：这里不使用 mode='json'，因为专用表字段已经定义了类型
        # datetime 会被 SQLAlchemy 自动处理，JSON 字段才需要序列化
        entity_dict = entity.model_dump()

        # 移除不需要的字段（如通用的 id 字段）
        if "id" in entity_dict and label in self.ENTITY_ID_FIELD_MAP:
            # 只保留业务 ID，移除通用 id
            entity_dict.pop("id", None)

        return entity_dict

    def create_tables(self):
        """创建所有表（仅用于开发测试，生产环境使用 Alembic）"""
        Base.metadata.create_all(self.engine)
        logger.info("所有表创建成功")

    def drop_tables(self):
        """删除所有表（危险操作，仅用于开发测试）"""
        Base.metadata.drop_all(self.engine)
        logger.warning("所有表已删除")


if __name__ == "__main__":
    # 示例用法
    from app.config.config_loader import config

    # 初始化客户端
    mysql_url = f"mysql+pymysql://{config.get('MYSQL_USER')}:{config.get('MYSQL_PASSWORD')}@{config.get('MYSQL_HOST')}:{config.get('MYSQL_PORT')}/{config.get('MYSQL_DATABASE')}"
    client = MySQLClient(url=mysql_url, echo=True)
