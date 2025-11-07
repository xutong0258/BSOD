# -*- coding: utf-8 -*-
# @Date     : 2025/10/10 17:27
# @Author   : q275343119
# @File     : dpcwatchdog.py
# @Description:

from app.services.log_analyze.command.kd.kd_base import KdCommand
from app.services.log_analyze.executer.kd import KdExecutor


class KdDpcwatchdog(KdCommand):
    name = "!dpcwatchdog"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd="!dpcwatchdog")

    def _parse(self):
        result_dict = {}
        self.update_context(self.out_put, result_dict, "dpcwatchdog_context")
        self.clue_dict.update(result_dict)
