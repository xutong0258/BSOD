# -*- coding: utf-8 -*-
# @Date     : 2025/10/10 10:36
# @Author   : q275343119
# @File     : vertarget.py
# @Description:
import re

from app.services.log_analyze.command.kd.kd_base import KdCommand
from app.services.log_analyze.common.constants import BsodClueType
from app.services.log_analyze.executer.kd import KdExecutor
from app.utils.logger_util import logger


class KdVerTarget(KdCommand):
    name = "vertarget"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd="vertarget")

    def _parse(self):
        self.clue_dict[BsodClueType.vertarget_Context.value] = self.out_put

        cmd_output_list = self.out_put.splitlines()
        OS_Version_ID = None
        if cmd_output_list:
            OS_Version_ID = self.get_list_text_line(
                cmd_output_list, "Edition build lab"
            )

            match = re.search(r"\d+\.\d+", OS_Version_ID)

            if match:
                OS_Version_ID = match.group()
                logger.info(
                    f"{BsodClueType.OS_Version_ID}：{OS_Version_ID}"
                )  # 输出：9600.17238

            else:
                logger.info("未找到OS_Version_ID")

        if OS_Version_ID:
            self.clue_dict[BsodClueType.OS_Version_ID.value] = float(OS_Version_ID)
        else:
            self.clue_dict[BsodClueType.OS_Version_ID.value] = OS_Version_ID
        return
