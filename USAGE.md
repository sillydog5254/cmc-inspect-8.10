# CMC质量检查MCP服务 使用指南

## 🚀 快速开始

### 1. 安装依赖

```powershell
# 使用uv安装依赖
uv sync

# 或者使用pip
pip install -e .
```

### 2. 启动服务器

```powershell
# 启动MCP服务器
uv run cmc-inspect-server server

# 指定日志级别
uv run cmc-inspect-server server --log-level DEBUG

# 启动时不清理临时文件
uv run cmc-inspect-server server --no-cleanup
```

### 3. 查看服务器信息

```powershell
uv run cmc-inspect-server info
```

## 🛠️ MCP工具说明

### 工具1: `analyze_single_build`

**功能**: 分析单个CMC B版本的详细结构和文件信息

**输入参数**:
- `b_version_id` (string, 必需): CMC B版本号，例如 "B123456"

**输出**: JSON格式的详细分析报告

```json
{
  "status": "SUCCESS",
  "package_info": {
    "b_version_id": "B123456",
    "download_timestamp": "2024-01-15T10:30:00Z",
    "total_size": 1048576,
    "extraction_time_seconds": 12.5
  },
  "directory_structure": {
    "total_files": 245,
    "total_directories": 32,
    "total_size": 1048576,
    "max_depth": 5,
    "size_distribution": {
      "0-1KB": 120,
      "1KB-1MB": 100,
      "1MB-10MB": 20,
      "10MB+": 5
    }
  },
  "files": [...],
  "file_patterns": {...},
  "largest_files": [...],
  "analysis_metadata": {...},
  "warnings": [...]
}
```

### 工具2: `generate_baseline_profile`

**功能**: 为指定的B版本生成基准画像，基于同C版本的历史B版本数据

**输入参数**:
- `b_version_id` (string, 必需): 目标CMC B版本号，例如 "B123456"

**输出**: JSON格式的基准画像报告

```json
{
  "status": "SUCCESS",
  "baseline_profile": {
    "baseline_info": {
      "c_version_id": "C78910",
      "reference_versions": ["B123451", "B123452", "B123453"],
      "generation_timestamp": "2024-01-15T10:30:00Z"
    },
    "size_profile": {...},
    "core_files": [...],
    "directory_patterns": [...],
    "file_extension_stats": {...}
  },
  "generation_metadata": {...},
  "warnings": [...]
}
```

## 💡 LLM使用流程

### 典型的质量检查工作流程:

1. **获取当前构建信息**
   ```
   LLM调用: analyze_single_build(b_version_id="B123456")
   获得: 当前构建的详细结构和文件信息
   ```

2. **生成基准画像**
   ```
   LLM调用: generate_baseline_profile(b_version_id="B123456")
   获得: 基于历史版本的基准数据
   ```

3. **智能分析比较**
   ```
   LLM分析:
   - 比较当前构建与基准的差异
   - 识别缺失文件、大小异常、新增文件等
   - 计算风险评分和严重级别
   ```

4. **生成最终报告**
   ```
   LLM输出:
   - 总体状态: PASS/WARN/FAIL
   - 具体问题列表和描述
   - 风险评估和优先级
   - 修复建议和后续步骤
   ```

## 🔧 高级用法

### 命令行工具

```powershell
# 测试服务器组件
uv run cmc-inspect-server test-connection

# 手动清理临时文件
uv run cmc-inspect-server cleanup

# 强制清理所有临时文件
uv run cmc-inspect-server cleanup --force --all-temp
```

### 配置调整

可以通过修改 `src/cmc_inspect_8_10/config/settings.py` 来调整配置：

```python
# 主要配置项
cmc_command = "company-command"        # CMC命令
max_extraction_rounds = 10             # 最大解压轮数
max_file_count = 10000                # 最大分析文件数
baseline_sample_count = 3             # 基准样本数量
```

## 🐛 错误处理

### 常见错误类型

1. **DOWNLOAD_FAILED**: CMC下载失败
   - 检查网络连接
   - 验证版本号是否存在
   - 确认CMC命令可用

2. **EXTRACTION_FAILED**: 解压失败
   - 检查压缩文件完整性
   - 验证磁盘空间是否充足

3. **VERSION_RESOLUTION_FAILED**: 版本解析失败
   - 检查版本号格式
   - 验证C版本关系配置

### 日志调试

```powershell
# 启用调试日志
uv run cmc-inspect-server server --log-level DEBUG
```

## 📝 开发说明

### 项目结构
```
src/cmc_inspect_8_10/
├── tools/           # MCP工具实现
├── core/            # 核心业务逻辑
├── models/          # 数据模型
├── services/        # 服务层
├── utils/           # 工具类
├── config/          # 配置管理
├── server.py        # MCP服务器
└── main.py         # 命令行入口
```

### 扩展开发

要添加新的MCP工具：

1. 在 `tools/` 目录创建新的工具类
2. 在 `server.py` 中注册新的MCP工具
3. 更新 `constants.py` 中的工具名称常量
4. 添加对应的测试用例

## 🔗 相关链接

- [MCP协议文档](https://modelcontextprotocol.io/)
- [FastMCP文档](https://github.com/pydantic/fastmcp)
- [项目GitHub仓库](./)
