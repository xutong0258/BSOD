import json
from urllib.parse import quote_plus


from app.config.config_loader import config
from app.db.base import DbClient
from app.db.mysql_cli import MySQLClient
from app.db.neo4j_cli import Neo4jClient
from app.services.log_analyze.command.kd.pnp import KdDevstack
from app.services.log_analyze.command.kd.power_triage import KdPowerTriage
from app.services.log_analyze.command.kd.swd import KdSwd
from app.services.log_analyze.executer.kd import KdExecutor

from enum import Enum
from app.models.BSOD.entity import (
    Module,
    Command,
    Result,
    Analysis,
    Clue,
    NextStep,
    BSOD,
    RootCause,
    Solution,
)
from app.models.BSOD.relation import (
    HAS_MODULE,
    CONTAINS_CMD,
    PRODUCES_RESULT,
    EXTRACTS_CLUE,
    EXECUTE_NEXT_CMD,
    EXECUTE_NEXT_MODULE,
    LEADS_TO_SOLUTION,
    EVIDENCES_CAUSE,
)
from collections import deque

import pkgutil
import importlib
import inspect
from typing import Type, List, Dict, Optional
import uuid
from datetime import datetime

from app.services.log_analyze.utils.util_safe_condition import eval_condition
from app.utils.logger_util import logger

from app.services.log_analyze.command.kd.kd_base import KdCommand
import re


def load_device_solution(path: str = "./BSOD_Cause_Driver_Matrix.json"):
    """
    读取设备解决方案
    """
    with open(path, "r") as f:
        solution_map = json.load(f)
    return solution_map


def format_with_placeholders(template: str, values: dict) -> str:
    """
    将字符串中形如 ${KEY} 的占位符，用传入 dict 中的对应值替换。

    :param template: 原始字符串，例如 "Hello ${name}, you have ${count} messages"
    :param values:   字典，例如 {"name": "Alice", "count": 5}
    :return: 替换后的字符串
    """

    def replacer(match):
        key = match.group(1)
        return str(values.get(key, match.group(0)))  # 如果 key 不在 dict 中，保留原样

    return re.sub(r"\#\{(\w+)\}", replacer, template)


def find_subclasses_in_package_recursive(
    package_name: str, base_class: Type
) -> List[Type]:
    """
    递归遍历指定包及其子包中的所有类，找出继承 base_class 的子类。

    :param package_name: 包名称（例如 "xxx.xxx.models"）
    :param base_class:  要匹配的基类，例如 class A
    :return: 所有继承自 base_class 的类（不含 base_class 本身）
    """
    subclasses = []

    def _walk_packages(pkg_name: str):
        """
        内部递归函数：扫描 pkg_name 对应的包及其子包
        """
        try:
            pkg = importlib.import_module(pkg_name)
        except Exception:
            # 导入失败直接跳过
            return

        # 使用 pkgutil.walk_packages 可以递归扫描
        for module_info in pkgutil.walk_packages(pkg.__path__, pkg_name + "."):
            if module_info.ispkg:
                # 是子包就继续递归
                _walk_packages(module_info.name)
            else:
                # 是模块则尝试导入
                try:
                    module = importlib.import_module(module_info.name)
                except Exception:
                    continue

                # 遍历模块中的类
                for name, obj in inspect.getmembers(module, inspect.isclass):
                    # 判断类是否继承 base_class 且不等于 base_class 本身
                    if issubclass(obj, base_class) and obj is not base_class:
                        # 防止重复添加
                        if obj not in subclasses:
                            subclasses.append(obj)

    _walk_packages(package_name)
    return subclasses


KDCMD: List[Type] = find_subclasses_in_package_recursive(
    "app.services.log_analyze.command.kd", KdCommand
)


class LabelsToEntity(Enum):
    Module = Module
    Command = Command
    Result = Result
    Analysis = Analysis
    Clue = Clue
    NextStep = NextStep
    BSOD = BSOD
    RootCause = RootCause
    Solution = Solution

    @classmethod
    def get_enum_by_name(cls, name: str):
        if getattr(cls, name) is not None:
            return getattr(cls, name).value
        return None


