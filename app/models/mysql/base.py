# -*- coding: utf-8 -*-
# @Date     : 2025/10/19
# @File     : base.py
# @Description: SQLAlchemy 基础配置和通用 Mixin

from datetime import datetime
from sqlalchemy import create_engine, Column, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker

# 创建基类
Base = declarative_base()


class TimestampMixin:
    """时间戳 Mixin，为模型添加创建和更新时间"""

    created_at = Column(DateTime, default=datetime.now, comment="创建时间")
    updated_at = Column(
        DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间"
    )


def get_engine(url: str, **kwargs):
    """创建数据库引擎"""
    return create_engine(url, **kwargs)


def get_session(engine):
    """创建 Session 工厂"""
    Session = sessionmaker(bind=engine)
    return Session()
