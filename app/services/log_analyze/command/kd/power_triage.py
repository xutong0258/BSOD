# -*- coding: utf-8 -*-
# @Date     : 2025/10/10 17:01
# @Author   : q275343119
# @File     : power_triage.py
# @Description:

from app.services.log_analyze.command.kd.kd_base import KdCommand
from app.services.log_analyze.executer.kd import KdExecutor


class KdPowerTriage(KdCommand):
    name = "!powertriage"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd="!powertriage")

    def _parse(self):
        result_dict = {}
        cmd_output_list = self.out_put.splitlines()
        index = self.get_list_text_line_first_index(cmd_output_list, "Power Action:")
        start_idx = index + 1
        end_idx = start_idx + 6
        System_State_Context = cmd_output_list[start_idx:end_idx]
        System_State_Context = "\n".join(System_State_Context).strip()
        result_dict["System_State_Context"] = System_State_Context
        # logger.info(f'System_State_Context: {System_State_Context}')

        index = self.get_list_text_line_first_index(cmd_output_list, "+")
        start_idx = index + 1
        end_idx = start_idx + 3
        Device_State_Context = cmd_output_list[start_idx:end_idx]
        Device_State_Context = "\n".join(Device_State_Context).strip()
        result_dict["Device_State_Context"] = Device_State_Context
        # logger.info(f'Device_State_Context: {Device_State_Context}')

        blocked_IRP_Driver = result_dict.get("blocked_IRP_Driver", None)
        if blocked_IRP_Driver:
            result_dict["BSOD_Suspicious_Driver"] = blocked_IRP_Driver
        # logger.info(f'BSOD_Suspicious_Driver: {blocked_IRP_Driver}')

        blocked_device_ServiceName = result_dict.get("blocked_device_ServiceName", None)
        # logger.info(f'blocked_device_ServiceName: {blocked_device_ServiceName}')

        blocked_device_DeviceInst = result_dict.get("blocked_device_DeviceInst", None)
        # logger.info(f'blocked_device_DeviceInst: {blocked_device_DeviceInst}')

        if blocked_device_ServiceName and blocked_device_DeviceInst:
            BSOD_Suspicious_Device = (
                f"{blocked_device_ServiceName} {blocked_device_DeviceInst}"
            )
            result_dict["BSOD_Suspicious_Device"] = BSOD_Suspicious_Device
            # logger.info(f'BSOD_Suspicious_Device: {BSOD_Suspicious_Device}')

        self.clue_dict.update(result_dict)
