"""
CMC软件包下载器模块

本模块负责与企业内部CMC系统交互，下载指定版本的软件包。
使用异步操作避免阻塞，支持超时控制和错误处理。

主要功能：
- 调用企业内部CMC命令行工具下载包
- 异步执行，不阻塞其他操作
- 自动发现下载内容的实际位置
- Windows PowerShell特殊优化
- 完善的错误处理和日志记录

技术特点：
- 使用asyncio.create_subprocess_exec进行异步命令执行
- 支持Windows的CREATE_NO_WINDOW标志避免弹窗
- 智能识别下载完成后的文件位置
- 完整的超时和异常处理机制
"""

import asyncio
import subprocess
from pathlib import Path
from typing import Optional

from ..config.settings import settings
from ..utils.logger import get_logger

logger = get_logger(__name__)


class CMCDownloader:
    """
    CMC软件包下载器类

    负责与企业内部CMC系统交互，下载指定B版本的软件包。
    使用企业标准的命令行工具，支持异步下载和完善的错误处理。

    工作流程：
    1. 接收B版本号和目标目录参数
    2. 构建CMC命令行调用参数
    3. 异步执行下载命令
    4. 监控下载进度和状态
    5. 验证下载结果并返回实际路径

    核心特性：
    - 异步下载：不阻塞其他操作
    - 超时控制：避免无限等待
    - 错误恢复：详细的错误分类和处理
    - 平台优化：针对Windows PowerShell的特殊处理
    - 智能定位：自动识别下载内容的实际位置

    Attributes:
        command: CMC命令行工具名称，从配置读取
        timeout: 下载超时时间（秒），从配置读取
    """

    def __init__(self):
        """
        初始化CMC下载器

        从全局配置中读取CMC命令名称和超时设置。
        这样可以通过配置文件或环境变量灵活调整行为。
        """
        self.command = settings.cmc_command  # CMC命令行工具名称
        self.timeout = settings.cmc_timeout  # 下载超时时间（秒）

    async def download(self, b_version_id: str, target_dir: Path) -> Path:
        """
        异步下载CMC软件包

        这是核心下载方法，负责调用企业内部CMC命令行工具下载指定版本的软件包。
        使用异步操作确保不阻塞其他任务，包含完善的错误处理和超时控制。

        Args:
            b_version_id: B版本号，格式如"B123456"，必须是有效的版本标识
            target_dir: 目标下载目录，如果不存在会自动创建

        Returns:
            Path: 下载完成后实际内容的路径（可能是文件或目录）

        Raises:
            Exception: 各种下载失败情况：
                - 网络连接失败
                - 版本号不存在或无权限访问
                - 磁盘空间不足
                - 下载超时
                - CMC命令执行失败

        下载流程：
        1. 创建目标目录（如果不存在）
        2. 构建CMC命令行参数
        3. 异步执行下载命令
        4. 等待下载完成并检查结果
        5. 定位下载的实际内容
        6. 返回内容路径

        技术要点：
        - 使用asyncio.create_subprocess_exec进行异步命令执行
        - Windows平台使用CREATE_NO_WINDOW避免命令行窗口弹出
        - 通过stdout/stderr捕获命令输出用于错误诊断
        - 使用asyncio.wait_for实现超时控制
        - 智能定位下载内容的实际位置
        """
        logger.info(
            "开始下载CMC包", b_version_id=b_version_id, target_dir=str(target_dir)
        )

        # 确保目标目录存在，parents=True递归创建父目录
        target_dir.mkdir(parents=True, exist_ok=True)

        # 构建CMC命令行参数
        # 格式: company-command pull "B123456" -ap "/target/directory"
        # -ap 参数指定下载到指定路径
        cmd = [self.command, "pull", f'"{b_version_id}"', "-ap", f'"{str(target_dir)}"']

        try:
            # 记录即将执行的命令，便于调试
            logger.info("执行下载命令", command=" ".join(cmd))

            # 根据平台特性选择合适的进程创建方式
            if hasattr(subprocess, "CREATE_NO_WINDOW"):
                # Windows平台：使用CREATE_NO_WINDOW标志避免弹出命令行窗口
                # 这在生产环境中很重要，避免用户界面干扰
                result = await asyncio.create_subprocess_exec(
                    *cmd,  # 命令参数列表
                    stdout=asyncio.subprocess.PIPE,  # 捕获标准输出
                    stderr=asyncio.subprocess.PIPE,  # 捕获错误输出
                    cwd=target_dir,  # 工作目录
                    creationflags=subprocess.CREATE_NO_WINDOW,  # Windows特定标志
                )
            else:
                # 非Windows平台：标准异步进程创建
                result = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    cwd=target_dir,
                )

            # 等待命令执行完成，带超时控制
            # communicate()返回(stdout, stderr)元组
            stdout, stderr = await asyncio.wait_for(
                result.communicate(), timeout=self.timeout
            )

            # 检查命令执行结果
            if result.returncode != 0:
                # 命令执行失败，解析错误信息
                error_msg = (
                    stderr.decode("utf-8", errors="ignore") if stderr else "未知错误"
                )
                logger.error(
                    "CMC下载失败",
                    b_version_id=b_version_id,
                    return_code=result.returncode,
                    error=error_msg,
                )
                raise Exception(f"CMC下载失败: {error_msg}")

            # 下载成功，查找实际下载的内容位置
            # CMC工具可能在目标目录下创建子目录或直接放置文件
            downloaded_path = self._find_downloaded_content(target_dir)
            if not downloaded_path:
                raise Exception("下载完成但未找到下载内容")

            logger.info(
                "CMC下载完成",
                b_version_id=b_version_id,
                downloaded_path=str(downloaded_path),
            )
            return downloaded_path

        except asyncio.TimeoutError:
            # 下载超时处理
            logger.error("CMC下载超时", b_version_id=b_version_id, timeout=self.timeout)
            raise Exception(f"CMC下载超时({self.timeout}秒)")
        except Exception as e:
            # 其他异常统一处理
            logger.error("CMC下载异常", b_version_id=b_version_id, error=str(e))
            raise

    def _find_downloaded_content(self, target_dir: Path) -> Optional[Path]:
        """
        智能查找下载的实际内容

        CMC下载工具的行为可能因版本和配置而异，下载的内容可能是：
        1. 单个压缩文件
        2. 解压后的目录
        3. 多个文件的混合

        此方法实现启发式算法来定位最可能的主要内容。

        Args:
            target_dir: 下载目标目录

        Returns:
            Optional[Path]: 找到的主要内容路径，找不到时返回None

        查找策略：
        1. 如果目录为空，返回None
        2. 如果只有一个项目，直接返回（最常见情况）
        3. 如果有多个项目，优先选择目录（通常是解压后的主目录）
        4. 如果都是文件，返回第一个（按字典序）

        Note:
            - 这是一个启发式方法，可能需要根据实际CMC工具行为调整
            - 如果下载行为有特定模式，可以在此处加入专门的识别逻辑
            - 异常情况下返回None，上层会处理错误
        """
        try:
            # 获取目录下所有内容
            contents = list(target_dir.iterdir())

            if not contents:
                # 目录为空，可能下载失败
                return None

            if len(contents) == 1:
                # 最常见情况：只有一个项目，直接返回
                return contents[0]

            # 多个项目的情况：应用启发式规则
            # 优先选择目录，因为通常解压后的主目录是我们需要的
            for item in contents:
                if item.is_dir():
                    return item

            # 如果都是文件，返回第一个（按字典序）
            # 这种情况较少见，可能是多个压缩文件
            return contents[0]

        except Exception as e:
            logger.warning("查找下载内容失败", error=str(e))
            return None

    async def verify_download(self, path: Path) -> bool:
        """
        验证下载内容的有效性

        对下载完成的内容进行基本验证，确保：
        1. 路径存在且可访问
        2. 文件不为空或目录包含内容
        3. 没有明显的损坏迹象

        Args:
            path: 要验证的下载内容路径

        Returns:
            bool: 验证是否通过，True表示内容有效

        验证规则：
        - 文件：大小必须大于0字节
        - 目录：必须包含至少一个项目
        - 不存在：验证失败
        - 访问异常：验证失败

        Note:
            - 这是基础验证，不检查内容的具体格式
            - 对于压缩文件，只检查大小，不验证格式完整性
            - 异常情况统一返回False，避免中断流程
        """
        try:
            if not path.exists():
                # 路径不存在
                return False

            if path.is_file():
                # 文件：检查大小是否大于0
                return path.stat().st_size > 0
            elif path.is_dir():
                # 目录：检查是否包含内容
                # any()会在找到第一个项目时立即返回True，效率较高
                return any(path.iterdir())

            # 其他类型（如符号链接）视为无效
            return False
        except Exception:
            # 任何访问异常都视为验证失败
            # 可能的原因：权限问题、磁盘错误、网络文件系统问题等
            return False
