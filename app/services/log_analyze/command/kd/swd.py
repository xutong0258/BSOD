# -*- coding: utf-8 -*-
# @Date     : 2025/10/10 17:19
# @Author   : q275343119
# @File     : swd.py
# @Description:
from app.services.log_analyze.command.kd.kd_base import KdCommand
from app.services.log_analyze.executer.kd import KdExecutor
from app.utils.logger_util import logger


class KdSwd(KdCommand):
    name = "!swd"

    def __init__(self, executor: KdExecutor, p1: str):
        super().__init__(executor, cmd="!swd")
        self.p1 = p1

    def _parse(self):
        result_dict = {}
        self.update_context(self.out_put, result_dict, "swd_DPCTimeout_Context")

        if self.out_put:
            cmd_output_list = self.out_put.splitlines()

            if self.p1 == "0":
                swd_DPCTimeout_CPU = self.get_swd_DPCTimeout_CPU_P1_0(cmd_output_list)
            elif self.p1 == "1":
                swd_DPCTimeout_CPU = self.get_swd_DPCTimeout_CPU_P1_1(cmd_output_list)
            logger.info(f"swd_DPCTimeout_CPU: {swd_DPCTimeout_CPU}")
            result_dict["swd_DPCTimeout_CPU"] = swd_DPCTimeout_CPU

        self.clue_dict.update(result_dict)
