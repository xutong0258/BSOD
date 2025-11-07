# -*- coding: utf-8 -*-
# @Date     : 2025/10/10 15:49
# @Author   : q275343119
# @File     : ndiskd.py
# @Description:
import re
from app.services.log_analyze.command.kd.kd_base import KdCommand
from app.services.log_analyze.executer.kd import KdExecutor
from app.utils.logger_util import logger


class KdLoadNdiskd(KdCommand):
    name = ".load ndiskd"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd=".load ndiskd")

    def _parse(self):
        """
        无输出
        :return:
        """
        self.clue_dict["KdLoadNdiskd_default_clue"] = 1


class KdNdiskdOid(KdCommand):
    name = "!ndiskd.oid"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd="!ndiskd.oid")

    def _parse(self):
        """
        无输出
        :return:
        """
        result_dict = {}
        self.update_context(self.out_put, result_dict, "NDIS_OID_Context")

        cmd_output_list = self.out_put.splitlines()
        Ndis_netadapter1_address = None
        Ndis_netadapter2_address = None
        NDIS_OID_Pending_Status = 0

        text_lines = self.get_list_text_lines(cmd_output_list, "NetAdapter")
        if text_lines:
            # logger.info(f'NetAdapter text_lines: {text_lines}')
            NDIS_OID_Pending_Status = 1
            Ndis_netadapter1_name = None
            text_line = text_lines[0].replace("NetAdapter", "").strip()

            match = re.search(r" - (.*)", text_line)
            if match:
                Ndis_netadapter1_name = match.group()
                # logger.info(f"Ndis_netadapter1_name：{Ndis_netadapter1_name}")
                Ndis_netadapter1_name = Ndis_netadapter1_name.replace(" - ", "").strip()
                # logger.info(f"Ndis_netadapter1_name：{Ndis_netadapter1_name}")
            else:
                logger.info("未找到: Ndis_netadapter1_name")

            temp_list = text_line.split("-")
            Ndis_netadapter1_address = temp_list[0].strip()
            # Ndis_netadapter1_name = temp_list[1].strip() # NG

            logger.info(f"NDIS_netadapter1_address: {Ndis_netadapter1_address}")
            logger.info(f"Ndis_netadapter1_name: {Ndis_netadapter1_name}")

            result_dict["Ndis_netadapter1_address"] = Ndis_netadapter1_address
            result_dict["Ndis_netadapter1_name"] = Ndis_netadapter1_name

        if len(text_lines) >= 2:
            text_line = text_lines[1].replace("NetAdapter", "").strip()
            temp_list = text_line.split("-")
            Ndis_netadapter2_address = temp_list[0].strip()
            # Ndis_netadapter2_name = temp_list[1].strip() # NG

            match = re.search(r" - (.*)", text_line)
            if match:
                Ndis_netadapter2_name = match.group()
                # logger.info(f"Ndis_netadapter2_name：{Ndis_netadapter2_name}")
                Ndis_netadapter2_name = Ndis_netadapter2_name.replace(" - ", "").strip()
                # logger.info(f"Ndis_netadapter2_name：{Ndis_netadapter2_name}")
            else:
                logger.info("未找到: Ndis_netadapter2_name")

            logger.info(f"Ndis_netadapter2_address: {Ndis_netadapter2_address}")
            logger.info(f"Ndis_netadapter2_name: {Ndis_netadapter2_name}")

            result_dict["Ndis_netadapter2_address"] = Ndis_netadapter2_address
            result_dict["Ndis_netadapter2_name"] = f"{Ndis_netadapter2_name}"

        result_dict["NDIS_OID_Pending_Status"] = NDIS_OID_Pending_Status

        self.clue_dict.update(result_dict)
        return Ndis_netadapter1_address, Ndis_netadapter2_address


class KdNdiskdNetAdapter1(KdCommand):
    name = "!ndiskd.netadapter1"

    def __init__(self, executor: KdExecutor, content: str):
        super().__init__(executor, cmd="!ndiskd.netadapter", content=content)

    def _parse(self):
        result_dict = {}
        self.update_context(self.out_put, result_dict, "NDIS_netadapter1_Context")
        self.clue_dict.update(result_dict)


class KdNdiskdNetAdapter2(KdCommand):
    name = "!ndiskd.netadapter2"

    def __init__(self, executor: KdExecutor, content: str):
        super().__init__(executor, cmd="!ndiskd.netadapter", content=content)

    def _parse(self):
        result_dict = {}
        self.update_context(self.out_put, result_dict, "NDIS_netadapter2_Context")
        self.clue_dict.update(result_dict)
