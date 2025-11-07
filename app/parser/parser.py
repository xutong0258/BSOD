import os.path

import yaml

from app.models.BSOD.entity import BSOD, Module
from app.models.BSOD.relation import HAS_MODULE

current_file = os.path.abspath(__file__)
grandparent = os.path.dirname(os.path.dirname(os.path.dirname(current_file)))
data_dir = os.path.join(grandparent, "data")

Automatic = Module(name="Automatic", level="Level 1", module_id=1)
Sysinfo = Module(name="Sysinfo", level="Level 1", module_id=2)
Current = Module(name="Current Thread", level="Level 1", module_id=3)
Process = Module(name="Process", level="Level 1", module_id=4)
Storage = Module(name="Storage", level="Level 1", module_id=5)
PnP = Module(name="PnP", level="Level 1", module_id=6)
ACPI = Module(name="ACPI", level="Level 2", module_id=7)
NDIS = Module(name="NDIS", level="Level 3", module_id=8)
USB = Module(name="USB", level="Level 3", module_id=9)
WHEA_0x124 = Module(name="WHEA_0x124", level="Level 2", module_id=10)
Power_0x9f_3 = Module(name="Power_0x9f_3", level="Level 2", module_id=11)
Power_0x9f_4 = Module(name="Power_0x9f_4", level="Level 1", module_id=12)
DPC_0x133 = Module(name="DPC_0x133", level="Level 2", module_id=13)
locks_0xE2 = Module(name="locks_0xE2", level="Level 2", module_id=14)


def parse_yaml(file_name: str):
    file_path = os.path.join(data_dir, file_name)
    with open(file_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    print(config)
    return config


class ParserYaml:
    def __init__(
        self,
        clue_file_name: str,
        command_file_name: str,
        command_result_file_name: str,
        title: str,
        desc: str = None,
    ):
        self.title = title
        self.desc = desc
        self.clue_file_name = clue_file_name
        self.command_file_name = command_file_name
        self.command_result_file_name = command_result_file_name

    def _load_data(self):
        self.clue_dict = parse_yaml(self.clue_file_name)
        self.command_list = parse_yaml(self.command_file_name)
        self.command_result_dict = parse_yaml(self.command_result_file_name)

    def start(self):
        bsod = BSOD(title=self.title, description=self.desc, bsod_id=1)
        module_list = [
            Automatic,
            Sysinfo,
            Process,
            Storage,
            PnP,
            NDIS,
            USB,
            locks_0xE2,
        ]
        bsod_module_relation_list = [
            HAS_MODULE(from_id=bsod.bsod_id, to_id=Automatic.module_id),
            HAS_MODULE(from_id=bsod.bsod_id, to_id=Sysinfo.module_id),
            HAS_MODULE(from_id=bsod.bsod_id, to_id=Process.module_id),
            HAS_MODULE(from_id=bsod.bsod_id, to_id=Storage.module_id),
            HAS_MODULE(from_id=bsod.bsod_id, to_id=PnP.module_id),
            HAS_MODULE(from_id=bsod.bsod_id, to_id=NDIS.module_id),
            HAS_MODULE(from_id=bsod.bsod_id, to_id=USB.module_id),
            HAS_MODULE(from_id=bsod.bsod_id, to_id=locks_0xE2.module_id),
        ]

        command_list = []

        for c in self.command_list:
            # 1. 实例化命令
            # 2. 找到命令对应的module
            # 3. 找到命名对应的Clue
            pass
