# -*- coding: utf-8 -*-
# @Date     : 2025/10/9 17:05
# @Author   : q275343119
# @File     : base.py
# @Description:


class CommandBase:
    """
    命令基础类
    """

    def run(self, *args, **kwargs):
        raise NotImplementedError("")