class LogAnalyzePipeline:
    """
    日志分析器
    """

    def __init__(self, executor: KdExecutor, cli: DbClient) -> None:
        self.execution_bsod: BSOD = None
        self.executor = executor
        self.cli: DbClient = cli
        # 线索字典
        self.result = {}
        # 线索类型到执行Clue节点ID的映射
        self.clue_type_to_exec_id: Dict[str, str] = {}
        # 执行图谱相关
        self.sop_to_exec_map: Dict[str, str] = {}  # SOP节点ID -> 执行节点ID映射
        self.execution_bsod_id: Optional[str] = None  # 当前执行的BSOD ID

        # NextStep触发追踪（用于建立执行顺序关系）
        self.last_clue_ids: List[str] = []  # 最近产生的Clue ID列表
        self.next_step_triggers: Dict[
            str, tuple
        ] = {}  # SOP目标ID -> (触发源Clue ID, 跳转类型)
        self.pending_nextsteps: List[
            tuple
        ] = []  # 延迟处理的NextStep队列 (sop_node_id, NextStep节点, 触发时的Clue ID)
        self.processed_nextsteps: set = (
            set()
        )  # 已处理的 NextStep ID 集合（避免重复判断）

    @staticmethod
    def _build_graph_structure(subgraph_data: dict):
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
        node_map = {
            n["id"]: LabelsToEntity.get_enum_by_name(n["labels"][0])(**n["properties"])
            for n in nodes
        }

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

    def get_step_map(self, bsod_id: str):
        """
        获取关系网
        """
        return self.cli.fetch_subgraph_by_bsod(bsod_id)

    def _parse_cmd_params(self, cmd: Command):
        """
        解析参数
        """
        return format_with_placeholders(cmd.content, self.result)

    def _run_cmd(self, cmd: Command):
        """ """
        for kd_cmd in KDCMD:
            if cmd.name == kd_cmd.name:
                content = self._parse_cmd_params(cmd)
                logger.info(f"运行命令:{cmd.name} - {cmd.content} - {content}")
                if issubclass(kd_cmd, KdDevstack):
                    self.result["blocked_device_Address"] = self.result.get(
                        "BUGCHECK_P2"
                    )
                # elif issubclass(kd_cmd,)

                if cmd.name == cmd.content:
                    if issubclass(kd_cmd, KdSwd):
                        _, clue_dict = kd_cmd(
                            self.executor, p1=self.result.get("BUGCHECK_P1")
                        ).run()
                    else:
                        _, clue_dict = kd_cmd(self.executor).run()
                    if issubclass(kd_cmd, KdPowerTriage):
                        blocked_IRP_Driver = self.result.get("blocked_IRP_Driver", None)
                        if blocked_IRP_Driver:
                            self.result["BSOD_Suspicious_Driver"] = blocked_IRP_Driver
                        logger.info(f"BSOD_Suspicious_Driver: {blocked_IRP_Driver}")

                        blocked_device_ServiceName = self.result.get(
                            "blocked_device_ServiceName", None
                        )
                        logger.info(
                            f"blocked_device_ServiceName: {blocked_device_ServiceName}"
                        )

                        blocked_device_DeviceInst = self.result.get(
                            "blocked_device_DeviceInst", None
                        )
                        logger.info(
                            f"blocked_device_DeviceInst: {blocked_device_DeviceInst}"
                        )

                        if blocked_device_ServiceName and blocked_device_DeviceInst:
                            BSOD_Suspicious_Device = f"{blocked_device_ServiceName} {blocked_device_DeviceInst}"
                            self.result["BSOD_Suspicious_Device"] = (
                                BSOD_Suspicious_Device
                            )
                            logger.info(
                                f"BSOD_Suspicious_Device: {BSOD_Suspicious_Device}"
                            )
                else:
                    _, clue_dict = kd_cmd(self.executor, content=content).run()
                self.result.update(clue_dict)
                logger.info(f"获得线索:{clue_dict}")
                self.result.update(clue_dict)
                break
        else:
            logger.warning(f"未找到命令:{cmd.name}")

    def _extract_condition_params(self, condition_str: str) -> List[str]:
        """
        从条件表达式中提取需要的参数（线索类型）
        例如: "#{A} == 1 and #{B} != ''" -> ['A', 'B']
        :param condition_str: 条件表达式
        :return: 参数列表
        """
        import re

        # 匹配 #{参数名} 格式
        pattern = r"#\{(\w+)\}"
        params = re.findall(pattern, condition_str)
        # 去重
        return list(set(params))

    def _check_params_ready(self, next_step: NextStep) -> tuple[bool, List[str]]:
        """
        检查 NextStep 条件所需的参数是否都已经在 self.result 中
        :param next_step: NextStep 节点
        :return: (是否就绪, 缺失的参数列表)
        """
        required_params = self._extract_condition_params(next_step.conditions)
        missing_params = []

        for param in required_params:
            # 强行赋值
            if (
                param == "BSOD_Suspicious_Driver"
                and "BSOD_Suspicious_Driver" not in self.result
            ):
                if "blocked_IRP_Driver" in self.result:
                    self.result["BSOD_Suspicious_Driver"] = self.result[
                        "blocked_IRP_Driver"
                    ]
                    self.clue_type_to_exec_id["BSOD_Suspicious_Driver"] = (
                        self.clue_type_to_exec_id["blocked_IRP_Driver"]
                    )
            if param not in self.result or self.result[param] is None:
                missing_params.append(param)

        is_ready = len(missing_params) == 0
        return is_ready, missing_params

    def _next_step_condition(self, next_step: NextStep):
        """
        判断下一步是否满足条件
        分两步：
        1. 检查所需参数是否都已收集
        2. 如果参数齐全，再进行逻辑判断
        """
        logger.info(f"判断是否触发下一步条件: {next_step.conditions}")

        # 第一步：检查参数是否齐全
        params_ready, missing_params = self._check_params_ready(next_step)
        if not params_ready:
            logger.info(f"NextStep 参数未齐全，缺失: {missing_params}")
            return False

        logger.info("NextStep 参数齐全，进行逻辑判断")

        # 第二步：参数齐全，进行逻辑判断
        if eval_condition(next_step.conditions, self.result):
            logger.info("触发下一步条件")
            return True

        logger.info("未触发下一步条件（逻辑判断不通过）")
        return False

    def _get_trigger_clue_ids(self, next_step: NextStep) -> List[str]:
        """
        从 NextStep 的条件中提取触发的 Clue ID 列表

        通过解析条件表达式，找出其中使用的参数（线索类型），
        然后在 clue_type_to_exec_id 映射中查找对应的执行 Clue ID

        Args:
            next_step: NextStep 节点

        Returns:
            List[str]: 触发的 Clue ID 列表
        """
        # 1. 提取条件中使用的参数（线索类型）
        params = self._extract_condition_params(next_step.conditions)

        # 2. 查找每个参数对应的执行 Clue ID
        trigger_clue_ids = []
        for param in params:
            if param in self.clue_type_to_exec_id:
                clue_id = self.clue_type_to_exec_id[param]
                trigger_clue_ids.append(clue_id)
                logger.debug(f"找到触发线索: 参数 '{param}' -> Clue ID '{clue_id}'")
            else:
                logger.debug(f"参数 '{param}' 在 clue_type_to_exec_id 映射中未找到")

        return trigger_clue_ids

    def _create_execution_bsod(self, sop_bsod: BSOD) -> BSOD:
        """
        创建执行实例的BSOD节点
        :param sop_bsod: SOP中的BSOD节点
        :return: 新创建的BSOD ID
        """
        exec_bsod = BSOD(
            bsod_id=f"ExecBSOD_{uuid.uuid4().hex}",
            title=f"[执行]{sop_bsod.title}",
            description=f"执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n基于SOP: {sop_bsod.bsod_id}\n{sop_bsod.description}",
            bound_modules=sop_bsod.bound_modules,
        )
        self.cli.create_node(exec_bsod)
        logger.info(f"创建执行BSOD节点: {exec_bsod.bsod_id}")
        return exec_bsod

    def _create_execution_module(self, sop_module: Module) -> str:
        """
        创建执行实例的Module节点
        """
        exec_module = Module(
            module_id=f"ExecModule_{uuid.uuid4().hex}",
            name=sop_module.name,
            level=sop_module.level,
            context_constraint=sop_module.context_constraint,
            output_clues=sop_module.output_clues,
        )
        self.cli.create_node(exec_module)
        logger.info(f"创建执行Module节点: {exec_module.module_id} - {exec_module.name}")
        return exec_module.module_id

    def _create_execution_command(self, sop_command: Command) -> str:
        """
        创建执行实例的Command节点
        """
        exec_command = Command(
            cmd_id=f"ExecCMD_{uuid.uuid4().hex}",
            name=sop_command.name,
            content=sop_command.content,
            params=sop_command.params,
            module_id=sop_command.module_id,
        )
        self.cli.create_node(exec_command)
        logger.info(f"创建执行Command节点: {exec_command.cmd_id} - {exec_command.name}")
        return exec_command.cmd_id

    def _create_execution_result(self, sop_command: Command, actual_output: str) -> str:
        """
        创建执行实例的Result节点(记录实际执行结果)
        """
        exec_result = Result(
            result_id=f"ExecResult_{uuid.uuid4().hex}",
            content=actual_output,
            gen_time=datetime.now(),
            source_cmd=sop_command.name,
        )
        self.cli.create_node(exec_result)
        logger.info(f"创建执行Result节点: {exec_result.result_id}")
        return exec_result.result_id

    def _create_execution_analysis(self, result_id: str) -> str:
        """
        创建执行实例的Analysis节点
        """
        exec_analysis = Analysis(
            analysis_id=f"ExecAnalysis_{uuid.uuid4().hex}",
            logic="执行时动态分析",
            input_result=result_id,
            output_clue="",  # 后续会更新
        )
        self.cli.create_node(exec_analysis)
        logger.info(f"创建执行Analysis节点: {exec_analysis.analysis_id}")
        return exec_analysis.analysis_id

    def _create_execution_clue(
        self, clue_type: str, clue_value: str, module_id: str
    ) -> str:
        """
        创建执行实例的Clue节点
        """
        exec_clue = Clue(
            clue_id=f"ExecClue_{uuid.uuid4().hex}",
            type=clue_type,
            value=clue_value,
            source_module=module_id,
        )
        self.cli.create_node(exec_clue)
        logger.info(f"创建执行Clue节点: {exec_clue.clue_id} - {clue_type}={clue_value}")
        return exec_clue.clue_id

    def _create_execution_nextstep(self, sop_nextstep: NextStep) -> str:
        """
        创建执行实例的NextStep节点
        """
        exec_nextstep = NextStep(
            step_id=f"ExecNextStep_{uuid.uuid4().hex}",
            step_type=sop_nextstep.step_type,
            target_id=sop_nextstep.target_id,
            conditions=sop_nextstep.conditions,
            priority=sop_nextstep.priority,
        )
        self.cli.create_node(exec_nextstep)
        logger.info(f"创建执行NextStep节点: {exec_nextstep.step_id}")
        return exec_nextstep.step_id

    def _create_execution_rootcause(self, sop_rootcause: RootCause) -> str:
        """
        创建执行实例的RootCause节点
        """
        exec_rootcause = RootCause(
            rc_id=f"ExecRC_{uuid.uuid4().hex}",
            rc_type=sop_rootcause.rc_type,
            rc_desc=sop_rootcause.rc_desc,
            related_ana_ids=sop_rootcause.related_ana_ids,
            related_clue_ids=sop_rootcause.related_clue_ids,
            severity=sop_rootcause.severity,
        )
        self.cli.create_node(exec_rootcause)
        logger.info(f"创建执行RootCause节点: {exec_rootcause.rc_id}")
        return exec_rootcause.rc_id

    def _create_execution_solution(self, sop_solution: Solution) -> str:
        """
        创建执行实例的Solution节点
        """
        exec_solution = Solution(
            sol_id=f"ExecSol_{uuid.uuid4().hex}",
            content=sop_solution.content,
            based_on_rc_id=sop_solution.based_on_rc_id,
        )
        self.cli.create_node(exec_solution)
        logger.info(f"创建执行Solution节点: {exec_solution.sol_id}")
        return exec_solution.sol_id

    def _save_execution_relation(self, from_id: str, to_id: str, rel_class):
        """
        保存执行图谱中的关系
        :param from_id: 起始节点ID
        :param to_id: 目标节点ID
        :param rel_class: 关系类型类(如HAS_MODULE, CONTAINS_CMD等)
        """
        relation = rel_class(from_id=from_id, to_id=to_id)
        self.cli.create_relation(relation)
        logger.info(f"创建执行关系: {from_id} -{rel_class.rel_type}-> {to_id}")

    def _process_command_execution(
        self,
        sop_cmd_id: str,
        sop_command: Command,
        exec_cmd_id: str,
        children_map: dict,
        node_map: dict,
    ):
        """
        处理Command执行,创建Result和Clue节点,建立 Command -> Result -> Clue 关系
        :param sop_cmd_id: SOP中的Command ID
        :param sop_command: SOP中的Command节点
        :param exec_cmd_id: 执行图谱中的Command ID
        :param children_map: SOP图谱的子节点映射(用于建立SOP映射)
        :param node_map: SOP图谱的节点映射(用于建立SOP映射)
        """
        # 1. 记录执行前的线索状态
        result_before = dict(self.result)

        # 2. 执行命令
        self._run_cmd(sop_command)

        # 3. 获取本次命令新产生的线索
        new_clues = {}
        for key, value in self.result.items():
            if key not in result_before or result_before[key] != value:
                new_clues[key] = value

        # 4. 创建 Result 节点（记录命令的原始输出）
        actual_output = str(new_clues) if new_clues else "无新线索"
        exec_result_id = self._create_execution_result(sop_command, actual_output)

        # 5. 建立 Command -> Result 关系
        self._save_execution_relation(exec_cmd_id, exec_result_id, PRODUCES_RESULT)

        # 6. 为每个新产生的线索创建Clue节点,并建立 Result -> Clue 关系
        # 清空上一次的Clue列表
        self.last_clue_ids.clear()

        for clue_type, clue_value in new_clues.items():
            if clue_value is not None and clue_value != "":
                # 创建Clue节点
                exec_clue_id = self._create_execution_clue(
                    clue_type, str(clue_value), sop_command.module_id
                )

                # 建立 Result -> Clue 关系
                self._save_execution_relation(
                    exec_result_id, exec_clue_id, EXTRACTS_CLUE
                )

                # 记录 clue_type 到 exec_clue_id 的映射(用于RootCause关联)
                self.clue_type_to_exec_id[clue_type] = exec_clue_id

                # 记录本次产生的Clue ID（用于NextStep触发）
                self.last_clue_ids.append(exec_clue_id)

                logger.info(f"记录线索映射: {clue_type} -> {exec_clue_id}")

                # 查找SOP中对应的Clue节点并建立映射(用于调试和追踪)
                sop_cmd_children = children_map.get(sop_cmd_id, [])
                for child_id in sop_cmd_children:
                    child_node = node_map.get(child_id)
                    # 遍历 Command -> Result -> Analysis -> Clue 链路找到对应的Clue
                    if isinstance(child_node, Result):
                        sop_result_children = children_map.get(child_id, [])
                        for analysis_child_id in sop_result_children:
                            analysis_node = node_map.get(analysis_child_id)
                            if isinstance(analysis_node, Analysis):
                                sop_analysis_children = children_map.get(
                                    analysis_child_id, []
                                )
                                for clue_child_id in sop_analysis_children:
                                    clue_node = node_map.get(clue_child_id)
                                    if (
                                        isinstance(clue_node, Clue)
                                        and clue_node.type == clue_type
                                    ):
                                        # 建立SOP Clue到执行Clue的映射
                                        self.sop_to_exec_map[clue_child_id] = (
                                            exec_clue_id
                                        )
                                        logger.info(
                                            f"建立SOP映射: SOP Clue {clue_child_id} -> Exec Clue {exec_clue_id}"
                                        )
                                        break

    def _process_module_children(
        self, module_id: str, children_map: dict, node_map: dict, parents_map: dict
    ):
        """
        递归处理 Module 的子节点
        :param module_id: Module 的 SOP ID
        :param children_map: 子节点映射
        :param node_map: 节点映射
        :param parents_map: 父节点映射
        """
        children_ids = children_map.get(module_id, [])
        for child_id in children_ids:
            child_node = node_map[child_id]

            if isinstance(child_node, Command):
                # 获取父 Module 的执行ID
                parent_exec_id = self.sop_to_exec_map.get(module_id)

                exec_node_id = self._create_execution_command(child_node)
                self.sop_to_exec_map[child_id] = exec_node_id

                # 建立 Module -> Command 关系
                if parent_exec_id:
                    self._save_execution_relation(
                        parent_exec_id, exec_node_id, CONTAINS_CMD
                    )

                # 执行命令
                self._process_command_execution(
                    child_id, child_node, exec_node_id, children_map, node_map
                )

                # 继续处理 Command 的子节点
                self._process_command_children(
                    child_id, children_map, node_map, parents_map
                )

    def _process_command_children(
        self, command_id: str, children_map: dict, node_map: dict, parents_map: dict
    ):
        """
        递归处理 Command 的子节点（主要是处理 NextStep）
        :param command_id: Command 的 SOP ID
        :param children_map: 子节点映射
        :param node_map: 节点映射
        :param parents_map: 父节点映射
        """
        children_ids = children_map.get(command_id, [])
        for child_id in children_ids:
            child_node = node_map[child_id]

            # 跳过 Result, Analysis, Clue（这些在 _process_command_execution 中已处理）
            if isinstance(child_node, (Result, Analysis, Clue)):
                # 继续处理它们的子节点（可能有 NextStep）
                self._process_command_children(
                    child_id, children_map, node_map, parents_map
                )

            elif isinstance(child_node, NextStep):
                # 检查是否已经处理过
                if child_id in self.processed_nextsteps:
                    logger.debug(f"递归处理: NextStep已处理过，跳过: {child_id}")
                    continue

                # 处理 NextStep
                if self._next_step_condition(child_node):
                    logger.info(f"递归处理: NextStep条件满足 {child_node.conditions}")

                    # 标记为已处理
                    self.processed_nextsteps.add(child_id)

                    if self.last_clue_ids:
                        trigger_clue_id = self.last_clue_ids[-1]
                        self.next_step_triggers[child_id] = (
                            trigger_clue_id,
                            child_node.step_type,
                        )

                        # 处理 NextStep 的子节点
                        next_children = children_map.get(child_id, [])
                        for next_child_id in next_children:
                            next_child_node = node_map[next_child_id]

                            if isinstance(next_child_node, Module):
                                if next_child_id not in self.sop_to_exec_map:
                                    exec_node_id = self._create_execution_module(
                                        next_child_node
                                    )
                                    self.sop_to_exec_map[next_child_id] = exec_node_id

                                    self._save_execution_relation(
                                        trigger_clue_id,
                                        exec_node_id,
                                        EXECUTE_NEXT_MODULE,
                                    )
                                    self._process_module_children(
                                        next_child_id,
                                        children_map,
                                        node_map,
                                        parents_map,
                                    )

                            elif isinstance(next_child_node, Command):
                                exec_node_id = self._create_execution_command(
                                    next_child_node
                                )
                                self.sop_to_exec_map[next_child_id] = exec_node_id

                                self._save_execution_relation(
                                    trigger_clue_id, exec_node_id, EXECUTE_NEXT_CMD
                                )
                                self._process_command_execution(
                                    next_child_id,
                                    next_child_node,
                                    exec_node_id,
                                    children_map,
                                    node_map,
                                )
                                self._process_command_children(
                                    next_child_id, children_map, node_map, parents_map
                                )
                else:
                    # 条件不满足，区分两种情况
                    params_ready, missing_params = self._check_params_ready(child_node)

                    if not params_ready:
                        # 参数不齐全，加入延迟队列
                        if self.last_clue_ids:
                            self.pending_nextsteps.append(
                                (child_id, child_node, self.last_clue_ids[-1])
                            )
                            logger.info(
                                f"递归处理: NextStep参数不齐全，加入延迟队列: 缺失参数={missing_params}"
                            )
                    else:
                        # 参数齐全但逻辑判断不通过，标记为已处理
                        self.processed_nextsteps.add(child_id)
                        logger.info(
                            f"递归处理: NextStep逻辑判断不通过，跳过: {child_node.conditions}"
                        )

    def run(self, bsod_id: str):
        """
        开始运行 - 执行SOP并记录执行图谱

        SOP图谱结构：
        BSOD -> Module(L1) -> Command -> Result -> Analysis -> Clue
                                                  └-> NextStep -> Command/Module

        执行图谱结构：
        BSOD -> Module(L1) -> Command -> Result -> Clue -> Command(NextStep触发) / Module(NextStep触发)

        记录节点: BSOD, Module, Command, Result, Clue, RootCause, Solution
        记录关系: HAS_MODULE, CONTAINS_CMD, PRODUCES_RESULT, EXTRACTS_CLUE,
                 EXECUTE_NEXT, EVIDENCES_CAUSE, LEADS_TO_SOLUTION
        :param bsod_id: SOP图谱中的BSOD ID
        :return: 执行图谱中的BSOD ID
        """
        logger.info(f"========== 开始执行SOP: {bsod_id} ==========")

        # 1. 获取SOP图谱结构
        nodes = self.get_step_map(bsod_id)
        node_map, children_map, parents_map = self._build_graph_structure(nodes)

        # 2. 找到SOP根节点(通常是BSOD节点)
        possible_roots = [nid for nid, parents in parents_map.items() if not parents][0]
        sop_root_node = node_map[possible_roots]

        # 3. 创建执行图谱的根节点(ExecutionBSOD)
        if isinstance(sop_root_node, BSOD):
            self.execution_bsod = self._create_execution_bsod(sop_root_node)
            self.execution_bsod_id = self.execution_bsod.bsod_id
            self.sop_to_exec_map[possible_roots] = self.execution_bsod_id
        else:
            logger.error(f"SOP根节点不是BSOD类型: {type(sop_root_node)}")
            return None

        # 4. 遍历SOP图谱并执行,仅记录关键节点
        children_list: deque = deque(children_map[possible_roots])

        while children_list:
            sop_node_id = children_list.popleft()
            current_node = node_map[sop_node_id]

            # === 处理 Module 节点 ===
            if isinstance(current_node, Module):
                # 检查是否已经创建过该 Module（防止重复创建）
                if sop_node_id in self.sop_to_exec_map:
                    logger.info(f"Module {sop_node_id} 已存在，跳过")
                    children_list.extendleft(children_map[sop_node_id])
                    continue
                if current_node.name == "DPC_0x133":
                    self.result["BSOD_Suspicious_Driver"] = self.result.get(
                        "MODULE_NAME"
                    )
                    self.clue_type_to_exec_id["BSOD_Suspicious_Driver"] = (
                        self.clue_type_to_exec_id["MODULE_NAME"]
                    )
                if current_node.name == "Power_0x9f_3":
                    self.result["blocked_device_Address"] = self.result.get(
                        "BUGCHECK_P2"
                    )
                    self.result["blocked_IRP_address"] = self.result.get("BUGCHECK_P4")
                    self.clue_type_to_exec_id["blocked_device_Address"] = (
                        self.clue_type_to_exec_id["BUGCHECK_P2"]
                    )

                    self.clue_type_to_exec_id["blocked_IRP_address"] = (
                        self.clue_type_to_exec_id["BUGCHECK_P4"]
                    )

                if current_node.name == "Power_0x9f_4":
                    self.result["blocked_thread_Address"] = self.result.get(
                        "BUGCHECK_P3"
                    )
                    self.clue_type_to_exec_id["blocked_thread_Address"] = (
                        self.clue_type_to_exec_id["BUGCHECK_P3"]
                    )

                # 判断是否被 NextStep 触发
                parent_ids = parents_map.get(sop_node_id, [])
                is_triggered = False
                should_skip = False

                if parent_ids:
                    parent_id = parent_ids[0]
                    parent_node = node_map.get(parent_id)

                    # 如果父节点是 NextStep
                    if (
                        isinstance(parent_node, NextStep)
                        and parent_id in self.next_step_triggers
                    ):
                        trigger_clue_id, step_type = self.next_step_triggers[parent_id]

                        if step_type == "IN_SCENE":
                            # IN_SCENE 应该跳转到 Command，不应该处理 Module
                            # 跳过这个 Module 节点，不创建
                            logger.info(
                                f"跳过 Module {sop_node_id} (父节点是 IN_SCENE 类型的 NextStep)"
                            )
                            should_skip = True
                        elif step_type == "CROSS_SCENE":
                            # CROSS_SCENE 才需要处理 Module
                            is_triggered = True

                # 如果需要跳过，直接继续下一个节点
                if should_skip:
                    children_list.extendleft(children_map[sop_node_id])
                    continue

                # 创建 Module 节点
                exec_node_id = self._create_execution_module(current_node)
                self.sop_to_exec_map[sop_node_id] = exec_node_id

                # 如果是被 CROSS_SCENE NextStep 触发的
                if is_triggered:
                    parent_id = parent_ids[0]
                    trigger_clue_id, _ = self.next_step_triggers[parent_id]
                    # 建立 Clue -> Module 执行顺序关系
                    self._save_execution_relation(
                        trigger_clue_id, exec_node_id, EXECUTE_NEXT_MODULE
                    )
                    logger.info(
                        f"跨模块跳转: Clue {trigger_clue_id} -> Module {exec_node_id}"
                    )
                    del self.next_step_triggers[parent_id]
                # 如果不是被触发的，是L1模块，建立 BSOD -> Module 关系
                elif current_node.level == "L1":
                    if self.execution_bsod_id:
                        self._save_execution_relation(
                            self.execution_bsod_id, exec_node_id, HAS_MODULE
                        )

            # === 处理 Command 节点 ===
            elif isinstance(current_node, Command):
                exec_node_id = self._create_execution_command(current_node)
                self.sop_to_exec_map[sop_node_id] = exec_node_id

                # 判断是否被 NextStep 触发（同Module内跳转）
                parent_ids = parents_map.get(sop_node_id, [])
                is_triggered = False

                if parent_ids:
                    parent_id = parent_ids[0]
                    parent_node = node_map.get(parent_id)

                    # 如果父节点是 NextStep，说明是被触发的
                    if (
                        isinstance(parent_node, NextStep)
                        and parent_id in self.next_step_triggers
                    ):
                        trigger_clue_id, step_type = self.next_step_triggers[parent_id]
                        if step_type == "IN_SCENE":
                            # 建立 Clue -> Command 执行顺序关系
                            self._save_execution_relation(
                                trigger_clue_id, exec_node_id, EXECUTE_NEXT_CMD
                            )
                            logger.info(
                                f"同模块内跳转: Clue {trigger_clue_id} -> Command {exec_node_id}"
                            )
                            del self.next_step_triggers[parent_id]
                            is_triggered = True

                # 如果不是被触发的，查找 Module 父节点，建立 Module -> Command 关系
                if not is_triggered:
                    for parent_id in parent_ids:
                        parent_node = node_map.get(parent_id)
                        if isinstance(parent_node, Module):
                            parent_exec_id = self.sop_to_exec_map.get(parent_id)
                            if parent_exec_id:
                                self._save_execution_relation(
                                    parent_exec_id, exec_node_id, CONTAINS_CMD
                                )
                                break

                # 执行命令并创建 Result 和 Clue 节点
                self._process_command_execution(
                    sop_node_id, current_node, exec_node_id, children_map, node_map
                )

            # === 跳过不需要记录的节点 ===
            elif isinstance(current_node, Result):
                # Result在Command执行时自动创建
                pass

            elif isinstance(current_node, Analysis):
                # Analysis节点不记录
                pass

            elif isinstance(current_node, Clue):
                # Clue在Command执行时自动创建
                pass

            # === 处理 NextStep 节点（不创建，只记录触发关系） ===
            elif isinstance(current_node, NextStep):
                # 检查是否已经处理过这个 NextStep（避免重复判断）
                if sop_node_id in self.processed_nextsteps:
                    logger.debug(f"NextStep已处理过，跳过: {sop_node_id}")
                    continue

                if self._next_step_condition(current_node):
                    logger.info(
                        f"NextStep条件满足,跳转类型: {current_node.step_type}, 目标: {current_node.target_id}"
                    )

                    # 标记为已处理（条件已满足，无需再判断）
                    self.processed_nextsteps.add(sop_node_id)

                    # 记录触发关系：根据条件中使用的参数找到对应的 Clue ID
                    trigger_clue_ids = self._get_trigger_clue_ids(current_node)

                    if trigger_clue_ids:
                        # 使用条件中涉及的第一个 Clue 作为主要触发源
                        # （如果需要记录多个触发源，可以修改数据结构）
                        trigger_clue_id = trigger_clue_ids[0]
                        # 关键：用 sop_node_id (NextStep的ID) 作为key
                        self.next_step_triggers[sop_node_id] = (
                            trigger_clue_id,
                            current_node.step_type,
                        )
                        logger.info(
                            f"记录触发: NextStep({sop_node_id}) <- Clue({trigger_clue_id}) --[{current_node.step_type}]--> {current_node.target_id}"
                        )
                        logger.debug(f"条件中涉及的所有 Clue: {trigger_clue_ids}")
                    else:
                        # 提取条件中的参数，显示更详细的调试信息
                        params = self._extract_condition_params(current_node.conditions)
                        logger.warning(
                            f"NextStep触发但没有可用的Clue作为触发源\n"
                            f"  条件: {current_node.conditions}\n"
                            f"  条件中的参数: {params}\n"
                            f"  当前 clue_type_to_exec_id 映射: {list(self.clue_type_to_exec_id.keys())}"
                        )

                    # 跳转到 NextStep 的子节点
                    children_list.extendleft(children_map[sop_node_id])
                    continue
                else:
                    # 条件不满足，需要区分两种情况：
                    # 1. 参数不齐全 -> 加入延迟队列（等待参数收集）
                    # 2. 参数齐全但逻辑判断不通过 -> 标记为已处理，直接跳过
                    params_ready, missing_params = self._check_params_ready(
                        current_node
                    )

                    if not params_ready:
                        # 参数不齐全，加入延迟队列
                        if self.last_clue_ids:
                            saved_clue_id = self.last_clue_ids[-1]
                            self.pending_nextsteps.append(
                                (sop_node_id, current_node, saved_clue_id)
                            )
                            logger.info(
                                f"NextStep参数不齐全,加入延迟队列: 条件={current_node.conditions}, 缺失参数={missing_params}"
                            )
                        else:
                            logger.info(
                                f"NextStep参数不齐全且无Clue,跳过: 缺失参数={missing_params}"
                            )
                    else:
                        # 参数齐全但逻辑判断不通过，标记为已处理（不会再重复判断）
                        self.processed_nextsteps.add(sop_node_id)
                        logger.info(
                            f"NextStep逻辑判断不通过,跳过: {current_node.conditions}"
                        )
                    continue

            # 继续处理子节点
            children_list.extendleft(children_map[sop_node_id])

        # 4.5. 处理延迟队列中的 NextStep（重试机制）
        logger.info("========== 主循环结束，开始处理延迟队列 ==========")
        max_retry = 5  # 最大重试次数
        retry_count = 0

        while self.pending_nextsteps and retry_count < max_retry:
            retry_count += 1
            logger.info(
                f"第 {retry_count} 次重试延迟队列，待处理数量: {len(self.pending_nextsteps)}"
            )

            retry_list = self.pending_nextsteps.copy()
            self.pending_nextsteps.clear()
            processed_count = 0

            for sop_node_id, next_step, saved_clue_id in retry_list:
                # 检查是否已经处理过（避免重复判断）
                if sop_node_id in self.processed_nextsteps:
                    logger.debug(f"延迟队列: NextStep已处理过，跳过: {sop_node_id}")
                    continue

                # 重新判断条件
                if self._next_step_condition(next_step):
                    logger.info(
                        f"重试成功: NextStep条件满足,跳转类型: {next_step.step_type}, 目标: {next_step.target_id}"
                    )

                    # 标记为已处理
                    self.processed_nextsteps.add(sop_node_id)

                    # 记录触发关系
                    self.next_step_triggers[sop_node_id] = (
                        saved_clue_id,
                        next_step.step_type,
                    )
                    logger.info(
                        f"记录触发: NextStep({sop_node_id}) -> Clue({saved_clue_id}) --[{next_step.step_type}]--> {next_step.target_id}"
                    )

                    # 处理 NextStep 的子节点
                    next_children = children_map.get(sop_node_id, [])
                    for child_id in next_children:
                        child_node = node_map[child_id]

                        # 处理 Module 或 Command
                        if isinstance(child_node, Module):
                            # 检查是否已创建
                            if child_id not in self.sop_to_exec_map:
                                exec_node_id = self._create_execution_module(child_node)
                                self.sop_to_exec_map[child_id] = exec_node_id

                                # 建立 Clue -> Module 关系
                                self._save_execution_relation(
                                    saved_clue_id, exec_node_id, EXECUTE_NEXT_MODULE
                                )
                                logger.info(f"延迟处理: Clue -> Module {exec_node_id}")

                                # 继续处理 Module 的子节点
                                self._process_module_children(
                                    child_id, children_map, node_map, parents_map
                                )

                        elif isinstance(child_node, Command):
                            exec_node_id = self._create_execution_command(child_node)
                            self.sop_to_exec_map[child_id] = exec_node_id

                            # 建立 Clue -> Command 关系
                            self._save_execution_relation(
                                saved_clue_id, exec_node_id, EXECUTE_NEXT_CMD
                            )
                            logger.info(f"延迟处理: Clue -> Command {exec_node_id}")

                            # 执行命令
                            self._process_command_execution(
                                child_id,
                                child_node,
                                exec_node_id,
                                children_map,
                                node_map,
                            )

                            # 继续处理 Command 的子节点
                            self._process_command_children(
                                child_id, children_map, node_map, parents_map
                            )

                    processed_count += 1
                else:
                    # 条件仍不满足，区分两种情况：
                    # 1. 参数不齐全 -> 放回队列继续等待
                    # 2. 参数齐全但逻辑判断不通过 -> 标记为已处理，不再放回队列
                    params_ready, missing_params = self._check_params_ready(next_step)

                    if not params_ready:
                        # 参数不齐全，放回队列
                        self.pending_nextsteps.append(
                            (sop_node_id, next_step, saved_clue_id)
                        )
                        logger.debug(
                            f"延迟队列: 参数仍不齐全，放回队列: 缺失参数={missing_params}"
                        )
                    else:
                        # 参数齐全但逻辑判断不通过，标记为已处理
                        self.processed_nextsteps.add(sop_node_id)
                        logger.info(
                            f"延迟队列: NextStep逻辑判断不通过，不再重试: {next_step.conditions}"
                        )

            logger.info(
                f"本次重试成功处理: {processed_count} 个，剩余: {len(self.pending_nextsteps)} 个"
            )

            # 如果没有任何进展，退出循环
            if processed_count == 0:
                logger.warning(
                    f"延迟队列无法继续处理，剩余 {len(self.pending_nextsteps)} 个 NextStep 条件不满足"
                )
                break

        if self.pending_nextsteps:
            logger.warning(f"仍有 {len(self.pending_nextsteps)} 个 NextStep 未处理")

        # 5. 执行完成后,创建 RootCause 和 Solution 节点
        root_flag = self.driver_root_cause()
        if not root_flag:
            self.device_root_cause()

        logger.info(
            f"========== 执行完成,执行图谱BSOD ID: {self.execution_bsod_id} =========="
        )

        if self.result.get("BUGCHECK_CODE"):
            logger.info("更新根节点title")
            self.execution_bsod.title = self.result.get("BUGCHECK_CODE")
            self.cli.update_node(self.execution_bsod, ["title"])

        return self.execution_bsod_id

    def _save_root_cause_solution(
        self, clues: List[str], root_type: str, solution_content: str
    ):
        """
        保存根因和解决方案
        :param clues: 线索类型列表
        :param root_type: 根因类型
        :param solution_content: 解决方案内容
        """
        logger.info(f"创建根因: {root_type}")

        # 创建 RootCause 节点
        root_cause = RootCause(
            rc_id=f"ExecRC_{uuid.uuid4().hex}",
            rc_type=root_type,
            rc_desc=f"基于线索: {', '.join(clues)}",
            related_ana_ids=[],  # 不再记录Analysis节点,设为空列表
            related_clue_ids=[],  # 稍后填充
            severity="",
        )

        # 创建 Solution 节点
        solution = Solution(
            sol_id=f"ExecSol_{uuid.uuid4().hex}",
            content=solution_content,
            based_on_rc_id=root_cause.rc_id,
        )

        # 查找执行图谱中对应的Clue ID
        exec_clue_ids = []
        for clue_type in clues:
            # 从 clue_type_to_exec_id 映射中查找对应的执行Clue ID
            if clue_type in self.clue_type_to_exec_id:
                exec_clue_id = self.clue_type_to_exec_id[clue_type]
                exec_clue_ids.append(exec_clue_id)
                logger.info(f"关联线索: {clue_type} -> {exec_clue_id}")
            else:
                logger.warning(f"未找到线索类型 {clue_type} 对应的执行Clue节点")

        root_cause.related_clue_ids = exec_clue_ids

        # 创建节点
        self.cli.create_node(root_cause)
        self.cli.create_node(solution)

        # 创建 RootCause -> Solution 关系
        self.cli.create_relation(
            LEADS_TO_SOLUTION(from_id=root_cause.rc_id, to_id=solution.sol_id)
        )

        logger.info(f"创建根因节点: {root_cause.rc_id}, 关联线索: {exec_clue_ids}")

        # 创建 Clue -> RootCause 关系
        for clue_id in exec_clue_ids:
            self.cli.create_relation(
                EVIDENCES_CAUSE(from_id=clue_id, to_id=root_cause.rc_id)
            )

    def device_root_cause(self):
        """
        获取设备根因和solution
        """
        logger.info("寻找设备根因和解决方案")
        if (
            self.result.get("Intel_Platform_Status", 0) == 1
            and self.result.get("CPU_Status_Abnormal", 0) == 1
        ):
            # Intel CPU	Intel CPU BSOD Pre-Debug List
            self._save_root_cause_solution(
                ["Intel_Platform_Status", "CPU_Status_Abnormal"],
                "Intel CPU",
                "Intel CPU BSOD Pre-Debug List",
            )

        elif (
            self.result.get("AMD_Platform_Status", 0) == 1
            and self.result.get("CPU_Status_Abnormal", 0) == 1
        ):
            # AMD CPU	AMD CPU BSOD Pre-Debug List
            self._save_root_cause_solution(
                ["AMD_Platform_Status", "CPU_Status_Abnormal"],
                "AMD CPU",
                "AMD CPU BSOD Pre-Debug List",
            )

        elif self.result.get(
            "Intel_Platform_Status", 0
        ) == 1 and "Memory" in self.result.get("BSOD_Suspicious_Device", ""):
            # Intel Memory	Intel Memory BSOD Pre-Debug List
            self._save_root_cause_solution(
                ["Intel_Platform_Status", "BSOD_Suspicious_Device"],
                "Intel Memory",
                "Intel Memory BSOD Pre-Debug List",
            )

        elif (
            self.result.get("AMD_Platform_Status", 0) == 1
            and self.result.get("Memory_Status_Abnormal", 0) == 1
        ):
            # AMD Memory	AMD Memory BSOD Pre-Debug List
            self._save_root_cause_solution(
                ["AMD_Platform_Status", "Memory_Status_Abnormal"],
                "AMD Memory",
                "AMD Memory BSOD Pre-Debug List",
            )

        elif self.result.get("Disk_Status_Abnormal", 0) == 1:
            # Disk	Disk BSOD Pre-Debug List
            self._save_root_cause_solution(
                [
                    "DISK_HARDWARE_ERROR_Status",
                    "storadapter_adapter1_SurpriseRemoval_Status",
                    "Storclass_FDO1_Failed_Requests_Status",
                    "storadapter_storunit1_Outstanding_IRP_Status",
                ],
                "Disk",
                "Disk BSOD Pre-Debug List",
            )

        elif self.result.get("Intel_Platform_Status", 0) == 1:
            # Intel Platform	3rd Common BSOD Pre-Debug List
            self._save_root_cause_solution(
                ["Intel_Platform_Status", ""],
                "Intel Platform",
                "3rd Common BSOD Pre-Debug List",
            )

        elif self.result.get("AMD_Platform_Status", 0) == 1:
            # AMD Platform	3rd Common BSOD Pre-Debug List
            self._save_root_cause_solution(
                ["AMD_Platform_Status"],
                "AMD Platform",
                "3rd Common BSOD Pre-Debug List",
            )

        elif self.result.get("ACPI_Status_Abnormal", 0) == 1:
            # ACPI	Intel CPU BSOD Pre-Debug List
            self._save_root_cause_solution(
                ["ACPI_Status_Abnormal"], "ACPI", "Intel CPU BSOD Pre-Debug List"
            )

        elif self.result.get("OS_Status_Abnormal", 0) == 1:
            # OS	3rd Common BSOD Pre-Debug List
            self._save_root_cause_solution(
                ["OS_Status_Abnormal"], "OS", "3rd Common BSOD Pre-Debug List"
            )

    def driver_root_cause(self):
        """
        获取驱动根因和solution
        """
        BSOD_Suspicious_Driver = self.result.get("BSOD_Suspicious_Driver", "")
        if not BSOD_Suspicious_Driver:
            return False
        device_map = load_device_solution()
        categories = device_map.get("Categories", {})
        groups = device_map.get("Groups", {})
        category = None
        for root_type, driver_info in groups.items():
            driver_list: List[str] = driver_info.get("Drivers", [])
            for driver in driver_list:
                if BSOD_Suspicious_Driver.lower() in driver.lower():
                    category = driver_info.get("Category", "")
                    break
            if category:
                solution_desc = categories.get(category, {}).get("Solution", "")
                self._save_root_cause_solution(
                    ["BSOD_Suspicious_Driver"], root_type, solution_desc
                )
                return True
        else:
            return False


