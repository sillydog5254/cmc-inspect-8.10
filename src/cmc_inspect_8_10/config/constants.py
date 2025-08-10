"""
项目常量定义模块

本模块定义了整个CMC检查服务中使用的常量值，包括支持的文件格式、
错误类型、工具名称等。使用常量可以确保代码的一致性和可维护性。

主要常量类别：
- 压缩文件格式：支持的压缩文件类型和处理映射
- 文件大小分类：用于统计分析的文件大小边界
- MCP工具：对外提供的MCP工具名称
- 错误和警告类型：标准化的错误和警告分类
"""

from typing import Dict, Set


class Constants:
    """
    项目常量类

    集中管理项目中使用的所有常量值，便于维护和修改。
    常量按功能分组，每组都有详细的说明和使用场景。
    """

    # ==================== 压缩文件格式支持 ====================

    SUPPORTED_ARCHIVE_EXTENSIONS: Set[str] = {
        # 主流压缩格式
        ".zip",  # Windows常用的压缩格式
        ".tar",  # Unix/Linux基础打包格式
        ".tar.gz",  # 最常用的Linux压缩格式
        ".tgz",  # tar.gz的简写形式
        ".tar.bz2",  # 使用bzip2压缩的tar包
        ".tar.xz",  # 使用xz压缩的tar包，压缩率高
        # 单文件压缩格式
        ".gz",  # gzip单文件压缩
        ".bz2",  # bzip2单文件压缩
        ".xz",  # xz单文件压缩
    }
    """
    支持的压缩文件扩展名集合
    
    包含所有CMC包中可能出现的压缩文件格式。
    系统会递归解压这些格式的文件，直到没有更多压缩文件为止。
    """

    ARCHIVE_TYPE_MAPPING: Dict[str, str] = {
        # 映射文件扩展名到处理器类型
        ".zip": "zip",  # ZIP格式使用zipfile模块
        ".tar": "tar",  # 纯TAR使用tarfile模块
        ".tar.gz": "tar.gz",  # 压缩TAR使用tarfile模块
        ".tgz": "tar.gz",  # tgz实际上就是tar.gz
        ".tar.bz2": "tar.bz2",  # bzip2压缩的TAR
        ".tar.xz": "tar.xz",  # xz压缩的TAR
        ".gz": "gzip",  # 单文件gzip
        ".bz2": "bzip2",  # 单文件bzip2
        ".xz": "xz",  # 单文件xz
    }
    """
    压缩文件扩展名到处理器类型的映射
    
    用于根据文件扩展名选择正确的解压方法。
    支持多种压缩格式，包括容器格式(tar)和压缩格式(gzip/bzip2/xz)的组合。
    """

    # ==================== 文件大小分类 ====================

    SIZE_CATEGORIES: Dict[str, int] = {
        "tiny": 1024,  # 1KB - 配置文件、小脚本
        "small": 1024 * 1024,  # 1MB - 文档、小程序
        "medium": 10 * 1024 * 1024,  # 10MB - 中等程序、库文件
        "large": 100 * 1024 * 1024,  # 100MB - 大型应用、数据文件
    }
    """
    文件大小分类边界(字节)
    
    用于统计分析和异常检测：
    - tiny: 通常是配置文件、脚本等
    - small: 文档、小型可执行文件
    - medium: 库文件、中等大小的程序
    - large: 大型应用程序、数据文件
    - 超过large的视为超大文件，可能需要特别关注
    """

    # ==================== MCP工具定义 ====================

    MCP_TOOLS: Dict[str, str] = {
        "ANALYZE_SINGLE_BUILD": "analyze_single_build",
        "GENERATE_BASELINE_PROFILE": "generate_baseline_profile",
    }
    """
    MCP工具名称映射
    
    定义对外提供的MCP工具名称：
    - ANALYZE_SINGLE_BUILD: 分析单个B版本构建的详细信息
    - GENERATE_BASELINE_PROFILE: 生成基于历史数据的基准画像
    
    这些工具名称会在FastMCP服务器中注册，供LLM客户端调用。
    """

    # ==================== 错误类型定义 ====================

    ERROR_TYPES: Dict[str, str] = {
        "DOWNLOAD_FAILED": "DOWNLOAD_FAILED",  # CMC下载失败
        "EXTRACTION_FAILED": "EXTRACTION_FAILED",  # 文件解压失败
        "SCAN_FAILED": "SCAN_FAILED",  # 目录扫描失败
        "VERSION_RESOLUTION_FAILED": "VERSION_RESOLUTION_FAILED",  # 版本解析失败
        "INVALID_INPUT": "INVALID_INPUT",  # 输入参数无效
        "CLEANUP_FAILED": "CLEANUP_FAILED",  # 清理操作失败
    }
    """
    标准化错误类型常量
    
    用于统一错误分类和处理：
    - DOWNLOAD_FAILED: 网络或权限问题导致的下载失败
    - EXTRACTION_FAILED: 文件损坏或格式不支持导致的解压失败
    - SCAN_FAILED: 权限或I/O问题导致的文件扫描失败
    - VERSION_RESOLUTION_FAILED: 版本号格式错误或版本不存在
    - INVALID_INPUT: 用户提供的参数不符合要求
    - CLEANUP_FAILED: 临时文件清理失败
    """

    # ==================== 警告类型定义 ====================

    WARNING_TYPES: Dict[str, str] = {
        "LARGE_FILE_DETECTED": "LARGE_FILE_DETECTED",  # 发现大文件
        "UNUSUAL_FILE_COUNT": "UNUSUAL_FILE_COUNT",  # 文件数量异常
        "EXTRACTION_PARTIAL": "EXTRACTION_PARTIAL",  # 解压部分成功
        "TIMEOUT_WARNING": "TIMEOUT_WARNING",  # 操作接近超时
        "INSUFFICIENT_SAMPLES": "INSUFFICIENT_SAMPLES",  # 样本数量不足
    }
    """
    标准化警告类型常量
    
    用于标识非致命性问题：
    - LARGE_FILE_DETECTED: 发现异常大的文件，可能影响性能
    - UNUSUAL_FILE_COUNT: 文件数量异常多或异常少
    - EXTRACTION_PARTIAL: 部分文件解压失败，但整体可以继续
    - TIMEOUT_WARNING: 操作时间较长，接近超时限制
    - INSUFFICIENT_SAMPLES: 基准生成时历史样本不够理想
    """
