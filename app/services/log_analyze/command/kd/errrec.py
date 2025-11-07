# -*- coding: utf-8 -*-
# @Date     : 2025/10/10 16:33
# @Author   : q275343119
# @File     : errrec.py
# @Description:

from app.services.log_analyze.command.kd.kd_base import KdCommand
from app.services.log_analyze.executer.kd import KdExecutor
from app.utils.logger_util import logger


class KdErrrec(KdCommand):
    name = "!errrec"

    def __init__(self, executor: KdExecutor, content: str):
        super().__init__(executor, cmd="!errrec", content=content)

    def _parse(self):
        result_dict = {}
        result_dict["WHEA_ERROR_RECORD_Context"] = self.out_put

        cmd_output_list = self.out_put.splitlines()
        CPU_Status_Abnormal = 0
        WHEA_ERROR_RECORD_Type = self.get_list_text_line(cmd_output_list, "Notify Type")
        if WHEA_ERROR_RECORD_Type:
            WHEA_ERROR_RECORD_Type = WHEA_ERROR_RECORD_Type.replace(
                "Notify Type", ""
            ).strip()
            WHEA_ERROR_RECORD_Type = WHEA_ERROR_RECORD_Type.replace(":", "").strip()
            logger.info(f"WHEA_ERROR_RECORD_Type: {WHEA_ERROR_RECORD_Type}")
            result_dict["WHEA_ERROR_RECORD_Type"] = WHEA_ERROR_RECORD_Type
            result_dict["BSOD_Suspicious_Device"] = WHEA_ERROR_RECORD_Type
        if "Machine Check Exception" == WHEA_ERROR_RECORD_Type:
            CPU_Status_Abnormal = 1
        result_dict["CPU_Status_Abnormal"] = CPU_Status_Abnormal
        self.clue_dict.update(result_dict)
