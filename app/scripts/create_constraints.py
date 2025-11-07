# -*- coding: utf-8 -*-
# @Date     : 2025/9/26 14:54
# @Author   : q275343119
# @File     : create_constraints.py
# @Description:
import importlib
import inspect

from app.config.config_loader import config
from app.db.neo4j_cli import Neo4jClient
from app.models.base import Entity
from app.utils.logger_util import logger


def create_constraints():
    logger.info("导入实体类")
    module = importlib.import_module("app.models.BSOD.entity")

    # 找出模块里所有 Entity 的子类
    entity_classes = []
    for name, obj in inspect.getmembers(module, inspect.isclass):
        if issubclass(obj, Entity) and obj is not Entity:
            entity_classes.append(obj)

    neo4j_client = Neo4jClient(
        uri=config.get("NEO4J_URL"),
        user=config.get("NEO4J_UESR"),
        password=config.get("NEO4J_PASSWORD"),
    )
    logger.info("建立实体约束")
    with neo4j_client.driver.session() as session:
        for cls in entity_classes:
            logger.info(f"建立 {cls.label} 约束")
            for q in cls.create_constraints():
                session.run(q)


if __name__ == "__main__":
    create_constraints()
