# -*- coding: utf-8 -*-
# @Date     : 2025/9/29 9:59
# @Author   : q275343119
# @File     : demo.py
# @Description:
import uuid
from datetime import datetime
from typing import List

from app.db.neo4j_cli import Neo4jClient
from app.models.BSOD.entity import (
    BSOD,
    Command,
    Result,
    Clue,
    Analysis,
    NextStep,
    Module,
)
from app.models.BSOD.relation import (
    HAS_MODULE,
    CONTAINS_CMD,
    PRODUCES_RESULT,
    FEEDS_ANALYSIS,
    EXTRACTS_CLUE,
    TRIGGERS_STEP,
    IN_SCENE_FLOW,
)
from app.services.log_analyze.command.kd.amli import KdAmliLc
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
from app.services.log_analyze.common.constants import BsodClueType, BsodModulesType
from app.services.log_analyze.executer.kd import KdExecutor

from app.utils.logger_util import logger
from app.config.config_loader import config


class LogAnalyze:
    """
    日志分析器
    """

    def __init__(self, executor: KdExecutor, cli: Neo4jClient) -> None:
        self.executor = executor
        self.cli = cli
        # 线索字典
        self.result = {i.name: None for i in BsodClueType}
        # 线索和分析的关系字典
        self.clue_analysis_map: dict[str, Analysis] = {}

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
            name=cmd.cmd,
            content=cmd.content,
            module_id=module_id,
        )
        # 创建实体，并建立关系
        self.cli.create_node(cmd_entity)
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

    def _save_analyze_next_step(
        self, analysis_ids: List[str], condition: str, priority: int = 0
    ):
        """
        下一步
        """
        next_step_entity = NextStep(
            step_id=f"NextStep_{uuid.uuid4().hex}",
            step_type="IN_SCENE",  # 写死，假定都是同场景的
            target_id="IN_SCENE",
            condition=condition,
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

    def save_module_cmd_result_clue(self, module_id, cmd: KdCommand):
        """
        保存 模块 cmd result clue 关系
        """
        _, clue_dict = cmd.run()
        self.result.update(clue_dict)

        cmd_id = self._save_module_cmd(module_id, cmd)
        result_id = self._save_cmd_result(cmd_id, cmd)
        self._save_result_analyze_clue(module_id, result_id, clue_dict)
        return cmd_id, result_id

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

    def automatic(self, bsod_id: str):
        """
        处理场景 automatic
        :return:
        """
        logger.info("1.Automatic")
        module_id = self.create_module_entity(BsodModulesType.Automatic)
        self._save_bsod_module(bsod_id, module_id)
        cmd = KdAnalyzeV(self.executor)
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
        self.save_module_cmd_result_clue(module_id, cmd)

        cmd = KdSysInfoCpuInfo(self.executor)
        self.save_module_cmd_result_clue(module_id, cmd)

        cmd = KdSysInfoCpuMicrocode(self.executor)
        self.save_module_cmd_result_clue(module_id, cmd)

        cmd = KdSysInfoCpuSpeed(self.executor)
        self.save_module_cmd_result_clue(module_id, cmd)

        cmd = KdSysInfoCpuSmbios(self.executor)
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

        cmd = KdLoadStorage(self.executor)
        self.save_module_cmd_result_clue(module_id, cmd)

        cmd = KdStorClass(self.executor)
        self.save_module_cmd_result_clue(module_id, cmd)

        if self.result.get("Storclass_FDO1_address"):
            cmd = KdStorageStorClass(
                self.executor,
                f"!storagekd.storclass {self.result.get('Storclass_FDO1_address')} 2",
            )
            self.save_module_cmd_result_clue(module_id, cmd)

        cmd = KdStoradapter(self.executor)
        self.save_module_cmd_result_clue(module_id, cmd)

        if self.result.get("storadapter_adapter1_address"):
            cmd = KdStoradapter1(
                self.executor,
                f"!storadapter {self.result.get('storadapter_adapter1_address')}",
            )
            self.save_module_cmd_result_clue(module_id, cmd)

        if self.result.get("storadapter_adapter2_address"):
            cmd = KdStoradapter2(
                self.executor,
                f"!storadapter {self.result.get('storadapter_adapter2_address')}",
            )
            self.save_module_cmd_result_clue(module_id, cmd)

        if self.result.get("storadapter_storunit1_address"):
            cmd = KdStorUnit1(
                self.executor,
                f"!storunit {self.result.get('storadapter_storunit1_address')}",
            )
            self.save_module_cmd_result_clue(module_id, cmd)

        if self.result.get("storadapter_storunit2_address"):
            cmd = KdStorUnit2(
                self.executor,
                f"!storunit {self.result.get('storadapter_storunit2_address')}",
            )
            self.save_module_cmd_result_clue(module_id, cmd)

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

        cmd = KdPnpTriage(self.executor)
        self.save_module_cmd_result_clue(module_id, cmd)
        if self.result.get("blocked_IRP_address"):
            cmd = KdIrp(
                self.executor, content=f"!irp {self.result.get('blocked_IRP_address')}"
            )
            self.save_module_cmd_result_clue(module_id, cmd)

        if self.result.get("blocked_device_Address"):
            cmd = KdDevstack(
                self.executor,
                content=f"!devstack {self.result.get('blocked_device_Address')}",
            )
            self.save_module_cmd_result_clue(module_id, cmd)

        cmd = KdDevnode1(self.executor)
        self.save_module_cmd_result_clue(module_id, cmd)

    def acpi(self, bsod_id: str):
        """
        场景 ACPI
        :param bsod_id:
        :return:
        """
        logger.info("7.ACPI")

        bug_check_code = self.result.get("BUGCHECK_CODE")
        bug_check_p1 = self.result.get("BUGCHECK_P1")
        module_name = self.result.get("MODULE_NAME")

        logger.info(f"BUGCHECK_CODE: {bug_check_code}")
        logger.info(f"BUGCHECK_P1: {bug_check_p1}")
        logger.info(f"MODULE_NAME: {module_name}")

        bsod_suspicious_driver = self.result.get("BSOD_Suspicious_Driver", None)
        logger.info(f"BSOD_Suspicious_Driver: {bsod_suspicious_driver}")

        if (
            bug_check_code == "9f"
            and bsod_suspicious_driver
            and bsod_suspicious_driver == "ACPI"
            or module_name == "ACPI"
        ):
            module_id = self.create_module_entity(BsodModulesType.ACPI)
            self._save_bsod_module(bsod_id, module_id)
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
                "bug_check_code == '9f' and bsod_suspicious_driver and bsod_suspicious_driver == 'ACPI' or module_name == 'ACPI'",
            )

            cmd = KdAmliLc(self.executor)
            cmd_id, _ = self.save_module_cmd_result_clue(module_id, cmd)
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

        cmd = KdLoadNdiskd(self.executor)
        self.save_module_cmd_result_clue(module_id, cmd)

        cmd = KdNdiskdOid(self.executor)
        self.save_module_cmd_result_clue(module_id, cmd)

        if self.result.get("Ndis_netadapter1_address"):
            cmd = KdNdiskdNetAdapter1(
                self.executor,
                content=f"!ndiskd.netadapter {self.result.get('Ndis_netadapter1_address')}",
            )
            self.save_module_cmd_result_clue(module_id, cmd)

        if self.result.get("Ndis_netadapter2_address"):
            cmd = KdNdiskdNetAdapter2(
                self.executor,
                content=f"!ndiskd.netadapter {self.result.get('Ndis_netadapter2_address')}",
            )
            self.save_module_cmd_result_clue(module_id, cmd)

    def usb(self, bsod_id: str):
        """
        场景 USB
        :param bsod_id:
        :return:
        """
        logger.info("9.USB")

        module_id = self.create_module_entity(BsodModulesType.USB)
        self._save_bsod_module(bsod_id, module_id)

        cmd = KdUsbLoad(self.executor)
        self.save_module_cmd_result_clue(module_id, cmd)

        cmd = KbUsbTree(self.executor)
        self.save_module_cmd_result_clue(module_id, cmd)

    def whea_0x123(self, bsod_id: str):
        """
        场景 WHEA_0x124
        :param bsod_id:
        :return:
        """
        condition = self.result.get("BUGCHECK_CODE") == "124"
        if not condition:
            return

        logger.info("10.WHEA_0x124")
        module_id = self.create_module_entity(BsodModulesType.WHEA_0x124)
        self._save_bsod_module(bsod_id, module_id)
        key_clues = [
            BsodClueType.BUGCHECK_CODE.value,
        ]
        analysis_ids = []
        for key_clue in key_clues:
            analysis_entity = self.clue_analysis_map.get(key_clue)
            if analysis_entity:
                analysis_ids.append(analysis_entity.analysis_id)
        next_step_id = self._save_analyze_next_step(
            analysis_ids,
            "BUGCHECK_CODE == '124'",
        )

        cmd = KdErrrec(
            self.executor, content=f"!errrec {self.result.get('BUGCHECK_P2', '')}"
        )
        cmd_id, _ = self.save_module_cmd_result_clue(module_id, cmd)
        self._save_next_step_cmd(next_step_id, cmd_id)
        cmd = KdWhea(self.executor)
        cmd_id, _ = self.save_module_cmd_result_clue(module_id, cmd)
        self._save_next_step_cmd(next_step_id, cmd_id)

    def power_0x9f_3(self, bsod_id: str):
        """
        场景 Power_0x9f_3
        :param bsod_id:
        :return:
        """

        condition = (
            self.result.get("BUGCHECK_CODE") == "9f"
            and self.result.get("BUGCHECK_P1") == "3"
        )
        if not condition:
            return
        logger.info("11.Power_0x9f_3")
        module_id = self.create_module_entity(BsodModulesType.Power_0x9f_3)
        self._save_bsod_module(bsod_id, module_id)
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
            "BUGCHECK_CODE == '9f' and BUGCHECK_P1 == '3'",
        )

        self.result["The Power Management Status Abnormal"] = 1

        cmd = KdDevstack(
            self.executor, content=f"!devstack {self.result.get('BUGCHECK_P2')}"
        )
        cmd_id, _ = self.save_module_cmd_result_clue(module_id, cmd)
        self._save_next_step_cmd(next_step_id, cmd_id)

        cmd = KdIrp(self.executor, content=f"!irp {self.result.get('BUGCHECK_P4')}")
        cmd_id, _ = self.save_module_cmd_result_clue(module_id, cmd)
        self._save_next_step_cmd(next_step_id, cmd_id)

        cmd = KdPowerTriage(self.executor)
        cmd_id, _ = self.save_module_cmd_result_clue(module_id, cmd)
        self._save_next_step_cmd(next_step_id, cmd_id)

    def power_0x9f_4(self, bsod_id: str):
        """
        场景 Power_0x9f_4
        :param bsod_id:
        :return:
        """
        condition = (
            self.result.get("BUGCHECK_CODE") == "9f"
            and self.result.get("BUGCHECK_P1") == "4"
        )
        if not condition:
            return
        logger.info("11.Power_0x9f_4")
        module_id = self.create_module_entity(BsodModulesType.Power_0x9f_4)
        self._save_bsod_module(bsod_id, module_id)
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
            "BUGCHECK_CODE == '9f' and BUGCHECK_P1 == '4'",
        )
        self.result["The Power Management Status Abnormal"] = 1
        self.result["blocked_thread_Address"] = self.result.get("BUGCHECK_P3")

        cmd = KdThread(
            self.executor,
            content=f"!thread {self.result.get('blocked_thread_Address')}",
        )
        cmd_id, _ = self.save_module_cmd_result_clue(module_id, cmd)
        self._save_next_step_cmd(next_step_id, cmd_id)

        if self.result.get("blocked_IRP_address"):
            cmd = KdIrp(
                self.executor, content=f"!irp {self.result.get('blocked_IRP_address')}"
            )
            cmd_id, _ = self.save_module_cmd_result_clue(module_id, cmd)
            self._save_next_step_cmd(next_step_id, cmd_id)

            if self.result.get("blocked_device_Address"):
                cmd = KdDevstack(
                    self.executor,
                    content=f"!devstack {self.result.get('blocked_device_Address')}",
                )
                cmd_id, _ = self.save_module_cmd_result_clue(module_id, cmd)
                self._save_next_step_cmd(next_step_id, cmd_id)

            cmd = KdPowerTriage(self.executor)
            cmd_id, _ = self.save_module_cmd_result_clue(module_id, cmd)
            self._save_next_step_cmd(next_step_id, cmd_id)

    def dpc_0x133(self, bsod_id: str):
        """
        场景 DPC_0x133
        :param bsod_id:
        :return:
        """
        condition = self.result.get("BUGCHECK_CODE") == "133"
        if not condition:
            return
        logger.info("13.DPC_0x133")
        module_id = self.create_module_entity(BsodModulesType.DPC_0x133)
        self._save_bsod_module(bsod_id, module_id)
        key_clues = [
            BsodClueType.BUGCHECK_CODE.value,
        ]
        analysis_ids = []
        for key_clue in key_clues:
            analysis_entity = self.clue_analysis_map.get(key_clue)
            if analysis_entity:
                analysis_ids.append(analysis_entity.analysis_id)
        next_step_id = self._save_analyze_next_step(
            analysis_ids,
            "BUGCHECK_CODE == '133'",
        )
        self.result["BSOD_Suspicious_Driver"] = self.result.get("MODULE_NAME")

        cmd = KdSwd(self.executor, self.result.get("BUGCHECK_P1", ""))
        cmd_id, _ = self.save_module_cmd_result_clue(module_id, cmd)
        self._save_next_step_cmd(next_step_id, cmd_id)
        if self.result.get("swd_DPCTimeout_CPU"):
            content = f"~{self.result.get('swd_DPCTimeout_CPU')}"
            cmd = KdthreadContext(self.executor, content=content)
            cmd_id, _ = self.save_module_cmd_result_clue(module_id, cmd)
            self._save_next_step_cmd(next_step_id, cmd_id)

            cmd = KdThreadOnly(self.executor)
            cmd_id, _ = self.save_module_cmd_result_clue(module_id, cmd)
            self._save_next_step_cmd(next_step_id, cmd_id)

        cmd = KdRunning(self.executor)
        cmd_id, _ = self.save_module_cmd_result_clue(module_id, cmd)
        self._save_next_step_cmd(next_step_id, cmd_id)

    def locks_0xe2(self, bsod_id: str):
        """
        场景 locks_0xE2
        :param bsod_id:
        :return:
        """
        condition = self.result.get("BUGCHECK_CODE") == "e2"
        if not condition:
            return
        logger.info("14.locks_0xE2")
        module_id = self.create_module_entity(BsodModulesType.Locks_0xE2)
        self._save_bsod_module(bsod_id, module_id)
        key_clues = [
            BsodClueType.BUGCHECK_CODE.value,
        ]
        analysis_ids = []
        for key_clue in key_clues:
            analysis_entity = self.clue_analysis_map.get(key_clue)
            if analysis_entity:
                analysis_ids.append(analysis_entity.analysis_id)
        next_step_id = self._save_analyze_next_step(
            analysis_ids,
            "BUGCHECK_CODE == 'e2'",
        )

        cmd = KDLock(self.executor)
        cmd_id, _ = self.save_module_cmd_result_clue(module_id, cmd)
        self._save_next_step_cmd(next_step_id, cmd_id)

        logger.info(
            f"blocked_thread_Address: {self.result.get('Locks_thread_Address')}"
        )

        cmd = KdThread(
            self.executor, content=f"!thread {self.result.get('Locks_thread_Address')}"
        )
        cmd_id, _ = self.save_module_cmd_result_clue(module_id, cmd)
        self._save_next_step_cmd(next_step_id, cmd_id)

        logger.info(f"blocked_IRP_address: {self.result.get('blocked_IRP_address')}")

        if self.result.get("blocked_IRP_address"):
            cmd = KdIrp(
                self.executor, content=f"!irp {self.result.get('blocked_IRP_address')}"
            )
            cmd_id, _ = self.save_module_cmd_result_clue(module_id, cmd)
            self._save_next_step_cmd(next_step_id, cmd_id)

            logger.info(
                f"blocked_device_Address:  {self.result.get('blocked_device_Address')}"
            )
        if self.result.get("blocked_device_Address"):
            cmd = KdDevstack(
                self.executor,
                content=f"!devstack {self.result.get('blocked_device_Address')}",
            )
            cmd_id, _ = self.save_module_cmd_result_clue(module_id, cmd)
            self._save_next_step_cmd(next_step_id, cmd_id)
        cmd = KdPowerTriage(self.executor)
        cmd_id, _ = self.save_module_cmd_result_clue(module_id, cmd)
        self._save_next_step_cmd(next_step_id, cmd_id)

    def run(self):
        """
        运行Demo
        :return:
        """
        bsod_entity = BSOD(
            bsod_id=f"BSOD_{uuid.uuid4().hex}",
            title="测试用例",
            description="这是一个测试案例",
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

        return bsod_entity.bsod_id


# =========================
# 3. 示例调用
# =========================
if __name__ == "__main__":
    kd_path = config.get("KD_PATH")
    # dump_path = r"D:\BaiduNetdiskDownload\开发样本_0x133 0 Realtek WLAN NDIS OID\MEMORY.DMP"
    dump_path = r"D:\BaiduNetdiskDownload\开发样本_0x9f_4_IRP_Intel WLAN\MEMORY.DMP"
    kd = KdExecutor(kd_path, dump_path)
    neo4j_client = Neo4jClient(
        uri=config.get("NEO4J_URL"),
        user=config.get("NEO4J_UESR"),
        password=config.get("NEO4J_PASSWORD"),
    )
    analyzer = LogAnalyze(kd, neo4j_client)
    bsod_id = analyzer.run()
    print(bsod_id)
