# -*- coding: utf-8 -*-
# @Date     : 2025/10/10 11:26
# @Author   : q275343119
# @File     : storage_kd.py
# @Description:
from app.services.log_analyze.command.kd.kd_base import KdCommand
from app.services.log_analyze.command.kd.utils import (
    parse_storadapter_driver_and_address,
)
from app.services.log_analyze.common.constants import BsodClueType
from app.services.log_analyze.executer.kd import KdExecutor
from app.utils.logger_util import logger


class KdLoadStorage(KdCommand):
    name = ".load storagekd"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd=".load storagekd")

    def _parse(self):
        """
        无输出
        :return:
        """
        self.clue_dict["KdLoadStorage_default_clue"] = 1


class KdStorClass(KdCommand):
    name = "!storclass"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd="!storclass")

    def _parse(self):
        cmd_output_list = self.out_put.splitlines()
        for idx, line in enumerate(cmd_output_list):
            if "FDO" in line and "# Device ID" in line:
                Storclass_FDO1_address = cmd_output_list[idx + 2]
                # logger.info(f'Storclass_FDO1: {Storclass_FDO1_address}')
                split_list = Storclass_FDO1_address.split(" ")
                # logger.info(f'split_list: {split_list}')

                Storclass_FDO1_address = split_list[0]
                Storclass_FDO1_DeviceID = f"{split_list[5]} {split_list[6]}"

                logger.info(
                    f"{BsodClueType.Storclass_FDO1_address.value}: {Storclass_FDO1_DeviceID}"
                )
                logger.info(
                    f"{BsodClueType.Storclass_FDO1_DeviceID.value}: {Storclass_FDO1_address}"
                )

                self.clue_dict[BsodClueType.Storclass_FDO1_address.value] = (
                    Storclass_FDO1_address
                )
                self.clue_dict[BsodClueType.Storclass_FDO1_DeviceID.value] = (
                    Storclass_FDO1_DeviceID
                )

        # result_dict['NDIS_OID_Context'] = result

        return


class KdStorageStorClass(KdCommand):
    name = "!storagekd.storclass"

    def __init__(self, executor: KdExecutor, content: str):
        super().__init__(executor, cmd="!storagekd.storclass", content=content)

    def _parse(self):
        cmd_output_list = self.out_put.splitlines()
        self.clue_dict[BsodClueType.Storclass_FDO1_Context.value] = cmd_output_list

        # need logic
        count = self.get_list_text_count(cmd_output_list, "Retried")
        if count > 4:
            Storclass_FDO1_Failed_Requests_Status = 1
        else:
            Storclass_FDO1_Failed_Requests_Status = 0

        self.clue_dict[BsodClueType.Storclass_FDO1_Failed_Requests_Status.value] = (
            Storclass_FDO1_Failed_Requests_Status
        )

        return


class KdStoradapter(KdCommand):
    name = "!storadapter"

    def __init__(self, executor: KdExecutor):
        super().__init__(executor, cmd="!storadapter")

    def _parse(self):
        cmd_output_list = self.out_put.splitlines()
        result_dict = {}
        for idx, line in enumerate(cmd_output_list):
            # logger.info(f'line: {line}')
            if "Driver" in line and "Object" in line:
                # logger.info(f'line: {line}')
                parse_storadapter_driver_and_address(
                    cmd_output_list[idx + 2 : idx + 4], result_dict
                )
        self.clue_dict.update(result_dict)
        return


