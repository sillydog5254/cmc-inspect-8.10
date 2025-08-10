"""错误处理数据模型"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ErrorLevel(str, Enum):
    """错误级别枚举"""

    FATAL = "FATAL_ERROR"
    WARNING = "WARNING"
    INFO = "INFO"


class ProcessingStatus(str, Enum):
    """处理状态枚举"""

    SUCCESS = "SUCCESS"
    SUCCESS_WITH_WARNINGS = "SUCCESS_WITH_WARNINGS"
    PARTIAL_SUCCESS = "PARTIAL_SUCCESS"
    FATAL_ERROR = "FATAL_ERROR"


class WarningInfo(BaseModel):
    """警告信息模型"""

    type: str = Field(description="警告类型")
    message: str = Field(description="警告消息")
    affected_path: Optional[str] = Field(default=None, description="受影响的路径")
    severity: ErrorLevel = Field(default=ErrorLevel.WARNING, description="严重级别")
    timestamp: datetime = Field(default_factory=datetime.now, description="发生时间")
    additional_data: Optional[Dict[str, Any]] = Field(
        default=None, description="附加数据"
    )


class ErrorResponse(BaseModel):
    """错误响应模型"""

    status: ProcessingStatus = Field(description="处理状态")
    timestamp: datetime = Field(default_factory=datetime.now, description="响应时间")

    # 错误信息(当status为FATAL_ERROR时使用)
    error_type: Optional[str] = Field(default=None, description="错误类型")
    error_message: Optional[str] = Field(default=None, description="错误消息")
    retry_possible: bool = Field(default=False, description="是否可重试")

    # 警告信息(当status为SUCCESS_WITH_WARNINGS或PARTIAL_SUCCESS时使用)
    warnings: List[WarningInfo] = Field(default_factory=list, description="警告列表")

    # 部分成功信息
    completeness: Optional[float] = Field(default=None, description="完整性指标(0-1)")

    # 上下文信息
    context: Dict[str, Any] = Field(default_factory=dict, description="上下文信息")

    @classmethod
    def fatal_error(
        cls,
        error_type: str,
        error_message: str,
        retry_possible: bool = False,
        context: Optional[Dict[str, Any]] = None,
    ) -> "ErrorResponse":
        """创建致命错误响应"""
        return cls(
            status=ProcessingStatus.FATAL_ERROR,
            error_type=error_type,
            error_message=error_message,
            retry_possible=retry_possible,
            context=context or {},
        )

    @classmethod
    def success_with_warnings(
        cls, warnings: List[WarningInfo], context: Optional[Dict[str, Any]] = None
    ) -> "ErrorResponse":
        """创建带警告的成功响应"""
        return cls(
            status=ProcessingStatus.SUCCESS_WITH_WARNINGS,
            warnings=warnings,
            context=context or {},
        )

    @classmethod
    def partial_success(
        cls,
        warnings: List[WarningInfo],
        completeness: float,
        context: Optional[Dict[str, Any]] = None,
    ) -> "ErrorResponse":
        """创建部分成功响应"""
        return cls(
            status=ProcessingStatus.PARTIAL_SUCCESS,
            warnings=warnings,
            completeness=completeness,
            context=context or {},
        )
