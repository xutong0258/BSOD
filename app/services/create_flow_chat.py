import uuid
from datetime import datetime
from typing import List
from urllib.parse import quote_plus

from app.config.config_loader import config
from app.db.base import DbClient
from app.db.mysql_cli import MySQLClient
from app.db.neo4j_cli import Neo4jClient
from app.models.BSOD.entity import (
    BSOD,
    Module,
    Command,
    Result,
    Clue,
    Analysis,
    NextStep,
    RootCause,
    Solution,
)
from app.models.BSOD.relation import (
    HAS_MODULE,
    CONTAINS_CMD,
    PRODUCES_RESULT,
    FEEDS_ANALYSIS,
    EXTRACTS_CLUE,
    TRIGGERS_STEP,
    IN_SCENE_FLOW,
    CROSS_SCENE_FLOW,
    EVIDENCES_CAUSE,
    LEADS_TO_SOLUTION,
)
from app.services.log_analyze.command.kd.amli import KdAmliLc, KdAmliR
from app.services.log_analyze.command.kd.analyze_v import KdAnalyzeV
from app.services.log_analyze.command.kd.errrec import KdErrrec
from app.services.log_analyze.command.kd.kd_base import KdCommand
from app.services.log_analyze.command.kd.locks import KDLock
from app.services.log_analyze.command.kd.ndiskd import (
    KdLoadNdiskd,
    KdNdiskdOid,
    KdNdiskdNetAdapter1,
    KdNdiskdNetAdapter2,
)
from app.services.log_analyze.command.kd.others import KdthreadContext
from app.services.log_analyze.command.kd.pnp import (
    KdPnpTriage,
    KdIrp,
    KdDevstack,
    KdDevnode1,
)
from app.services.log_analyze.command.kd.power_triage import KdPowerTriage
from app.services.log_analyze.command.kd.running import KdRunning
from app.services.log_analyze.command.kd.storage_kd import (
    KdLoadStorage,
    KdStorClass,
    KdStorageStorClass,
    KdStoradapter,
    KdStoradapter1,
    KdStoradapter2,
    KdStorUnit1,
    KdStorUnit2,
)
from app.services.log_analyze.command.kd.swd import KdSwd
from app.services.log_analyze.command.kd.sysinfo import (
    KdSysInfoCpuInfo,
    KdSysInfoCpuMicrocode,
    KdSysInfoCpuSpeed,
    KdSysInfoCpuSmbios,
)
from app.services.log_analyze.command.kd.thread import KdThread, KdThreadOnly
from app.services.log_analyze.command.kd.usb import KdUsbLoad, KbUsbTree
from app.services.log_analyze.command.kd.vertarget import KdVerTarget
from app.services.log_analyze.command.kd.vm import KdVm
from app.services.log_analyze.command.kd.whea import KdWhea
from app.services.log_analyze.common.constants import BsodModulesType, BsodClueType
from app.services.log_analyze.executer.kd import KdExecutor
from app.utils.logger_util import logger


