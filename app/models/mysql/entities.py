# -*- coding: utf-8 -*-
# @Date     : 2025/10/19
# @File     : entities.py
# @Description: 专用实体表 ORM 模型

from sqlalchemy import Column, String, Integer, Text, JSON, DateTime, Index
from .base import Base, TimestampMixin


class EntityTypes(Base, TimestampMixin):
    """实体类型表 - 定义所有实体类型的元数据"""

    __tablename__ = "entity_types"

    id = Column(Integer, primary_key=True, autoincrement=True)
    label = Column(String(100), unique=True, nullable=False, comment="本体名称")
    table_name = Column(String(100), nullable=False, comment="查询表名")
    description = Column(String(255), nullable=True, comment="描述")

    __table_args__ = (Index("label", "label", unique=True),)

    def __repr__(self):
        return f"<EntityTypes(label={self.label}, table_name={self.table_name})>"


class EntityBSOD(Base, TimestampMixin):
    """BSOD 诉求实体表"""

    __tablename__ = "entity_bsod"

    bsod_id = Column(String(255), primary_key=True, unique=True, comment="id")
    title = Column(String(255), nullable=False, comment="问题标题")
    description = Column(Text, nullable=False, comment="问题描述")
    bound_modules = Column(JSON, nullable=False, comment="关联的 14 个诊断模块")

    __table_args__ = (Index("bsod_id", "bsod_id", unique=True),)

    def __repr__(self):
        return f"<EntityBSOD(bsod_id={self.bsod_id}, title={self.title})>"


class EntityModule(Base, TimestampMixin):
    """诊断模块实体表"""

    __tablename__ = "entity_module"

    module_id = Column(
        String(255),
        primary_key=True,
        unique=True,
        comment="诊断模块唯一标识（L1/L2/L3 分层）",
    )
    name = Column(String(255), nullable=False, comment="模块名称")
    level = Column(String(50), nullable=False, comment="模块层级")
    context_constraint = Column(
        JSON, nullable=True, comment="模块执行的上下文约束（OS、硬件等）"
    )
    output_clues = Column(JSON, nullable=False, comment="模块输出的线索类型")

    __table_args__ = (Index("module_id", "module_id", unique=True),)

    def __repr__(self):
        return f"<EntityModule(module_id={self.module_id}, name={self.name})>"


class EntityCommand(Base, TimestampMixin):
    """调试命令实体表"""

    __tablename__ = "entity_command"

    cmd_id = Column(
        String(255), primary_key=True, unique=True, comment="调试命令唯一标识"
    )
    name = Column(String(255), nullable=False, comment="命令名称")
    content = Column(Text, nullable=False, comment="命令内容（反引号包裹特殊字符）")
    params = Column(JSON, nullable=True, comment="命令参数")
    module_id = Column(
        String(255), nullable=False, comment="所属模块 ID（明确命令归属）"
    )

    __table_args__ = (Index("cmd_id", "cmd_id", unique=True),)

    def __repr__(self):
        return f"<EntityCommand(cmd_id={self.cmd_id}, name={self.name})>"


class EntityResult(Base, TimestampMixin):
    """命令输出结果实体表"""

    __tablename__ = "entity_result"

    result_id = Column(
        String(255), primary_key=True, unique=True, comment="命令输出结果唯一标识"
    )
    content = Column(Text, nullable=False, comment="命令输出内容")
    gen_time = Column(DateTime, nullable=True, comment="结果生成时间")
    source_cmd = Column(String(255), nullable=False, comment="生成结果的命令 ID")

    __table_args__ = (Index("result_id", "result_id", unique=True),)

    def __repr__(self):
        return f"<EntityResult(result_id={self.result_id})>"


