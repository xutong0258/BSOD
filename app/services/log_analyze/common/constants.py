# -*- coding: utf-8 -*-
# @Date     : 2025/10/9 16:24
# @Author   : q275343119
# @File     : constants.py
# @Description:
from enum import Enum
from typing import List


class BsodModulesType(Enum):
    """
    Module id 枚举
    """

    Automatic = (
        "Automatic",
        [
            "Bugcheck_Analysis",
            "Bugcheck_Code",
            "Bugcheck_P1",
            "Bugcheck_P2",
            "Bugcheck_P3",
            "Bugcheck_P4",
            "FAILURE_BUCKET_ID",
            "DISK_HARDWARE_ERROR_Status",
            "Moduel_Name",
            "Trap_FRAME_Context",
            "Context_Memory Corruption_Status",
            "Stack_Text",
            "Stack_Memory Operation Status",
        ],
        "L1",
    )
    Sysinfo = (
        "Sysinfo",
        [
            "vertarget_Context",
            "OS Version ID",
            "cpuinfo_Context",
            "cpumicrocode_context",
            "cpuspeed_context",
            "CPUID",
            "smbios_context",
        ],
        "L1",
    )
    CurrentThread = (
        "CurrentThread",
        [
            "Current_thread_context",
            "blocked_IRP_address_status",
            "blocked_IRP_address",
            "nt!PopFxActivateDevice_Status",
            "nt!PopFxActivateDevice_frameNo",
            "blocked_irp_Context",
            "blocked_irp_Driver",
            "blocked_device_Address",
            "nt!PopFxActivateDevice_address",
            "blocked_device_address",
            "blocked_irp_address",
            "blocked_device_Context",
            "blocked_device_ServiceName",
            "blocked_device_DeviceInst",
            "blocked_device_DevExta_address",
            "blocked_irp_Context",
            "blocked_irp_Driver",
            "System_State_Context",
            "Device_State_Context",
            "BSOD_Suspicious_Driver",
            "BSOD_Suspicious_Device",
            "running_Context",
        ],
        "L1",
    )
    Process = ("Process", ["VM_context"], "L1")
    Storage = (
        "Storage",
        [
            "Storclass_FDO1_Context",
            "Storclass_FDO2_Context",
            "Storclass_FDO1_DeviceID",
            "Storclass_FDO2_DeviceID",
            "Storclass_FDO1_Failed Requests Status",
            "Storclass_FDO2_Failed Requests Status",
            "storadapter_adapter1_Context",
            "storadapter_adapter2_Context",
            "storadapter_adapter1_driver",
            "storadapter_adapter2_driver",
            "storadapter_adapter1_Lost",
            "storadapter_adapter2_Lost",
            "storadapter_storunit1_context",
            "storadapter_storunit1_Outstanding IRP_Context",
            "storadapter_storunit1_Outstanding IRP_Status",
            "storadapter_storunit2_context",
            "storadapter_storunit2_Outstanding IRP_Context",
            "storadapter_storunit2_Outstanding IRP_Status",
        ],
        "L1",
    )
    PnP = (
        "PnP",
        [
            "blocked_IRP_address_status",
            "blocked_IRP_address",
            "blocked_irp_Context",
            "blocked_irp_Driver",
            "blocked_device_Address",
            "blocked_device_Context",
            "blocked_device_ServiceName",
            "blocked_device_DeviceInst",
            "blocked_device_DevExta_address",
            "Pending_Removal_Status",
            "Pending_Removal_Context",
        ],
        "L1",
    )
    ACPI = (
        "ACPI",
        [
            "ACPI_Method_Address",
            "ACPI_Method_Object",
            "ACPI_Method_Status",
            "ACPI_Method_Context",
            "ACPI_Method_AMLPointer",
        ],
        "L2",
    )
    NDIS = (
        "NDIS",
        [
            "NDIS_OID_Context",
            "NDIS_OID_Pending_Status",
            "Ndis_netadapter1_address",
            "Ndis_netadapter1_name",
            "Ndis_netadapter2_address",
            "Ndis_netadapter2_name",
            "NDIS_netadapter1_Context",
            "NDIS_netadapter2_Context",
        ],
        "L3",
    )
    USB = ("USB", ["usb_tree_Context"], "L3")
    WHEA_0x124 = (
        "WHEA_0x124",
        [
            "WHEA_ERROR_RECORD_Addres",
            "WHEA_ERROR_RECORD_Context",
            "WHEA_ERROR_RECORD_Type",
            "WHEA_Context",
            "BSOD_Suspicious_Device",
        ],
        "L2",
    )
    Power_0x9f_3 = (
        "Power_0x9f_3",
        [
            "blocked_device_Address",
            "blocked_device_Context",
            "blocked_device_ServiceName",
            "blocked_device_DeviceInst",
            "blocked_irp_Address",
            "blocked_irp_Context",
            "blocked_irp_Driver",
            "System_State_Context",
            "Device_State_Context",
            "BSOD_Suspicious_Driver",
        ],
        "L2",
    )
    Power_0x9f_4 = (
        "Power_0x9f_4",
        [
            "blocked_thread_Address",
            "blocked_thread_context",
            "blocked_IRP_address_status",
            "blocked_IRP_address",
            "nt!PopFxActivateDevice_Status",
            "nt!PopFxActivateDevice_frameNo",
            "blocked_irp_Context",
            "blocked_irp_Driver",
            "blocked_device_Address",
            "nt!PopFxActivateDevice_address",
            "blocked_device_address",
            "blocked_irp_address",
            "blocked_device_Context",
            "blocked_device_ServiceName",
            "blocked_device_DeviceInst",
            "blocked_device_DevExta_address",
            "blocked_irp_Context",
            "blocked_irp_Driver",
            "System_State_Context",
            "Device_State_Context",
            "BSOD_Suspicious_Driver",
            "BSOD_Suspicious_Device",
        ],
        "L1",
    )
    DPC_0x133 = (
        "DPC_0x133",
        [
            "swd_DPCTimeout_CPU",
            "swd_DPCTimeout_Context",
            "dpcwatchdog_context",
            "thread_Context",
            "running_Context",
        ],
        "L2",
    )
    Locks_0xE2 = (
        "Locks_0xE2",
        [
            "locks_thread_Address",
            "locks_thread_Status",
            "blocked_thread_Address",
            "blocked_thread_context",
            "blocked_IRP_address_status",
            "blocked_IRP_address",
            "nt!PopFxActivateDevice_Status",
            "nt!PopFxActivateDevice_frameNo",
            "blocked_irp_Context",
            "blocked_irp_Driver",
            "blocked_device_Address",
            "nt!PopFxActivateDevice_address",
            "blocked_device_address",
            "blocked_irp_address",
            "blocked_device_Context",
            "blocked_device_ServiceName",
            "blocked_device_DeviceInst",
            "blocked_device_DevExta_address",
            "blocked_irp_Context",
            "blocked_irp_Driver",
            "System_State_Context",
            "Device_State_Context",
            "BSOD_Suspicious_Driver",
            "BSOD_Suspicious_Device",
        ],
        "L2",
    )

    def __init__(self, module_name: str, out_clues: List[str], level: str):
        self.module_name = module_name
        self.out_clues = out_clues
        self.level = level


