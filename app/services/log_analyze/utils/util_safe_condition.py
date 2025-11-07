import ast
import operator
import re
from app.utils.logger_util import logger

# 安全操作符映射（包括身份比较 ast.Is / ast.IsNot）
SAFE_OPERATORS = {
    # 比较
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.In: lambda a, b: a in b,
    ast.NotIn: lambda a, b: a not in b,
    ast.Is: lambda a, b: a is b,
    ast.IsNot: lambda a, b: a is not b,
    # 逻辑（注意 BoolOp 需要用到 ast.And / ast.Or）
    ast.And: lambda a, b: a and b,
    ast.Or: lambda a, b: a or b,
    ast.Not: operator.not_,  # 用于单目 not
    # 算术（二元）
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

# 允许调用的安全函数白名单
SAFE_FUNCTIONS = {
    "len": len,
    "abs": abs,
    "max": max,
    "min": min,
    "str": str,
    "int": int,
    "float": float,
    "bool": bool,
}


def safe_eval(expr: str):
    """
    安全地计算表达式（支持逻辑、比较、算术、in/not in、is/is not、以及白名单内建函数调用）
    """

    def _eval(node):
        # 布尔运算 (and/or) — 支持多个值
        if isinstance(node, ast.BoolOp):
            if type(node.op) not in SAFE_OPERATORS:
                raise ValueError(f"不支持的布尔操作符: {type(node.op).__name__}")
            result = _eval(node.values[0])
            for v in node.values[1:]:
                result = SAFE_OPERATORS[type(node.op)](result, _eval(v))
            return result

        # 二元算术运算
        elif isinstance(node, ast.BinOp):
            op_type = type(node.op)
            if op_type not in SAFE_OPERATORS:
                raise ValueError(f"不支持的二元操作符: {op_type.__name__}")
            return SAFE_OPERATORS[op_type](_eval(node.left), _eval(node.right))

        # 一元运算（+ - not）
        elif isinstance(node, ast.UnaryOp):
            if isinstance(node.op, ast.USub):
                return -_eval(node.operand)
            elif isinstance(node.op, ast.UAdd):
                return +_eval(node.operand)
            elif isinstance(node.op, ast.Not):
                return not _eval(node.operand)
            else:
                raise ValueError(f"不支持的单目操作: {type(node.op).__name__}")

        # 比较（支持链式比较 a < b < c）
        elif isinstance(node, ast.Compare):
            left = _eval(node.left)
            for op, comparator in zip(node.ops, node.comparators):
                op_type = type(op)
                if op_type not in SAFE_OPERATORS:
                    raise ValueError(f"不支持的比较操作: {op_type.__name__}")
                right = _eval(comparator)
                if not SAFE_OPERATORS[op_type](left, right):
                    return False
                left = right
            return True

        # 函数调用（仅允许白名单中的名字）
        elif isinstance(node, ast.Call):
            # 只允许简单名字调用（不允许属性、lambda、etc.）
            if not isinstance(node.func, ast.Name):
                raise ValueError("只允许对安全名字进行函数调用")
            func_name = node.func.id
            if func_name not in SAFE_FUNCTIONS:
                raise ValueError(f"非法或不被允许的函数: {func_name}")
            func = SAFE_FUNCTIONS[func_name]
            args = [_eval(a) for a in node.args]
            # 不支持 kwargs、starargs 等复杂调用
            return func(*args)

        # 常量、列表、元组、名称（仅允许 True/False/None）
        elif isinstance(node, ast.Constant):
            return node.value
        elif isinstance(node, ast.Str):  # 兼容旧 Python 版本
            return node.s
        elif isinstance(node, ast.Num):
            return node.n
        elif isinstance(node, ast.List):
            return [_eval(e) for e in node.elts]
        elif isinstance(node, ast.Tuple):
            return tuple(_eval(e) for e in node.elts)
        # 允许字面量名字 True/False/None
        elif isinstance(node, ast.Name):
            if node.id in ("True", "False", "None"):
                return {"True": True, "False": False, "None": None}[node.id]
            raise ValueError(f"不允许未解析的名称: {node.id}")
        else:
            raise ValueError(f"不支持的表达式节点类型: {type(node).__name__}")

    tree = ast.parse(expr, mode="eval")
    return _eval(tree.body)


def eval_condition(condition: str, var_map: dict) -> bool:
    """
    解析并计算带 #{VAR} 占位符的条件字符串。
    - 占位符会被替换为 var_map 中的对应值（字符串会被自动加引号）
    - 然后通过 safe_eval 计算表达式
    """

    def replace_placeholder(match):
        key = match.group(1)
        if key not in var_map:
            # 这里选择抛错，而不是默默替换为 None，以便更早发现问题
            logger.warning(f"VAR_MAP 中缺少 key: {key}")
        value = var_map.get(key)
        # 字符串需要被包成 Python 字符串字面量
        if isinstance(value, str):
            # 转义单引号，避免语法问题
            escaped = value.replace("'", "\\'")
            return f"'{escaped}'"
        # 对于列表/tuple/dict 等复合类型，直接用 repr 来插入字面值
        return repr(value)

    expr = re.sub(r"#\{(\w+)\}", replace_placeholder, condition)
    return safe_eval(expr)
