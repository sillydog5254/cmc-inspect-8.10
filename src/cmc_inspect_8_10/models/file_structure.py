"""
文件结构数据模型模块

本模块定义了用于描述文件系统结构的数据模型，包括单个文件信息和
整体目录结构统计。这些模型是CMC包分析的核心数据结构。

主要模型：
- FileType: 文件类型枚举，区分不同类型的文件系统对象
- FileInfo: 单个文件或目录的详细信息模型
- DirectoryStructure: 整体目录结构的统计信息模型

这些模型广泛用于结构扫描、基准生成和异常检测等功能。
"""

from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class FileType(str, Enum):
    """
    文件类型枚举

    定义文件系统中不同类型对象的分类，用于统计分析和处理逻辑。
    每种类型都有特定的处理方式和统计意义。
    """

    FILE = "file"  # 普通文件：包含数据的文件，会统计大小
    DIRECTORY = "directory"  # 目录：用于组织文件的容器，不计算大小
    SYMLINK = "symlink"  # 符号链接：指向其他文件的链接，不计算大小
    UNKNOWN = "unknown"  # 未知类型：无法识别的文件系统对象


class FileInfo(BaseModel):
    """
    文件信息数据模型

    描述文件系统中单个对象的完整信息，包括路径、大小、类型等属性。
    是结构分析的基本单元，用于统计、对比和异常检测。

    Attributes:
        path: 文件的绝对路径，用于定位和访问
        size: 文件大小（字节），仅对普通文件有意义
        type: 文件类型，决定处理和统计方式
        extension: 文件扩展名，用于类型分析和模式识别
        depth: 在目录树中的深度，用于结构分析
        relative_path: 相对于扫描根目录的路径，便于展示和对比
    """

    path: str = Field(description="文件绝对路径，用于精确定位文件位置")
    size: int = Field(description="文件大小(字节)，目录和链接为0")
    type: FileType = Field(description="文件类型，决定如何处理和统计")
    extension: Optional[str] = Field(
        default=None,
        description="文件扩展名(小写)，用于文件类型分析，目录和无扩展名文件为None",
    )
    depth: int = Field(description="目录深度，根目录为1，依次递增")
    relative_path: str = Field(description="相对于扫描根目录的路径，便于展示")

    @classmethod
    def from_path(cls, file_path: Path, base_path: Path) -> "FileInfo":
        """
        从文件系统路径创建FileInfo对象

        这是创建FileInfo对象的主要方法，会自动检测文件类型、
        获取文件大小、计算深度等信息。包含完善的错误处理。

        Args:
            file_path: 文件的绝对路径，可以是文件、目录或链接
            base_path: 扫描的根目录路径，用于计算相对路径和深度

        Returns:
            FileInfo: 包含完整文件信息的对象

        Note:
            - 对于符号链接，不会跟随链接获取目标文件的信息
            - 如果无法访问文件（权限问题等），会返回UNKNOWN类型
            - 扩展名会转换为小写，便于统一处理
            - 深度计算基于相对路径的组件数量
        """
        try:
            # 计算相对路径，用于深度计算和展示
            relative = file_path.relative_to(base_path)

            # 根据文件系统对象类型进行分类处理
            if file_path.is_dir():
                # 目录：不计算大小，无扩展名
                file_type = FileType.DIRECTORY
                size = 0
                extension = None
            elif file_path.is_symlink():
                # 符号链接：不计算大小，无扩展名
                file_type = FileType.SYMLINK
                size = 0
                extension = None
            elif file_path.is_file():
                # 普通文件：获取实际大小和扩展名
                file_type = FileType.FILE
                size = file_path.stat().st_size
                # 提取扩展名并转为小写，便于统一处理
                extension = file_path.suffix.lower() if file_path.suffix else None
            else:
                # 未知类型：可能是特殊文件或无法访问的对象
                file_type = FileType.UNKNOWN
                size = 0
                extension = None

            return cls(
                path=str(file_path),  # 保存绝对路径
                size=size,  # 文件大小（字节）
                type=file_type,  # 文件类型
                extension=extension,  # 扩展名（小写）
                depth=len(relative.parts),  # 目录深度
                relative_path=str(relative),  # 相对路径
            )

        except Exception:
            # 异常处理：路径解析失败或访问权限问题
            # 返回基本信息，避免整个扫描过程中断
            return cls(
                path=str(file_path),
                size=0,
                type=FileType.UNKNOWN,
                extension=None,
                depth=0,
                relative_path=str(file_path),
            )


