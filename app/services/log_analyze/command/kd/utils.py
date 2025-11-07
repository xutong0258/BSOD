# -*- coding: utf-8 -*-
# @Date     : 2025/10/10 11:56
# @Author   : q275343119
# @File     : utils.py
# @Description:
from app.utils.logger_util import logger


def get_storadapter_driver_and_address(input_line, result_dict, index):
    storadapter_adapter_driver = None
    storadapter_adapter_address = None

    if r"\Driver" in input_line:
        split_list = input_line.split(" ")
        # logger.info(f'split_list: {split_list}')

        storadapter_adapter_driver = split_list[0]
        result_dict[f"storadapter_adapter{index}_driver"] = storadapter_adapter_driver
        logger.info(f"storadapter_adapter_driver: {storadapter_adapter_driver}")

        for idx, line in enumerate(split_list):
            if "" != line and idx > 0:
                result_dict[f"storadapter_adapter{index}_address"] = line
                logger.info(f"storadapter_adapter_address: {line}")
                break
    return storadapter_adapter_driver, storadapter_adapter_address


def parse_storadapter_driver_and_address(input_list, result_dict):
    # logger.info(f'input_list: {input_list}')
    get_storadapter_driver_and_address(input_list[0], result_dict, 1)
    if len(input_list) > 1:
        get_storadapter_driver_and_address(input_list[1], result_dict, 2)
    return