class FlowChat:
    def __init__(self, executor: KdExecutor | None, cli: DbClient):
        self.executor = executor
        self.cli = cli
        # 线索字典
        self.result = {i.name: None for i in BsodClueType}
        # 线索和分析的关系字典
        self.clue_analysis_map: dict[str, Analysis] = {}

    def create_bsod_entity(self, bsod_entity: BSOD):
        """
        建立bsod实体
        :param bsod_entity:
        :return:
        """
        self.cli.create_node(bsod_entity)
        return bsod_entity.bsod_id

    def create_module_entity(self, module_enum: BsodModulesType):
        """
        建立场景实体
        :return:
        """
        module_entity = Module(
            module_id=f"Module_{uuid.uuid4().hex}",
            name=module_enum.module_name,
            level=module_enum.level,
            output_clues=module_enum.out_clues,
        )
        self.cli.create_node(module_entity)
        return module_entity.module_id

    def create_root_cause_entity(self, rc_type: str, rc_desc: str, severity="中"):
        """
        建立根因节点
        :return:
        """
        root_cause = RootCause(
            rc_id=f"RootCause_{uuid.uuid4().hex}",
            rc_type=rc_type,
            rc_desc=rc_desc,
            severity=severity,
        )

        return root_cause.rc_id

    def create_solution_entity(self, content: str):
        """
        建立solution节点
        :return:
        """
        solution = Solution(sol_id=f"Solution_{uuid.uuid4().hex}", content=content)
        return solution.sol_id

    def _save_bsod_module(self, bsod_id: str, module_id: str):
        """
        存储bsod和module
        """

        # 建立bsod实体和module的关系
        self.cli.create_relation(HAS_MODULE(from_id=bsod_id, to_id=module_id))

    def _save_module_cmd(self, module_id: str, cmd: KdCommand):
        """
        储存module 和 cmd 的关系
        """

        cmd_entity = Command(
            cmd_id=f"CMD_{uuid.uuid4().hex}",
            name=cmd.name,
            content=cmd.content,
            module_id=module_id,
        )
        # 创建实体，并建立关系
        self.cli.create_node(cmd_entity)
        if cmd.level == 1:
            # 一级命令才建立与module的关联
            self.cli.create_relation(
                CONTAINS_CMD(from_id=module_id, to_id=cmd_entity.cmd_id)
            )
        return cmd_entity.cmd_id

    def _save_cmd_result(self, cmd_id: str, cmd: KdCommand):
        """
        储存cmd和result的关系
        """
        result_entity = Result(
            result_id=f"Result_{uuid.uuid4().hex}",
            content=cmd.out_put,
            gen_time=datetime.now(),
            source_cmd=cmd.cmd,
        )
        # 创建实体，并建立关系
        self.cli.create_node(result_entity)
        self.cli.create_relation(
            PRODUCES_RESULT(from_id=cmd_id, to_id=result_entity.result_id)
        )
        return result_entity.result_id

    def _save_result_analyze_clue(
        self, module_id: str, result_id: str, clues_dict: dict
    ):
        """
        储存 结果 分析 和 线索
        """
        clue_analysis_map = {}
        for k, v in clues_dict.items():
            if v is None:
                continue
            clue_entity = Clue(
                clue_id=f"Clue_{uuid.uuid4().hex}",
                type=k,
                value=v,
                source_module=module_id,
            )
            analysis_entity = Analysis(
                analysis_id=f"Analysis_{uuid.uuid4().hex}",
                logic="",
                input_result=result_id,
                output_clue=clue_entity.clue_id,
            )
            clue_analysis_map[k] = analysis_entity
            self.cli.create_node(clue_entity)
            self.cli.create_node(analysis_entity)
            self.cli.create_relation(
                FEEDS_ANALYSIS(from_id=result_id, to_id=analysis_entity.analysis_id)
            )
            self.cli.create_relation(
                EXTRACTS_CLUE(
                    from_id=analysis_entity.analysis_id, to_id=clue_entity.clue_id
                )
            )
        self.clue_analysis_map.update(clue_analysis_map)
        return clue_analysis_map

    def _save_root_cause_solution(
        self, clues: List[str], root_type: str, solution_content: str
    ):
        """
        保存 根因和方案
        """
        logger.info(root_type)
        root_cause = RootCause(
            rc_id=f"RootCause_{uuid.uuid4().hex}",
            rc_type=root_type,
        )
        solution = Solution(
            sol_id=f"Solution_{uuid.uuid4().hex}", content=solution_content
        )
        clue_ids = []
        analysis_ids = []
        for clue_name in clues:
            entity = self.clue_analysis_map.get(clue_name)
            if entity:
                clue_ids.append(entity.output_clue)
                analysis_ids.append(entity.analysis_id)
        root_cause.related_clue_ids = clue_ids
        root_cause.related_ana_ids = analysis_ids
        # 建立实体
        self.cli.create_node(root_cause)
        solution.based_on_rc_id = root_cause.rc_id
        self.cli.create_node(solution)
        # 建立关系
        self.cli.create_relation(
            LEADS_TO_SOLUTION(from_id=root_cause.rc_id, to_id=solution.sol_id)
        )
        logger.info(clue_ids)
        for clue_id in clue_ids:
            self.cli.create_relation(
                EVIDENCES_CAUSE(from_id=clue_id, to_id=root_cause.rc_id)
            )

    def _save_analyze_next_step(
        self,
        analysis_ids: List[str],
        condition: str,
        priority: int = 0,
        step_type: str = "IN_SCENE",
    ):
        """
        下一步
        """
        next_step_entity = NextStep(
            step_id=f"NextStep_{uuid.uuid4().hex}",
            step_type=step_type,
            target_id=step_type,
            conditions=condition,
            priority=priority,
        )
        self.cli.create_node(next_step_entity)
        for analysis_id in analysis_ids:
            self.cli.create_relation(
                TRIGGERS_STEP(from_id=analysis_id, to_id=next_step_entity.step_id)
            )

        return next_step_entity.step_id

    def _save_next_step_cmd(self, step_id: str, cmd_id: str):
        """
        下一步和命令
        """
        # 建立关系
        self.cli.create_relation(IN_SCENE_FLOW(from_id=step_id, to_id=cmd_id))

    def _save_next_step_module(self, step_id: str, module_id: str):
        """
        下一步和命令
        """
        # 建立关系
        self.cli.create_relation(CROSS_SCENE_FLOW(from_id=step_id, to_id=module_id))

    def save_module_cmd_result_clue(self, module_id, cmd: KdCommand):
        """
        保存 模块 cmd result clue 关系
        """
        cmd_id = self._save_module_cmd(module_id, cmd)
        result_id = self._save_cmd_result(cmd_id, cmd)
        clue_analysis_map = self._save_result_analyze_clue(
            module_id, result_id, cmd.clue_dict
        )
        return cmd_id, result_id, clue_analysis_map

    def automatic(self, bsod_id: str):
        """
        处理场景 automatic
        :return:
        """
        logger.info("1.Automatic")
        module_id = self.create_module_entity(BsodModulesType.Automatic)
        self._save_bsod_module(bsod_id, module_id)
        cmd = KdAnalyzeV(self.executor)
        cmd.clue_dict = {
            BsodClueType.Bugcheck_Analysis.value: "",
            BsodClueType.BUGCHECK_CODE.value: "",
            BsodClueType.BUGCHECK_P1.value: "",
            BsodClueType.BUGCHECK_P2.value: "",
            BsodClueType.BUGCHECK_P3.value: "",
            BsodClueType.BUGCHECK_P4.value: "",
            BsodClueType.FAILURE_BUCKET_ID.value: "",
            BsodClueType.MODULE_NAME.value: "",
            BsodClueType.DISK_HARDWARE_ERROR_Status.value: "",
            BsodClueType.Conext_Memory_Corruption_Status.value: "",
            BsodClueType.Stack_Memory_Operation_Status.value: "",
            BsodClueType.Memory_Status_Abnormal.value: "",
            BsodClueType.STACK_TEXT.value: "",
        }
        self.save_module_cmd_result_clue(module_id, cmd)

    def sysinfo(self, bsod_id: str):
        """
        处理场景 automatic
        :param bsod_id:
        :return:
        """
        logger.info("2.Sysinfo")
        module_id = self.create_module_entity(BsodModulesType.Sysinfo)
        self._save_bsod_module(bsod_id, module_id)

        cmd = KdVerTarget(self.executor)
        cmd.clue_dict = {
            BsodClueType.vertarget_Context.value: "",
            BsodClueType.OS_Version_ID.value: "",
        }
        self.save_module_cmd_result_clue(module_id, cmd)

        cmd = KdSysInfoCpuInfo(self.executor)
        cmd.clue_dict = {BsodClueType.cpuinfo_Context.value: ""}
        self.save_module_cmd_result_clue(module_id, cmd)

        cmd = KdSysInfoCpuMicrocode(self.executor)
        cmd.clue_dict = {BsodClueType.cpumicrocode_context.value: ""}
        self.save_module_cmd_result_clue(module_id, cmd)

        cmd = KdSysInfoCpuSpeed(self.executor)
        cmd.clue_dict = {
            BsodClueType.cpuspeed_context.value: "",
            BsodClueType.CPUID.value: "",
            BsodClueType.Intel_Platform_Status.value: "",
            BsodClueType.AMD_Platform_Status.value: "",
        }
        self.save_module_cmd_result_clue(module_id, cmd)

        cmd = KdSysInfoCpuSmbios(self.executor)
        cmd.clue_dict = {BsodClueType.smbios_context.value: ""}
        self.save_module_cmd_result_clue(module_id, cmd)

    def process(self, bsod_id: str):
        """
        场景 Process
        :param bsod_id:
        :return:
        """
        logger.info("4.Process")
        module_id = self.create_module_entity(BsodModulesType.Process)
        self._save_bsod_module(bsod_id, module_id)

        cmd = KdVm(self.executor)
        cmd.clue_dict = {BsodClueType.VM_Context.value: ""}
        self.save_module_cmd_result_clue(module_id, cmd)

    def storage(self, bsod_id: str):
        """
        场景 Storage
        :param bsod_id:
        :return:
        """
        logger.info("5.Storage")
        module_id = self.create_module_entity(BsodModulesType.Storage)
        self._save_bsod_module(bsod_id, module_id)

        # 一级节点
        cmd = KdLoadStorage(self.executor)
        cmd.clue_dict = {"KdLoadStorage_default_clue": ""}
        _, _, KdLoadStorage_clue_analysis_map = self.save_module_cmd_result_clue(
            module_id, cmd
        )

        # 加入nextStep节点
        frist_next_step_id = self._save_analyze_next_step(
            [KdLoadStorage_clue_analysis_map["KdLoadStorage_default_clue"].analysis_id],
            "#{KdLoadStorage_default_clue}==1",
        )

        # 二级节点
        cmd = KdStorClass(self.executor)
        cmd.level = 2
        cmd.clue_dict = {
            BsodClueType.Storclass_FDO1_address.value: "",
            BsodClueType.Storclass_FDO1_DeviceID.value: "",
        }
        cmd_id, _, KdStorClass_clue_analysis_map = self.save_module_cmd_result_clue(
            module_id, cmd
        )
        # 创建frist_next_step_id节点与命令连接
        self._save_next_step_cmd(frist_next_step_id, cmd_id)

        # 加入nextStep节点
        KdStorClass_second_next_step_id = self._save_analyze_next_step(
            [
                KdStorClass_clue_analysis_map[
                    BsodClueType.Storclass_FDO1_address.value
                ].analysis_id
            ],
            "#{Storclass_FDO1_address} is not None and #{Storclass_FDO1_address} != ''",
        )

        # 三级节点
        # 此命令是否依赖于 KdStorClass 命令的线索
        cmd = KdStorageStorClass(
            self.executor,
            "!storagekd.storclass #{Storclass_FDO1_address} 2",
        )
        cmd.level = 3
        cmd.clue_dict = {
            BsodClueType.Storclass_FDO1_Context.value: "",
            BsodClueType.Storclass_FDO1_Failed_Requests_Status.value: "",
        }
        cmd_id, _, _ = self.save_module_cmd_result_clue(module_id, cmd)
        # 创建KdStorClass_second_next_step_id节点与命令连接
        self._save_next_step_cmd(KdStorClass_second_next_step_id, cmd_id)

        # 二级节点
        cmd = KdStoradapter(self.executor)
        cmd.clue_dict = {
            "storadapter_adapter1_driver": "",
            "storadapter_adapter2_driver": "",
            "storadapter_adapter1_address": "",
            "storadapter_adapter2_address": "",
        }
        cmd.level = 2
        cmd_id, _, KdStoradapter_clue_analysis_map = self.save_module_cmd_result_clue(
            module_id, cmd
        )
        # 创建frist_next_step_id节点与命令连接
        self._save_next_step_cmd(frist_next_step_id, cmd_id)

        # 加入nextStep节点
        KdStoradapter_second_next_step_id_1 = self._save_analyze_next_step(
            [
                KdStoradapter_clue_analysis_map[
                    "storadapter_adapter1_address"
                ].analysis_id
            ],
            "#{storadapter_adapter1_driver} is not None and #{storadapter_adapter1_driver} != ''",
        )
        KdStoradapter_second_next_step_id_2 = self._save_analyze_next_step(
            [
                KdStoradapter_clue_analysis_map[
                    "storadapter_adapter2_address"
                ].analysis_id
            ],
            "#{storadapter_adapter2_address} is not None and #{storadapter_adapter2_address} != ''",
        )

        # 三级节点
        # 此命令是否执行依赖于 KdStoradapter命令
        cmd = KdStoradapter1(
            self.executor,
            "!storadapter #{storadapter_adapter1_address}",
        )
        cmd.level = 3
        cmd.clue_dict = {
            "storadapter_adapter1_Context": "",
            "storadapter_adapter1_SurpriseRemoval_Status": "",
            "storadapter_storunit1_address": "",
            "storadapter_storunit2_address": "",
        }
        cmd_id, _, KdStoradapter1_clue_analysis_map = self.save_module_cmd_result_clue(
            module_id, cmd
        )
        # 创建KdStoradapter_second_next_step_id节点与命令连接
        self._save_next_step_cmd(KdStoradapter_second_next_step_id_1, cmd_id)

        # 加入nextStep节点
        KdStoradapter1_second_next_step_id_1 = self._save_analyze_next_step(
            [
                KdStoradapter1_clue_analysis_map[
                    "storadapter_storunit1_address"
                ].analysis_id
            ],
            "#{storadapter_storunit1_address} is not None and #{storadapter_storunit1_address} != ''",
        )
        KdStoradapter1_second_next_step_id_2 = self._save_analyze_next_step(
            [
                KdStoradapter1_clue_analysis_map[
                    "storadapter_storunit2_address"
                ].analysis_id
            ],
            "#{storadapter_storunit2_address} is not None and #{storadapter_storunit2_address} != ''",
        )

        # 三级节点
        # 此命令是否执行依赖于 KdStoradapter命令
        cmd = KdStoradapter2(
            self.executor,
            "!storadapter #{storadapter_adapter2_address}",
        )
        cmd.level = 3
        cmd.clue_dict = {
            "storadapter_adapter1_driver": "",
            "storadapter_adapter2_driver": "",
            "storadapter_adapter1_address": "",
            "storadapter_adapter2_address": "",
        }
        cmd_id, _, _ = self.save_module_cmd_result_clue(module_id, cmd)
        # 创建KdStoradapter_second_next_step_id节点与命令连接
        self._save_next_step_cmd(KdStoradapter_second_next_step_id_2, cmd_id)

        # 四级节点
        cmd = KdStorUnit1(
            self.executor,
            "!storunit #{storadapter_storunit1_address}",
        )
        cmd.level = 4
        cmd.clue_dict = {
            "storadapter_storunit1_context": "",
            "storadapter_storunit1_Outstanding_IRP_Context": "",
            "storadapter_storunit1_Outstanding_IRP_Status": "",
        }
        cmd_id, _, _ = self.save_module_cmd_result_clue(module_id, cmd)
        # 创建KdStoradapter1_second_next_step_id_1节点与命令连接
        self._save_next_step_cmd(KdStoradapter1_second_next_step_id_1, cmd_id)

        # 四级节点
        cmd = KdStorUnit2(
            self.executor,
            f"!storunit {self.result.get('storadapter_storunit2_address')}",
        )
        cmd.level = 4
        cmd.clue_dict = {"storadapter_storunit2_context": ""}
        cmd_id, _, _ = self.save_module_cmd_result_clue(module_id, cmd)
        # 创建KdStoradapter1_second_next_step_id_2节点与命令连接
        self._save_next_step_cmd(KdStoradapter1_second_next_step_id_2, cmd_id)

        DISK_HARDWARE_ERROR_Status = self.result.get("DISK_HARDWARE_ERROR_Status", None)
        storadapter_adapter1_SurpriseRemoval_Status = self.result.get(
            "storadapter_adapter1_SurpriseRemoval_Status", None
        )
        Storclass_FDO1_Failed_Requests_Status = self.result.get(
            "Storclass_FDO1_Failed_Requests_Status", None
        )
        storadapter_storunit1_Outstanding_IRP_Status = self.result.get(
            "storadapter_storunit1_Outstanding_IRP_Status", None
        )

        check_point = False
        if DISK_HARDWARE_ERROR_Status and DISK_HARDWARE_ERROR_Status == 1:
            check_point = True
        if (
            storadapter_adapter1_SurpriseRemoval_Status
            and storadapter_adapter1_SurpriseRemoval_Status == 1
        ):
            check_point = True
        if (
            Storclass_FDO1_Failed_Requests_Status
            and Storclass_FDO1_Failed_Requests_Status == 1
        ):
            check_point = True
        if (
            storadapter_storunit1_Outstanding_IRP_Status
            and storadapter_storunit1_Outstanding_IRP_Status == 1
        ):
            check_point = True

        Disk_Status_Abnormal = 0
        if check_point:
            Disk_Status_Abnormal = 1
        self.result["Disk_Status_Abnormal"] = Disk_Status_Abnormal

        return

    def pnp(self, bsod_id: str):
        """
        场景 Pnp
        :param bsod_id:
        :return:
        """
        logger.info("6.PnP")
        module_id = self.create_module_entity(BsodModulesType.PnP)
        self._save_bsod_module(bsod_id, module_id)

        # 一级命令
        cmd = KdPnpTriage(self.executor)
        cmd.clue_dict = {
            "Locks_thread_context": "",
            "blocked_IRP_address": "",
            "blocked_IRP_address_status": "",
        }

        cmd_id, _, KdPnpTriage_clue_analysis_map = self.save_module_cmd_result_clue(
            module_id, cmd
        )
        # 加入nextStep节点
        KdPnpTriage_next_step_id = self._save_analyze_next_step(
            [KdPnpTriage_clue_analysis_map["blocked_IRP_address"].analysis_id],
            "#{blocked_IRP_address} is not None and #{blocked_IRP_address} != ''",
        )

        # 二级命令
        cmd = KdIrp(self.executor, content="!irp #{blocked_IRP_address}")
        cmd.clue_dict = {
            "blocked_irp_context": "",
            "blocked_IRP_driver": "",
            "blocked_device_Address": "",
        }
        cmd.level = 2
        cmd_id, _, KdIrp_clue_analysis_map = self.save_module_cmd_result_clue(
            module_id, cmd
        )
        # 创建KdPnpTriage_next_step_id节点与命令连接
        self._save_next_step_cmd(KdPnpTriage_next_step_id, cmd_id)
        # 加入nextStep节点
        KdIrp_next_step_id = self._save_analyze_next_step(
            [KdIrp_clue_analysis_map["blocked_device_Address"].analysis_id],
            "#{blocked_device_Address} is not None and #{blocked_device_Address} != ''",
        )

        # 三级命令
        cmd = KdDevstack(
            self.executor,
            content="!devstack #{blocked_device_Address}",
        )
        cmd.level = 3
        cmd.clue_dict = {
            "blocked_device_Context": "",
            "blocked_device_ServiceName": "",
            "blocked_device_DeviceInst": "",
            "blocked_device_DevExta_address": "",
            "BSOD_Suspicious_Device": "",
        }
        cmd_id, _, _ = self.save_module_cmd_result_clue(module_id, cmd)
        # 创建KdIrp_next_step_id节点与命令连接
        self._save_next_step_cmd(KdIrp_next_step_id, cmd_id)

        # 一级命令
        cmd = KdDevnode1(self.executor)
        cmd.level = 1
        self.save_module_cmd_result_clue(module_id, cmd)

    def acpi(self, bsod_id: str):
        """
        场景 ACPI
        :param bsod_id:
        :return:
        """
        logger.info("7.ACPI")

        key_clues = [
            BsodClueType.BUGCHECK_CODE.value,
            BsodClueType.BUGCHECK_P1.value,
        ]
        analysis_ids = []
        for key_clue in key_clues:
            analysis_entity = self.clue_analysis_map.get(key_clue)
            if analysis_entity:
                analysis_ids.append(analysis_entity.analysis_id)

        # 不同模块之间的跳转
        next_step_id = self._save_analyze_next_step(
            analysis_ids,
            "#{BUGCHECK_CODE} == '9f' and #{BSOD_Suspicious_Driver} and #{BSOD_Suspicious_Driver} == 'ACPI' or #{MODULE_NAME} == 'ACPI'",
            step_type="CROSS_SCENE",
        )

        module_id = self.create_module_entity(BsodModulesType.ACPI)
        # 建立与next_step的连接
        self._save_next_step_module(next_step_id, module_id)

        cmd = KdAmliLc(self.executor)
        cmd.clue_dict = {
            "ACPI_Method_Status": "",
            "ACPI_Method_Address": "",
            "ACPI_Method_Object": "",
            "ACPI_Status_Abnormal": "",
        }
        cmd_id, _, analysis_map = self.save_module_cmd_result_clue(module_id, cmd)

        cmd_id, _, KdThread_clue_analysis_map = self.save_module_cmd_result_clue(
            module_id, cmd
        )
        # 加入nextStep节点
        next_step_id = self._save_analyze_next_step(
            [analysis_map["ACPI_Method_Status"].analysis_id],
            "#{ACPI_Method_Status} is not None and #{ACPI_Method_Status} == 1",
        )

        # 二级命令
        cmd = KdAmliR(self.executor, content="!amli r #{ACPI_Method_Address}")
        cmd.clue_dict = {
            "ACPI_Method_AMLPointer": "",
        }
        cmd.level = 2
        cmd_id, _, _ = self.save_module_cmd_result_clue(module_id, cmd)
        # 连接 next_step_id 与 KdAmliR
        self._save_next_step_cmd(next_step_id, cmd_id)

    def ndis(self, bsod_id: str):
        """
        场景 NDIS
        :param bsod_id:
        :return:
        """
        logger.info("8. NDIS")
        module_id = self.create_module_entity(BsodModulesType.NDIS)
        self._save_bsod_module(bsod_id, module_id)
        # 一级命令
        cmd = KdLoadNdiskd(self.executor)
        cmd.clue_dict = {"KdLoadNdiskd_default_clue": ""}
        _, _, KdLoadNdiskd_clue_analysis_map = self.save_module_cmd_result_clue(
            module_id, cmd
        )
        # 加入nextStep节点
        KdLoadNdiskd_next_step_id = self._save_analyze_next_step(
            [KdLoadNdiskd_clue_analysis_map["KdLoadNdiskd_default_clue"].analysis_id],
            "#{KdLoadNdiskd_default_clue}==1",
        )
        # 二级命令
        cmd = KdNdiskdOid(self.executor)
        cmd.level = 2
        cmd.clue_dict = {
            "Ndis_netadapter1_address": "",
            "Ndis_netadapter1_name": "",
            "Ndis_netadapter2_address": "",
            "Ndis_netadapter2_name": "",
            "NDIS_OID_Pending_Status": "",
            "NDIS_OID_Context": "",
        }
        cmd_id, _, KdNdiskdOid_clue_analysis_map = self.save_module_cmd_result_clue(
            module_id, cmd
        )
        # 创建KdLoadNdiskd_next_step_id节点与命令连接
        self._save_next_step_cmd(KdLoadNdiskd_next_step_id, cmd_id)
        # 加入nextStep节点
        KdNdiskdOid_next_step_id_1 = self._save_analyze_next_step(
            [KdNdiskdOid_clue_analysis_map["Ndis_netadapter1_address"].analysis_id],
            "#{Ndis_netadapter1_address} is not None and #{Ndis_netadapter1_address} != ''",
        )
        KdNdiskdOid_next_step_id_2 = self._save_analyze_next_step(
            [KdNdiskdOid_clue_analysis_map["Ndis_netadapter1_address"].analysis_id],
            "#{Ndis_netadapter2_address} is not None and #{Ndis_netadapter2_address} != ''",
        )

        # 三级命令
        cmd = KdNdiskdNetAdapter1(
            self.executor,
            content="!ndiskd.netadapter #{Ndis_netadapter1_address}",
        )
        cmd.clue_dict = {"NDIS_netadapter1_Context": ""}
        cmd.level = 3
        cmd_id, _, _ = self.save_module_cmd_result_clue(module_id, cmd)
        # 创建KdNdiskdOid_next_step_id_1节点与命令连接
        self._save_next_step_cmd(KdNdiskdOid_next_step_id_1, cmd_id)

        # 三级命令
        cmd = KdNdiskdNetAdapter2(
            self.executor,
            content="!ndiskd.netadapter #{Ndis_netadapter2_address}",
        )
        cmd.clue_dict = {"NDIS_netadapter2_Context": ""}
        cmd.level = 3
        cmd_id, _, _ = self.save_module_cmd_result_clue(module_id, cmd)
        # 创建KdNdiskdOid_next_step_id_1节点与命令连接
        self._save_next_step_cmd(KdNdiskdOid_next_step_id_2, cmd_id)

    def usb(self, bsod_id: str):
        """
        场景 USB
        :param bsod_id:
        :return:
        """
        logger.info("9.USB")
        module_id = self.create_module_entity(BsodModulesType.USB)
        self._save_bsod_module(bsod_id, module_id)
        # 一级命名
        cmd = KdUsbLoad(self.executor)
        cmd.clue_dict = {"KdUsbLoad_default_clue": ""}
        _, _, KdUsbLoad_clue_analysis_map = self.save_module_cmd_result_clue(
            module_id, cmd
        )
        # 加入nextStep节点
        KdLoadNdiskd_next_step_id = self._save_analyze_next_step(
            [KdUsbLoad_clue_analysis_map["KdUsbLoad_default_clue"].analysis_id],
            "#{KdUsbLoad_default_clue}==1",
        )
        # 二级命令
        cmd = KbUsbTree(self.executor)
        cmd.level = 2
        cmd.clue_dict = {"usb_tree_Context": ""}
        cmd_id, _, _ = self.save_module_cmd_result_clue(module_id, cmd)
        # 创建KdLoadNdiskd_next_step_id节点与命令连接
        self._save_next_step_cmd(KdLoadNdiskd_next_step_id, cmd_id)

    def whea_0x123(self, bsod_id: str):
        """
        场景 WHEA_0x124
        :param bsod_id:
        :return:
        """
        logger.info("10.WHEA_0x124")
        key_clues = [
            BsodClueType.BUGCHECK_CODE.value,
        ]
        analysis_ids = []
        for key_clue in key_clues:
            analysis_entity = self.clue_analysis_map.get(key_clue)
            if analysis_entity:
                analysis_ids.append(analysis_entity.analysis_id)
        next_step_id = self._save_analyze_next_step(
            analysis_ids, "#{BUGCHECK_CODE} == '124'", step_type="CROSS_SCENE"
        )

        module_id = self.create_module_entity(BsodModulesType.WHEA_0x124)
        # 连接next_step与 module
        self._save_next_step_module(next_step_id, module_id)

        cmd = KdErrrec(self.executor, content="!errrec #{BUGCHECK_P2}")
        cmd.clue_dict = {
            "WHEA_ERROR_RECORD_Context": "",
            "WHEA_ERROR_RECORD_Type": "",
            "BSOD_Suspicious_Device": "",
            "CPU_Status_Abnormal": "",
        }
        cmd_id, _, _ = self.save_module_cmd_result_clue(module_id, cmd)

        cmd = KdWhea(self.executor)
        cmd.clue_dict = {"WHEA_Context": ""}
        cmd_id, _, _ = self.save_module_cmd_result_clue(module_id, cmd)

    def power_0x9f_3(self, bsod_id: str):
        """
        场景 Power_0x9f_3
        :param bsod_id:
        :return:
        """
        logger.info("11.Power_0x9f_3")
        key_clues = [
            BsodClueType.BUGCHECK_CODE.value,
            BsodClueType.BUGCHECK_P1.value,
        ]
        analysis_ids = []
        for key_clue in key_clues:
            analysis_entity = self.clue_analysis_map.get(key_clue)
            if analysis_entity:
                analysis_ids.append(analysis_entity.analysis_id)
        next_step_id = self._save_analyze_next_step(
            analysis_ids,
            "#{BUGCHECK_CODE} == '9f' and #{BUGCHECK_P1} == '3'",
            step_type="CROSS_SCENE",
        )
        # 连接next_step 与 module
        module_id = self.create_module_entity(BsodModulesType.Power_0x9f_3)
        self._save_next_step_module(next_step_id, module_id)

        self.result["The Power Management Status Abnormal"] = 1

        # 一级命令
        cmd = KdDevstack(self.executor, content="!devstack #{BUGCHECK_P2}")
        cmd.clue_dict = {
            "blocked_device_Context": "",
            "blocked_device_ServiceName": "",
            "blocked_device_DeviceInst": "",
            "blocked_device_DevExta_address": "",
            "BSOD_Suspicious_Device": "",
        }
        self.save_module_cmd_result_clue(module_id, cmd)

        # 一级命令
        cmd = KdIrp(self.executor, content="!irp #{BUGCHECK_P4}")
        cmd.clue_dict = {
            "blocked_irp_context": "",
            "blocked_IRP_driver": "",
            "blocked_device_Address": "",
        }
        self.save_module_cmd_result_clue(module_id, cmd)

        # 一级命令
        cmd = KdPowerTriage(self.executor)
        cmd.clue_dict = {
            "System_State_Context": "",
            "Device_State_Context": "",
            "BSOD_Suspicious_Driver": "",
            "blocked_device_ServiceName": "",
            "blocked_device_DeviceInst": "",
        }
        self.save_module_cmd_result_clue(module_id, cmd)

    def power_0x9f_4(self, bsod_id: str):
        """
        场景 Power_0x9f_4
        :param bsod_id:
        :return:
        """
        logger.info("12.Power_0x9f_4")
        key_clues = [
            BsodClueType.BUGCHECK_CODE.value,
            BsodClueType.BUGCHECK_P1.value,
        ]
        analysis_ids = []
        for key_clue in key_clues:
            analysis_entity = self.clue_analysis_map.get(key_clue)
            if analysis_entity:
                analysis_ids.append(analysis_entity.analysis_id)
        next_step_id = self._save_analyze_next_step(
            analysis_ids,
            "#{BUGCHECK_CODE} == '9f' and #{BUGCHECK_P1} == '4'",
            step_type="CROSS_SCENE",
        )
        module_id = self.create_module_entity(BsodModulesType.Power_0x9f_4)
        self._save_next_step_module(next_step_id, module_id)

        self.result["The Power Management Status Abnormal"] = 1
        self.result["blocked_thread_Address"] = self.result.get("BUGCHECK_P3")

        # 一级命令
        cmd = KdThread(
            self.executor,
            content="!thread #{blocked_thread_Address}",
        )
        cmd.clue_dict = {
            "Locks_thread_context": "",
            "blocked_IRP_address": "",
            "blocked_IRP_address_status": "",
            "nt!PopFxActivateDevice_Status": "",
            "nt!PopFxActivateDevice_frameNo": "",
        }
        cmd_id, _, KdThread_clue_analysis_map = self.save_module_cmd_result_clue(
            module_id, cmd
        )
        # 加入nextStep节点
        KdThread_next_step_id = self._save_analyze_next_step(
            [KdThread_clue_analysis_map["blocked_IRP_address"].analysis_id],
            "#{blocked_IRP_address} is not None and #{blocked_IRP_address} != ''",
        )

        # 二级命令
        cmd = KdIrp(self.executor, content="!irp #{blocked_IRP_address}")
        cmd.clue_dict = {
            "blocked_irp_context": "",
            "blocked_IRP_driver": "",
            "blocked_device_Address": "",
        }
        cmd.level = 2
        cmd_id, _, KdIrp_clue_analysis_map = self.save_module_cmd_result_clue(
            module_id, cmd
        )
        # 连接 KdThread_next_step_id 与 KdIrp
        self._save_next_step_cmd(KdThread_next_step_id, cmd_id)
        # 加入nextStep节点
        KdIrp_next_step_id = self._save_analyze_next_step(
            [KdIrp_clue_analysis_map["blocked_device_Address"].analysis_id],
            "#{blocked_device_Address} is not None and #{blocked_device_Address} != ''",
        )

        # 三级命令
        cmd = KdDevstack(
            self.executor,
            content="!devstack #{blocked_device_Address}",
        )
        cmd.level = 3
        cmd.clue_dict = {
            "blocked_device_Context": "",
            "blocked_device_ServiceName": "",
            "blocked_device_DeviceInst": "",
            "blocked_device_DevExta_address": "",
            "BSOD_Suspicious_Device": "",
        }
        cmd_id, _, _ = self.save_module_cmd_result_clue(module_id, cmd)
        # 连接 KdIrp_next_step_id 与 KdDevstack
        self._save_next_step_cmd(KdIrp_next_step_id, cmd_id)

        # 二级命令
        cmd = KdPowerTriage(self.executor)
        cmd_id, _, _ = self.save_module_cmd_result_clue(module_id, cmd)
        # 连接 KdThread_next_step_id 与 KdIrp
        self._save_next_step_cmd(KdThread_next_step_id, cmd_id)

    def dpc_0x133(self, bsod_id: str):
        """
        场景 DPC_0x133
        :param bsod_id:
        :return:
        """
        logger.info("13.DPC_0x133")
        key_clues = [
            BsodClueType.BUGCHECK_CODE.value,
        ]
        analysis_ids = []
        for key_clue in key_clues:
            analysis_entity = self.clue_analysis_map.get(key_clue)
            if analysis_entity:
                analysis_ids.append(analysis_entity.analysis_id)
        next_step_id = self._save_analyze_next_step(
            analysis_ids, "#{BUGCHECK_CODE} == '133'", step_type="CROSS_SCENE"
        )

        module_id = self.create_module_entity(BsodModulesType.DPC_0x133)
        # 连接next_step与module
        self._save_next_step_module(next_step_id, module_id)

        self.result["BSOD_Suspicious_Driver"] = self.result.get("MODULE_NAME")
        # 一级命令
        cmd = KdSwd(self.executor, "#{BUGCHECK_P1}")
        cmd.clue_dict = {
            "swd_DPCTimeout_Context": "",
            "swd_DPCTimeout_CPU": "",
        }
        cmd_id, _, KdSwd_clue_analysis_map = self.save_module_cmd_result_clue(
            module_id, cmd
        )
        # 加入nextStep节点
        KdSwd_next_step_id = self._save_analyze_next_step(
            [KdSwd_clue_analysis_map["swd_DPCTimeout_CPU"].analysis_id],
            "#{swd_DPCTimeout_CPU} is not None and #{swd_DPCTimeout_CPU} != ''",
        )

        # 二级命令
        cmd = KdthreadContext(self.executor, content="~#{swd_DPCTimeout_CPU}")
        cmd.level = 2
        cmd.clue_dict = {"thread_Context": ""}
        cmd_id, _, _ = self.save_module_cmd_result_clue(module_id, cmd)
        self._save_next_step_cmd(KdSwd_next_step_id, cmd_id)
        # 二级命令
        cmd = KdThreadOnly(self.executor)
        cmd.level = 2
        cmd.clue_dict = {"thread_Context": ""}
        cmd_id, _, _ = self.save_module_cmd_result_clue(module_id, cmd)
        self._save_next_step_cmd(KdSwd_next_step_id, cmd_id)

        # 一级命令
        cmd = KdRunning(self.executor)
        cmd.clue_dict = {"running_Context": ""}
        self.save_module_cmd_result_clue(module_id, cmd)

    def locks_0xe2(self, bsod_id: str):
        """
        场景 locks_0xE2
        :param bsod_id:
        :return:
        """
        logger.info("14.locks_0xE2")
        key_clues = [
            BsodClueType.BUGCHECK_CODE.value,
        ]
        analysis_ids = []
        for key_clue in key_clues:
            analysis_entity = self.clue_analysis_map.get(key_clue)
            if analysis_entity:
                analysis_ids.append(analysis_entity.analysis_id)
        next_step_id = self._save_analyze_next_step(
            analysis_ids, "#{BUGCHECK_CODE} == 'e2'", step_type="CROSS_SCENE"
        )

        module_id = self.create_module_entity(BsodModulesType.Locks_0xE2)
        self._save_next_step_module(next_step_id, module_id)

        # 一级命令
        cmd = KDLock(self.executor)
        cmd.clue_dict = {
            "Locks_Context": "",
            "Locks_thread_Address": "",
            "blocked_thread_Address": "",
            "Locks_thread_Status": "",
        }
        _, _, KDLock_clue_analysis_map = self.save_module_cmd_result_clue(
            module_id, cmd
        )
        # 加入nextStep节点
        KDLock_next_step_id = self._save_analyze_next_step(
            [KDLock_clue_analysis_map["Locks_thread_Address"].analysis_id],
            "#{Locks_thread_Address} is not None and #{Locks_thread_Address} != ''",
        )

        # 二级命令
        cmd = KdThread(self.executor, content="!thread #{Locks_thread_Address}")
        cmd.level = 2
        cmd.clue_dict = {
            "Locks_thread_context": "",
            "blocked_IRP_address": "",
            "blocked_IRP_address_status": "",
            "nt!PopFxActivateDevice_Status": "",
            "nt!PopFxActivateDevice_frameNo": "",
        }
        cmd_id, _, KdThread_clue_analysis_map = self.save_module_cmd_result_clue(
            module_id, cmd
        )
        self._save_next_step_cmd(KDLock_next_step_id, cmd_id)
        # 加入nextStep节点
        KdThread_next_step_id = self._save_analyze_next_step(
            [KdThread_clue_analysis_map["blocked_IRP_address"].analysis_id],
            "#{blocked_IRP_address} is not None and #{blocked_IRP_address} != ''",
        )

        # 三级命令
        cmd = KdIrp(self.executor, content="!irp #{blocked_IRP_address}")
        cmd.level = 3
        cmd.clue_dict = {
            "blocked_irp_context": "",
            "blocked_IRP_driver": "",
            "blocked_device_Address": "",
        }
        cmd_id, _, KdIrp_clue_analysis_map = self.save_module_cmd_result_clue(
            module_id, cmd
        )
        self._save_next_step_cmd(KdThread_next_step_id, cmd_id)
        # 加入nextStep节点
        KdIrp_next_step_id = self._save_analyze_next_step(
            [KdIrp_clue_analysis_map["blocked_device_Address"].analysis_id],
            "#{blocked_device_Address} is not None and #{blocked_device_Address} != ''",
        )

        # 四级命令
        cmd = KdDevstack(
            self.executor,
            content="!devstack #{blocked_device_Address}",
        )
        cmd.clue_dict = {
            "blocked_device_Context": "",
            "blocked_device_ServiceName": "",
            "blocked_device_DeviceInst": "",
            "blocked_device_DevExta_address": "",
            "BSOD_Suspicious_Device": "",
        }
        cmd.level = 4
        cmd_id, _, _ = self.save_module_cmd_result_clue(module_id, cmd)
        self._save_next_step_cmd(KdIrp_next_step_id, cmd_id)

        # 一级命令
        cmd = KdPowerTriage(self.executor)
        cmd_id, _, _ = self.save_module_cmd_result_clue(module_id, cmd)

    def device_root_cause(self):
        """
        设备根因
        """
        # if (
        #     self.result.get("Intel_Platform_Status", 0) == 1
        #     and self.result.get("CPU_Status_Abnormal", 0) == 1
        # ):
        # Intel CPU	Intel CPU BSOD Pre-Debug List
        self._save_root_cause_solution(
            ["Intel_Platform_Status", "CPU_Status_Abnormal"],
            "Intel CPU",
            "Intel CPU BSOD Pre-Debug List",
        )

        # if (
        #     self.result.get("AMD_Platform_Status", 0) == 1
        #     and self.result.get("CPU_Status_Abnormal", 0) == 1
        # ):
        # AMD CPU	AMD CPU BSOD Pre-Debug List
        self._save_root_cause_solution(
            ["AMD_Platform_Status", "CPU_Status_Abnormal"],
            "AMD CPU",
            "AMD CPU BSOD Pre-Debug List",
        )

        # if (
        #     self.result.get("Intel_Platform_Status", 0) == 1
        #     and self.result.get("Memory_Status_Abnormal", 0) == 1
        # ):
        # Intel Memory	Intel Memory BSOD Pre-Debug List
        self._save_root_cause_solution(
            ["Intel_Platform_Status", "Memory_Status_Abnormal"],
            "Intel Memory",
            "Intel Memory BSOD Pre-Debug List",
        )

        # if (
        #     self.result.get("AMD_Platform_Status", 0) == 1
        #     and self.result.get("Memory_Status_Abnormal", 0) == 1
        # ):
        # AMD Memory	AMD Memory BSOD Pre-Debug List
        self._save_root_cause_solution(
            ["AMD_Platform_Status", "Memory_Status_Abnormal"],
            "AMD Memory",
            "AMD Memory BSOD Pre-Debug List",
        )

        # if self.result.get("Disk_Status_Abnormal", 0) == 1:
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

        # if self.result.get("Intel_Platform_Status", 0) == 1:
        # Intel Platform	3rd Common BSOD Pre-Debug List
        self._save_root_cause_solution(
            ["Intel_Platform_Status", ""],
            "Intel Platform",
            "3rd Common BSOD Pre-Debug List",
        )

        # if self.result.get("AMD_Platform_Status", 0) == 1:
        # AMD Platform	3rd Common BSOD Pre-Debug List
        self._save_root_cause_solution(
            ["AMD_Platform_Status"],
            "AMD Platform",
            "3rd Common BSOD Pre-Debug List",
        )

        # if self.result.get("ACPI_Status_Abnormal", 0) == 1:
        # ACPI	Intel CPU BSOD Pre-Debug List
        self._save_root_cause_solution(
            ["ACPI_Status_Abnormal"], "ACPI", "Intel CPU BSOD Pre-Debug List"
        )

        # if self.result.get("OS_Status_Abnormal", 0) == 1:
        # OS	3rd Common BSOD Pre-Debug List
        self._save_root_cause_solution(
            ["OS_Status_Abnormal"], "OS", "3rd Common BSOD Pre-Debug List"
        )

    def driver_root_cause(self):
        """
        驱动根因
        """
        self._save_root_cause_solution(
            ["BSOD_Suspicious_Driver"],
            "BSOD_Suspicious_Driver",
            "BSOD_Suspicious_Driver",
        )

    def run(self):
        bsod_entity = BSOD(
            bsod_id="BSOD_ROOT",
            title="测试流程图",
            description="这是一个测试流程图",
            bound_modules=[i.module_name for i in BsodModulesType],
        )
        self.create_bsod_entity(bsod_entity)
        # 1. Automatic
        self.automatic(bsod_entity.bsod_id)
        # 2. Sysinfo
        self.sysinfo(bsod_entity.bsod_id)
        # 4.Process
        self.process(bsod_entity.bsod_id)
        # 5. Storage
        self.storage(bsod_entity.bsod_id)
        # 6. PnP
        self.pnp(bsod_entity.bsod_id)
        # 7. ACPI
        self.acpi(bsod_entity.bsod_id)
        # 8. NDIS
        self.ndis(bsod_entity.bsod_id)

        # 9. USB
        self.usb(bsod_entity.bsod_id)
        # 10. WHEA_0x124
        self.whea_0x123(bsod_entity.bsod_id)
        # 11. Power_0x9f_3
        self.power_0x9f_3(bsod_entity.bsod_id)
        # 12. Power_0x9f_4
        self.power_0x9f_4(bsod_entity.bsod_id)
        # 13. DPC_0x133
        self.dpc_0x133(bsod_entity.bsod_id)
        # 14. locks_0xE2
        self.locks_0xe2(bsod_entity.bsod_id)

        # 设备相关的根因
        self.device_root_cause()
        # 驱动相关的根因
        self.driver_root_cause()
        return bsod_entity.bsod_id