class KdStoradapter1(KdCommand):
    name = "!storadapter1"

    def __init__(self, executor: KdExecutor, content: str):
        super().__init__(executor, cmd="!storadapter", content=content)

    def _parse(self):
        cmd_output_list = self.out_put.splitlines()
        result_dict = {}
        self.parse_storadapter_storadapter_adapter1_address(
            cmd_output_list, result_dict
        )
        self.clue_dict.update(result_dict)
        return

    def parse_storadapter_storadapter_adapter1_address(
        self, cmd_output_list, result_dict
    ):
        result_dict["storadapter_adapter1_Context"] = cmd_output_list

        count = self.get_list_text_count(cmd_output_list, "SurpriseRemoval")
        if count:
            storadapter_adapter1_SurpriseRemoval_Status = 1
        else:
            storadapter_adapter1_SurpriseRemoval_Status = 0
        result_dict["storadapter_adapter1_SurpriseRemoval_Status"] = (
            storadapter_adapter1_SurpriseRemoval_Status
        )

        self.parse_storadapter_storadapter_adapter_address1_sub(
            cmd_output_list, result_dict
        )

        return

    def parse_storadapter_storadapter_adapter_address1_sub(
        self, cmd_output_list, result_dict
    ):
        first_index = self.get_list_text_line_first_index(cmd_output_list, "Product")
        if first_index:
            target_line = cmd_output_list[first_index + 3]
            # logger.info(f'target_line:{target_line}')

            split_list = target_line.split(" ")
            # logger.info(f'split_list:{split_list}')
            storadapter_storunit1_address = self.get_list_first_valide_adress(
                split_list
            )
            # logger.info(f'storadapter_storunit1_address: {storadapter_storunit1_address}')
            if storadapter_storunit1_address:
                result_dict["storadapter_storunit1_address"] = (
                    storadapter_storunit1_address
                )
                logger.info(
                    f"storadapter_storunit1_address: {storadapter_storunit1_address}"
                )

        last_index = self.get_list_text_line_last_index(cmd_output_list, "Product")
        if last_index and last_index != first_index:
            target_line = cmd_output_list[last_index + 3]
            # logger.info(f'target_line:{target_line}')

            split_list = target_line.split(" ")
            # logger.info(f'split_list:{split_list}')
            storadapter_storunit2_address = self.get_list_first_valide_adress(
                split_list
            )
            if storadapter_storunit2_address:
                result_dict["storadapter_storunit2_address"] = (
                    storadapter_storunit2_address
                )
                logger.info(
                    f"storadapter_storunit2_address: {storadapter_storunit2_address}"
                )
        return


class KdStoradapter2(KdCommand):
    name = "!storadapter2"

    def __init__(self, executor: KdExecutor, content: str):
        super().__init__(executor, cmd="!storadapter", content=content)

    def _parse(self):
        cmd_output_list = self.out_put.splitlines()
        result_dict = {}
        self.parse_storadapter_storadapter_adapter2_address(
            cmd_output_list, result_dict
        )
        self.clue_dict.update(result_dict)
        return

    def parse_storadapter_storadapter_adapter2_address(
        self, cmd_output_list, result_dict
    ):
        result_dict["storadapter_adapter1_Context"] = cmd_output_list

        count = self.get_list_text_count(cmd_output_list, "SurpriseRemoval")
        if count:
            storadapter_adapter1_SurpriseRemoval_Status = 1
        else:
            storadapter_adapter1_SurpriseRemoval_Status = 0
        result_dict["storadapter_adapter1_SurpriseRemoval_Status"] = (
            storadapter_adapter1_SurpriseRemoval_Status
        )

        self.parse_storadapter_storadapter_adapter_address2_sub(
            cmd_output_list, result_dict
        )
        return

    def parse_storadapter_storadapter_adapter_address2_sub(
        self, cmd_output_list, result_dict
    ):
        first_index = self.get_list_text_line_first_index(cmd_output_list, "Product")
        if first_index:
            target_line = cmd_output_list[first_index + 3]
            # logger.info(f'target_line:{target_line}')

            split_list = target_line.split(" ")
            # logger.info(f'split_list:{split_list}')
            storadapter_storunit1_address = self.get_list_first_valide_value(split_list)
            result_dict["storadapter_storunit1_address"] = storadapter_storunit1_address
        return


class KdStorUnit1(KdCommand):
    name = "!storunit1"

    def __init__(self, executor: KdExecutor, content: str):
        super().__init__(executor, cmd="!storunit", content=content)

    def _parse(self):
        result_dict = {}
        result_dict["storadapter_storunit1_context"] = self.out_put
        cmd_output_list = self.out_put.splitlines()

        first_index = self.get_list_text_line_first_index(
            cmd_output_list, "[Outstanding Requests]"
        )
        storadapter_storunit1_Outstanding_IRP_Status = 0
        # logger.info(f'first_index: {first_index}')
        if first_index:
            result_dict["storadapter_storunit1_Outstanding_IRP_Context"] = (
                cmd_output_list[first_index : first_index + 6]
            )
            storadapter_storunit1_Outstanding_IRP_Status = 1
        result_dict["storadapter_storunit1_Outstanding_IRP_Status"] = (
            storadapter_storunit1_Outstanding_IRP_Status
        )
        self.clue_dict.update(result_dict)


class KdStorUnit2(KdCommand):
    name = "!storunit2"

    def __init__(self, executor: KdExecutor, content: str):
        super().__init__(executor, cmd="!storunit", content=content)

    def _parse(self):
        result_dict = {}
        result_dict["storadapter_storunit2_context"] = self.out_put
        self.clue_dict.update(result_dict)
