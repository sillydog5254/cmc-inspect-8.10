"""
JSON格式化工具模块

本模块提供统一的JSON序列化和反序列化功能，专门为MCP服务的数据交换设计。
支持复杂对象的自动序列化，包括Pydantic模型、日期时间、路径对象等。

主要功能：
- 智能对象序列化：自动处理datetime、Path、Pydantic模型等复杂类型
- 安全错误处理：序列化失败时返回结构化错误信息
- 格式化输出：美观的JSON格式，便于调试和LLM处理
- 错误响应生成：标准化的错误响应格式

设计原则：
- LLM友好：输出格式便于LLM解析和理解
- 容错性强：即使序列化失败也能返回有用的错误信息
- 类型安全：智能识别和处理各种Python对象类型
- 国际化支持：正确处理Unicode字符
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

from ..utils.logger import get_logger

logger = get_logger(__name__)


class JSONFormatter:
    """
    JSON格式化器类

    提供专门为MCP服务设计的JSON序列化功能。
    主要处理MCP工具返回的复杂数据结构，确保能正确序列化为
    LLM可以理解和处理的JSON格式。

    核心特性：
    1. 智能类型处理：自动识别和转换各种Python对象
    2. 容错机制：序列化失败时返回错误信息而非崩溃
    3. 格式优化：生成便于阅读和处理的格式化JSON
    4. 标准化输出：统一的响应格式和错误处理
    """

    @staticmethod
    def serialize_for_json(obj: Any) -> Any:
        """
        智能序列化对象为JSON兼容格式

        这是自定义序列化函数，用作json.dumps的default参数。
        能够处理Python标准库和常用第三方库的对象类型。

        Args:
            obj: 要序列化的Python对象

        Returns:
            Any: JSON兼容的数据类型（str、int、float、bool、list、dict、None）

        支持的对象类型：
        1. datetime对象：转换为ISO格式字符串
        2. Path对象：转换为字符串路径
        3. Pydantic模型：调用.dict()方法转换
        4. 普通对象：使用__dict__属性转换
        5. 其他类型：直接返回（可能引发序列化错误）

        转换规则：
        - datetime → ISO格式字符串（便于跨平台处理）
        - pathlib.Path → 字符串路径（便于传输和显示）
        - Pydantic模型 → 字典（保持数据结构）
        - 有__dict__的对象 → 字典（通用对象处理）

        Note:
            - 此函数由json.dumps自动调用，不需要直接使用
            - 优先检查特定类型，避免误判
            - 对于不支持的类型，让json.dumps抛出标准错误
        """
        if isinstance(obj, datetime):
            # 日期时间转为ISO格式字符串，便于跨平台处理
            return obj.isoformat()
        elif isinstance(obj, Path):
            # 路径对象转为字符串，便于传输和显示
            return str(obj)
        elif hasattr(obj, "dict"):  # Pydantic模型
            # Pydantic模型有专门的dict()方法，保持数据完整性
            return obj.dict()
        elif hasattr(obj, "__dict__"):
            # 普通Python对象，使用__dict__属性
            return obj.__dict__
        else:
            # 其他类型直接返回，让json.dumps处理
            return obj

    @staticmethod
    def format_response(data: Any, ensure_ascii: bool = False, indent: int = 2) -> str:
        """
        格式化数据为标准JSON响应字符串

        将Python对象转换为格式化的JSON字符串，用于MCP工具的返回值。
        包含完善的错误处理，确保即使序列化失败也能返回有用信息。

        Args:
            data: 要序列化的数据，可以是任何Python对象
            ensure_ascii: 是否确保ASCII编码，False允许Unicode字符
            indent: 缩进空格数，用于美化输出格式

        Returns:
            str: 格式化的JSON字符串

        序列化配置：
        - ensure_ascii=False: 支持中文等Unicode字符
        - indent=2: 便于阅读的缩进格式
        - separators=(",", ": "): 标准分隔符，保持一致性
        - default=serialize_for_json: 使用自定义序列化函数

        错误处理：
        - 序列化成功：返回格式化的JSON字符串
        - 序列化失败：返回包含错误信息的JSON字符串
        - 错误信息包括：错误类型、错误消息、原始数据类型

        Usage:
            result = {"status": "SUCCESS", "data": complex_object}
            json_str = JSONFormatter.format_response(result)
            return json_str  # 返回给MCP客户端
        """
        try:
            return json.dumps(
                data,
                ensure_ascii=ensure_ascii,  # 支持Unicode字符（中文等）
                indent=indent,  # 美化格式，便于调试
                default=JSONFormatter.serialize_for_json,  # 自定义序列化函数
                separators=(",", ": "),  # 标准分隔符格式
            )
        except Exception as e:
            # 序列化失败时的容错处理
            logger.error("JSON格式化失败", error=str(e))

            # 返回错误信息的JSON格式，确保总是返回有效JSON
            return json.dumps(
                {
                    "status": "JSON_FORMAT_ERROR",
                    "error": str(e),
                    "original_data_type": str(type(data)),
                },
                ensure_ascii=ensure_ascii,
                indent=indent,
            )

    @staticmethod
    def parse_json_safely(json_str: str) -> Dict[str, Any]:
        """
        安全解析JSON字符串

        解析JSON字符串为Python字典，包含完善的错误处理。
        主要用于处理外部输入的JSON数据。

        Args:
            json_str: 要解析的JSON字符串

        Returns:
            Dict[str, Any]: 解析结果字典，失败时返回错误信息字典

        解析行为：
        - 成功：返回解析后的字典对象
        - 失败：返回包含错误信息的字典，而不是抛出异常

        错误处理：
        - JSON格式错误：返回{"status": "JSON_PARSE_ERROR", "error": "..."}
        - 记录详细错误日志，便于问题诊断

        安全特性：
        - 不会抛出异常，总是返回字典
        - 错误信息结构化，便于程序处理
        - 详细的错误日志记录

        Usage:
            result = JSONFormatter.parse_json_safely(input_json)
            if result.get("status") == "JSON_PARSE_ERROR":
                logger.warning("JSON解析失败", error=result["error"])
                return error_response
            # 正常处理解析结果...
        """
        try:
            return json.loads(json_str)
        except json.JSONDecodeError as e:
            # JSON解析错误的详细处理
            logger.error("JSON解析失败", error=str(e))
            return {"status": "JSON_PARSE_ERROR", "error": str(e)}

    @staticmethod
    def create_error_response(error_type: str, error_message: str, **kwargs) -> str:
        """
        创建标准化错误响应JSON

        生成统一格式的错误响应，用于MCP工具的错误返回。
        确保所有错误响应都具有一致的结构和必要的信息。

        Args:
            error_type: 错误类型标识，如"DOWNLOAD_FAILED"、"INVALID_INPUT"等
            error_message: 详细错误描述，便于用户理解和问题诊断
            **kwargs: 额外的上下文信息，会添加到响应中

        Returns:
            str: 格式化的错误响应JSON字符串

        标准错误响应结构：
        {
            "status": "ERROR",
            "error_type": "错误类型",
            "error_message": "详细描述",
            "timestamp": "发生时间",
            ...额外字段
        }

        设计原则：
        - 统一格式：所有错误响应都有相同的基础结构
        - 信息完整：包含错误类型、描述、时间戳等关键信息
        - 扩展性强：支持通过kwargs添加额外上下文
        - LLM友好：结构化信息便于LLM理解和处理

        Usage:
            # 基础错误响应
            error_json = JSONFormatter.create_error_response(
                "DOWNLOAD_FAILED",
                "网络连接超时"
            )

            # 包含额外上下文的错误响应
            error_json = JSONFormatter.create_error_response(
                "INVALID_INPUT",
                "版本号格式不正确",
                b_version_id="invalid_version",
                expected_format="B123456"
            )
        """
        # 构建标准错误响应结构
        response = {
            "status": "ERROR",  # 固定状态标识
            "error_type": error_type,  # 错误类型，用于程序处理
            "error_message": error_message,  # 人类可读的错误描述
            "timestamp": datetime.now().isoformat(),  # 错误发生时间
        }

        # 添加额外的上下文信息
        response.update(kwargs)

        # 使用标准格式化函数输出JSON
        return JSONFormatter.format_response(response)
