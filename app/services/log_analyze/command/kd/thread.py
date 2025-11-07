# -*- coding: utf-8 -*-
# @Date     : 2025/10/10 17:08
# @Author   : q275343119
# @File     : thread.py
# @Description:
from app.services.log_analyze.command.kd.kd_base import KdCommand
from app.services.log_analyze.executer.kd import KdExecutor
from app.utils.logger_util import logger


class KdThread(KdCommand):
    name = "!thread"

    def __init__(self, executor: KdExecutor, content: str):
        super().__init__(executor, cmd="!thread", content=content)

    def _parse(self):
        result_dict = {}
        cmd_output_list = self.out_put.splitlines()
        result_dict["Locks_thread_context"] = cmd_output_list

        for idx, line in enumerate(cmd_output_list):
            line = line.strip()
            if "IRP List" in line:
                logger.info(f"IRP List: {cmd_output_list[idx + 1]}")
                blocked_IRP_address = cmd_output_list[idx + 1].split(":")[0]
                logger.info(f"blocked_IRP_address: {blocked_IRP_address}")
                result_dict["blocked_IRP_address"] = blocked_IRP_address
                result_dict["blocked_IRP_address_status"] = 1
        count = self.get_list_text_count(cmd_output_list, "nt!PopFxActivateDevice")
        # nt!PopFxActivateDevice_Status = 1
        # nt!PopFxActivateDevice_frameNo = 4
        if count:
            PopFxActivateDevice_Status = 1
            PopFxActivateDevice_frameNo = 4
            result_dict["nt!PopFxActivateDevice_Status"] = PopFxActivateDevice_Status
            result_dict["nt!PopFxActivateDevice_frameNo"] = PopFxActivateDevice_frameNo

        self.clue_dict.update(result_dict)


class KdThreadOnly(KdCommand):
    name = "!threadOnly"

    def __init__(self, executor: KdExecutor, content=None):
        super().__init__(executor, cmd="!thread", content=content)

    def _parse(self):
        result_dict = {}
        self.update_context(self.out_put, result_dict, "thread_Context")
        self.clue_dict.update(result_dict)
