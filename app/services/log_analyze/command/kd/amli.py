# -*- coding: utf-8 -*-
# @Date     : 2025/10/10 15:27
# @Author   : q275343119
# @File     : amli.py
# @Description:
import re
from app.services.log_analyze.command.kd.kd_base import KdCommand
from app.services.log_analyze.executer.kd import KdExecutor
from app.utils.logger_util import logger


class KdAmliLc(KdCommand):
    name = "!amli lc"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd="!amli lc")

    def _parse(self):
        cmd_output_list = self.out_put.splitlines()
        result_dict = {}
        ACPI_Method_Address = ""
        ACPI_Method_Object = ""
        ACPI_Method_Status = 0
        ACPI_Status_Abnormal = 0
        for item in cmd_output_list:
            # logger.info(f"item: {item}")
            if "Ctxt=" in item:
                ACPI_Method_Address = re.findall(r"Ctxt=(.*?),", item)
                ACPI_Method_Address = ACPI_Method_Address[0]
                ACPI_Method_Status = 1
            if "Obj=" in item:
                prefix = "Obj="
                # 查找前缀在字符串中的位置
                prefix_index = item.find(prefix)
                if prefix_index != -1:
                    # 提取前缀后面的所有内容（从prefix结束位置开始截取）
                    ACPI_Method_Object = item[prefix_index + len(prefix) :]
                    ACPI_Method_Object = ACPI_Method_Object.strip()
                    logger.info(
                        f"提取到的Obj字段值: {ACPI_Method_Object}"
                    )  # 输出: _SB,hello
                else:
                    logger.info(f"字符串中未找到 '{prefix}'")
                ACPI_Method_Status = 1

        if ACPI_Method_Status == 1:
            ACPI_Status_Abnormal = 0
        result_dict["ACPI_Method_Status"] = ACPI_Method_Status
        result_dict["ACPI_Method_Address"] = ACPI_Method_Address
        result_dict["ACPI_Method_Object"] = ACPI_Method_Object
        result_dict["ACPI_Status_Abnormal"] = ACPI_Status_Abnormal

        logger.info(f"ACPI_Method_Address: {ACPI_Method_Address}")
        logger.info(f"ACPI_Method_Object: {ACPI_Method_Object}")
        logger.info(f"ACPI_Method_Status: {ACPI_Method_Status}")
        logger.info(f"ACPI_Status_Abnormal: {ACPI_Status_Abnormal}")
        self.clue_dict.update(result_dict)


class KdAmliR(KdCommand):
    name = "!amli r"

    def __init__(self, executor: KdExecutor, content):
        super().__init__(executor, cmd="!amli r", content=content)

    def _parse(self):
        cmd_output_list = self.out_put.splitlines()
        result_dict = {}
        self.update_context(self.out_put, result_dict, "ACPI_Method_Context")
        ACPI_Method_AMLPointer = self.get_list_text_line(
            cmd_output_list, "Next AML Pointer:"
        )

        # 使用正则表达式匹配 [ 和 + 之间的内容
        match = re.search(r"\[(.*?)\+", ACPI_Method_AMLPointer)

        if match:
            ACPI_Method_AMLPointer = match.group(1)
        else:
            logger.info("can't find ACPI_Method_AMLPointer")

        result_dict["ACPI_Method_AMLPointer"] = ACPI_Method_AMLPointer
        logger.info(f"ACPI_Method_AMLPointer: {ACPI_Method_AMLPointer}")
        self.clue_dict.update(result_dict)
