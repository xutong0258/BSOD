# -*- coding: utf-8 -*-
# @Date     : 2025/10/10 10:43
# @Author   : q275343119
# @File     : sysinfo.py
# @Description:
import re
from app.services.log_analyze.command.kd.kd_base import KdCommand
from app.services.log_analyze.common.constants import BsodClueType
from app.services.log_analyze.executer.kd import KdExecutor
from app.utils.logger_util import logger


class KdSysInfoCpuInfo(KdCommand):
    name = "!sysinfo cpuinfo"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd="!sysinfo cpuinfo")

    def _parse(self):
        self.clue_dict[BsodClueType.cpuinfo_Context.value] = self.out_put


class KdSysInfoCpuMicrocode(KdCommand):
    name = "!sysinfo cpumicrocode"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd="!sysinfo cpumicrocode")

    def _parse(self):
        self.clue_dict[BsodClueType.cpumicrocode_context.value] = self.out_put


class KdSysInfoCpuSpeed(KdCommand):
    name = "!sysinfo cpuspeed"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd="!sysinfo cpuspeed")

    def _parse(self):
        self.clue_dict[BsodClueType.cpuspeed_context.value] = self.out_put

        cmd_output_list = self.out_put.splitlines()
        CPUID = None
        if cmd_output_list:
            CPUID = self.get_list_text_line(cmd_output_list, "CPUID:")
            logger.info(f"CPUID: {CPUID}")
            match = re.search(r"CPUID:(.*)", CPUID)
            if match:
                CPUID = match.group()
                logger.info(f"CPUID：{CPUID}")

            else:
                logger.info("未找到数字部分")
            CPUID = CPUID.replace("CPUID:", "").strip()
            CPUID = CPUID.replace('"', "")
            logger.info(f"{BsodClueType.CPUID.value}: {CPUID}")

        self.clue_dict[BsodClueType.CPUID.value] = CPUID
        if CPUID is not None and "intel" in CPUID.lower():
            self.clue_dict[BsodClueType.Intel_Platform_Status.value] = 1
        else:
            self.clue_dict[BsodClueType.Intel_Platform_Status.value] = 0
        if CPUID is not None and "amd" in CPUID.lower():
            self.clue_dict[BsodClueType.AMD_Platform_Status.value] = 1
        else:
            self.clue_dict[BsodClueType.AMD_Platform_Status.value] = 0
        return


class KdSysInfoCpuSmbios(KdCommand):
    name = "!sysinfo smbios"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd="!sysinfo smbios")

    def _parse(self):
        self.clue_dict[BsodClueType.smbios_context.value] = self.out_put
