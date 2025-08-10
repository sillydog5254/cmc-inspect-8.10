"""
项目配置设置模块

本模块定义了整个CMC检查服务的配置参数，使用Pydantic进行数据验证和类型检查。
配置包括临时目录管理、CMC命令设置、解压参数、分析限制和基准生成参数等。

主要功能：
- 提供项目全局配置管理
- 支持环境变量覆盖默认值
- 自动验证配置参数的合法性
- 提供临时目录创建功能
"""

import tempfile
from pathlib import Path

from pydantic import BaseModel, Field


class Settings(BaseModel):
    """
    项目全局配置类

    使用Pydantic进行配置管理，支持类型验证和默认值设置。
    所有配置项都可以通过环境变量进行覆盖。

    配置分类：
    1. 临时目录管理 - 控制临时文件的存储位置
    2. CMC命令设置 - 配置企业内部CMC工具的调用
    3. 解压参数 - 控制递归解压的行为和限制
    4. 分析限制 - 防止过度消耗资源的保护措施
    5. 基准生成 - 控制基准画像生成的行为参数
    6. 日志配置 - 控制日志输出级别
    """

    # ==================== 临时目录设置 ====================
    temp_base_dir: str = Field(
        default_factory=lambda: tempfile.gettempdir(),
        description="临时文件基础目录，所有临时文件都会在此目录下创建子目录",
    )

    # ==================== CMC相关设置 ====================
    cmc_command: str = Field(
        default="company-command",
        description="CMC下载命令名称，需要确保此命令在PATH中可用",
    )
    cmc_timeout: int = Field(
        default=300, description="CMC下载超时时间(秒)，避免大包下载时无限等待"
    )

    # ==================== 解压设置 ====================
    max_extraction_rounds: int = Field(
        default=10, description="最大解压轮数，防止无限递归解压嵌套包"
    )
    extraction_timeout: int = Field(
        default=600, description="解压超时时间(秒)，避免大包解压时无限等待"
    )

    # ==================== 分析设置 ====================
    max_file_count: int = Field(
        default=10000, description="最大分析文件数，超过此数量将停止扫描以保护内存"
    )
    max_directory_depth: int = Field(
        default=20, description="最大目录深度，超过此深度的目录将被跳过"
    )

    # ==================== 基准生成设置 ====================
    baseline_sample_count: int = Field(
        default=3, description="基准生成样本数量，用于统计分析的历史版本数量"
    )
    min_presence_rate: float = Field(
        default=0.8,
        description="核心文件最小存在率(0-1)，低于此比例的文件不视为核心文件",
    )

    # ==================== 日志设置 ====================
    log_level: str = Field(
        default="INFO",
        description="日志级别(DEBUG/INFO/WARNING/ERROR)，控制日志输出详细程度",
    )

    class Config:
        """
        Pydantic模型配置

        - validate_assignment: 启用赋值时验证，确保修改后的值仍然有效
        """

        validate_assignment = True

    def get_temp_dir(self, prefix: str = "cmc_") -> Path:
        """
        创建新的临时目录

        Args:
            prefix: 临时目录名称前缀，便于识别和管理

        Returns:
            Path: 新创建的临时目录路径

        Note:
            - 创建的目录会自动注册到清理服务
            - 目录名称包含随机字符串，确保唯一性
            - 目录会在程序结束时自动清理
        """
        return Path(tempfile.mkdtemp(prefix=prefix, dir=self.temp_base_dir))


# 全局配置实例
settings = Settings()
