# -*- coding: utf-8 -*-
# @Date     : 2025/9/26 11:49
# @Author   : q275343119
# @File     : neo4j_cli.py
# @Description:
from typing import List, Dict, Any

from neo4j import GraphDatabase

from app.config.config_loader import config
from app.db.base import DbClient
from app.models.base import Entity, Relation
from app.utils.logger_util import logger


class Neo4jClient(DbClient):
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    def create_node(self, entity: Entity):
        query = f"MERGE (n:{entity.label} {{id: $id}}) SET n += $props"
        with self.driver.session() as session:
            session.run(query, id=entity.id, props=entity.to_cypher_dict())

    def create_relation(self, relation: Relation):
        data = relation.to_cypher_dict()
        query = f"""
        MATCH (a:{data["from_label"]} {{{relation.from_id_field}: $from_id}}), (b:{data["to_label"]} {{{relation.to_id_field}: $to_id}})
        MERGE (a)-[r:{data["rel_type"]}]->(b)
        """
        with self.driver.session() as session:
            session.run(query, from_id=data["from_id"], to_id=data["to_id"])

    def create_constraints(self, entities: List[Entity.__class__]):
        with self.driver.session() as session:
            for e in entities:
                for q in e.create_constraints():
                    session.run(q)

    def create_relation_constraints(self, relations: list[Relation.__class__]):
        with self.driver.session() as session:
            for r in relations:
                session.run(r.create_constraints())

    def update_node(self, entity: Entity, fields: List[str] = None) -> bool:
        """
        基于 Entity 对象更新节点

        Args:
            entity: Entity 对象
            fields: 要更新的字段列表，None 表示全量更新

        Returns:
            bool: 更新成功返回 True，节点不存在返回 False
        """
        try:
            # 获取业务 ID 字段名（如 bsod_id, module_id 等）
            id_field = self._get_business_id_field(entity)
            business_id = getattr(entity, id_field)

            # 构建查询：先检查节点是否存在
            check_query = (
                f"MATCH (n:{entity.label} {{{id_field}: $id}}) RETURN count(n) as count"
            )

            with self.driver.session() as session:
                # 检查节点是否存在
                result = session.run(check_query, id=business_id)
                record = result.single()

                if not record or record["count"] == 0:
                    logger.warning(
                        f"节点不存在，无法更新: label={entity.label}, {id_field}={business_id}"
                    )
                    return False

                # 节点存在，执行更新
                if fields is None:
                    # 全量更新
                    update_props = entity.to_cypher_dict()
                else:
                    # 部分字段更新
                    entity_dict = entity.to_cypher_dict()
                    update_props = {k: v for k, v in entity_dict.items() if k in fields}

                update_query = (
                    f"MATCH (n:{entity.label} {{{id_field}: $id}}) SET n += $props"
                )
                session.run(update_query, id=business_id, props=update_props)

                logger.info(
                    f"成功更新节点: label={entity.label}, {id_field}={business_id}, "
                    f"更新字段={'全部' if fields is None else fields}"
                )
                return True

        except Exception as e:
            logger.error(f"更新节点失败: {e}")
            return False

    def update_node_by_fields(
        self, node_id: str, label: str, updates: Dict[str, Any]
    ) -> bool:
        """
        基于字典更新节点的特定字段

        Args:
            node_id: 节点业务ID
            label: 节点标签
            updates: 要更新的字段字典

        Returns:
            bool: 更新成功返回 True，节点不存在或字段验证失败返回 False
        """
        try:
            # 1. 验证字段是否有效
            if not self._validate_fields(label, updates):
                logger.warning(f"字段验证失败: label={label}, updates={updates}")
                return False

            # 2. 确定业务 ID 字段名
            id_field = self._get_id_field_by_label(label)

            # 3. 检查节点是否存在
            check_query = (
                f"MATCH (n:{label} {{{id_field}: $id}}) RETURN count(n) as count"
            )

            with self.driver.session() as session:
                result = session.run(check_query, id=node_id)
                record = result.single()

                if not record or record["count"] == 0:
                    logger.warning(
                        f"节点不存在，无法更新: label={label}, {id_field}={node_id}"
                    )
                    return False

                # 4. 执行更新
                update_query = f"MATCH (n:{label} {{{id_field}: $id}}) SET n += $props"
                session.run(update_query, id=node_id, props=updates)

                logger.info(
                    f"成功更新节点: label={label}, {id_field}={node_id}, "
                    f"更新字段={list(updates.keys())}"
                )
                return True

        except Exception as e:
            logger.error(f"更新节点失败: {e}")
            return False

    def _get_business_id_field(self, entity: Entity) -> str:
        """
        获取 Entity 的业务 ID 字段名

        Args:
            entity: Entity 对象

        Returns:
            str: 业务 ID 字段名（如 "bsod_id", "module_id"）
        """
        label = entity.label
        return self._get_id_field_by_label(label)

    def _get_id_field_by_label(self, label: str) -> str:
        """
        根据 label 获取业务 ID 字段名

        Args:
            label: 节点标签

        Returns:
            str: 业务 ID 字段名
        """
        # 映射关系：label -> 业务 ID 字段名
        id_field_map = {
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
        return id_field_map.get(label, "id")  # 默认使用 "id"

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

    def fetch_subgraph_by_bsod(
        self, bsod_id: str, deep_num: int = 15
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        返回结构化的 nodes/relationships 列表，格式为 dict 列表，
        避免 driver Node/Relationship 对象直接带到业务层。
        优先使用 APOC（如果可用），否则使用 fallback query。
        """
        # 1) 首先尝试使用 APOC（如果你的环境装了 apoc）
        cypher_apoc = """
        MATCH (root:BSOD {bsod_id: $bsod_id})
        CALL apoc.path.subgraphAll(root, {}) YIELD nodes, relationships
        RETURN
          [n IN nodes | {id: id(n), labels: labels(n), properties: properties(n)}] AS nodes,
          [r IN relationships | {
              id: id(r),
              type: type(r),
              start_node_id: id(startNode(r)),
              end_node_id: id(endNode(r)),
              properties: properties(r)
          }] AS relationships
        """

        # 2) Fallback（没有 apoc 时使用）——把 nodes/relationships 收集后再去重并返回 map
        cypher_fallback = f"""
        MATCH p = (root:BSOD {{bsod_id: $bsod_id}})-[*0..{deep_num}]-(related)
        WITH collect(DISTINCT nodes(p)) AS nlists, collect(DISTINCT relationships(p)) AS rlists
        UNWIND nlists AS nl
        UNWIND nl AS n
        WITH collect(DISTINCT n) AS nodes, rlists
        UNWIND rlists AS rl
        UNWIND rl AS r
        WITH collect(DISTINCT r) AS relationships, nodes
        RETURN
          [x IN nodes | {{id: id(x), labels: labels(x), properties: properties(x)}}] AS nodes,
          [y IN relationships | {{
              id: id(y),
              type: type(y),
              start_node_id: id(startNode(y)),
              end_node_id: id(endNode(y)),
              properties: properties(y)
          }}] AS relationships
        """

        with self.driver.session() as session:
            # 优先尝试 apoc 语句
            try:
                rec = session.run(cypher_apoc, bsod_id=bsod_id).single()
                if rec and rec["nodes"] is not None:
                    return {
                        "nodes": rec["nodes"],
                        "relationships": rec["relationships"],
                    }
            except Exception as e:
                # 如果 apoc 不可用，捕获并 fallback（不要吞掉异常细节，方便 debug）
                logger.warning("apoc failed, fallback to collect-based query:", e)
                pass

            # fallback
            rec = session.run(cypher_fallback, bsod_id=bsod_id).single()
            if not rec:
                return {"nodes": [], "relationships": []}
            return {
                "nodes": rec["nodes"] or [],
                "relationships": rec["relationships"] or [],
            }


if __name__ == "__main__":
    neo4j_client = Neo4jClient(
        uri=config.get("NEO4J_URL"),
        user=config.get("NEO4J_UESR"),
        password=config.get("NEO4J_PASSWORD"),
    )
    nodes = neo4j_client.fetch_subgraph_by_bsod("BSOD_20d93bb6b4f7479396a68a751b82073b")

    def build_graph_structure(subgraph_data):
        """
        subgraph_data = {
          "nodes": [{id, labels, properties}, ...],
          "relationships": [{
             "id", "type", "start_node_id", "end_node_id", "properties"
          }, ...]
        }
        return:
          node_map: 节点ID → 节点详情
          children_map: 父节点ID → 子节点ID列表
          parents_map: 子节点ID → 父节点ID列表
        """
        nodes = subgraph_data["nodes"]
        rels = subgraph_data["relationships"]

        # 1. 方便快速查询节点
        node_map = {n["id"]: n for n in nodes}

        # 2. 父子映射关系
        children_map = {n["id"]: [] for n in nodes}
        parents_map = {n["id"]: [] for n in nodes}

        for r in rels:
            start_id = r["start_node_id"]
            end_id = r["end_node_id"]
            if start_id in children_map:
                children_map[start_id].append(end_id)
            if end_id in parents_map:
                parents_map[end_id].append(start_id)

        return node_map, children_map, parents_map

    node_map, children_map, parents_map = build_graph_structure(nodes)
    # pprint(node_map)
    # pprint(children_map)
    # pprint(parents_map)
    possible_roots = [nid for nid, parents in parents_map.items() if not parents][0]
    # print(possible_roots)
    children_list: list = children_map[possible_roots][:]
    while children_list:
        node = children_list.pop(0)
        print(node_map[node])
        print("***")
        children_list.extend(children_map[node])
