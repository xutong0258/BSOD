# -*- coding: utf-8 -*-
"""Initial schema from bsod.sql

Revision ID: 001
Revises:
Create Date: 2025-10-19 21:30:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """创建所有表"""

    # 1. 创建 entity_types 表
    op.create_table(
        "entity_types",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("label", sa.String(length=100), nullable=False, comment="本体名称"),
        sa.Column(
            "table_name", sa.String(length=100), nullable=False, comment="查询表名"
        ),
        sa.Column("description", sa.String(length=255), nullable=True, comment="描述"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("label", name="label"),
    )

    # 2. 创建 nodes 表（通用节点表）
    op.create_table(
        "nodes",
        sa.Column(
            "id",
            sa.BigInteger(),
            autoincrement=True,
            nullable=False,
            comment="自增主键",
        ),
        sa.Column("node_id", sa.String(length=255), nullable=False, comment="实体id"),
        sa.Column("label", sa.String(length=100), nullable=False, comment="实体标签"),
        sa.Column("properties", mysql.JSON(), nullable=True, comment="属性"),
        sa.Column("created_at", sa.DateTime(), nullable=True, comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=True, comment="更新时间"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("node_id", name="ux_nodes_external_id"),
    )
    op.create_index("idx_nodes_label", "nodes", ["label"])

    # 3. 创建 relations 表（通用关系表）
    op.create_table(
        "relations",
        sa.Column(
            "id",
            sa.BigInteger(),
            autoincrement=True,
            nullable=False,
            comment="自增主键",
        ),
        sa.Column("type", sa.String(length=100), nullable=False, comment="关系类型"),
        sa.Column(
            "from_node", sa.String(length=255), nullable=False, comment="来源节点ID"
        ),
        sa.Column(
            "to_node", sa.String(length=255), nullable=False, comment="去向节点ID"
        ),
        sa.Column(
            "directed",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("1"),
            comment="是否有向:1-有向(默认) 0-无向",
        ),
        sa.Column("properties", mysql.JSON(), nullable=True, comment="属性"),
        sa.Column("created_at", sa.DateTime(), nullable=True, comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=True, comment="更新时间"),
        sa.ForeignKeyConstraint(["from_node"], ["nodes.node_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["to_node"], ["nodes.node_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_rel_from", "relations", ["from_node"])
    op.create_index("idx_rel_to", "relations", ["to_node"])
    op.create_index("idx_rel_type", "relations", ["type"])

    # 4. 创建 relation_properties 表
    op.create_table(
        "relation_properties",
        sa.Column("relation_id", sa.BigInteger(), nullable=False, comment="关系id"),
        sa.Column("prop_key", sa.String(length=100), nullable=False, comment="属性Key"),
        sa.Column(
            "prop_value", sa.String(length=1000), nullable=True, comment="属性Value"
        ),
        sa.ForeignKeyConstraint(["relation_id"], ["relations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("relation_id", "prop_key"),
    )
    op.create_index(
        "idx_rel_prop_key_value", "relation_properties", ["prop_key", "prop_value"]
    )

    # 5. 创建 entity_bsod 表
    op.create_table(
        "entity_bsod",
        sa.Column("bsod_id", sa.String(length=255), nullable=False, comment="id"),
        sa.Column("title", sa.String(length=255), nullable=False, comment="问题标题"),
        sa.Column("description", sa.Text(), nullable=False, comment="问题描述"),
        sa.Column(
            "bound_modules",
            mysql.JSON(),
            nullable=False,
            comment="关联的 14 个诊断模块",
        ),
        sa.PrimaryKeyConstraint("bsod_id"),
        sa.UniqueConstraint("bsod_id", name="bsod_id"),
    )

    # 6. 创建 entity_module 表
    op.create_table(
        "entity_module",
        sa.Column(
            "module_id",
            sa.String(length=255),
            nullable=False,
            comment="诊断模块唯一标识（L1/L2/L3 分层）",
        ),
        sa.Column("name", sa.String(length=255), nullable=False, comment="模块名称"),
        sa.Column("level", sa.String(length=50), nullable=False, comment="模块层级"),
        sa.Column(
            "context_constraint",
            mysql.JSON(),
            nullable=True,
            comment="模块执行的上下文约束（OS、硬件等）",
        ),
        sa.Column(
            "output_clues", mysql.JSON(), nullable=False, comment="模块输出的线索类型"
        ),
        sa.PrimaryKeyConstraint("module_id"),
        sa.UniqueConstraint("module_id", name="module_id"),
    )

    # 7. 创建 entity_command 表
    op.create_table(
        "entity_command",
        sa.Column(
            "cmd_id", sa.String(length=255), nullable=False, comment="调试命令唯一标识"
        ),
        sa.Column("name", sa.String(length=255), nullable=False, comment="命令名称"),
        sa.Column(
            "content",
            sa.Text(),
            nullable=False,
            comment="命令内容（反引号包裹特殊字符）",
        ),
        sa.Column("params", mysql.JSON(), nullable=True, comment="命令参数"),
        sa.Column(
            "module_id",
            sa.String(length=255),
            nullable=False,
            comment="所属模块 ID（明确命令归属）",
        ),
        sa.PrimaryKeyConstraint("cmd_id"),
        sa.UniqueConstraint("cmd_id", name="cmd_id"),
    )

    # 8. 创建 entity_result 表
    op.create_table(
        "entity_result",
        sa.Column(
            "result_id",
            sa.String(length=255),
            nullable=False,
            comment="命令输出结果唯一标识",
        ),
        sa.Column("content", sa.Text(), nullable=False, comment="命令输出内容"),
        sa.Column("gen_time", sa.DateTime(), nullable=True, comment="结果生成时间"),
        sa.Column(
            "source_cmd",
            sa.String(length=255),
            nullable=False,
            comment="生成结果的命令 ID",
        ),
        sa.PrimaryKeyConstraint("result_id"),
        sa.UniqueConstraint("result_id", name="result_id"),
    )

    # 9. 创建 entity_clue 表
    op.create_table(
        "entity_clue",
        sa.Column(
            "clue_id", sa.String(length=255), nullable=False, comment="诊断线索唯一标识"
        ),
        sa.Column("type", sa.String(length=100), nullable=False, comment="线索类型"),
        sa.Column("value", mysql.JSON(), nullable=False, comment="线索具体值"),
        sa.Column(
            "source_module",
            sa.String(length=255),
            nullable=False,
            comment="生成线索的模块 ID",
        ),
        sa.PrimaryKeyConstraint("clue_id"),
        sa.UniqueConstraint("clue_id", name="clue_id"),
    )

    # 10. 创建 entity_context 表
    op.create_table(
        "entity_context",
        sa.Column(
            "ctx_id",
            sa.String(length=255),
            nullable=False,
            comment="执行上下文唯一标识",
        ),
        sa.Column(
            "type",
            sa.String(length=100),
            nullable=False,
            comment="上下文类型（如 OS + 硬件）",
        ),
        sa.Column(
            "value", mysql.JSON(), nullable=False, comment="上下文具体值（JSON 格式）"
        ),
        sa.PrimaryKeyConstraint("ctx_id"),
        sa.UniqueConstraint("ctx_id", name="ctx_id"),
    )

    # 11. 创建 entity_analysis 表
    op.create_table(
        "entity_analysis",
        sa.Column(
            "analysis_id",
            sa.String(length=255),
            nullable=False,
            comment="分析逻辑唯一标识",
        ),
        sa.Column("logic", sa.Text(), nullable=False, comment="分析逻辑描述"),
        sa.Column(
            "input_result",
            sa.String(length=255),
            nullable=False,
            comment="输入的命令结果 ID",
        ),
        sa.Column(
            "output_clue",
            sa.String(length=255),
            nullable=False,
            comment="输出的诊断线索 ID",
        ),
        sa.PrimaryKeyConstraint("analysis_id"),
        sa.UniqueConstraint("analysis_id", name="analysis_id"),
    )

    # 12. 创建 entity_root_cause 表
    op.create_table(
        "entity_root_cause",
        sa.Column(
            "rc_id", sa.String(length=255), nullable=False, comment="根本原因唯一标识"
        ),
        sa.Column(
            "rc_type",
            sa.String(length=100),
            nullable=False,
            comment="根本原因类型（驱动问题）",
        ),
        sa.Column("rc_desc", sa.Text(), nullable=False, comment="根本原因详细描述"),
        sa.Column(
            "related_ana_ids", mysql.JSON(), nullable=False, comment="关联的分析逻辑 ID"
        ),
        sa.Column(
            "related_clue_ids",
            mysql.JSON(),
            nullable=False,
            comment="关联的诊断线索 ID",
        ),
        sa.Column(
            "severity", sa.String(length=50), nullable=False, comment="原因严重程度"
        ),
        sa.PrimaryKeyConstraint("rc_id"),
        sa.UniqueConstraint("rc_id", name="rc_id"),
    )

    # 13. 创建 entity_next_step 表
    op.create_table(
        "entity_next_step",
        sa.Column(
            "step_id", sa.String(length=255), nullable=False, comment="流转规则唯一标识"
        ),
        sa.Column(
            "step_type",
            sa.String(length=50),
            nullable=False,
            comment="流转类型：IN_SCENE：同场景内命令流转 CROSS_SCENE：跨场景模块跳转",
        ),
        sa.Column(
            "target_id",
            sa.String(length=255),
            nullable=False,
            comment="流转目标 ID（按step_type关联）",
        ),
        sa.Column(
            "conditions", sa.Text(), nullable=False, comment="流转触发条件（表达式）"
        ),
        sa.Column(
            "priority",
            sa.Integer(),
            nullable=False,
            comment="规则优先级（值越小越先匹配）",
        ),
        sa.PrimaryKeyConstraint("step_id"),
        sa.UniqueConstraint("step_id", name="step_id"),
    )

    # 14. 创建 entity_solution 表
    op.create_table(
        "entity_solution",
        sa.Column(
            "sol_id", sa.String(length=255), nullable=False, comment="解决方案唯一标识"
        ),
        sa.Column("content", sa.Text(), nullable=False, comment="方案内容"),
        sa.Column(
            "based_on_rc_id",
            sa.String(length=255),
            nullable=False,
            comment="方案依据的根本原因 ID",
        ),
        sa.PrimaryKeyConstraint("sol_id"),
        sa.UniqueConstraint("sol_id", name="sol_id"),
    )


def downgrade() -> None:
    """删除所有表"""

    # 按照创建的逆序删除表（考虑外键约束）
    op.drop_table("entity_solution")
    op.drop_table("entity_next_step")
    op.drop_table("entity_root_cause")
    op.drop_table("entity_analysis")
    op.drop_table("entity_context")
    op.drop_table("entity_clue")
    op.drop_table("entity_result")
    op.drop_table("entity_command")
    op.drop_table("entity_module")
    op.drop_table("entity_bsod")
    op.drop_table("relation_properties")
    op.drop_table("relations")
    op.drop_table("nodes")
    op.drop_table("entity_types")