class BsodClueType(Enum):
    """
    线索枚举
    """

    BSOD_Suspicious_Driver = "BSOD_Suspicious_Driver"
    BUGCHECK_CODE = "BUGCHECK_CODE"
    BUGCHECK_P1 = "BUGCHECK_P1"
    BUGCHECK_P2 = "BUGCHECK_P2"
    BUGCHECK_P3 = "BUGCHECK_P3"
    BUGCHECK_P4 = "BUGCHECK_P4"
    Bugcheck_Analysis = "Bugcheck_Analysis"
    CPUID = "CPUID"
    Conext_Memory_Corruption_Status = "Conext_Memory_Corruption_Status"
    DISK_HARDWARE_ERROR_Status = "DISK_HARDWARE_ERROR_Status"
    Disk_Status_Abnormal = "Disk_Status_Abnormal"
    FAILURE_BUCKET_ID = "FAILURE_BUCKET_ID"
    MODULE_NAME = "MODULE_NAME"
    Memory_Status_Abnormal = "Memory_Status_Abnormal"
    NDIS_OID_Context = "NDIS_OID_Context"
    NDIS_OID_Pending_Status = "NDIS_OID_Pending_Status"
    NDIS_netadapter1_Context = "NDIS_netadapter1_Context"
    NDIS_netadapter2_Context = "NDIS_netadapter2_Context"
    Ndis_netadapter1_address = "Ndis_netadapter1_address"
    Ndis_netadapter1_name = "Ndis_netadapter1_name"
    Ndis_netadapter2_address = "Ndis_netadapter2_address"
    Ndis_netadapter2_name = "Ndis_netadapter2_name"
    OS_Version_ID = "OS_Version_ID"
    STACK_TEXT = "STACK_TEXT"
    Stack_Memory_Operation_Status = "Stack_Memory_Operation_Status"
    Trap_Frame_Context = "Trap_Frame_Context"
    VM_Context = "VM_Context"
    cpuinfo_Context = "cpuinfo_Context"
    cpumicrocode_context = "cpumicrocode_context"
    cpuspeed_context = "cpuspeed_context"
    dpcwatchdog_context = "dpcwatchdog_context"
    pending_Removal_status = "pending_Removal_status"
    running_Context = "running_Context"
    smbios_context = "smbios_context"
    swd_DPCTimeout_Context = "swd_DPCTimeout_Context"
    thread_Context = "thread_Context"
    usb_tree_Context = "usb_tree_Context"
    vertarget_Context = "vertarget_Context"
    Storclass_FDO1_address = "Storclass_FDO1_address"
    Storclass_FDO1_DeviceID = "Storclass_FDO1_DeviceID"
    Storclass_FDO1_Context = "Storclass_FDO1_Context"
    Storclass_FDO1_Failed_Requests_Status = "Storclass_FDO1_Failed_Requests_Status"
    Intel_Platform_Status = "Intel_Platform_Status"
    AMD_Platform_Status = "AMD_Platform_Status"


class RootCauseType(Enum):
    """
    根因枚举
    """

    # device
    Intel_CPU = "Intel CPU"
    AMD_CPU = "AMD CPU"
    Intel_Memory = "Intel Memory"
    AMD_Memory = "AMD Memory"
    Disk = "Disk"
    Intel_Platform = "Intel Platform"
    AMD_Platform = "AMD Platform"
    ACPI = "ACPI"
    OS = "OS"
    # driver
    Intel_iGPU = "Intel iGPU"
    AMD_iGPU = "AMD iGPU"
    NVidia_dGPU = "NVidia dGPU"
    Audio = "Audio"
    WLAN = "WLAN"
    BT = "BT"
    Camera = "Camera"
