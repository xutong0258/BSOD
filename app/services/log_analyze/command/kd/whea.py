# -*- coding: utf-8 -*-
# @Date     : 2025/10/10 16:37
# @Author   : q275343119
# @File     : whea.py
# @Description:
from app.services.log_analyze.command.kd.kd_base import KdCommand
from app.services.log_analyze.executer.kd import KdExecutor


class KdWhea(KdCommand):
    name = "!WHEA"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd="!WHEA")

    def _parse(self):
        self.clue_dict["WHEA_Context"] = self.out_put
