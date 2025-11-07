# issue_kg

一个基于知识图谱的 BSOD（蓝屏）日志分析系统，通过 SOP 流程图谱自动化分析 Windows 内存转储文件，定位根因并提供解决方案。

## 项目简介

本项目提供：
1. **SOP 图谱生成**：基于预定义的诊断流程创建标准操作图谱
2. **自动化日志分析**：使用 KD（Kernel Debugger）工具自动执行诊断命令
3. **执行图谱记录**：记录实际执行过程，包括命令、结果、线索和根因分析
4. **知识图谱存储**：支持 Neo4j 图数据库和 MySQL 关系数据库

## 环境要求

- **操作系统**: Windows 11（或 Windows 10）
- **Python**: 3.10+
- **数据库**: Neo4j 4.x+ 或 MySQL 8.0+（二选一或同时配置）
- **调试工具**: Windows SDK 中的 KD 调试器（需自行下载安装）

## 快速开始

### 1. 配置环境变量

复制 `.env.example` 文件为 `.env`：

```bash
copy .env.example .env
```

编辑 `.env` 文件，根据实际情况配置以下参数：

```bash
# 选择使用的数据库客户端
CLIENT=neo4j  # 可选: neo4j 或 mysql

# Neo4j 配置（如果使用 Neo4j）
NEO4J_URL=bolt://localhost:7687
NEO4J_UESR=neo4j
NEO4J_PASSWORD=your_password

# MySQL 配置（如果使用 MySQL）
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=issue_kg

# KD 调试工具路径
KD_PATH=C:\Program Files (x86)\Windows Kits\10\Debuggers\x64\kd.exe
```

**注意**：
- 如果选择 `CLIENT=neo4j`，只需配置 Neo4j 相关参数
- 如果选择 `CLIENT=mysql`，只需配置 MySQL 相关参数
- KD_PATH 需要指向 Windows SDK 调试器的安装路径

### 2. 安装项目依赖

本项目使用 [uv](https://github.com/astral-sh/uv) 作为包管理器。

```bash
# 安装依赖
uv sync
```

### 3. 初始化数据库

#### 如果使用 MySQL：

**步骤 1：创建数据库**

```sql
CREATE DATABASE issue_kg CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

**步骤 2：运行数据库迁移**

```bash
alembic upgrade head
```

#### 如果使用 Neo4j：

启动 Neo4j 数据库服务，确保可以通过配置的 URL 访问。

**创建约束（必需）**：

```bash
uv run python app/scripts/create_constraints.py
```

### 4. 生成 SOP 图谱

运行脚本生成标准操作流程图谱：

```bash
uv run python app/services/create_flow_chat.py
```

此步骤会创建包含以下模块的 SOP 图谱：
- Automatic（自动分析）
- Sysinfo（系统信息）
- Process（进程分析）
- Storage（存储分析）
- PnP（即插即用）
- ACPI、NDIS、USB、WHEA、Power、DPC、Locks 等专项模块

### 5. 运行分析脚本

**步骤 1：修改配置**

编辑 `app/services/log_analyze/pipeline.py` 文件，找到 `__main__` 部分，修改 `dump_path` 变量为你的内存转储文件绝对路径：

```python
# 示例：
dump_path = r"D:\dumps\MEMORY.DMP"
```

**步骤 2：执行分析**

```bash
uv run python -m app.services.log_analyze.pipeline
```

脚本会自动：
1. 加载 SOP 图谱
2. 使用 KD 工具执行诊断命令
3. 收集和分析线索
4. 生成执行图谱
5. 输出根因分析和解决方案

## 项目结构

```
issue_kg/
├── app/
│   ├── config/          # 配置加载
│   ├── db/              # 数据库客户端 (MySQL/Neo4j)
│   ├── models/          # 数据模型
│   │   └── BSOD/        # 实体和关系定义
│   ├── services/
│   │   ├── create_flow_chat.py    # SOP 图谱生成
│   │   └── log_analyze/           # 日志分析模块
│   │       ├── command/           # 调试命令封装
│   │       ├── executer/          # KD 执行器
│   │       └── pipeline.py        # 分析流程主逻辑
│   ├── scripts/         # 工具脚本
│   └── utils/           # 工具函数
├── alembic/             # 数据库迁移脚本
├── data/                # 配置数据
└── README.md
```

## 图谱节点说明

### SOP 图谱（标准操作流程）
- **BSOD**: 根节点，表示一个 BSOD 场景
- **Module**: 诊断模块（如 Storage、PnP 等）
- **Command**: 调试命令
- **Result**: 命令输出结果
- **Analysis**: 分析逻辑
- **Clue**: 提取的线索
- **NextStep**: 条件跳转节点

### 执行图谱（实际执行记录）
- **ExecBSOD**: 执行实例根节点
- **ExecModule**: 实际执行的模块
- **ExecCommand**: 实际执行的命令
- **ExecResult**: 实际命令输出
- **ExecClue**: 实际提取的线索
- **ExecRootCause**: 根因分析结果
- **ExecSolution**: 解决方案

## 常见问题

### 1. KD 工具在哪里下载？
KD 调试器包含在 Windows SDK 中，可从 [Microsoft 官网](https://developer.microsoft.com/en-us/windows/downloads/windows-sdk/) 下载安装。

### 2. 如何查看生成的图谱？
- **Neo4j**: 访问 `http://localhost:7474`，使用 Neo4j Browser 可视化查询
- **MySQL**: 使用任意 MySQL 客户端查询数据库表

### 3. 执行分析时找不到命令输出？
确保：
- KD_PATH 配置正确
- dump 文件路径正确且可访问
- dump 文件格式正确（完整的内存转储）

### 4. 如何切换数据库？
修改 `.env` 文件中的 `CLIENT` 参数，重新运行脚本即可。

## 许可证

见 [LICENSE](LICENSE) 文件

## 更新日志

见 [CHANGELOG.md](CHANGELOG.md) 文件
