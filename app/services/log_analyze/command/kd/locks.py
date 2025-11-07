# -*- coding: utf-8 -*-
# @Date     : 2025/10/10 17:42
# @Author   : q275343119
# @File     : locks.py
# @Description:

from app.services.log_analyze.command.kd.kd_base import KdCommand
from app.services.log_analyze.executer.kd import KdExecutor
from app.utils.logger_util import logger


class KDLock(KdCommand):
    name = "!locks"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd="!locks")

    def _parse(self):
        result_dict = {}
        cmd_output_list = self.out_put.splitlines()
        new_result = self.get_list_strip(cmd_output_list)
        result_dict["Locks_Context"] = new_result

        # 执行解析
        # logger.info(f'file_content_new: {file_content_new}')
        thread_contention_pairs, Locks_thread_Address = self.parse_locks_content(
            new_result
        )
        logger.info(f"thread_contention_pairs: {thread_contention_pairs}")
        Locks_thread_Address = Locks_thread_Address.replace("-01<*>", "").strip()
        logger.info(f"Locks_thread_Address: {Locks_thread_Address}")

        result_dict["Locks_thread_Address"] = Locks_thread_Address
        result_dict["blocked_thread_Address"] = Locks_thread_Address

        if Locks_thread_Address:
            result_dict["Locks_thread_Status"] = 1
        else:
            result_dict["Locks_thread_Status"] = 0

        self.clue_dict.update(result_dict)
