"""
结构化日志工具模块

本模块提供基于structlog的结构化日志功能，为整个CMC检查服务提供
统一的日志记录能力。结构化日志便于后续分析和监控。

主要特性：
- JSON格式输出：便于日志收集和分析系统处理
- 自动上下文：自动添加时间戳、日志级别、模块名称等信息
- 异常处理：自动记录异常堆栈信息
- 性能优化：缓存日志器实例，避免重复创建

使用方式：
1. 在程序启动时调用setup_logging()初始化日志系统
2. 在各模块中使用get_logger(__name__)获取日志器
3. 使用结构化参数记录日志：logger.info("消息", key1=value1, key2=value2)
"""

import logging
import sys
from typing import Any

import structlog


def setup_logging(log_level: str = "INFO") -> None:
    """
    设置结构化日志系统

    初始化全局日志配置，设置输出格式和处理器链。
    必须在使用任何日志功能之前调用此函数。

    Args:
        log_level: 日志级别，支持DEBUG/INFO/WARNING/ERROR，不区分大小写

    配置特性：
    1. 输出到标准输出：便于容器化部署和日志收集
    2. JSON格式：结构化输出，便于解析和分析
    3. ISO时间戳：标准化时间格式，便于跨时区处理
    4. 异常信息：自动包含异常堆栈，便于问题诊断
    5. Unicode支持：正确处理中文和特殊字符

    处理器链说明：
    - filter_by_level: 根据日志级别过滤消息
    - add_logger_name: 添加模块名称，便于定位日志来源
    - add_log_level: 添加日志级别信息
    - PositionalArgumentsFormatter: 处理位置参数
    - TimeStamper: 添加ISO格式时间戳
    - StackInfoRenderer: 渲染调用栈信息
    - format_exc_info: 格式化异常信息
    - UnicodeDecoder: 处理Unicode字符
    - JSONRenderer: 最终JSON格式化输出
    """
    # 配置标准库logging，作为structlog的后端
    logging.basicConfig(
        format="%(message)s",  # 简单格式，由structlog处理详细格式化
        stream=sys.stdout,  # 输出到标准输出，便于容器化部署
        level=getattr(logging, log_level.upper()),  # 动态设置日志级别
    )

    # 配置structlog处理器链和行为
    structlog.configure(
        processors=[
            # 基础处理器：级别过滤和元数据添加
            structlog.stdlib.filter_by_level,  # 根据级别过滤日志
            structlog.stdlib.add_logger_name,  # 添加logger名称（通常是模块名）
            structlog.stdlib.add_log_level,  # 添加日志级别（INFO/DEBUG等）
            structlog.stdlib.PositionalArgumentsFormatter(),  # 处理位置参数格式化
            # 时间和上下文处理器
            structlog.processors.TimeStamper(fmt="iso"),  # 添加ISO格式时间戳
            structlog.processors.StackInfoRenderer(),  # 渲染调用栈信息（如果需要）
            structlog.processors.format_exc_info,  # 格式化异常信息
            # 编码和输出处理器
            structlog.processors.UnicodeDecoder(),  # 正确处理Unicode字符
            structlog.processors.JSONRenderer(
                ensure_ascii=False
            ),  # JSON格式输出，支持中文
        ],
        # 配置选项
        context_class=dict,  # 使用dict作为上下文容器
        logger_factory=structlog.stdlib.LoggerFactory(),  # 使用标准库logger作为后端
        wrapper_class=structlog.stdlib.BoundLogger,  # 使用BoundLogger包装器
        cache_logger_on_first_use=True,  # 缓存logger实例，提高性能
    )


def get_logger(name: str) -> Any:
    """
    获取结构化日志器实例

    为指定模块创建或获取缓存的日志器实例。推荐使用模块的__name__
    作为参数，这样可以在日志中清楚地看到日志来源。

    Args:
        name: 日志器名称，通常使用__name__，如"cmc_inspect_8_10.core.scanner"

    Returns:
        BoundLogger: 结构化日志器实例，支持链式调用和结构化参数

    使用示例:
        logger = get_logger(__name__)
        logger.info("开始处理", file_path="/tmp/test.zip", file_size=1024)
        logger.error("处理失败", error="文件不存在", retry_count=3)

    日志器特性：
    - 支持结构化参数：logger.info("消息", key=value)
    - 自动上下文绑定：可以绑定常用上下文信息
    - 异常自动记录：logger.exception()会自动包含异常信息
    - 性能优化：相同名称的日志器会被缓存复用

    Note:
        - 必须先调用setup_logging()初始化日志系统
        - 返回的日志器是线程安全的
        - 建议在模块级别创建日志器：logger = get_logger(__name__)
    """
    return structlog.get_logger(name)
