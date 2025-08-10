# CMC质量检查MCP服务器 - LLM项目上下文

## 📋 项目概述

### 核心价值
你正在处理一个**企业级CMC软件包质量检查系统**，基于MCP（Model Context Protocol）协议实现。这个项目的核心目标是：

- **问题解决**：CMC B版本包在构建后经常存在缺失文件、错误内容、依赖问题等质量缺陷，传统上只能在测试或集成阶段才被发现，导致修复成本高、影响交付效率
- **解决方案**：通过智能代理在B版本构建完成后立即进行质量检查，实现早期发现和拦截
- **技术实现**：MCP服务器提供数据分析能力，LLM提供智能判断能力，形成完整的自动化质量检查流程

### 业务背景
- **CMC系统**：企业内部的配置管理和持续构建系统
- **版本关系**：C版本（Candidate）包含多个B版本（Build），同一C版本下的B版本应该具有相似的结构特征
- **质量检查时机**：B版本构建完成后，在测试阶段之前进行检查
- **检查策略**：基于历史版本数据建立基准，通过对比分析判断当前版本质量

## 🏗️ 技术架构

### 架构设计哲学
```
┌─────────────────┐    MCP协议    ┌──────────────────┐
│   LLM客户端     │ ←──────────→  │  MCP服务器       │
│  (智能分析)     │               │  (数据处理)      │
└─────────────────┘               └──────────────────┘
                                         │
                                         ▼
                                  ┌──────────────────┐
                                  │  企业CMC系统     │
                                  │  (数据源)        │
                                  └──────────────────┘
```

**职责分工**：
- **MCP服务器**：数据获取、处理、分析 → 提供结构化数据
- **LLM**：智能判断、对比分析、生成报告 → 提供认知能力

### 核心组件
```
src/cmc_inspect_8_10/
├── server.py              # MCP服务器入口，定义两个核心工具
├── main.py                # CLI命令行入口
├── config/                # 配置管理
├── models/                # 数据模型定义
├── core/                  # 核心业务逻辑
│   ├── cmc_downloader.py     # CMC包下载器
│   ├── recursive_extractor.py # 递归解压器
│   ├── structure_scanner.py   # 结构扫描器
│   └── version_resolver.py    # 版本关系解析器
├── tools/                 # MCP工具实现
│   ├── single_build_analyzer.py    # 工具1：单个构建分析
│   └── baseline_generator.py       # 工具2：基准画像生成
├── services/              # 支持服务
├── utils/                 # 工具类
└── examples/              # 使用示例
```

## 🛠️ 核心MCP工具详解

### 工具1：analyze_single_build
**功能**：分析单个CMC B版本的详细结构和文件信息

**输入**：
```json
{
  "b_version_id": "B123456"  // CMC B版本号
}
```

**输出**：详细的JSON分析报告
```json
{
  "status": "SUCCESS",
  "package_info": {
    "b_version_id": "B123456",
    "total_size": 52428800,
    "download_timestamp": "2024-01-01T12:00:00Z",
    "extraction_time_seconds": 23.45
  },
  "directory_structure": {
    "total_files": 1250,
    "total_directories": 85,
    "max_depth": 8,
    "size_distribution": {
      "0-1KB": 450, "1KB-1MB": 650, "1MB-10MB": 140,
      "10MB-100MB": 9, "100MB+": 1
    }
  },
  "files": [
    {
      "path": "/path/to/file.jar",
      "relative_path": "lib/app.jar",
      "size": 1048576,
      "type": "file",
      "extension": "jar",
      "depth": 2
    }
    // ... 更多文件信息
  ],
  "file_patterns": {
    "by_extension": {".jar": 45, ".xml": 12},
    "by_directory": {"lib/": 45, "config/": 12},
    "by_depth": {"1": 12, "2": 145}
  },
  "largest_files": [...],  // 最大文件列表
  "warnings": [...]        // 异常检测结果
}
```

**处理流程**：下载 → 递归解压 → 结构扫描 → 统计分析 → 异常检测 → 生成报告

### 工具2：generate_baseline_profile
**功能**：基于历史版本数据生成统计基准画像

**输入**：
```json
{
  "b_version_id": "B123456"  // 目标B版本号(用于确定C版本)
}
```

**输出**：统计基准画像
```json
{
  "status": "SUCCESS",
  "baseline_profile": {
    "baseline_info": {
      "c_version_id": "C12.34",
      "reference_versions": ["B123450", "B123451", "B123452"],
      "sample_count": 3
    },
    "size_profile": {
      "total_size": {"min": 45000000, "max": 55000000, "avg": 50000000, "std_dev": 2500000},
      "file_count": {"min": 1100, "max": 1400, "avg": 1250, "std_dev": 75}
    },
    "core_files": [
      {
        "path": "config/application.properties",
        "presence_rate": 1.0,  // 100%出现率
        "is_critical": true
      }
    ],
    "directory_patterns": [...],
    "file_extension_stats": {...}
  }
}
```

**算法特点**：
- **频率分析**：统计文件在历史版本中的出现频率(≥80%视为核心文件)
- **统计建模**：计算均值、标准差建立正常范围
- **并发处理**：同时分析多个历史版本提高效率
- **容错设计**：部分样本失败不影响整体基准生成

## 💡 LLM使用指南

### 典型工作流程
```python
# 1. 分析当前B版本
current_analysis = await mcp_call("analyze_single_build", {"b_version_id": "B123456"})

# 2. 生成基准画像
baseline = await mcp_call("generate_baseline_profile", {"b_version_id": "B123456"})

# 3. LLM进行智能对比分析
quality_report = analyze_quality(current_analysis, baseline)
```

