"""基准画像数据模型"""

from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class SizeRange(BaseModel):
    """大小范围模型"""

    min: int = Field(description="最小值")
    max: int = Field(description="最大值")
    avg: float = Field(description="平均值")
    std_dev: Optional[float] = Field(default=None, description="标准差")


class CoreFile(BaseModel):
    """核心文件模型"""

    path: str = Field(description="文件路径")
    presence_rate: float = Field(description="存在率(0-1)")
    size_range: Optional[SizeRange] = Field(default=None, description="大小范围")
    is_critical: bool = Field(default=False, description="是否为关键文件")


class DirectoryPattern(BaseModel):
    """目录模式模型"""

    pattern: str = Field(description="目录模式")
    expected: bool = Field(description="是否期望存在")
    file_count_range: Optional[SizeRange] = Field(
        default=None, description="文件数量范围"
    )
    description: Optional[str] = Field(default=None, description="模式描述")


class BaselineInfo(BaseModel):
    """基准信息"""

    c_version_id: str = Field(description="C版本号")
    reference_versions: List[str] = Field(description="参考的B版本列表")
    generation_timestamp: datetime = Field(description="生成时间戳")
    sample_count: int = Field(description="样本数量")


class BaselineProfile(BaseModel):
    """基准画像模型"""

    baseline_info: BaselineInfo
    size_profile: Dict[str, SizeRange] = Field(description="大小特征")
    core_files: List[CoreFile] = Field(description="核心文件列表")
    directory_patterns: List[DirectoryPattern] = Field(description="目录模式列表")
    file_extension_stats: Dict[str, Dict[str, float]] = Field(
        description="文件扩展名统计", default_factory=dict
    )
    quality_thresholds: Dict[str, float] = Field(
        description="质量阈值",
        default_factory=lambda: {
            "min_presence_rate": 0.8,  # 核心文件最小存在率
            "size_deviation_threshold": 2.0,  # 大小偏差阈值(标准差倍数)
            "missing_file_threshold": 0.1,  # 缺失文件阈值
        },
    )

    class Config:
        """Pydantic配置"""

        validate_assignment = True
