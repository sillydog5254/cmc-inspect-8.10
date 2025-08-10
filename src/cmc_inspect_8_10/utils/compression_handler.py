"""
压缩文件处理工具模块

本模块提供多格式压缩文件的识别和解压功能，是递归解压系统的核心组件。
支持企业常见的压缩格式，包括容器格式(tar)和压缩格式(gzip/bzip2/xz)的各种组合。

主要功能：
- 多格式压缩文件识别：智能识别文件扩展名和压缩类型
- 异步解压操作：使用线程池避免阻塞主事件循环
- 批量文件发现：递归查找目录中的所有压缩文件
- 格式兼容性：支持Windows和Unix/Linux常见的压缩格式

支持格式：
- ZIP: Windows标准格式，广泛使用
- TAR: Unix/Linux打包格式，可组合压缩
- GZIP: 快速压缩，常与tar组合
- BZIP2: 高压缩率，适合存储
- XZ: 最新压缩算法，压缩率最高

技术特点：
- 异步操作：使用asyncio.run_in_executor避免阻塞
- 智能识别：支持复合扩展名(.tar.gz)的正确识别
- 容错处理：单个文件失败不影响整体处理
- 自动清理：支持解压后删除原文件节省空间
"""

import asyncio
import bz2
import gzip
import lzma
import shutil
import tarfile
import zipfile
from pathlib import Path
from typing import List, Optional

from ..config.constants import Constants
from ..utils.logger import get_logger

logger = get_logger(__name__)


