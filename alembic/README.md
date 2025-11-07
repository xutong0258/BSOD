# Alembic 数据库迁移指南

本目录包含了使用 Alembic 管理 MySQL 数据库结构变更的配置和迁移脚本。

## 📁 目录结构

```
alembic/
├── versions/              # 迁移脚本目录
│   └── 001_initial_schema_from_bsod_sql.py  # 初始表结构迁移
├── env.py                 # Alembic 环境配置
├── script.py.mako         # 迁移脚本模板
└── README                 # 说明文件
```

## 🚀 快速开始

### 1. 配置数据库连接

在项目根目录的 `.env` 文件中配置 MySQL 连接信息：

```env
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=bsod
```

### 2. 初始化数据库

执行初始迁移，创建所有表结构：

```bash
# 升级到最新版本（head）
uv run alembic upgrade head
```

## 📚 常用命令

### 查看迁移状态

```bash
# 查看当前数据库版本
uv run alembic current

# 查看迁移历史
uv run alembic history --verbose

# 查看待执行的迁移
uv run alembic heads
```

### 执行迁移

```bash
# 升级到最新版本
uv run alembic upgrade head

# 升级到指定版本
uv run alembic upgrade <revision>

# 升级一个版本
uv run alembic upgrade +1

# 回滚到上一个版本
uv run alembic downgrade -1

# 回滚到指定版本
uv run alembic downgrade <revision>

# 回滚所有迁移（清空数据库）
uv run alembic downgrade base
```

### 创建新迁移

```bash
# 手动创建空迁移脚本
uv run alembic revision -m "描述你的变更"

# 自动生成迁移脚本（根据模型变更）
uv run alembic revision --autogenerate -m "描述你的变更"
```

### 其他命令

```bash
# 查看特定版本的 SQL（不执行）
uv run alembic upgrade <revision> --sql

# 检查配置是否正确
uv run alembic check

# 显示特定版本信息
uv run alembic show <revision>
```

## 🔄 工作流程

### 修改数据库结构的标准流程

1. **修改 ORM 模型**

   ```python
   # 在 app/models/mysql/ 目录下修改相应的模型文件
   class EntityBSOD(Base):
       # 添加新字段
       new_field = Column(String(100), nullable=True)
   ```

2. **生成迁移脚本**

   ```bash
   uv run alembic revision --autogenerate -m "Add new_field to entity_bsod"
   ```

3. **检查生成的迁移脚本**

   ```bash
   # 查看生成的文件：alembic/versions/xxxx_add_new_field_to_entity_bsod.py
   # 确认 upgrade() 和 downgrade() 函数正确
   ```

4. **应用迁移**

   ```bash
   uv run alembic upgrade head
   ```

5. **验证变更**
   ```sql
   -- 连接数据库检查表结构
   DESCRIBE entity_bsod;
   ```

## 📝 迁移脚本说明

### 001_initial_schema_from_bsod_sql.py

这是初始迁移脚本，创建了项目所需的所有表：

**通用图结构表：**

- `nodes` - 通用节点表
- `relations` - 通用关系表
- `relation_properties` - 关系属性表
- `entity_types` - 实体类型元数据表

**专用实体表：**

- `entity_bsod` - BSOD 诉求
- `entity_module` - 诊断模块
- `entity_command` - 调试命令
- `entity_result` - 命令结果
- `entity_clue` - 诊断线索
- `entity_context` - 执行上下文
- `entity_analysis` - 分析逻辑
- `entity_root_cause` - 根本原因
- `entity_next_step` - 流转规则
- `entity_solution` - 解决方案

## ⚠️ 注意事项

### 数据安全

1. **生产环境迁移前必须备份数据库**

   ```bash
   mysqldump -u root -p bsod > backup_$(date +%Y%m%d_%H%M%S).sql
   ```

2. **先在测试环境验证迁移**

   ```bash
   # 在测试数据库上执行
   MYSQL_DATABASE=bsod_test uv run alembic upgrade head
   ```

3. **审查自动生成的迁移脚本**
   - Alembic 的 autogenerate 不是 100% 准确
   - 特别注意：数据迁移、索引变更、外键约束

### 版本控制

1. **提交迁移脚本到 Git**

   ```bash
   git add alembic/versions/
   git commit -m "feat: add new migration for xxx"
   ```

2. **团队协作时注意冲突**
   - 多人同时创建迁移会产生分支
   - 使用 `alembic merge` 合并分支

### 回滚策略

1. **确保 downgrade() 函数正确**

   - 每个迁移都应该能够回滚
   - 涉及数据变更时特别注意

2. **紧急回滚**

   ```bash
   # 回滚到上一个版本
   uv run alembic downgrade -1

   # 查看回滚的 SQL（不执行）
   uv run alembic downgrade -1 --sql
   ```

## 🔧 故障排除

### 问题：迁移失败

```bash
# 查看详细错误信息
uv run alembic upgrade head --verbose

# 查看将要执行的 SQL
uv run alembic upgrade head --sql
```

### 问题：版本不一致

```bash
# 强制设置当前版本（慎用）
uv run alembic stamp head

# 查看当前版本
uv run alembic current
```

### 问题：需要清空并重建数据库

```bash
# 1. 回滚所有迁移
uv run alembic downgrade base

# 2. 重新执行迁移
uv run alembic upgrade head
```

## 📖 参考资源

- [Alembic 官方文档](https://alembic.sqlalchemy.org/)
- [SQLAlchemy 官方文档](https://www.sqlalchemy.org/)
- [MySQL 官方文档](https://dev.mysql.com/doc/)
