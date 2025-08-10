"""
临时文件清理服务模块

本模块提供统一的临时文件和目录清理服务，是CMC包处理过程中资源管理的核心组件。
确保处理完成后能够及时清理临时文件，防止磁盘空间泄漏和系统资源浪费。

主要功能：
- 路径注册管理：跟踪需要清理的临时路径
- 异步清理操作：使用异步方式清理大量文件，不阻塞主流程
- 批量并发清理：同时处理多个清理任务，提高效率
- 强制清理模式：即使遇到错误也尽力完成清理
- 紧急清理机制：系统级临时目录清理，防止资源泄漏

设计原则：
- 安全优先：清理前验证路径，避免误删重要文件
- 容错性强：单个路径清理失败不影响其他路径
- 性能优化：异步并发处理，充分利用系统资源
- 监控友好：详细的清理统计和日志记录

使用场景：
- CMC包下载后的临时文件清理
- 解压过程中的中间文件清理
- 分析完成后的工作目录清理
- 程序异常退出时的紧急清理
"""

import asyncio
import shutil
from pathlib import Path
from typing import Any, Dict, Set

from ..utils.logger import get_logger
from ..utils.path_manager import PathManager

logger = get_logger(__name__)


class CleanupService:
    """
    临时文件清理服务类

    提供统一的文件清理服务，管理CMC包处理过程中产生的临时文件和目录。
    支持路径注册、批量清理、强制清理等多种清理策略。

    核心职责：
    1. 路径生命周期管理：注册、跟踪、清理临时路径
    2. 异步清理操作：使用异步方式避免阻塞主流程
    3. 容错清理策略：即使部分清理失败也继续处理其他路径
    4. 资源泄漏防护：提供紧急清理机制防止系统资源耗尽

    清理策略：
    - 标准清理：正常的文件删除，遇到错误会停止
    - 强制清理：忽略错误，尽最大努力删除文件
    - 并发清理：同时处理多个清理任务，提高效率
    - 紧急清理：系统级清理，处理遗留的临时文件

    Attributes:
        path_manager: 路径管理器实例，提供底层路径操作
        cleanup_registry: 注册的清理路径集合，用于批量清理
    """

    def __init__(self):
        """
        初始化清理服务

        创建路径管理器实例和清理注册表，准备提供清理服务。
        """
        self.path_manager = PathManager()  # 路径管理工具
        self.cleanup_registry: Set[Path] = set()  # 待清理路径注册表

    def register_for_cleanup(self, path: Path) -> None:
        """
        注册需要清理的路径

        将指定路径添加到清理注册表中，便于后续批量清理。
        通常在创建临时文件或目录时调用，确保资源能被正确清理。

        Args:
            path: 需要清理的文件或目录路径

        Note:
            - 使用set存储，自动去重，避免重复注册
            - 路径会在cleanup_all_registered()时被清理
            - 调用此方法不会立即清理，只是标记待清理

        Usage:
            temp_dir = create_temp_directory()
            cleanup_service.register_for_cleanup(temp_dir)
            # ... 使用临时目录 ...
            cleanup_service.cleanup_all_registered()  # 统一清理
        """
        self.cleanup_registry.add(path)
        logger.debug("注册清理路径", path=str(path))

    def unregister_cleanup(self, path: Path) -> None:
        """
        取消注册清理路径

        从清理注册表中移除指定路径，通常在提前手动清理或
        决定保留某个临时文件时使用。

        Args:
            path: 要从清理列表中移除的路径

        Note:
            - 使用discard()方法，即使路径不存在也不会报错
            - 取消注册后，该路径不会在批量清理时被处理
            - 如果路径已经被清理，调用此方法是安全的

        Usage:
            # 某个临时文件需要保留
            cleanup_service.unregister_cleanup(important_temp_file)
        """
        self.cleanup_registry.discard(path)
        logger.debug("取消注册清理路径", path=str(path))

    async def cleanup_path(self, path: Path, force: bool = False) -> bool:
        """
        异步清理指定路径的文件或目录

        这是核心清理方法，支持文件和目录的删除，包含两种清理模式：
        标准模式遇到错误会停止，强制模式会尽最大努力完成清理。

        Args:
            path: 要清理的文件或目录路径
            force: 是否启用强制清理模式
                  - False: 标准模式，遇到错误立即返回失败
                  - True: 强制模式，忽略错误继续尝试删除

        Returns:
            bool: 清理是否成功完成
                 - True: 路径已成功删除或本来就不存在
                 - False: 清理过程中遇到无法解决的错误

        清理逻辑：
        1. 检查路径是否存在，不存在视为成功
        2. 根据路径类型选择删除方法：
           - 目录：使用异步删除避免阻塞
           - 文件：直接删除
        3. 强制模式下会忽略权限等错误，尽力删除

        异常处理：
        - 标准模式：任何异常都会导致返回False
        - 强制模式：先尝试标准删除，失败后使用ignore_errors=True强制删除

        Usage:
            # 标准清理
            success = await cleanup_service.cleanup_path(temp_file)

            # 强制清理（推荐用于清理临时文件）
            success = await cleanup_service.cleanup_path(temp_dir, force=True)
        """
        if not path.exists():
            logger.debug("路径不存在，无需清理", path=str(path))
            return True

        try:
            logger.info("开始清理路径", path=str(path))

            if path.is_dir():
                # 目录：使用异步删除避免阻塞主事件循环
                await self._async_rmtree(path)
            else:
                # 文件：直接删除
                path.unlink()

            logger.info("路径清理完成", path=str(path))
            return True

        except Exception as e:
            if force:
                # 强制清理模式：忽略错误，尝试强制删除
                logger.warning("强制清理模式，忽略错误", path=str(path), error=str(e))
                try:
                    if path.is_dir():
                        # 强制删除目录，忽略所有错误
                        shutil.rmtree(path, ignore_errors=True)
                    else:
                        # 强制删除文件，missing_ok=True避免文件不存在错误
                        path.unlink(missing_ok=True)
                    return True
                except Exception:
                    # 即使强制删除也失败，返回False但不记录错误（已经尽力了）
                    pass

            logger.error("清理路径失败", path=str(path), error=str(e))
            return False

    async def _async_rmtree(self, path: Path) -> None:
        """
        异步删除目录树

        使用线程池执行目录删除操作，避免阻塞主事件循环。
        对于包含大量文件的目录，删除操作可能比较耗时，
        异步执行可以保证其他任务正常进行。

        Args:
            path: 要删除的目录路径

        Raises:
            各种文件系统异常：权限错误、文件被占用、磁盘错误等

        技术实现：
        - 使用run_in_executor将同步的shutil.rmtree放到线程池执行
        - ignore_errors=False确保错误能被正确捕获和处理
        - 调用者负责异常处理，这里只负责异步化

        Note:
            - 这是内部方法，不直接对外提供
            - 只处理目录删除，文件删除不需要异步化
            - 删除大目录时可能需要较长时间
        """

        def rmtree():
            # 同步删除目录的实际操作
            shutil.rmtree(path, ignore_errors=False)

        # 在线程池中执行以避免阻塞事件循环
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, rmtree)

    async def cleanup_all_registered(self, force: bool = True) -> Dict[str, bool]:
        """
        批量清理所有注册的路径

        这是最常用的清理方法，一次性清理所有注册的临时路径。
        使用并发执行大大提高清理效率，适合清理大量临时文件。

        Args:
            force: 是否使用强制清理模式，默认True
                  建议使用True确保临时文件能被可靠清理

        Returns:
            Dict[str, bool]: 清理结果字典
                key: 路径字符串
                value: 该路径是否清理成功

        执行流程：
        1. 为每个注册路径创建异步清理任务
        2. 使用asyncio.gather并发执行所有任务
        3. 收集和统计清理结果
        4. 清空注册表（无论成功失败）
        5. 记录详细的清理统计信息

        并发优势：
        - 大量文件时显著提高清理速度
        - I/O密集型操作的理想场景
        - 充分利用系统资源

        Usage:
            # 注册多个临时路径
            cleanup_service.register_for_cleanup(temp_dir1)
            cleanup_service.register_for_cleanup(temp_dir2)

            # 一次性清理所有路径
            results = await cleanup_service.cleanup_all_registered()
            print(f"清理完成: {sum(results.values())}/{len(results)}")
        """
        logger.info("开始清理所有注册路径", count=len(self.cleanup_registry))

        results = {}
        cleanup_tasks = []

        # 为每个注册路径创建清理任务
        for path in self.cleanup_registry:
            task = self._cleanup_with_result(path, force)
            cleanup_tasks.append(task)

        # 并行执行所有清理任务，return_exceptions=True确保单个失败不影响其他任务
        task_results = await asyncio.gather(*cleanup_tasks, return_exceptions=True)

        # 整理和统计清理结果
        for path, result in zip(self.cleanup_registry, task_results):
            if isinstance(result, Exception):
                # 任务执行过程中的异常
                results[str(path)] = False
                logger.error("清理任务异常", path=str(path), error=str(result))
            else:
                # 正常的清理结果
                results[str(path)] = result

        # 清空注册表，无论成功失败都要清空，避免重复清理
        self.cleanup_registry.clear()

        # 统计和记录清理结果
        success_count = sum(1 for success in results.values() if success)
        logger.info(
            "清理完成",
            total=len(results),
            success=success_count,
            failed=len(results) - success_count,
        )

        return results

    async def _cleanup_with_result(self, path: Path, force: bool) -> bool:
        """
        包装清理方法以确保总是返回布尔结果

        这是cleanup_path的包装器，确保即使发生异常也能返回布尔值，
        便于在批量清理中统计结果。

        Args:
            path: 要清理的路径
            force: 是否强制清理

        Returns:
            bool: 清理是否成功，异常时返回False

        Note:
            - 这是内部方法，用于cleanup_all_registered的并发执行
            - 确保异常不会传播到上层，而是转换为False结果
            - 所有异常都会被记录到日志中
        """
        try:
            return await self.cleanup_path(path, force)
        except Exception as e:
            logger.error("清理任务异常", path=str(path), error=str(e))
            return False

    def get_cleanup_stats(self) -> Dict[str, Any]:
        """
        获取当前清理服务的统计信息

        提供清理服务的状态信息，便于监控和调试。
        包含注册路径数量和具体路径列表。

        Returns:
            Dict[str, Any]: 统计信息字典
                - registered_paths_count: 当前注册的路径数量
                - registered_paths: 具体的路径列表（字符串格式）

        用途：
        - 监控系统：检查是否有路径泄漏
        - 调试工具：查看当前待清理的路径
        - 状态报告：了解清理服务的当前状态

        Usage:
            stats = cleanup_service.get_cleanup_stats()
            print(f"待清理路径: {stats['registered_paths_count']}")
            for path in stats['registered_paths']:
                print(f"  - {path}")
        """
        return {
            "registered_paths_count": len(self.cleanup_registry),
            "registered_paths": [str(p) for p in self.cleanup_registry],
        }

    async def emergency_cleanup(self, base_temp_dir: Path) -> None:
        """
        紧急清理系统临时目录中的CMC相关文件

        这是一个安全机制，用于清理系统临时目录中遗留的CMC相关临时文件。
        通常在程序启动时或异常退出后使用，防止临时文件累积导致磁盘空间耗尽。

        Args:
            base_temp_dir: 系统临时目录路径，通常是系统默认临时目录

        清理策略：
        1. 扫描指定目录下所有以"cmc_"开头的子目录
        2. 并发清理所有找到的CMC临时目录
        3. 使用强制清理模式确保能够删除
        4. 详细记录清理过程和结果

        安全考虑：
        - 只清理以"cmc_"开头的目录，避免误删其他文件
        - 只处理目录，忽略文件，降低误删风险
        - 使用force=True确保能够清理被占用的文件
        - 完整的异常处理，确保清理失败不影响程序运行

        使用场景：
        - 程序启动时清理上次异常退出遗留的文件
        - 定期清理累积的临时文件
        - 磁盘空间不足时的紧急清理
        - 开发测试环境的重置清理

        Warning:
            这是一个相对激进的清理操作，会删除所有匹配的临时目录。
            确保没有其他CMC进程正在使用这些目录。

        Usage:
            # 清理系统临时目录中的CMC文件
            import tempfile
            await cleanup_service.emergency_cleanup(Path(tempfile.gettempdir()))
        """
        logger.warning("执行紧急清理", base_dir=str(base_temp_dir))

        try:
            if not base_temp_dir.exists():
                # 目录不存在，无需清理
                return

            # 查找所有CMC相关的临时目录
            temp_dirs = []
            for item in base_temp_dir.iterdir():
                if item.is_dir() and item.name.startswith("cmc_"):
                    temp_dirs.append(item)

            logger.info("发现临时目录", count=len(temp_dirs))

            if not temp_dirs:
                # 没有找到CMC临时目录
                return

            # 并行清理所有找到的临时目录
            # 使用force=True确保能够删除被占用的文件
            cleanup_tasks = [
                self.cleanup_path(temp_dir, force=True) for temp_dir in temp_dirs
            ]
            results = await asyncio.gather(*cleanup_tasks, return_exceptions=True)

            # 统计清理结果
            success_count = sum(1 for r in results if r is True)
            logger.info("紧急清理完成", success=success_count, total=len(temp_dirs))

        except Exception as e:
            # 紧急清理失败不应该影响程序继续运行
            logger.error("紧急清理失败", error=str(e))
