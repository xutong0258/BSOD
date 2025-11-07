# -*- coding: utf-8 -*-
# @Date     : 2025/10/10 17:40
# @Author   : q275343119
# @File     : running.py
# @Description:

from app.services.log_analyze.command.kd.kd_base import KdCommand
from app.services.log_analyze.executer.kd import KdExecutor


class KdRunning(KdCommand):
    name = "!running -it"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd="!running -it")

    def _parse(self):
        result_dict = {}
        self.update_context(self.out_put, result_dict, "running_Context")