class CompressionHandler:
    """
    压缩文件处理器类

    提供统一的压缩文件识别、解压和管理功能。
    支持多种常见压缩格式的自动识别和异步解压操作。

    设计原则：
    1. 格式无关：通过统一接口处理不同压缩格式
    2. 异步优先：所有I/O操作都是异步的，不阻塞事件循环
    3. 容错性强：单个文件失败不影响整体处理流程
    4. 资源高效：支持解压后自动清理原文件

    核心能力：
    - 压缩格式识别：基于文件扩展名智能识别压缩类型
    - 多格式解压：支持ZIP、TAR、GZIP、BZIP2、XZ等格式
    - 批量处理：递归发现和处理目录中的所有压缩文件
    - 异步操作：使用线程池处理I/O密集型解压操作

    Attributes:
        supported_extensions: 支持的压缩文件扩展名集合
        type_mapping: 扩展名到处理器类型的映射表
    """

    def __init__(self):
        """
        初始化压缩文件处理器

        从常量配置中加载支持的格式和映射关系，
        确保与项目配置保持一致。
        """
        self.supported_extensions = Constants.SUPPORTED_ARCHIVE_EXTENSIONS
        self.type_mapping = Constants.ARCHIVE_TYPE_MAPPING

    def is_archive(self, file_path: Path) -> bool:
        """
        判断文件是否为支持的压缩文件

        通过文件扩展名判断是否为系统支持的压缩格式。
        使用不区分大小写的匹配，支持混合大小写的文件名。

        Args:
            file_path: 要检查的文件路径

        Returns:
            bool: 如果是支持的压缩文件返回True，否则返回False

        检查策略：
        - 提取文件名并转为小写进行比较
        - 遍历所有支持的扩展名进行匹配
        - 支持复合扩展名（如.tar.gz）的正确识别

        Note:
            - 只检查扩展名，不验证文件内容或格式有效性
            - 支持的扩展名列表在Constants中定义
            - 空文件或损坏文件也可能返回True（仅基于扩展名）
        """
        file_name = file_path.name.lower()

        # 检查文件名是否以支持的扩展名结尾
        for ext in self.supported_extensions:
            if file_name.endswith(ext):
                return True
        return False

    def get_archive_type(self, file_path: Path) -> Optional[str]:
        """
        获取压缩文件的处理器类型

        根据文件扩展名确定应该使用哪种解压方法。
        支持复合扩展名的正确识别，如.tar.gz优先于.gz。

        Args:
            file_path: 压缩文件路径

        Returns:
            Optional[str]: 处理器类型名称，如"zip"、"tar.gz"等；
                          无法识别时返回None

        识别策略：
        - 按扩展名长度降序排列，优先匹配长扩展名
        - 这确保.tar.gz被识别为tar.gz而不是gz
        - 使用映射表将扩展名转换为处理器类型

        处理器类型：
        - "zip": ZIP格式文件
        - "tar": 纯TAR打包文件
        - "tar.gz"/"tar.bz2"/"tar.xz": 压缩的TAR文件
        - "gzip"/"bzip2"/"xz": 单文件压缩格式

        Usage:
            archive_type = handler.get_archive_type(Path("data.tar.gz"))
            # 返回 "tar.gz"，而不是 "gz"
        """
        file_name = file_path.name.lower()

        # 按长度排序，优先匹配长扩展名(如.tar.gz)
        # 这样可以正确识别复合扩展名
        sorted_extensions = sorted(self.supported_extensions, key=len, reverse=True)

        for ext in sorted_extensions:
            if file_name.endswith(ext):
                return self.type_mapping.get(ext)
        return None

    async def extract_archive(
        self, archive_path: Path, extract_dir: Path, remove_after_extract: bool = True
    ) -> bool:
        """
        解压单个压缩文件

        Args:
            archive_path: 压缩文件路径
            extract_dir: 解压目录
            remove_after_extract: 解压后是否删除原文件

        Returns:
            是否解压成功
        """
        if not archive_path.exists() or not self.is_archive(archive_path):
            return False

        archive_type = self.get_archive_type(archive_path)
        if not archive_type:
            logger.warning("未知的压缩文件类型", file=str(archive_path))
            return False

        # 确保解压目录存在
        extract_dir.mkdir(parents=True, exist_ok=True)

        logger.info(
            "开始解压文件",
            archive=str(archive_path),
            type=archive_type,
            extract_dir=str(extract_dir),
        )

        try:
            success = await self._extract_by_type(
                archive_path, extract_dir, archive_type
            )

            if success and remove_after_extract:
                try:
                    archive_path.unlink()
                    logger.debug("已删除原压缩文件", file=str(archive_path))
                except Exception as e:
                    logger.warning(
                        "删除原压缩文件失败", file=str(archive_path), error=str(e)
                    )

            return success

        except Exception as e:
            logger.error("解压文件失败", archive=str(archive_path), error=str(e))
            return False

    async def _extract_by_type(
        self, archive_path: Path, extract_dir: Path, archive_type: str
    ) -> bool:
        """根据类型解压文件"""
        try:
            if archive_type == "zip":
                return await self._extract_zip(archive_path, extract_dir)
            elif archive_type in ["tar", "tar.gz", "tar.bz2", "tar.xz"]:
                return await self._extract_tar(archive_path, extract_dir, archive_type)
            elif archive_type in ["gzip", "bzip2", "xz"]:
                return await self._extract_single_compressed(
                    archive_path, extract_dir, archive_type
                )
            else:
                logger.warning("不支持的压缩类型", type=archive_type)
                return False
        except Exception as e:
            logger.error(
                "解压失败", archive=str(archive_path), type=archive_type, error=str(e)
            )
            return False

    async def _extract_zip(self, archive_path: Path, extract_dir: Path) -> bool:
        """解压ZIP文件"""

        def extract():
            with zipfile.ZipFile(archive_path, "r") as zip_ref:
                zip_ref.extractall(extract_dir)

        # 在线程池中执行以避免阻塞
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, extract)
        return True

    async def _extract_tar(
        self, archive_path: Path, extract_dir: Path, archive_type: str
    ) -> bool:
        """解压TAR文件"""
        mode_mapping = {
            "tar": "r",
            "tar.gz": "r:gz",
            "tar.bz2": "r:bz2",
            "tar.xz": "r:xz",
        }

        mode = mode_mapping.get(archive_type, "r")

        def extract():
            with tarfile.open(archive_path, mode) as tar_ref:
                tar_ref.extractall(extract_dir)

        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, extract)
        return True

    async def _extract_single_compressed(
        self, archive_path: Path, extract_dir: Path, archive_type: str
    ) -> bool:
        """解压单个压缩文件(gz/bz2/xz)"""
        # 确定输出文件名
        if archive_type == "gzip" and archive_path.name.endswith(".gz"):
            output_name = archive_path.name[:-3]  # 移除.gz
        elif archive_type == "bzip2" and archive_path.name.endswith(".bz2"):
            output_name = archive_path.name[:-4]  # 移除.bz2
        elif archive_type == "xz" and archive_path.name.endswith(".xz"):
            output_name = archive_path.name[:-3]  # 移除.xz
        else:
            output_name = f"{archive_path.stem}_extracted"

        output_path = extract_dir / output_name

        def extract():
            if archive_type == "gzip":
                with gzip.open(archive_path, "rb") as src:
                    with open(output_path, "wb") as dst:
                        shutil.copyfileobj(src, dst)
            elif archive_type == "bzip2":
                with bz2.open(archive_path, "rb") as src:
                    with open(output_path, "wb") as dst:
                        shutil.copyfileobj(src, dst)
            elif archive_type == "xz":
                with lzma.open(archive_path, "rb") as src:
                    with open(output_path, "wb") as dst:
                        shutil.copyfileobj(src, dst)

        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, extract)
        return True

    def find_archives(self, root_path: Path) -> List[Path]:
        """查找目录下所有压缩文件"""
        archives = []
        try:
            for file_path in root_path.rglob("*"):
                if file_path.is_file() and self.is_archive(file_path):
                    archives.append(file_path)
        except Exception as e:
            logger.warning("查找压缩文件失败", root=str(root_path), error=str(e))

        return archives
