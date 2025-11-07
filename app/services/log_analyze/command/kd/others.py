# -*- coding: utf-8 -*-
# @Date     : 2025/10/10 17:36
# @Author   : q275343119
# @File     : others.py
# @Description:

from app.services.log_analyze.command.kd.kd_base import KdCommand
from app.services.log_analyze.executer.kd import KdExecutor


class KdthreadContext(KdCommand):
    name = "~"

    def __init__(self, executor: KdExecutor, content: str):
        super().__init__(executor, cmd="~", content=content)

    def _parse(self):
        self.clue_dict["thread_Context"] = self.out_put
