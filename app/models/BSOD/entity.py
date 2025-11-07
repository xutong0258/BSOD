# -*- coding: utf-8 -*-
# @Date     : 2025/9/26 11:59
# @Author   : q275343119
# @File     : entity.py
# @Description:
from datetime import datetime
from typing import List, Any, Optional

from pydantic import Field, field_validator
from neo4j.time import DateTime as Neo4jDateTime

from app.models.base import Entity


class BSOD(Entity):
    label = "BSOD"
    bsod_id: str = Field(..., description="蓝屏诊断诉求唯一标识")
    title: str = Field(..., description="问题标题")
    description: str = Field(..., description="问题描述")
    bound_modules: List[str] = Field(..., description="关联的 14 个诊断模块")
    unique_fields = ["bsod_id"]


class Module(Entity):
    label = "Module"
    module_id: str = Field(..., description="诊断模块唯一标识（L1/L2/L3 分层）")
    name: str = Field(..., description="模块名称")
    level: str = Field(..., description="模块层级")
    context_constraint: Optional[dict] = Field(
        None, description="模块执行的上下文约束（OS、硬件等）"
    )
    output_clues: List[str] = Field(..., description="模块输出的线索类型")
    unique_fields = ["module_id"]


class Command(Entity):
    label = "Command"
    cmd_id: str = Field(..., description="调试命令唯一标识")
    name: str = Field(..., description="命令名称")
    content: str = Field(..., description="命令内容（反引号包裹特殊字符）")
    params: Optional[dict] = Field(None, description="命令参数")
    module_id: str = Field(..., description="所属模块 ID（明确命令归属）")
    unique_fields = ["cmd_id"]


class Result(Entity):
    label = "Result"
    result_id: str = Field(..., description="命令输出结果唯一标识")
    content: str = Field(..., description="命令输出内容")
    gen_time: datetime = Field(..., description="结果生成时间")
    source_cmd: str = Field(..., description="生成结果的命令 ID")
    unique_fields = ["result_id"]

    @field_validator("gen_time", mode="before")
    def convert_neo4j_datetime(cls, v):
        if isinstance(v, Neo4jDateTime):
            return v.to_native()
        return v


class Clue(Entity):
    label = "Clue"
    clue_id: str = Field(..., description="诊断线索唯一标识")
    type: str = Field(..., description="线索类型")
    value: Any = Field(..., description="线索具体值")
    source_module: str = Field(..., description="生成线索的模块 ID")
    unique_fields = ["clue_id"]


class Context(Entity):
    label = "Context"
    ctx_id: str = Field(..., description="执行上下文唯一标识")
    type: str = Field(..., description="上下文类型（如 OS + 硬件）")
    value: str = Field(..., description="上下文具体值（JSON 格式）")
    unique_fields = ["ctx_id"]


class Analysis(Entity):
    label = "Analysis"
    analysis_id: str = Field(..., description="分析逻辑唯一标识")
    logic: str = Field(..., description="分析逻辑描述")
    input_result: str = Field(..., description="输入的命令结果 ID")
    output_clue: str = Field(..., description="输出的诊断线索 ID")
    unique_fields = ["analysis_id"]


class RootCause(Entity):
    label = "RootCause"
    rc_id: str = Field(..., description="根本原因唯一标识")
    rc_type: str = Field(..., description="根本原因类型（驱动问题）")
    rc_desc: Optional[str] = Field("", description="根本原因详细描述")
    related_ana_ids: Optional[List[str]] = Field([], description="关联的分析逻辑 ID")
    related_clue_ids: Optional[List[str]] = Field([], description="关联的诊断线索 ID")
    severity: Optional[str] = Field("", description="原因严重程度")
    unique_fields = ["rc_id"]


class NextStep(Entity):
    label = "NextStep"
    step_id: str = Field(..., description="流转规则唯一标识")
    step_type: str = Field(
        ...,
        description="流转类型：- IN_SCENE：同场景内命令流转 - CROSS_SCENE：跨场景模块跳转",
    )
    target_id: str = Field(..., description="流转目标 ID（按step_type关联）")
    conditions: str = Field(..., description="流转触发条件（表达式）")
    priority: int = Field(..., description="规则优先级（值越小越先匹配）")
    unique_fields = ["step_id"]


class Solution(Entity):
    label = "Solution"
    sol_id: str = Field(..., description="解决方案唯一标识")
    content: str = Field(..., description="方案内容")
    based_on_rc_id: Optional[str] = Field(None, description="方案依据的根本原因 ID")
    unique_fields = ["sol_id"]
