"""
路径管理工具模块

本模块提供安全的文件系统路径操作和临时目录管理功能。
主要用于管理CMC包处理过程中的临时文件和目录，确保资源正确清理。

主要功能：
- 临时目录创建和自动注册
- 路径安全性检查（防止路径遍历攻击）
- 批量路径清理和资源管理
- 目录大小计算和相对路径转换

安全特性：
- 防止路径遍历攻击
- 安全的文件删除操作
- 异常处理和错误恢复
- 资源泄漏防护
"""

import shutil
import tempfile
from pathlib import Path
from typing import List, Optional

from ..utils.logger import get_logger

logger = get_logger(__name__)


class PathManager:
    """
    路径管理器类

    提供安全的文件系统操作和临时目录生命周期管理。
    主要用于CMC包处理过程中的临时文件管理，确保资源正确清理，
    防止磁盘空间泄漏和安全问题。

    核心职责：
    1. 临时目录创建和跟踪
    2. 路径安全性验证
    3. 自动资源清理
    4. 文件系统工具方法

    Attributes:
        managed_paths: 由此管理器创建的路径列表，用于批量清理
    """

    def __init__(self):
        """
        初始化路径管理器

        创建空的路径跟踪列表，用于记录需要清理的临时路径。
        """
        self.managed_paths: List[Path] = []

    def create_temp_dir(self, prefix: str = "cmc_") -> Path:
        """
        创建临时目录并自动注册到管理列表

        创建一个临时目录用于CMC包处理，目录会自动添加到管理列表中，
        便于后续批量清理。目录名包含随机字符串，确保唯一性。

        Args:
            prefix: 目录名前缀，便于识别和分类管理

        Returns:
            Path: 创建的临时目录路径

        Note:
            - 目录会自动注册到managed_paths列表
            - 目录创建在系统临时目录下
            - 调用者有责任在适当时候调用cleanup方法

        Usage:
            temp_dir = path_manager.create_temp_dir("download_")
            # 使用临时目录进行操作...
            path_manager.cleanup_all()  # 清理所有临时目录
        """
        temp_dir = Path(tempfile.mkdtemp(prefix=prefix))
        self.managed_paths.append(temp_dir)
        logger.info("创建临时目录", path=str(temp_dir))
        return temp_dir

    def cleanup_path(self, path: Path) -> bool:
        """
        安全清理指定路径

        删除指定的文件或目录，包含完善的错误处理。
        对于目录，会递归删除所有内容。

        Args:
            path: 要清理的文件或目录路径

        Returns:
            bool: 清理是否成功，True表示成功或路径不存在

        清理行为：
        - 文件：直接删除
        - 目录：递归删除所有内容
        - 不存在：视为成功
        - 异常：记录警告并返回False

        安全特性：
        - 使用ignore_errors=True避免权限问题导致的中断
        - 详细的异常日志记录
        - 不会因为单个文件失败而影响整体清理
        """
        try:
            if path.exists():
                if path.is_dir():
                    # 递归删除目录及其所有内容
                    shutil.rmtree(path, ignore_errors=True)
                else:
                    # 删除单个文件
                    path.unlink()
                logger.info("清理路径完成", path=str(path))
                return True
            # 路径不存在也视为清理成功
            return True
        except Exception as e:
            logger.warning("清理路径失败", path=str(path), error=str(e))
            return False

    def cleanup_all(self) -> None:
        """
        清理所有管理的路径

        批量清理所有通过create_temp_dir()创建的临时目录。
        清理完成后会清空管理列表。这是资源清理的主要方法。

        清理流程：
        1. 遍历所有managed_paths中的路径
        2. 逐一调用cleanup_path()进行清理
        3. 清空managed_paths列表
        4. 记录清理完成日志

        Note:
            - 即使某些路径清理失败，也会继续清理其他路径
            - 清理失败的详细信息会在cleanup_path()中记录
            - 建议在程序结束前或处理完成后调用此方法
        """
        for path in self.managed_paths:
            self.cleanup_path(path)
        self.managed_paths.clear()
        logger.info("清理所有路径完成")

    def is_safe_path(self, path: Path, base_path: Path) -> bool:
        """
        检查路径是否安全（防止路径遍历攻击）

        验证给定路径是否在指定的基础路径内，防止路径遍历攻击。
        这是一个重要的安全措施，防止恶意文件包含相对路径（如../../../etc/passwd）
        逃出预期的工作目录。

        Args:
            path: 要检查的路径
            base_path: 基础路径（预期的工作目录）

        Returns:
            bool: 路径是否安全，True表示安全（在base_path内）

        安全检查原理：
        1. 将两个路径都解析为绝对路径
        2. 尝试计算path相对于base_path的相对路径
        3. 如果成功，说明path在base_path内，是安全的
        4. 如果抛出ValueError，说明path在base_path外，不安全

        Usage:
            if not path_manager.is_safe_path(file_path, work_dir):
                logger.warning("检测到不安全路径", path=str(file_path))
                continue  # 跳过处理此文件
        """
        try:
            # 尝试计算相对路径，如果成功说明在安全范围内
            path.resolve().relative_to(base_path.resolve())
            return True
        except ValueError:
            # 无法计算相对路径，说明在base_path外，不安全
            return False

    def get_relative_path(self, path: Path, base_path: Path) -> Optional[str]:
        """
        安全获取相对路径字符串

        计算path相对于base_path的相对路径字符串表示。
        主要用于显示和日志记录，提供更友好的路径展示。

        Args:
            path: 目标路径
            base_path: 基础路径

        Returns:
            Optional[str]: 相对路径字符串，如果无法计算则返回None

        用途：
        - 日志记录：显示简洁的相对路径而非冗长的绝对路径
        - 用户界面：向用户展示相对路径信息
        - 数据存储：存储便于移植的相对路径信息

        Note:
            - 如果path不在base_path内，返回None
            - 返回的是字符串形式，便于序列化和显示
            - 与is_safe_path()可以配合使用进行安全检查
        """
        try:
            return str(path.relative_to(base_path))
        except ValueError:
            # 无法计算相对路径，返回None
            return None

    def calculate_directory_size(self, path: Path) -> int:
        """
        计算目录总大小（字节）

        递归计算指定目录下所有文件的总大小。
        主要用于统计分析和存储容量评估。

        Args:
            path: 要计算大小的目录路径

        Returns:
            int: 目录总大小（字节），计算失败时返回0

        计算逻辑：
        1. 使用rglob("*")递归遍历所有文件和目录
        2. 只统计普通文件的大小，忽略目录和链接
        3. 跳过无法访问的文件（权限问题等）
        4. 累计所有可访问文件的大小

        异常处理：
        - 权限错误：跳过无法访问的文件，继续处理其他文件
        - 其他错误：记录警告日志，返回已统计的大小

        性能考虑：
        - 对于大型目录，此操作可能耗时较长
        - 建议在后台线程中执行，避免阻塞主流程

        Usage:
            size = path_manager.calculate_directory_size(work_dir)
            logger.info("目录大小", path=str(work_dir), size_mb=size / 1024 / 1024)
        """
        total_size = 0
        try:
            # 递归遍历目录下所有项目
            for file_path in path.rglob("*"):
                if file_path.is_file():
                    try:
                        # 累加文件大小
                        total_size += file_path.stat().st_size
                    except (OSError, IOError):
                        # 跳过无法访问的文件（权限问题等）
                        continue
        except Exception as e:
            logger.warning("计算目录大小失败", path=str(path), error=str(e))
        return total_size