if __name__ == "__main__":
    kd_path = config.get("KD_PATH")
    # dump_path = (
    #     r"D:\BaiduNetdiskDownload\开发样本_0x133 0 Realtek WLAN NDIS OID\MEMORY.DMP"
    # )
    # dump_path = r"D:\BaiduNetdiskDownload\开发样本_0x9f_4_IRP_Intel WLAN\MEMORY.DMP"
    # dump_path = r"D:\测试样本1_0x9f_3_ACPI_cdrom\MEMORY.DMP"
    # dump_path = r"D:\5.1 Disk_0x7A_SurpriseRemoval\memory.dmp"
    dump_path = r"D:\10.1 0x124_0_Machine Check Error\MEMORY.DMP"

    kd = KdExecutor(kd_path, dump_path)
    if config.get("CLIENT") == "mysql":
        mysql_url = f"mysql+pymysql://{config.get('MYSQL_USER')}:{quote_plus(config.get('MYSQL_PASSWORD'))}@{config.get('MYSQL_HOST')}:{config.get('MYSQL_PORT')}/{config.get('MYSQL_DATABASE')}"
        client = MySQLClient(url=mysql_url, echo=False)

    else:
        client = Neo4jClient(
            uri=config.get("NEO4J_URL"),
            user=config.get("NEO4J_UESR"),
            password=config.get("NEO4J_PASSWORD"),
        )
    p = LogAnalyzePipeline(kd, client)

    p.run("BSOD_ROOT")
