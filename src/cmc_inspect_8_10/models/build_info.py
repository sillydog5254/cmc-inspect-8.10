"""构建信息数据模型"""

from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class PackageInfo(BaseModel):
    """软件包基础信息"""

    b_version_id: str = Field(description="B版本号")
    c_version_id: Optional[str] = Field(default=None, description="C版本号")
    download_timestamp: datetime = Field(description="下载时间戳")
    total_size: int = Field(description="总大小(字节)")
    extraction_time_seconds: float = Field(description="解压耗时(秒)")
    download_path: str = Field(description="下载路径")


class BuildInfo(BaseModel):
    """构建信息完整模型"""

    package_info: PackageInfo
    directory_structure: Dict[str, Any] = Field(description="目录结构信息")
    files: list = Field(description="文件列表")
    file_patterns: Dict[str, Dict[str, int]] = Field(description="文件模式统计")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="附加元数据")

    class Config:
        """Pydantic配置"""

        validate_assignment = True
        extra = "allow"
