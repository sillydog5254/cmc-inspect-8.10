"""递归解压器"""

import asyncio
from pathlib import Path
from typing import List, Set

from ..config.settings import settings
from ..utils.compression_handler import CompressionHandler
from ..utils.logger import get_logger

logger = get_logger(__name__)


class RecursiveExtractor:
    """递归解压器"""

    def __init__(self):
        self.compression_handler = CompressionHandler()
        self.max_rounds = settings.max_extraction_rounds
        self.timeout = settings.extraction_timeout
        self.processed_files: Set[Path] = set()

    async def extract_all(self, root_path: Path) -> Path:
        """
        递归解压所有压缩文件

        Args:
            root_path: 根目录路径

        Returns:
            解压完成的根目录路径
        """
        logger.info("开始递归解压", root_path=str(root_path))

        try:
            # 使用超时保护
            await asyncio.wait_for(
                self._recursive_extract_internal(root_path), timeout=self.timeout
            )

            logger.info("递归解压完成", root_path=str(root_path))
            return root_path

        except asyncio.TimeoutError:
            logger.error("递归解压超时", root_path=str(root_path), timeout=self.timeout)
            raise Exception(f"递归解压超时({self.timeout}秒)")
        except Exception as e:
            logger.error("递归解压失败", root_path=str(root_path), error=str(e))
            raise

    async def _recursive_extract_internal(self, root_path: Path) -> None:
        """内部递归解压逻辑"""
        round_count = 0

        while round_count < self.max_rounds:
            # 查找当前轮次的压缩文件
            archives = self._find_unprocessed_archives(root_path)

            if not archives:
                logger.info("没有发现更多压缩文件，解压完成", round=round_count)
                break

            logger.info("开始第{}轮解压", round_count + 1, archive_count=len(archives))

            # 并行解压当前轮次的所有压缩文件
            extraction_tasks = []
            for archive_path in archives:
                task = self._extract_single_archive(archive_path)
                extraction_tasks.append(task)

            # 等待所有解压任务完成
            results = await asyncio.gather(*extraction_tasks, return_exceptions=True)

            # 统计解压结果
            success_count = sum(1 for result in results if result is True)
            logger.info(
                "第{}轮解压完成",
                round_count + 1,
                success=success_count,
                total=len(archives),
            )

            round_count += 1

        if round_count >= self.max_rounds:
            logger.warning("达到最大解压轮数限制", max_rounds=self.max_rounds)

        # 清理处理记录
        self.processed_files.clear()

    def _find_unprocessed_archives(self, root_path: Path) -> List[Path]:
        """查找未处理的压缩文件"""
        archives = self.compression_handler.find_archives(root_path)

        # 过滤已处理的文件
        unprocessed = [
            archive for archive in archives if archive not in self.processed_files
        ]

        return unprocessed

    async def _extract_single_archive(self, archive_path: Path) -> bool:
        """解压单个压缩文件"""
        if archive_path in self.processed_files:
            return True

        try:
            # 创建解压目录
            extract_dir = archive_path.parent / f"{archive_path.stem}_extracted"

            # 执行解压
            success = await self.compression_handler.extract_archive(
                archive_path, extract_dir, remove_after_extract=True
            )

            # 标记为已处理
            self.processed_files.add(archive_path)

            if success:
                logger.debug("解压成功", archive=str(archive_path))
            else:
                logger.warning("解压失败", archive=str(archive_path))

            return success

        except Exception as e:
            logger.error("解压异常", archive=str(archive_path), error=str(e))
            self.processed_files.add(archive_path)  # 标记为已处理以避免重复尝试
            return False

    def get_extraction_stats(self) -> dict:
        """获取解压统计信息"""
        return {
            "processed_files_count": len(self.processed_files),
            "max_rounds": self.max_rounds,
            "timeout_seconds": self.timeout,
        }