### 关键分析点
1. **大小异常**：总大小、文件数量是否在基准范围内
2. **文件缺失**：核心文件(presence_rate>0.8)是否存在
3. **结构异常**：目录深度、文件分布是否正常
4. **内容异常**：大文件、异常扩展名、可疑路径等

### 判断逻辑示例
```python
def analyze_quality(current, baseline):
    issues = []
    
    # 检查大小异常
    current_size = current["package_info"]["total_size"]
    size_range = baseline["baseline_profile"]["size_profile"]["total_size"]
    if current_size < size_range["min"] or current_size > size_range["max"]:
        issues.append(f"包大小异常: {current_size}, 正常范围: {size_range['min']}-{size_range['max']}")
    
    # 检查核心文件
    current_files = {f["relative_path"] for f in current["files"]}
    for core_file in baseline["baseline_profile"]["core_files"]:
        if core_file["is_critical"] and core_file["path"] not in current_files:
            issues.append(f"缺失关键文件: {core_file['path']}")
    
    # 生成最终判断
    if not issues:
        return {"status": "PASS", "message": "质量检查通过"}
    elif len(issues) <= 2:
        return {"status": "WARN", "issues": issues}
    else:
        return {"status": "FAIL", "issues": issues}
```

## 🚀 快速开始

### 环境配置
```bash
# 1. 安装依赖
uv sync

# 2. 测试组件
uv run cmc-inspect-server test-connection

# 3. 启动服务器
uv run cmc-inspect-server server
```

### 使用示例
```python
# MCP客户端调用示例
async def check_build_quality(b_version_id: str):
    # 调用工具1：分析当前版本
    current_result = await mcp_client.call_tool(
        "analyze_single_build", 
        {"b_version_id": b_version_id}
    )
    
    # 调用工具2：生成基准
    baseline_result = await mcp_client.call_tool(
        "generate_baseline_profile", 
        {"b_version_id": b_version_id}
    )
    
    # LLM分析和判断
    return analyze_and_generate_report(current_result, baseline_result)
```

## 🔧 开发和扩展指南

### 项目特点
- **异步架构**：全程使用asyncio，支持高并发处理
- **模块化设计**：核心组件独立，易于测试和维护
- **类型安全**：使用Pydantic进行数据验证和序列化
- **错误友好**：多层次错误处理，详细的错误信息
- **资源管理**：自动临时文件清理，防止资源泄漏

### 扩展点
1. **新增检查规则**：在`single_build_analyzer.py`的`_check_anomalies`方法中添加
2. **优化基准算法**：在`baseline_generator.py`中改进统计模型
3. **支持新格式**：在`compression_handler.py`中添加新的压缩格式支持
4. **集成其他系统**：修改`cmc_downloader.py`支持其他包管理系统

### 配置项
```python
# src/cmc_inspect_8_10/config/settings.py
class Settings:
    cmc_timeout: int = 300              # CMC下载超时
    max_file_count: int = 10000         # 最大分析文件数
    baseline_sample_count: int = 3      # 基准样本数量
    min_presence_rate: float = 0.8      # 核心文件最小出现率
```

### 常用CLI命令
```bash
# 查看服务器信息
uv run cmc-inspect-server info

# 启动调试模式
uv run cmc-inspect-server server --log-level DEBUG

# 清理临时文件
uv run cmc-inspect-server cleanup --all-temp --force
```

## ⚠️ 重要注意事项

### 权限要求
- 需要访问企业内部CMC系统的权限
- 需要执行`company-command`命令行工具
- 需要临时目录的读写权限

### 性能考虑
- 大包分析可能需要几分钟时间
- 基准生成需要分析多个历史版本，耗时较长
- 临时文件可能占用大量磁盘空间

### 错误处理
- 网络问题：CMC下载失败，建议重试
- 权限问题：文件访问失败，检查权限配置
- 资源不足：磁盘空间或内存不足，清理环境

### Windows兼容性
- 使用PowerShell作为默认Shell
- subprocess调用使用CREATE_NO_WINDOW标志
- 路径处理兼容Windows路径格式

## 📚 关键文件说明

### 必读文件
- `server.py`：MCP工具定义和服务器实现
- `tools/single_build_analyzer.py`：核心分析逻辑
- `tools/baseline_generator.py`：基准生成算法
- `main.py`：命令行接口和使用方法

### 数据模型
- `models/build_info.py`：构建信息模型
- `models/file_structure.py`：文件结构模型
- `models/baseline_profile.py`：基准画像模型
- `models/error_handling.py`：错误处理模型

### 工具类
- `utils/json_formatter.py`：JSON序列化处理
- `utils/logger.py`：结构化日志配置
- `services/cleanup_service.py`：资源清理服务

## 🎯 项目成功标准

一个高质量的CMC质量检查实现应该：

1. **准确性**：能够准确识别真正的质量问题，误报率低
2. **及时性**：在合理时间内完成分析，不影响CI/CD流程
3. **可靠性**：稳定运行，异常恢复能力强
4. **可扩展性**：易于添加新的检查规则和支持新的包格式
5. **用户友好**：提供清晰的错误信息和操作指导

---

**记住**：这是一个数据驱动的智能系统，MCP服务器负责提供高质量的结构化数据，LLM负责提供智能的分析和判断。两者结合才能实现真正有效的自动化质量检查。
