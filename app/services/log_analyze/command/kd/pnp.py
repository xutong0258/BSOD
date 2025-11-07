# -*- coding: utf-8 -*-
# @Date     : 2025/10/10 14:44
# @Author   : q275343119
# @File     : pnp.py
# @Description:
from app.services.log_analyze.command.kd.kd_base import KdCommand
from app.services.log_analyze.executer.kd import KdExecutor
from app.utils.logger_util import logger


class KdPnpTriage(KdCommand):
    name = "!pnptriage"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd="!pnptriage")

    def _parse(self):
        result_dict = {}
        cmd_output_list = self.out_put.splitlines()
        result_dict["Locks_thread_context"] = cmd_output_list

        for idx, line in enumerate(cmd_output_list):
            line = line.strip()
            if "IRP List" in line:
                logger.info(f"IRP List: {cmd_output_list[idx + 1]}")
                blocked_IRP_address = cmd_output_list[idx + 1].split(":")[0]
                logger.info(f"blocked_IRP_address: {blocked_IRP_address}")
                result_dict["blocked_IRP_address"] = blocked_IRP_address
                result_dict["blocked_IRP_address_status"] = 1

        self.clue_dict.update(result_dict)


class KdIrp(KdCommand):
    name = "!irp"

    def __init__(self, executor: KdExecutor, content: str):
        super().__init__(executor, cmd="!irp", content=content)

    def _parse(self):
        result_dict = {}
        cmd_output_list = self.out_put.splitlines()
        result_dict["blocked_irp_context"] = cmd_output_list
        index = self.get_stack_begin_index(cmd_output_list)
        if index is not None:
            # 偏移3行
            blocked_IRP_driver = cmd_output_list[index + 2].strip()
            # logger.info(f'blocked_IRP_driver: {blocked_IRP_driver}')
            split_list = blocked_IRP_driver.split("\t")
            blocked_IRP_driver = split_list[0]
            # logger.info(f'blocked_IRP_driver: {blocked_IRP_driver}')
            last_index = self.get_list_text_line_last_index(blocked_IRP_driver, "\\")
            blocked_IRP_driver = blocked_IRP_driver[last_index + 1 :]
            logger.info(f"blocked_IRP_driver: {blocked_IRP_driver}")
            result_dict["blocked_IRP_Driver"] = blocked_IRP_driver

            # 偏移2行
            blocked_device_Address = cmd_output_list[index + 1].strip()
            logger.info(f"blocked_device_Address: {blocked_device_Address}")
            split_list = blocked_device_Address.split(" ")
            # logger.info(f'split_list: {split_list}')
            blocked_device_Address = self.get_address_by_list(split_list)

            logger.info(f"blocked_device_Address: {blocked_device_Address}")
            result_dict["blocked_device_Address"] = blocked_device_Address

        self.clue_dict.update(result_dict)


class KdDevstack(KdCommand):
    name = "!devstack"

    def __init__(self, executor: KdExecutor, content: str):
        super().__init__(executor, cmd="!devstack", content=content)

    def _parse(self):
        result_dict = {}
        cmd_output_list = self.out_put.splitlines()
        result_dict["blocked_device_Context"] = cmd_output_list

        line = self.get_list_text_line(cmd_output_list, "ServiceName is")
        if line:
            line = line.replace("ServiceName is", "")
            line = line.replace('"', "").strip()
            result_dict["blocked_device_ServiceName"] = line

        line = self.get_list_text_line(cmd_output_list, "DeviceInst is")
        if line:
            line = line.replace("DeviceInst is", "")
            line = line.replace('"', "").strip()
            result_dict["blocked_device_DeviceInst"] = line

        line = self.get_list_text_line(cmd_output_list[1:], ">")
        # logger.info(f'line: {line}')
        if line:
            split_list = line.split(" ")
            # logger.info(f'split_list: {split_list}')

            new_list = self.get_list_strip(split_list)
            # logger.info(f'new_list: {new_list}')

            blocked_device_DevExta_address = new_list[3]
            logger.info(
                f"blocked_device_DevExta_address: {blocked_device_DevExta_address}"
            )
            result_dict["blocked_device_DevExta_address"] = (
                blocked_device_DevExta_address
            )
        if result_dict.get("blocked_device_ServiceName") and result_dict.get(
            "blocked_device_DeviceInst"
        ):
            result_dict["BSOD_Suspicious_Device"] = (
                f"{result_dict['blocked_device_ServiceName']} {result_dict['blocked_device_DeviceInst']}"
            )

        self.clue_dict.update(result_dict)


class KdDevnode1(KdCommand):
    name = "!devnode 1"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd="!devnode 1")

    def _parse(self):
        result_dict = {}
        cmd_output_list = self.out_put.splitlines()
        count = self.get_list_text_count(cmd_output_list, "Pending Removal")
        Pending_Removal_Status = 0
        if count:
            Pending_Removal_Status = 1
            self.update_context(self.out_put, result_dict, "Pending_Removal_Context")

        result_dict["pending_Removal_status"] = Pending_Removal_Status

        self.clue_dict.update(result_dict)