class EntityClue(Base, TimestampMixin):
    """诊断线索实体表"""

    __tablename__ = "entity_clue"

    clue_id = Column(
        String(255), primary_key=True, unique=True, comment="诊断线索唯一标识"
    )
    type = Column(String(100), nullable=False, comment="线索类型")
    value = Column(JSON, nullable=False, comment="线索具体值")
    source_module = Column(String(255), nullable=False, comment="生成线索的模块 ID")

    __table_args__ = (Index("clue_id", "clue_id", unique=True),)

    def __repr__(self):
        return f"<EntityClue(clue_id={self.clue_id}, type={self.type})>"


class EntityContext(Base, TimestampMixin):
    """执行上下文实体表"""

    __tablename__ = "entity_context"

    ctx_id = Column(
        String(255), primary_key=True, unique=True, comment="执行上下文唯一标识"
    )
    type = Column(String(100), nullable=False, comment="上下文类型（如 OS + 硬件）")
    value = Column(JSON, nullable=False, comment="上下文具体值（JSON 格式）")

    __table_args__ = (Index("ctx_id", "ctx_id", unique=True),)

    def __repr__(self):
        return f"<EntityContext(ctx_id={self.ctx_id}, type={self.type})>"


class EntityAnalysis(Base, TimestampMixin):
    """分析逻辑实体表"""

    __tablename__ = "entity_analysis"

    analysis_id = Column(
        String(255), primary_key=True, unique=True, comment="分析逻辑唯一标识"
    )
    logic = Column(Text, nullable=False, comment="分析逻辑描述")
    input_result = Column(String(255), nullable=False, comment="输入的命令结果 ID")
    output_clue = Column(String(255), nullable=False, comment="输出的诊断线索 ID")

    __table_args__ = (Index("analysis_id", "analysis_id", unique=True),)

    def __repr__(self):
        return f"<EntityAnalysis(analysis_id={self.analysis_id})>"


class EntityRootCause(Base, TimestampMixin):
    """根本原因实体表"""

    __tablename__ = "entity_root_cause"

    rc_id = Column(
        String(255), primary_key=True, unique=True, comment="根本原因唯一标识"
    )
    rc_type = Column(String(100), nullable=False, comment="根本原因类型（驱动问题）")
    rc_desc = Column(Text, nullable=False, comment="根本原因详细描述")
    related_ana_ids = Column(JSON, nullable=False, comment="关联的分析逻辑 ID")
    related_clue_ids = Column(JSON, nullable=False, comment="关联的诊断线索 ID")
    severity = Column(String(50), nullable=False, comment="原因严重程度")

    __table_args__ = (Index("rc_id", "rc_id", unique=True),)

    def __repr__(self):
        return f"<EntityRootCause(rc_id={self.rc_id}, rc_type={self.rc_type})>"


class EntityNextStep(Base, TimestampMixin):
    """流转规则实体表"""

    __tablename__ = "entity_next_step"

    step_id = Column(
        String(255), primary_key=True, unique=True, comment="流转规则唯一标识"
    )
    step_type = Column(
        String(50),
        nullable=False,
        comment="流转类型：IN_SCENE：同场景内命令流转 CROSS_SCENE：跨场景模块跳转",
    )
    target_id = Column(
        String(255), nullable=False, comment="流转目标 ID（按step_type关联）"
    )
    conditions = Column(Text, nullable=False, comment="流转触发条件（表达式）")
    priority = Column(Integer, nullable=False, comment="规则优先级（值越小越先匹配）")

    __table_args__ = (Index("step_id", "step_id", unique=True),)

    def __repr__(self):
        return f"<EntityNextStep(step_id={self.step_id}, step_type={self.step_type})>"


class EntitySolution(Base, TimestampMixin):
    """解决方案实体表"""

    __tablename__ = "entity_solution"

    sol_id = Column(
        String(255), primary_key=True, unique=True, comment="解决方案唯一标识"
    )
    content = Column(Text, nullable=False, comment="方案内容")
    based_on_rc_id = Column(
        String(255), nullable=False, comment="方案依据的根本原因 ID"
    )

    __table_args__ = (Index("sol_id", "sol_id", unique=True),)

    def __repr__(self):
        return f"<EntitySolution(sol_id={self.sol_id})>"