# =========================
# 3. 示例调用
# =========================
if __name__ == "__main__":
    kd_path = config.get("KD_PATH")
    # dump_path = r"D:\BaiduNetdiskDownload\开发样本_0x133 0 Realtek WLAN NDIS OID\MEMORY.DMP"
    # dump_path = r"D:\BaiduNetdiskDownload\开发样本_0x9f_4_IRP_Intel WLAN\MEMORY.DMP"
    # kd = KdExecutor(kd_path, dump_path)
    if config.get("CLIENT") == "mysql":
        mysql_url = f"mysql+pymysql://{config.get('MYSQL_USER')}:{quote_plus(config.get('MYSQL_PASSWORD'))}@{config.get('MYSQL_HOST')}:{config.get('MYSQL_PORT')}/{config.get('MYSQL_DATABASE')}"
        client = MySQLClient(url=mysql_url, echo=False)

    else:
        client = Neo4jClient(
            uri=config.get("NEO4J_URL"),
            user=config.get("NEO4J_UESR"),
            password=config.get("NEO4J_PASSWORD"),
        )
    # mysql_url = f"mysql+pymysql://{config.get('MYSQL_USER')}:{config.get('MYSQL_PASSWORD')}@{config.get('MYSQL_HOST')}:{config.get('MYSQL_PORT')}/{config.get('MYSQL_DATABASE')}"
    # client = MySQLClient(url=mysql_url, echo=True)
    analyzer = FlowChat(None, client)
    bsod_id = analyzer.run()
    print(bsod_id)
