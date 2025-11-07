# -*- coding: utf-8 -*-
# @Date     : 2025/10/9 17:06
# @Author   : q275343119
# @File     : analyze_v.py
# @Description:
from app.services.log_analyze.command.kd.kd_base import KdCommand
from app.services.log_analyze.common.constants import BsodClueType
from app.services.log_analyze.executer.kd import KdExecutor
from app.utils.logger_util import logger


class KdAnalyzeV(KdCommand):
    name = "!analyze -v"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd="!analyze -v")

    def _parse(self):
        cmd_output_list = self.out_put.splitlines()
        start_text = "***************************"
        end_text = "Debugging Details:"

        result_list = self.get_text_with_start_and_end(
            cmd_output_list, start_text, end_text
        )
        new_list = self.remove_list_text_with_target_text(
            result_list, "*", "Bugcheck Analysis"
        )

        # remove Debugging Details:
        new_list = new_list[:-1]

        result_str = "\n" + "\n".join(new_list)
        self.clue_dict[BsodClueType.Bugcheck_Analysis.value] = result_str

        item_list = [
            BsodClueType.BUGCHECK_CODE.value,
            BsodClueType.BUGCHECK_P1.value,
            BsodClueType.BUGCHECK_P2.value,
            BsodClueType.BUGCHECK_P3.value,
            BsodClueType.BUGCHECK_P4.value,
            BsodClueType.FAILURE_BUCKET_ID.value,
            BsodClueType.MODULE_NAME.value,
        ]

        self.update_dict_by_parse(cmd_output_list, item_list, self.clue_dict)

        count = self.get_list_text_count(cmd_output_list, "DISK_HARDWARE_ERROR")
        if count:
            self.clue_dict[BsodClueType.DISK_HARDWARE_ERROR_Status.value] = 1
        else:
            self.clue_dict[BsodClueType.DISK_HARDWARE_ERROR_Status.value] = 0

        # Trap_Frame_Context
        start_text = "CONTEXT:"
        end_text = "Resetting default scope"
        result = self.get_text_with_start_and_end(cmd_output_list, start_text, end_text)
        if result:
            self.update_context_with_list(
                result, self.clue_dict, BsodClueType.Trap_Frame_Context.value
            )

        start_text = "TRAP_FRAME"
        end_text = "Resetting default scope"
        result = self.get_text_with_start_and_end(cmd_output_list, start_text, end_text)
        if result:
            self.update_context_with_list(
                result, self.clue_dict, BsodClueType.Trap_Frame_Context.value
            )

        Conext_Memory_Corruption_Status = 0
        content_count = self.get_list_text_count(result, "=?")
        if content_count:
            Conext_Memory_Corruption_Status = 1

        if result and len(result) > 2:
            target_line = result[-2]
            if "?" in target_line:
                Conext_Memory_Corruption_Status = 1

        self.clue_dict[BsodClueType.Conext_Memory_Corruption_Status.value] = (
            Conext_Memory_Corruption_Status
        )

        # STACK_TEXT
        start_text = "STACK_TEXT:"
        end_text = "SYMBOL_NAME:"
        result = self.get_text_with_start_and_end(cmd_output_list, start_text, end_text)
        self.update_context_with_list(
            result, self.clue_dict, BsodClueType.STACK_TEXT.value
        )

        Stack_Memory_Operation_Status = 0
        if result:
            Stack_Memory_Operation_Status = self.get_Stack_Memory_Operation_Status(
                result
            )

        logger.info(
            f"{BsodClueType.Stack_Memory_Operation_Status.value}: {Stack_Memory_Operation_Status}"
        )
        self.clue_dict[BsodClueType.Stack_Memory_Operation_Status.value] = (
            Stack_Memory_Operation_Status
        )

        Memory_Status_Abnormal = 0
        if Conext_Memory_Corruption_Status or Stack_Memory_Operation_Status:
            Memory_Status_Abnormal = 1

        self.clue_dict[BsodClueType.Memory_Status_Abnormal.value] = (
            Memory_Status_Abnormal
        )

        return
