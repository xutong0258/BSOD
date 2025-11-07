# -*- coding: utf-8 -*-
# @Date     : 2025/10/10 16:08
# @Author   : q275343119
# @File     : usb.py
# @Description:
from app.services.log_analyze.command.kd.kd_base import KdCommand
from app.services.log_analyze.executer.kd import KdExecutor


class KdUsbLoad(KdCommand):
    name = ".load usb3kd"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd=".load usb3kd")

    def _parse(self):
        """
        无输出
        :return:
        """
        self.clue_dict["KdUsbLoad_default_clue"] = 1


class KbUsbTree(KdCommand):
    name = "!usb_tree"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd="!usb_tree")

    def _parse(self):
        """
        无输出
        :return:
        """
        result_dict = {}
        self.update_context(self.out_put, result_dict, "usb_tree_Context")
        self.clue_dict.update(result_dict)
