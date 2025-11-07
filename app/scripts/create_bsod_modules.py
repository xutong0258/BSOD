# -*- coding: utf-8 -*-
# @Date     : 2025/9/30 15:49
# @Author   : q275343119
# @File     : create_bsod_modules.py
# @Description:

from app.config.config_loader import config
from app.db.neo4j_cli import Neo4jClient
from app.utils.logger_util import logger
from app.models.BSOD.entity import Module

# 初始化14个场景

# 1.Automatic
automatic = Module(
    name="Automatic",
    module_id="Automatic",
    level="L1",
    output_clues=[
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
)

# 2.Sysinfo
sysinfo = Module(
    name="Sysinfo",
    module_id="Sysinfo",
    level="L1",
    output_clues=[
        "vertarget_Context",
        "OS Version ID",
        "cpuinfo_Context",
        "cpumicrocode_context",
        "cpuspeed_context",
        "CPUID",
        "smbios_context",
    ],
)
# 3.CurrentThread
current_thread = Module(
    name="CurrentThread",
    module_id="CurrentThread",
    level="L1",
    output_clues=[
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
)
# 4.Process
process = Module(
    name="Process",
    module_id="Process",
    level="L1",
    output_clues=["VM_context"],
)
# 5.Storage
storage = Module(
    name="Storage",
    module_id="Storage",
    level="L1",
    output_clues=[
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
)
# 6.PnP
pnp = Module(
    name="PnP",
    module_id="PnP",
    level="L1",
    output_clues=[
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
)
# 7.ACPI
acpi = Module(
    name="ACPI",
    module_id="ACPI",
    level="L2",
    output_clues=[
        "ACPI_Method_Address",
        "ACPI_Method_Object",
        "ACPI_Method_Status",
        "ACPI_Method_Context",
        "ACPI_Method_AMLPointer",
    ],
)
# 8.NDIS
ndis = Module(
    name="NDIS",
    module_id="NDIS",
    level="L3",
    output_clues=[
        "NDIS_OID_Context",
        "NDIS_OID_Pending_Status",
        "Ndis_netadapter1_address",
        "Ndis_netadapter1_name",
        "Ndis_netadapter2_address",
        "Ndis_netadapter2_name",
        "NDIS_netadapter1_Context",
        "NDIS_netadapter2_Context",
    ],
)
# 9.USB
usb = Module(
    name="USB",
    module_id="USB",
    level="L3",
    output_clues=["usb_tree_Context"],
)
# 10.WHEA_0x124
whea_0x124 = Module(
    name="WHEA_0x124",
    module_id="WHEA_0x124",
    level="L2",
    output_clues=[
        "WHEA_ERROR_RECORD_Addres",
        "WHEA_ERROR_RECORD_Context",
        "WHEA_ERROR_RECORD_Type",
        "WHEA_Context",
        "BSOD_Suspicious_Device",
    ],
)
# 11.Power_0x9f_3
power_0x9f_3 = Module(
    name="Power_0x9f_3",
    module_id="Power_0x9f_3",
    level="L2",
    output_clues=[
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
)
# 12.Power_0x9f_4
power_0x9f_4 = Module(
    name="Power_0x9f_4",
    module_id="Power_0x9f_4",
    level="L1",
    output_clues=[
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
)
# 13.DPC_0x133
dpc_0x133 = Module(
    name="DPC_0x133",
    module_id="DPC_0x133",
    level="L2",
    output_clues=[
        "swd_DPCTimeout_CPU",
        "swd_DPCTimeout_Context",
        "dpcwatchdog_context",
        "thread_Context",
        "running_Context",
    ],
)
# 14.locks_0xE2
locks_0xE2 = Module(
    name="Locks_0xE2",
    module_id="Locks_0xE2",
    level="L2",
    output_clues=[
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
)


def main():
    neo4j_client = Neo4jClient(
        uri=config.get("NEO4J_URL"),
        user=config.get("NEO4J_UESR"),
        password=config.get("NEO4J_PASSWORD"),
    )
    logger.info("导入module")
    for module in (
        automatic,
        sysinfo,
        current_thread,
        process,
        storage,
        pnp,
        acpi,
        ndis,
        usb,
        whea_0x124,
        power_0x9f_3,
        power_0x9f_4,
        dpc_0x133,
        locks_0xE2,
    ):
        logger.info(f"导入 {module.name}")
        neo4j_client.create_node(module)


if __name__ == "__main__":
    main()
