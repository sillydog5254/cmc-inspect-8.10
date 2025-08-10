"""结构扫描器"""

import asyncio
from pathlib import Path
from typing import Any, Dict, List

from ..config.settings import settings
from ..models.file_structure import DirectoryStructure, FileInfo, FileType
from ..utils.logger import get_logger
from ..utils.path_manager import PathManager

logger = get_logger(__name__)


class StructureScanner:
    """目录结构扫描器"""

    def __init__(self):
        self.path_manager = PathManager()
        self.max_files = settings.max_file_count
        self.max_depth = settings.max_directory_depth

    async def scan(self, root_path: Path) -> DirectoryStructure:
        """
        扫描目录结构

        Args:
            root_path: 根目录路径

        Returns:
            目录结构信息
        """
        logger.info("开始扫描目录结构", root_path=str(root_path))

        if not root_path.exists():
            raise Exception(f"根目录不存在: {root_path}")

        # 收集文件信息
        files_info = await self._collect_files_info(root_path)

        # 计算统计信息
        structure = self._calculate_structure_stats(files_info)

        logger.info(
            "目录结构扫描完成",
            total_files=structure.total_files,
            total_directories=structure.total_directories,
            total_size=structure.total_size,
        )

        return structure

    async def _collect_files_info(self, root_path: Path) -> List[FileInfo]:
        """收集文件信息"""
        files_info = []
        file_count = 0

        try:
            # 使用递归遍历
            for file_path in root_path.rglob("*"):
                # 检查文件数量限制
                if file_count >= self.max_files:
                    logger.warning("达到最大文件数量限制", max_files=self.max_files)
                    break

                # 检查路径安全性
                if not self.path_manager.is_safe_path(file_path, root_path):
                    logger.warning("不安全的路径，跳过", path=str(file_path))
                    continue

                # 检查目录深度
                try:
                    relative_path = file_path.relative_to(root_path)
                    depth = len(relative_path.parts)
                    if depth > self.max_depth:
                        logger.warning(
                            "超过最大目录深度，跳过", path=str(file_path), depth=depth
                        )
                        continue
                except ValueError:
                    continue

                # 创建文件信息
                try:
                    file_info = FileInfo.from_path(file_path, root_path)
                    files_info.append(file_info)
                    file_count += 1
                except Exception as e:
                    logger.warning("处理文件失败", path=str(file_path), error=str(e))
                    continue

                # 定期让出控制权
                if file_count % 100 == 0:
                    await asyncio.sleep(0)

        except Exception as e:
            logger.error("收集文件信息失败", root_path=str(root_path), error=str(e))
            raise

        return files_info

    def _calculate_structure_stats(
        self, files_info: List[FileInfo]
    ) -> DirectoryStructure:
        """计算结构统计信息"""
        total_files = 0
        total_directories = 0
        total_size = 0
        max_depth = 0

        # 统计基本信息
        for file_info in files_info:
            if file_info.type == FileType.FILE:
                total_files += 1
                total_size += file_info.size
            elif file_info.type == FileType.DIRECTORY:
                total_directories += 1

            max_depth = max(max_depth, file_info.depth)

        # 创建目录结构对象
        structure = DirectoryStructure(
            total_files=total_files,
            total_directories=total_directories,
            total_size=total_size,
            max_depth=max_depth,
            size_distribution={},
        )

        # 计算大小分布
        structure.calculate_size_distribution(files_info)

        return structure

    def analyze_file_patterns(
        self, files_info: List[FileInfo]
    ) -> Dict[str, Dict[str, int]]:
        """分析文件模式"""
        patterns = {"by_extension": {}, "by_directory": {}, "by_depth": {}}

        for file_info in files_info:
            if file_info.type == FileType.FILE:
                # 按扩展名统计
                ext = file_info.extension or "无扩展名"
                patterns["by_extension"][ext] = patterns["by_extension"].get(ext, 0) + 1

                # 按目录统计
                dir_path = str(Path(file_info.relative_path).parent)
                if dir_path == ".":
                    dir_path = "根目录"
                patterns["by_directory"][dir_path] = (
                    patterns["by_directory"].get(dir_path, 0) + 1
                )

                # 按深度统计
                depth_key = f"深度{file_info.depth}"
                patterns["by_depth"][depth_key] = (
                    patterns["by_depth"].get(depth_key, 0) + 1
                )

        return patterns

    def get_largest_files(
        self, files_info: List[FileInfo], count: int = 10
    ) -> List[FileInfo]:
        """获取最大的文件列表"""
        file_items = [f for f in files_info if f.type == FileType.FILE]
        return sorted(file_items, key=lambda x: x.size, reverse=True)[:count]

    async def quick_scan(self, root_path: Path) -> Dict[str, Any]:
        """快速扫描(仅统计基本信息)"""
        logger.info("执行快速扫描", root_path=str(root_path))

        stats = {
            "total_items": 0,
            "files": 0,
            "directories": 0,
            "total_size": 0,
            "scan_complete": True,
        }

        try:
            for item in root_path.rglob("*"):
                stats["total_items"] += 1

                if item.is_file():
                    stats["files"] += 1
                    try:
                        stats["total_size"] += item.stat().st_size
                    except (OSError, IOError):
                        pass
                elif item.is_dir():
                    stats["directories"] += 1

                # 限制扫描数量
                if stats["total_items"] >= self.max_files:
                    stats["scan_complete"] = False
                    break

                # 定期让出控制权
                if stats["total_items"] % 500 == 0:
                    await asyncio.sleep(0)

        except Exception as e:
            logger.warning("快速扫描异常", error=str(e))
            stats["scan_complete"] = False

        return stats
