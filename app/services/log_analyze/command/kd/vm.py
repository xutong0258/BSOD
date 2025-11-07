# -*- coding: utf-8 -*-
# @Date     : 2025/10/10 10:57
# @Author   : q275343119
# @File     : vm.py
# @Description:

from app.services.log_analyze.command.kd.kd_base import KdCommand
from app.services.log_analyze.common.constants import BsodClueType
from app.services.log_analyze.executer.kd import KdExecutor


class KdVm(KdCommand):
    name = "!VM"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd="!VM")

    def _parse(self):
        self.clue_dict[BsodClueType.VM_Context.value] = self.out_put