class DirectoryStructure(BaseModel):
    """
    目录结构统计模型

    对整个目录树进行统计分析的结果，提供目录结构的整体视图。
    包括文件数量、大小分布、深度分析等关键指标。

    这些统计信息用于：
    1. 基准对比：与历史版本对比判断结构变化
    2. 异常检测：识别文件数量或大小的异常情况
    3. 性能评估：评估处理复杂度和资源需求
    4. 质量分析：判断包结构的合理性

    Attributes:
        total_files: 普通文件总数，不包括目录和链接
        total_directories: 目录总数，反映结构复杂度
        total_size: 所有文件的总大小，用于容量分析
        max_depth: 最大目录深度，反映结构的层次性
        size_distribution: 按大小范围统计的文件分布
    """

    total_files: int = Field(description="普通文件总数，用于数量对比和异常检测")
    total_directories: int = Field(description="目录总数，反映目录结构的复杂程度")
    total_size: int = Field(description="所有文件总大小(字节)，用于容量分析")
    max_depth: int = Field(description="最大目录深度，反映目录结构的层次性")
    size_distribution: Dict[str, int] = Field(
        description="按大小范围分类的文件数量统计，用于分析文件分布模式"
    )

    def calculate_size_distribution(self, files: List[FileInfo]) -> None:
        """
        计算文件大小分布统计

        根据预定义的大小范围对文件进行分类统计，生成文件大小分布图。
        这个分布用于分析包的组成结构和识别异常大文件。

        Args:
            files: 要统计的文件列表，只处理type为FILE的文件

        Side Effects:
            更新self.size_distribution字典，包含各大小范围的文件数量

        大小范围定义：
        - 0-1KB: 配置文件、脚本等小文件
        - 1KB-1MB: 文档、小程序等中小文件
        - 1MB-10MB: 库文件、中等程序等
        - 10MB-100MB: 大型程序、数据文件等
        - 100MB+: 超大文件，可能需要特别关注

        Note:
            - 只统计普通文件，忽略目录和链接
            - 大小为0的文件计入0-1KB范围
            - 统计结果会覆盖现有的size_distribution
        """
        # 初始化各大小范围的计数器
        distribution = {
            "0-1KB": 0,  # 微小文件：配置、脚本等
            "1KB-1MB": 0,  # 小文件：文档、小程序等
            "1MB-10MB": 0,  # 中等文件：库、中型程序等
            "10MB-100MB": 0,  # 大文件：大型程序、数据等
            "100MB+": 0,  # 超大文件：可能需要特别关注
        }

        # 遍历所有文件进行分类统计
        for file_info in files:
            # 只统计普通文件，跳过目录和链接
            if file_info.type == FileType.FILE:
                size = file_info.size

                # 根据文件大小进行分类
                if size < 1024:  # 小于1KB
                    distribution["0-1KB"] += 1
                elif size < 1024 * 1024:  # 1KB到1MB
                    distribution["1KB-1MB"] += 1
                elif size < 10 * 1024 * 1024:  # 1MB到10MB
                    distribution["1MB-10MB"] += 1
                elif size < 100 * 1024 * 1024:  # 10MB到100MB
                    distribution["10MB-100MB"] += 1
                else:  # 大于100MB
                    distribution["100MB+"] += 1

        # 更新实例的分布统计
        self.size_distribution = distribution
