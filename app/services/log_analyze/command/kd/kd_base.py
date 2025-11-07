# -*- coding: utf-8 -*-
# @Date     : 2025/10/9 17:08
# @Author   : q275343119
# @File     : kd_base.py
# @Description:
from app.services.log_analyze.command.base import CommandBase
from app.services.log_analyze.executer.kd import KdExecutor
from app.utils.logger_util import logger


def get_list_text_line(result, text):
    text_line = ""
    if result is None:
        return text_line

    for item in result:
        if text in item:
            text_line = item
            break
    return text_line


def get_list_text_line_first_index(input_list, text):
    index = None
    if input_list is None:
        return index

    for idx, line in enumerate(input_list):
        if text in line:
            index = idx
            break
    return index


class KdCommand(CommandBase):
    name = "cmd"

    def __init__(
        self,
        executor: KdExecutor,
        cmd: str = None,
        params: dict = None,
        content: str = None,
        level: int = 1,
    ):
        self.executor = executor
        self.cmd = cmd
        self.params = params
        self.content = content if content is not None else cmd
        self.out_put = ""
        self.clue_dict = {}
        self.level = level

    def run(self):
        self.out_put = self.executor.send_command(self.content)
        self._parse()
        return self.out_put, self.clue_dict

    def _parse(self):
        return

    @staticmethod
    def get_text_with_start_and_end(str_list, start_text, end_text):
        """
        解析日志文件中从!devstack开始到ServiceName is结束的目标片段
        :param log_file: 日志文件路径（如level_2_log.txt）
        :return: 目标解析片段（字符串格式），若解析失败返回None
        """
        # logger.info(f'log_file:{log_file}')
        # 2. 定位目标片段的起始行（包含"!devstack"的首行，即命令行起始）
        start_idx = None
        for idx, line in enumerate(str_list):
            if start_text in line:  # 匹配起始标记
                start_idx = idx
                # logger.info(f'start_idx: {start_idx}')
                break
        if start_idx is None:
            logger.info(f"❌ 未在日志中找到起始标记:{start_text}")
            # logger.info(f'str_list:{str_list}')
            return None

        # 3. 定位目标片段的结束行（包含"ServiceName is"的行）
        end_idx = None
        # 从起始行之后开始查找，避免跨片段匹配
        for idx, line in enumerate(str_list[start_idx + 1 :]):
            if end_text in line:
                end_idx = start_idx + idx  # 转换为全局索引
                break
        if end_idx is None:
            logger.info(f"❌ 未在日志中找到结束标记{end_text}")
            target_segment = str_list[start_idx:]
        else:  # case 1.3 include end text
            target_segment = str_list[start_idx : end_idx + 2]

        # logger.info(f'target_segment:\n{target_segment}')
        final_list = list()
        for item in target_segment:
            item = item.strip()
            if item:
                final_list.append(item)
        return final_list

    @staticmethod
    def remove_list_text_with_target_text(
        input_list, remove_target_text_1, remove_target_text_2
    ):
        new_list = []
        if input_list is None:
            return new_list

        for item in input_list:
            item = item.replace(remove_target_text_1, "").strip()
            item = item.replace(remove_target_text_2, "").strip()
            if item:
                new_list.append(item)
        return new_list

    @staticmethod
    def update_dict_by_parse(cmd_output_list, item_list, result_dict):
        for item in item_list:
            value = get_list_text_line(cmd_output_list, f"{item}")
            value = value.replace(f"{item}:", "").strip()
            result_dict[f"{item}"] = value
        return

    @staticmethod
    def get_list_text_count(result, text):
        count = 0
        if result is None:
            return count

        for item in result:
            if text in item:
                count = count + 1
        return count

    @staticmethod
    def update_context_with_list(cmd_output_list, result_dict, key):
        target_str = None
        index = get_list_text_line_first_index(cmd_output_list, "kd>")
        if index is not None:
            target_list = cmd_output_list[index + 1 :]
            target_str = "\n".join(target_list)
        else:
            if cmd_output_list:
                target_str = "\n".join(cmd_output_list)

        if target_str:
            result_dict[key] = target_str
        return

    @staticmethod
    def get_Stack_Memory_Operation_Status(result):
        Stack_Memory_Operation_Status = 0
        for idx, line in enumerate(result):
            if "nt!KeBugCheck" in line:
                # logger.info(f'line: {line}')
                target_line = result[idx + 1]
                target_line = target_line.lower()
                # logger.info(f'last_line: {last_line}')
                if (
                    "nt!mi" in target_line
                    or "nt!kipagefault" in target_line
                    or "nt!mm" in target_line
                ):
                    Stack_Memory_Operation_Status = 1
                    break
                target_line = result[idx + 2]
                target_line = target_line.lower()
                # logger.info(f'last_line: {last_line}')
                if (
                    "nt!mi" in target_line
                    or "nt!kipagefault" in target_line
                    or "nt!mm" in target_line
                ):
                    Stack_Memory_Operation_Status = 1
                    break
        return Stack_Memory_Operation_Status

    @staticmethod
    def get_list_text_line(result, text):
        text_line = ""
        if result is None:
            return text_line

        for item in result:
            if text in item:
                text_line = item
                break
        return text_line

    @staticmethod
    def get_list_text_line_first_index(input_list, text):
        index = None
        if input_list is None:
            return index

        for idx, line in enumerate(input_list):
            if text in line:
                index = idx
                break
        return index

    @staticmethod
    def get_list_first_valide_adress(result):
        return_value = None
        for item in result:
            if len(item) > 4 and "ffff" in item:
                return item
        return return_value

    @staticmethod
    def get_list_text_line_last_index(input_list, text):
        index = None
        if input_list is None:
            return index

        for idx, line in enumerate(input_list):
            if text in line:
                index = idx
        return index

    @staticmethod
    def get_list_first_valide_value(result):
        return_value = None
        for item in result:
            if len(item) > 3:
                return item
        return return_value

    @staticmethod
    def get_stack_begin_index(input_list):
        index = None
        for idx, line in enumerate(input_list):
            line = line.strip()
            # logger.info(f'line: {line}, idx: {idx}')
            if ">" in line and "kd>" not in line:
                index = idx
                break
        return index

    @staticmethod
    def get_address_by_list(input_list):
        adress = None
        for item in input_list:
            if len(item) > 3:
                adress = item
                break
        return adress

    @staticmethod
    def get_list_strip(result):
        text_lines = []
        if result is None:
            return text_lines

        for item in result:
            item = item.strip("\n")
            item = item.strip()
            if item:
                # logger.info(f'item:{item}')
                text_lines.append(f"{item}")
        return text_lines

    @staticmethod
    def update_context(input_str, result_dict, key):
        cmd_output_list = input_str.splitlines()
        index = get_list_text_line_first_index(cmd_output_list, "kd>")
        if index is not None:
            target_list = cmd_output_list[index + 1 :]
            target_str = "\n".join(target_list)
            result_dict[key] = target_str
        else:
            result_dict[key] = input_str
        return

    @staticmethod
    def get_list_text_lines(result, text):
        text_lines = []
        if result is None:
            return text_lines
        for item in result:
            value = item.strip("\n")
            value = item.strip()
            if value and text in value:
                text_lines.append(value)
        return text_lines

    def get_DPC_Timeout_Cout_cpu_P1_0(self, input_list):
        # logger.info(f'input_list:{input_list}')
        cpu_num = None
        Period_line = input_list[2]
        logger.info(f"Period_line:{Period_line}")

        split_list = Period_line.split(" ")
        split_list = self.get_list_strip(split_list)
        Period = split_list[3]
        logger.info(f"Period:{Period}")

        DPC_Timeout_Cout_line = input_list[3]
        logger.info(f"DPC_Timeout_Cout_line:{DPC_Timeout_Cout_line}")

        split_list = DPC_Timeout_Cout_line.split(" ")
        split_list = self.get_list_strip(split_list)
        logger.info(f"split_list:{split_list}")
        DPC_Timeout_Cout = split_list[3]
        logger.info(f"DPC_Timeout_Cout:{DPC_Timeout_Cout}")

        if eval(DPC_Timeout_Cout) > eval(Period):
            colon_index = Period_line.index(":")
            cpu_num = Period_line[0:colon_index]
            logger.info(f"cpu_num:{cpu_num}")
        return cpu_num

    def get_swd_DPCTimeout_CPU_P1_0(self, log_lines):
        log_lines = self.get_list_strip(log_lines[1:])
        # logger.info(f'log_lines:{log_lines}')

        # logger.info(f'log_lines len:{len(log_lines)}')

        index = self.get_cpu_index(log_lines)
        # logger.info(f'index:{log_lines[index]}')

        cpu_group_list = log_lines[index:]
        # logger.info(f'cpu_group_list:{cpu_group_list}')

        len_cpu_group_list = len(cpu_group_list)
        logger.info(f"len_cpu_group_list:{len_cpu_group_list}")

        cpu_group_count = len_cpu_group_list / 5
        logger.info(f"cpu_group_count:{cpu_group_count}")

        cpu_num = None
        for idx in range(int(cpu_group_count)):
            # logger.info(f'idx:{idx}')
            start_idx = idx * 5
            end_idx = (idx + 1) * 5
            tmp_group_list = cpu_group_list[start_idx:end_idx]
            tmp_cpu_num = self.get_DPC_Timeout_Cout_cpu_P1_0(tmp_group_list)
            logger.info(f"tmp_cpu_num:{tmp_cpu_num}")
            if tmp_cpu_num:
                cpu_num = int(tmp_cpu_num)
        return cpu_num

    def get_swd_DPCTimeout_CPU_P1_1(self, log_lines):
        log_lines = self.get_list_strip(log_lines[1:])
        # logger.info(f'log_lines:{log_lines}')

        # logger.info(f'log_lines len:{len(log_lines)}')

        index = self.get_cpu_index(log_lines)
        # logger.info(f'index:{log_lines[index]}')

        cpu_group_list = log_lines[index:]
        # logger.info(f'cpu_group_list:{cpu_group_list}')

        len_cpu_group_list = len(cpu_group_list)
        logger.info(f"len_cpu_group_list:{len_cpu_group_list}")

        cpu_group_count = len_cpu_group_list / 5
        logger.info(f"cpu_group_count:{cpu_group_count}")

        cpu_num = None
        for idx in range(int(cpu_group_count)):
            # logger.info(f'idx:{idx}')
            start_idx = idx * 5
            end_idx = (idx + 1) * 5
            tmp_group_list = cpu_group_list[start_idx:end_idx]
            tmp_cpu_num = self.get_DPC_Timeout_Cout_cpu_P1_1(tmp_group_list)
            logger.info(f"tmp_cpu_num:{tmp_cpu_num}")
            if tmp_cpu_num:
                cpu_num = int(tmp_cpu_num)
        return cpu_num

    def get_DPC_Timeout_Cout_cpu_P1_1(self, input_list):
        # logger.info(f'input_list:{input_list}')
        cpu_num = None
        DPC_Count_line = input_list[1]
        logger.info(f"DPC_Count_line:{DPC_Count_line}")

        split_list = DPC_Count_line.split(" ")
        split_list = self.get_list_strip(split_list)
        DPC_Count = split_list[3]
        logger.info(f"DPC_Count:{DPC_Count}")

        DPC_Timeout_Period_line = input_list[2]
        logger.info(f"DPC_Timeout_Period_line:{DPC_Timeout_Period_line}")

        split_list = DPC_Timeout_Period_line.split(" ")
        split_list = self.get_list_strip(split_list)
        logger.info(f"split_list:{split_list}")
        DPC_Timeout_Period = split_list[3]
        logger.info(f"DPC_Timeout_Period:{DPC_Timeout_Period}")

        if eval(DPC_Count) > eval(DPC_Timeout_Period):
            colon_index = DPC_Count_line.index(":")
            cpu_num = DPC_Count_line[0:colon_index]
            logger.info(f"cpu_num:{cpu_num}")
        return cpu_num

    @staticmethod
    def parse_locks_content(log_lines):
        thread_contention_pairs = {}
        max_count = 0
        max_thread_name = None
        for idx, line in enumerate(log_lines):
            if "Contention Count =" in line:
                # logger.info(f'line {line}')
                Contention_Count = line.split("Contention Count =")[1]
                if "Threads:" in log_lines[idx + 2]:
                    thread_idx = idx + 2
                else:
                    thread_idx = idx + 1
                thread = log_lines[thread_idx]
                # logger.info(f'thread: {thread}')
                thread = thread.split("Threads:")[1]
                thread_contention_pairs[thread] = Contention_Count

                if int(Contention_Count) > max_count:
                    max_count = int(Contention_Count)
                    max_thread_name = thread

        return thread_contention_pairs, max_thread_name

    @staticmethod
    def get_cpu_index(input_list):
        index = None
        for idx, line in enumerate(input_list):
            if "CPU Type" in line:
                index = idx + 1
                logger.info(f"CPU Type index:{index}")
        return index
