"""
命令行版本的日志分析工具
用法: python pipeline_cmd.py <dump_path>
"""

import sys
import argparse
from pathlib import Path
from urllib.parse import quote_plus

from app.config.config_loader import config
from app.db.mysql_cli import MySQLClient
from app.db.neo4j_cli import Neo4jClient
from app.services.log_analyze.executer.kd import KdExecutor
from app.services.log_analyze.pipeline import LogAnalyzePipeline
from app.utils.logger_util import logger


def validate_dump_path(dump_path: str) -> Path:
    """
    验证 dump 文件路径是否存在

    :param dump_path: dump 文件路径
    :return: Path 对象
    :raises: FileNotFoundError 如果文件不存在
    """
    path = Path(dump_path)
    if not path.exists():
        raise FileNotFoundError(f"错误: dump 文件不存在: {dump_path}")
    if not path.is_file():
        raise ValueError(f"错误: 路径不是文件: {dump_path}")
    return path


def create_database_client():
    """
    根据配置创建数据库客户端

    :return: 数据库客户端实例
    :raises: ValueError 如果配置不正确
    """
    client_type = config.get("CLIENT")

    if client_type == "mysql":
        # 构建 MySQL 连接 URL
        mysql_url = (
            f"mysql+pymysql://{config.get('MYSQL_USER')}:"
            f"{quote_plus(config.get('MYSQL_PASSWORD'))}@"
            f"{config.get('MYSQL_HOST')}:{config.get('MYSQL_PORT')}/"
            f"{config.get('MYSQL_DATABASE')}"
        )
        logger.info(
            f"使用 MySQL 数据库: {config.get('MYSQL_HOST')}:{config.get('MYSQL_PORT')}"
        )
        return MySQLClient(url=mysql_url, echo=False)

    elif client_type == "neo4j":
        logger.info(f"使用 Neo4j 数据库: {config.get('NEO4J_URL')}")
        return Neo4jClient(
            uri=config.get("NEO4J_URL"),
            user=config.get("NEO4J_UESR"),
            password=config.get("NEO4J_PASSWORD"),
        )

    else:
        raise ValueError(f"不支持的数据库类型: {client_type}")


def parse_arguments():
    """
    解析命令行参数

    :return: 解析后的参数
    """
    parser = argparse.ArgumentParser(
        description="BSOD 日志分析工具 - 分析内存转储文件并生成根因分析",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python pipeline_cmd.py D:\\dumps\\MEMORY.DMP
  python pipeline_cmd.py "C:\\Program Files\\dumps\\crash.dmp"
        """,
    )

    parser.add_argument(
        "dump_path", type=str, help="内存转储文件 (MEMORY.DMP) 的完整路径"
    )

    parser.add_argument(
        "--bsod-id",
        type=str,
        default="BSOD_ROOT",
        help="BSOD 分析模板 ID (默认: BSOD_ROOT)",
    )

    return parser.parse_args()


def main():
    """
    主函数

    :return: 退出码 (0=成功, 1=失败)
    """
    try:
        # 1. 解析命令行参数
        args = parse_arguments()

        logger.info("=" * 60)
        logger.info("BSOD 日志分析工具启动")
        logger.info("=" * 60)

        # 2. 验证 dump 文件路径
        dump_path = validate_dump_path(args.dump_path)
        logger.info(f"Dump 文件: {dump_path}")

        # 3. 获取 KD 调试器路径
        kd_path = config.get("KD_PATH")
        if not kd_path:
            raise ValueError("错误: 配置文件中未设置 KD_PATH")
        logger.info(f"KD 路径: {kd_path}")

        # 4. 创建 KD 执行器
        logger.info("初始化 KD 执行器...")
        kd_executor = KdExecutor(kd_path, str(dump_path))

        # 5. 创建数据库客户端
        logger.info("连接数据库...")
        db_client = create_database_client()

        # 6. 创建分析管道
        logger.info("创建分析管道...")
        pipeline = LogAnalyzePipeline(kd_executor, db_client)

        # 7. 执行分析
        logger.info(f"开始分析 (BSOD ID: {args.bsod_id})...")
        execution_bsod_id = pipeline.run(args.bsod_id)

        # 8. 输出结果
        logger.info("=" * 60)
        logger.info("分析完成!")
        logger.info("=" * 60)
        logger.info(f"执行结果 BSOD ID: {execution_bsod_id}")

        # # 输出关键线索摘要
        # if pipeline.result:
        #     logger.info("\n关键线索:")
        #     for key, value in pipeline.result.items():
        #         if value and value != "":
        #             logger.info(f"  - {key}: {value}")

        logger.info("=" * 60)

        return 0

    except FileNotFoundError as e:
        logger.error(str(e))
        return 1

    except ValueError as e:
        logger.error(str(e))
        return 1

    except KeyboardInterrupt:
        logger.warning("\n用户中断执行")
        return 130

    except Exception as e:
        logger.error(f"执行失败: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    """
    uv run python -m app.services.log_analyze.pipeline_cmd 'D:\BaiduNetdiskDownload\开发样本_0x9f_4_IRP_Intel WLAN\MEMORY.DMP'
    """
    exit_code = main()
    sys.exit(exit_code)
