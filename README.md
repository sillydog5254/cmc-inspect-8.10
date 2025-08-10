# CMC包质量检查MCP服务

<div align="center">

![Python](https://img.shields.io/badge/python-v3.13+-blue.svg)
![FastMCP](https://img.shields.io/badge/FastMCP-2.0-green.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Build Status](https://img.shields.io/badge/build-passing-brightgreen.svg)

**基于MCP协议的智能CMC软件包质量检查服务**

*为您的CMC构建流程提供智能化的质量保障*

</div>

## 📋 目录

- [概述](#概述)
- [核心功能](#核心功能)
- [快速开始](#快速开始)
- [安装指南](#安装指南)
- [使用方法](#使用方法)
- [MCP工具详解](#mcp工具详解)
- [架构设计](#架构设计)
- [开发指南](#开发指南)
- [配置选项](#配置选项)
- [故障排除](#故障排除)
- [贡献指南](#贡献指南)

## 🎯 概述

CMC包质量检查MCP服务是一个基于**Model Context Protocol (MCP)**的智能质量检查工具，专门为CMC（Cloud Manage Configuration）软件包构建流程设计。该服务通过深度分析B版本包的结构、内容和历史数据，为LLM提供结构化的分析结果，实现智能化的质量检查和异常检测。

### 🚀 为什么选择MCP？

- **🔌 即插即用** - 与Claude Desktop、其他MCP客户端无缝集成
- **🤖 LLM友好** - 为AI助手提供结构化数据，支持智能决策
- **⚡ 高效处理** - 异步架构，支持并发分析和处理
- **🛡️ 错误恢复** - 分层错误处理，支持部分成功和警告机制

## ✨ 核心功能

### 🔍 单包深度分析
- **递归解压缩** - 支持zip、tar、tar.gz、bz2、xz等多种格式的嵌套解压
- **结构扫描** - 完整的目录结构分析，包括文件统计、大小分布、深度分析
- **模式识别** - 智能识别文件类型、目录模式和异常结构
- **实时监控** - 大文件检测、异常文件数量警告、深度目录结构检测

### 📊 基准画像生成
- **历史分析** - 基于同C版本的历史B版本数据生成统计基准
- **核心文件识别** - 自动识别高频出现的关键文件和目录
- **质量阈值** - 可配置的质量标准和异常检测阈值
- **趋势分析** - 文件大小、数量、结构的历史趋势分析

### 🛠️ 开发友好特性
- **结构化输出** - 完整的JSON格式报告，便于LLM处理
- **Windows优化** - 专门优化的PowerShell命令执行
- **资源管理** - 自动临时文件清理，防止磁盘空间泄漏
- **扩展性设计** - 模块化架构，便于功能扩展和定制

## 🚀 快速开始

### 前置要求

- **Python 3.13+** 
- **uv包管理器** (推荐) 或 pip
- **CMC命令行工具** (企业内部工具)
- **网络连接** (用于下载CMC包)

### ⚡ 5分钟快速体验

```bash
# 1. 克隆项目
git clone <repository-url>
cd cmc-inspect-8.10

# 2. 安装依赖
uv sync --group dev

# 3. 查看服务信息
uv run cmc-inspect-server info

# 4. 启动MCP服务器
uv run cmc-inspect-server server
```

### 🔧 与Claude Desktop集成

1. **配置Claude Desktop**

   打开配置文件：
   ```bash
   # Windows
   notepad %APPDATA%\Claude\claude_desktop_config.json
   
   # macOS/Linux  
   code ~/Library/Application\ Support/Claude/claude_desktop_config.json
   ```

2. **添加服务器配置**

   ```json
   {
     "mcpServers": {
       "cmc-inspect": {
         "command": "uv",
         "args": [
           "--directory", 
           "C:\\path\\to\\cmc-inspect-8.10",
           "run", 
           "cmc-inspect-server", 
           "server"
         ]
       }
     }
   }
   ```

3. **重启Claude Desktop**，开始使用CMC包分析功能！

## 📦 安装指南

### 使用uv (推荐)

```bash
# 安装uv包管理器
curl -LsSf https://astral.sh/uv/install.sh | sh  # macOS/Linux
# 或 
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"  # Windows

# 克隆并设置项目
git clone <repository-url>
cd cmc-inspect-8.10

# 同步依赖
uv sync

# 安装开发依赖（可选）
uv sync --group dev
```

### 使用pip

```bash
# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# 或
.venv\Scripts\activate     # Windows

# 安装项目
pip install -e .

# 安装开发依赖（可选）
pip install -e ".[dev]"
```

### 验证安装

```bash
# 检查安装
uv run cmc-inspect-server --help

# 运行测试
uv run python -m pytest tests/ -v

# 检查代码质量
uv run black --check src/
uv run isort --check-only src/
```

## 🎮 使用方法

### 命令行工具

```bash
# 启动MCP服务器
uv run cmc-inspect-server server

# 查看服务器信息
uv run cmc-inspect-server info

# 清理临时文件
uv run cmc-inspect-server cleanup

# 查看帮助
uv run cmc-inspect-server --help
```

### MCP客户端调用

服务器启动后，MCP客户端可以调用以下工具：

```python
# 通过MCP客户端调用示例
await client.call_tool("analyze_single_build", {
    "b_version_id": "B123456"
})

await client.call_tool("generate_baseline_profile", {
    "b_version_id": "B123456"  
})
```

### Claude Desktop使用示例

在Claude Desktop中，您可以这样使用：

```
请分析CMC包B123456的结构，并与历史基准进行对比。

请为B版本B789012生成基准画像，我需要了解这个C版本的标准结构。
```

## 🛠️ MCP工具详解

### 1. analyze_single_build

**功能**: 分析单个CMC B版本的详细结构和文件信息

**参数**:
- `b_version_id` (string, 必需): CMC B版本号，例如 "B123456"

**返回**: JSON格式的详细分析报告

<details>
<summary>📄 输出结构示例</summary>

```json
{
  "status": "SUCCESS",
  "package_info": {
    "b_version_id": "B123456",
    "total_size": 1048576000,
    "download_timestamp": "2024-01-15T10:30:00Z",
    "extraction_time_seconds": 45.2
  },
  "directory_structure": {
    "total_files": 1250,
    "total_directories": 85,
    "max_depth": 8,
    "size_distribution": {
      "0-1KB": 450,
      "1KB-1MB": 650,
      "1MB-10MB": 120,
      "10MB-100MB": 25,
      "100MB+": 5
    }
  },
  "file_patterns": {
    "by_extension": {".jar": 45, ".xml": 120, ".properties": 80},
    "by_directory": {"lib": 200, "config": 150, "docs": 80}
  },
  "largest_files": [...],
  "warnings": [...]
}
```

</details>

### 2. generate_baseline_profile

**功能**: 为指定B版本生成基准画像，基于同C版本的历史数据

**参数**:
- `b_version_id` (string, 必需): 目标CMC B版本号

**返回**: JSON格式的基准画像报告

<details>
<summary>📄 输出结构示例</summary>

```json
{
  "status": "SUCCESS",
  "baseline_profile": {
    "baseline_info": {
      "c_version_id": "C78",
      "reference_versions": ["B123454", "B123455", "B123456"],
      "sample_count": 3
    },
    "size_profile": {
      "total_size": {"min": 900000000, "max": 1100000000, "avg": 1000000000},
      "file_count": {"min": 1200, "max": 1300, "avg": 1250}
    },
    "core_files": [
      {
        "path": "lib/core.jar",
        "presence_rate": 1.0,
        "is_critical": true,
        "size_range": {"min": 5000000, "max": 5200000, "avg": 5100000}
      }
    ],
    "quality_thresholds": {
      "min_presence_rate": 0.8,
      "size_deviation_threshold": 2.0
    }
  }
}
```

</details>

## 🏗️ 架构设计

### 系统架构图

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   MCP客户端     │    │   FastMCP服务器  │    │   CMC系统       │
│  (Claude等)     │◄──►│   (本项目)      │◄──►│  (企业内部)     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                               │
                       ┌───────▼───────┐
                       │  核心组件架构  │
                       └───────────────┘
```

### 核心组件

```
src/cmc_inspect_8_10/
├── 📁 models/           # 数据模型层
│   ├── build_info.py    # 构建信息模型
│   ├── file_structure.py # 文件结构模型  
│   ├── baseline_profile.py # 基准画像模型
│   └── error_handling.py # 错误处理模型
├── 📁 core/             # 核心业务逻辑
│   ├── cmc_downloader.py # CMC下载器
│   ├── recursive_extractor.py # 递归解压器
│   ├── structure_scanner.py # 结构扫描器
│   └── version_resolver.py # 版本解析器
├── 📁 tools/            # MCP工具实现
│   ├── single_build_analyzer.py # 单包分析器
│   └── baseline_generator.py # 基准生成器
├── 📁 services/         # 服务层
│   └── cleanup_service.py # 清理服务
├── 📁 utils/            # 工具层
│   ├── logger.py        # 日志工具
│   ├── path_manager.py  # 路径管理
│   ├── json_formatter.py # JSON格式化
│   └── compression_handler.py # 压缩处理
├── 📁 config/           # 配置层
│   ├── settings.py      # 设置管理
│   └── constants.py     # 常量定义
├── server.py            # MCP服务器
└── main.py             # 主入口点
```

### 数据流向

1. **MCP客户端请求** → FastMCP服务器接收
2. **参数验证** → 调用对应的分析器/生成器
3. **CMC下载** → 递归解压 → 结构扫描
4. **数据处理** → 模式分析 → 基准对比
5. **结果格式化** → JSON输出 → 返回客户端
6. **资源清理** → 临时文件删除

## 👨‍💻 开发指南

### 开发环境设置

```bash
# 克隆项目
git clone <repository-url>
cd cmc-inspect-8.10

# 设置开发环境
uv sync --group dev

# 安装pre-commit钩子（可选）
uv run pre-commit install
```

### 代码规范

我们使用以下工具确保代码质量：

```bash
# 代码格式化
uv run black src/ tests/

# 导入排序
uv run isort src/ tests/

# 类型检查
uv run mypy src/

# 运行测试
uv run pytest tests/ -v --cov=src/
```

### 添加新的MCP工具

1. **创建工具类** (在 `src/cmc_inspect_8_10/tools/`)

```python
# your_new_tool.py
class YourNewAnalyzer:
    async def analyze(self, params):
        # 实现您的分析逻辑
        return {"status": "SUCCESS", "data": "..."}
```

2. **注册MCP工具** (在 `src/cmc_inspect_8_10/server.py`)

```python
@mcp.tool("your_new_tool")
async def your_new_tool(param1: str, param2: int) -> str:
    """工具描述"""
    analyzer = YourNewAnalyzer()
    result = await analyzer.analyze({"param1": param1, "param2": param2})
    return JSONFormatter.format_response(result)
```

3. **添加测试** (在 `tests/`)

```python
def test_your_new_tool():
    # 添加单元测试
    pass
```

### 扩展数据模型

在 `src/cmc_inspect_8_10/models/` 中添加新的Pydantic模型：

```python
from pydantic import BaseModel, Field
from typing import Optional

class YourNewModel(BaseModel):
    """新数据模型"""
    
    field1: str = Field(description="字段描述")
    field2: Optional[int] = Field(default=None, description="可选字段")
    
    class Config:
        validate_assignment = True
```

### 调试技巧

1. **启用调试日志**

```python
from src.cmc_inspect_8_10.utils.logger import setup_logging
setup_logging("DEBUG")
```

2. **使用MCP Inspector**

```bash
# 安装MCP Inspector
npx @modelcontextprotocol/inspector

# 连接到您的服务器
npx @modelcontextprotocol/inspector uv run cmc-inspect-server server
```

3. **本地测试**

```python
# 直接测试分析器
from src.cmc_inspect_8_10.tools.single_build_analyzer import SingleBuildAnalyzer

analyzer = SingleBuildAnalyzer()
result = await analyzer.analyze("B123456")
print(result)
```

## ⚙️ 配置选项

### 环境变量

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `CMC_COMMAND` | `company-command` | CMC命令行工具名称 |
| `CMC_TIMEOUT` | `300` | CMC下载超时时间(秒) |
| `LOG_LEVEL` | `INFO` | 日志级别 |
| `TEMP_BASE_DIR` | 系统临时目录 | 临时文件基础目录 |

### 配置文件

您可以通过修改 `src/cmc_inspect_8_10/config/settings.py` 来调整默认配置：

```python
class Settings(BaseModel):
    # 修改这些值来自定义行为
    max_file_count: int = 10000
    max_extraction_rounds: int = 10
    baseline_sample_count: int = 3
    min_presence_rate: float = 0.8
```

### Claude Desktop配置示例

```json
{
  "mcpServers": {
    "cmc-inspect": {
      "command": "uv",
      "args": [
        "--directory", "/path/to/cmc-inspect-8.10",
        "run", "cmc-inspect-server", "server"
      ],
      "env": {
        "CMC_COMMAND": "your-cmc-command",
        "LOG_LEVEL": "DEBUG"
      }
    }
  }
}
```

## 🔧 故障排除

### 常见问题

<details>
<summary><strong>Q: 服务器启动失败，提示端口占用</strong></summary>

A: MCP使用STDIO传输，不需要端口。如果看到端口错误，请检查：
- Claude Desktop配置是否正确
- 路径是否使用绝对路径
- uv命令是否在PATH中

</details>

<details>
<summary><strong>Q: CMC下载失败</strong></summary>

A: 请检查：
1. CMC命令行工具是否正确安装和配置
2. 网络连接是否正常
3. B版本号是否存在和有效
4. 权限是否足够

```bash
# 测试CMC命令
company-command pull "B123456" -ap ./test_dir
```

</details>

<details>
<summary><strong>Q: 解压缩失败</strong></summary>

A: 可能原因：
- 压缩文件损坏
- 磁盘空间不足
- 文件权限问题
- 不支持的压缩格式

查看日志获取详细错误信息：
```bash
uv run cmc-inspect-server server 2>&1 | grep ERROR
```

</details>

<details>
<summary><strong>Q: 内存不足或处理超时</strong></summary>

A: 对于大型包，可以调整配置：

```python
# 在settings.py中调整
max_file_count = 5000      # 减少文件扫描数量
extraction_timeout = 1200  # 增加解压超时时间
```

</details>

### 日志分析

启用详细日志进行问题诊断：

```bash
# 设置调试级别
export LOG_LEVEL=DEBUG
uv run cmc-inspect-server server

# 或者在代码中
setup_logging("DEBUG")
```

### 性能优化

对于大型CMC包的处理优化：

1. **增加超时时间**
2. **限制文件扫描深度**
3. **使用SSD存储临时文件**
4. **增加内存分配**

## 🤝 贡献指南

我们欢迎所有形式的贡献！

### 如何贡献

1. **Fork项目** 并创建功能分支
2. **编写代码** 并确保通过所有测试
3. **更新文档** 如果需要的话
4. **提交Pull Request**

### 贡献类型

- 🐛 **Bug修复** - 发现并修复问题
- ✨ **新功能** - 添加新的MCP工具或功能
- 📚 **文档改进** - 改善文档质量
- 🎨 **代码优化** - 性能或代码质量改进
- 🧪 **测试** - 增加测试覆盖率

### 开发流程

```bash
# 1. 创建功能分支
git checkout -b feature/your-feature-name

# 2. 进行开发
# ...编写代码...

# 3. 运行测试
uv run pytest tests/ -v
uv run black --check src/
uv run isort --check-only src/

# 4. 提交更改
git add .
git commit -m "feat: add your feature description"

# 5. 推送并创建PR
git push origin feature/your-feature-name
```

### 代码审查标准

- ✅ 所有测试通过
- ✅ 代码格式符合规范 (Black + isort)
- ✅ 有适当的类型提示
- ✅ 包含必要的文档和注释
- ✅ 向后兼容性考虑

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🙏 致谢

- **FastMCP团队** - 提供优秀的MCP开发框架
- **Anthropic** - 创建Model Context Protocol
- **企业内部团队** - CMC系统支持和需求指导

## 📞 支持与反馈

- 📧 **邮箱**: ruyileng26@gmail.com
- 🐛 **问题报告**: [GitHub Issues](link-to-issues)
- 💬 **讨论**: [GitHub Discussions](link-to-discussions)
- 📖 **文档**: [项目Wiki](link-to-wiki)

---

<div align="center">

**⭐ 如果这个项目对您有帮助，请给我们一个Star！**

Made with ❤️ by SillyDog5254

</div>
