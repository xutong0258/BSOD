# -*- coding: utf-8 -*-
# @Date     : 2025/9/26 11:59
# @Author   : q275343119
# @File     : relation.py
# @Description:
from app.models.base import Relation


class HAS_MODULE(Relation):
    """
    BSOD 诉求关联所有诊断模块
    """

    from_label = "BSOD"
    to_label = "Module"
    rel_type = "HAS_MODULE"
    from_id_field = "bsod_id"
    to_id_field = "module_id"


class CONTAINS_CMD(Relation):
    """
    模块包含多命令，定义执行顺序
    """

    from_label = "Module"
    to_label = "Command"
    rel_type = "CONTAINS_CMD"
    from_id_field = "module_id"
    to_id_field = "cmd_id"


class PRODUCES_RESULT(Relation):
    """
    命令执行产生输出结果
    """

    from_label = "Command"
    to_label = "Result"
    rel_type = "PRODUCES_RESULT"
    from_id_field = "cmd_id"
    to_id_field = "result_id"


class FEEDS_ANALYSIS(Relation):
    """
    结果作为分析逻辑的输入
    """

    from_label = "Result"
    to_label = "Analysis"
    rel_type = "FEEDS_ANALYSIS"
    from_id_field = "result_id"
    to_id_field = "analysis_id"


class IDENTIFIES_CAUSE(Relation):
    """
    多分析联合定位根本原因
    """

    from_label = "Analysis"
    to_label = "RootCause"
    rel_type = "IDENTIFIES_CAUSE"
    from_id_field = "analysis_id"
    to_id_field = "rc_id"


class AFFECTS_MODULE(Relation):
    """
    上下文约束模块是否执行
    """

    from_label = "Context"
    to_label = "Module"
    rel_type = "AFFECTS_MODULE"
    from_id_field = "ctx_id"
    to_id_field = "module_id"


class TRIGGERS_STEP(Relation):
    """
    分析结果触发流转规则
    """

    from_label = "Analysis"
    to_label = "NextStep"
    rel_type = "TRIGGERS_STEP"
    from_id_field = "analysis_id"
    to_id_field = "step_id"


class IN_SCENE_FLOW(Relation):
    """
    同场景内流转到下一个命令
    """

    from_label = "NextStep"
    to_label = "Command"
    rel_type = "IN_SCENE_FLOW"
    from_id_field = "step_id"
    to_id_field = "cmd_id"


class CROSS_SCENE_FLOW(Relation):
    """
    跨场景流转到目标模块
    """

    from_label = "NextStep"
    to_label = "Module"
    rel_type = "CROSS_SCENE_FLOW"
    from_id_field = "step_id"
    to_id_field = "module_id"


class LEADS_TO_SOLUTION(Relation):
    """
    根本原因推导解决方案
    """

    from_label = "RootCause"
    to_label = "Solution"
    rel_type = "LEADS_TO_SOLUTION"
    from_id_field = "rc_id"
    to_id_field = "sol_id"


class EVIDENCES_CAUSE(Relation):
    """
    线索作为根本原因的证据
    """

    from_label = "Clue"
    to_label = "RootCause"
    rel_type = "EVIDENCES_CAUSE"
    from_id_field = "clue_id"
    to_id_field = "rc_id"


class EXTRACTS_CLUE(Relation):
    """
    结果中提取诊断线索
    """

    from_label = "Result"
    to_label = "Clue"
    rel_type = "EXTRACTS_CLUE"
    from_id_field = "result_id"
    to_id_field = "clue_id"


class EXECUTE_NEXT_CMD(Relation):
    """
    线索触发执行下一个命令(同Module内的NextStep)
    Clue -> Command
    """

    from_label = "Clue"
    to_label = "Command"
    rel_type = "EXECUTE_NEXT_CMD"
    from_id_field = "clue_id"
    to_id_field = "cmd_id"


class EXECUTE_NEXT_MODULE(Relation):
    """
    线索触发执行下一个模块(跨Module的NextStep)
    Clue -> Module
    """

    from_label = "Clue"
    to_label = "Module"
    rel_type = "EXECUTE_NEXT_MODULE"
    from_id_field = "clue_id"
    to_id_field = "module_id"
