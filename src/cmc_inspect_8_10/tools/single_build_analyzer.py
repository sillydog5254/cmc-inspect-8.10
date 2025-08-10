"""
单个CMC构建分析器模块

本模块实现了analyze_single_build MCP工具的核心逻辑，负责对单个CMC B版本进行
完整的下载、解压、扫描和分析流程。这是CMC质量检查系统的核心组件之一。

主要功能：
- CMC包下载：从企业内部CMC系统下载指定B版本包
- 递归解压：深度解压所有嵌套的压缩文件，直到完全展开
- 结构扫描：详细扫描目录结构，收集文件信息和统计数据
- 异常检测：智能识别潜在的质量问题和异常情况
- 数据整合：将所有分析结果整合为结构化的JSON报告

分析流程：
1. 创建临时工作目录
2. 下载CMC包到临时目录
3. 递归解压所有压缩文件
4. 扫描目录结构收集文件信息
5. 分析文件模式和统计数据
6. 检测异常情况并生成警告
7. 构建完整的分析报告
8. 清理临时文件

输出特性：
- LLM友好的JSON格式输出
- 详细的元数据和统计信息
- 分层的错误和警告处理
- 完整的处理时间统计

安全保障：
- 自动临时文件清理
- 完善的异常处理和恢复
- 资源使用限制和保护
- 详细的操作日志记录
"""

from datetime import datetime
from typing import Any, Dict, List

from ..config.settings import settings
from ..core.cmc_downloader import CMCDownloader
from ..core.recursive_extractor import RecursiveExtractor
from ..core.structure_scanner import StructureScanner
from ..models.build_info import PackageInfo
from ..models.error_handling import ProcessingStatus, WarningInfo
from ..models.file_structure import FileInfo
from ..services.cleanup_service import CleanupService
from ..utils.logger import get_logger

logger = get_logger(__name__)


class SingleBuildAnalyzer:
    """
    单个CMC构建分析器类

    实现analyze_single_build MCP工具的核心业务逻辑，提供完整的
    CMC包分析能力。集成下载、解压、扫描等多个组件，形成端到端的分析流程。

    设计原则：
    1. 组件化：将复杂的分析流程分解为独立的组件
    2. 容错性：每个步骤都有完善的错误处理
    3. 可观测：详细的日志记录和进度跟踪
    4. 资源安全：确保临时文件得到正确清理

    核心组件：
    - CMCDownloader: 负责从企业CMC系统下载包
    - RecursiveExtractor: 递归解压嵌套的压缩文件
    - StructureScanner: 扫描和分析目录结构
    - CleanupService: 管理临时文件的生命周期

    分析能力：
    - 文件数量和大小统计
    - 目录深度和结构分析
    - 文件类型分布统计
    - 大文件和异常检测
    - 处理时间性能分析

    Attributes:
        downloader: CMC下载器实例
        extractor: 递归解压器实例
        scanner: 结构扫描器实例
        cleanup_service: 清理服务实例
    """

    def __init__(self):
        """
        初始化单个构建分析器

        创建所有必需的组件实例，准备进行CMC包分析。
        每个组件都是独立配置的，便于测试和维护。
        """
        self.downloader = CMCDownloader()  # CMC包下载器
        self.extractor = RecursiveExtractor()  # 递归解压器
        self.scanner = StructureScanner()  # 目录结构扫描器
        self.cleanup_service = CleanupService()  # 临时文件清理服务

    async def analyze(self, b_version_id: str) -> Dict[str, Any]:
        """
        异步分析单个CMC B版本构建的完整流程

        这是analyze_single_build MCP工具的核心实现方法，执行完整的
        CMC包分析流程，从下载到最终报告生成。

        Args:
            b_version_id: CMC B版本标识符，格式如"B123456"

        Returns:
            Dict[str, Any]: 结构化的分析结果字典，包含以下主要部分：

            成功响应结构：
            {
                "status": "SUCCESS" | "SUCCESS_WITH_WARNINGS",
                "package_info": {
                    "b_version_id": "B123456",
                    "total_size": 1048576,
                    "download_timestamp": "2024-01-01T00:00:00Z",
                    "extraction_time_seconds": 45.2,
                    "download_path": "/tmp/path"
                },
                "directory_structure": {
                    "total_files": 1250,
                    "total_directories": 85,
                    "total_size": 1048576,
                    "max_depth": 8,
                    "size_distribution": {...}
                },
                "files": [文件详细信息列表],
                "file_patterns": {文件模式统计},
                "largest_files": [最大文件列表],
                "analysis_metadata": {分析元数据},
                "warnings": [警告信息列表]
            }

            错误响应结构：
            {
                "status": "FATAL_ERROR",
                "error_type": "DOWNLOAD_FAILED|SCAN_FAILED|ANALYSIS_FAILED",
                "error_message": "详细错误描述",
                "b_version_id": "B123456",
                "timestamp": "2024-01-01T00:00:00Z",
                "retry_possible": true|false
            }

        分析流程：
        1. 环境准备：创建临时工作目录，注册清理任务
        2. 包下载：从CMC系统下载指定B版本包
        3. 内容解压：递归解压所有嵌套压缩文件
        4. 结构扫描：详细扫描目录结构和文件信息
        5. 模式分析：分析文件类型分布和大小统计
        6. 异常检测：识别潜在的质量问题
        7. 结果整合：构建结构化的分析报告
        8. 资源清理：清理临时文件和目录

        错误处理策略：
        - 下载失败：立即返回错误，不继续处理
        - 解压失败：记录警告，尝试分析原始内容
        - 扫描失败：立即返回错误，数据不完整
        - 其他异常：记录详细错误信息并安全退出

        性能特点：
        - 异步执行，不阻塞其他任务
        - 详细的时间统计，便于性能分析
        - 内存友好，大文件流式处理
        - 自动资源清理，防止泄漏

        Usage:
            analyzer = SingleBuildAnalyzer()
            result = await analyzer.analyze("B123456")

            if result["status"] == "SUCCESS":
                print(f"分析完成，文件数: {result['directory_structure']['total_files']}")
            else:
                print(f"分析失败: {result['error_message']}")
        """
        start_time = datetime.now()
        temp_dir = None
        warnings = []

        try:
            logger.info("开始分析单个构建", b_version_id=b_version_id)

            # 1. 创建临时目录
            temp_dir = settings.get_temp_dir(f"single_build_{b_version_id}_")
            self.cleanup_service.register_for_cleanup(temp_dir)

            # 2. 下载构建包
            logger.info("下载构建包", b_version_id=b_version_id)
            download_start = datetime.now()
            try:
                downloaded_path = await self.downloader.download(b_version_id, temp_dir)
            except Exception as e:
                error_msg = f"下载失败: {str(e)}"
                logger.error(error_msg, b_version_id=b_version_id)
                return self._create_error_response(
                    "DOWNLOAD_FAILED", error_msg, b_version_id
                )

            download_time = (datetime.now() - download_start).total_seconds()

            # 3. 递归解压
            logger.info("开始递归解压", path=str(downloaded_path))
            extract_start = datetime.now()
            try:
                extracted_path = await self.extractor.extract_all(downloaded_path)
            except Exception as e:
                error_msg = f"解压失败: {str(e)}"
                logger.error(error_msg, b_version_id=b_version_id)
                warnings.append(
                    WarningInfo(
                        type="EXTRACTION_WARNING",
                        message=error_msg,
                        affected_path=str(downloaded_path),
                    )
                )
                # 即使解压失败，也尝试分析原始内容
                extracted_path = downloaded_path

            extract_time = (datetime.now() - extract_start).total_seconds()

            # 4. 扫描目录结构
            logger.info("扫描目录结构", path=str(extracted_path))
            try:
                directory_structure = await self.scanner.scan(extracted_path)
                files_info = await self.scanner._collect_files_info(extracted_path)
            except Exception as e:
                error_msg = f"结构扫描失败: {str(e)}"
                logger.error(error_msg, b_version_id=b_version_id)
                return self._create_error_response(
                    "SCAN_FAILED", error_msg, b_version_id
                )

            # 5. 分析文件模式
            file_patterns = self.scanner.analyze_file_patterns(files_info)
            largest_files = self.scanner.get_largest_files(files_info, 10)

            # 6. 检查异常情况
            warnings.extend(self._check_anomalies(directory_structure, files_info))

            # 7. 构建分析结果
            package_info = PackageInfo(
                b_version_id=b_version_id,
                download_timestamp=start_time,
                total_size=directory_structure.total_size,
                extraction_time_seconds=extract_time,
                download_path=str(downloaded_path),
            )

            analysis_result = {
                "status": (
                    ProcessingStatus.SUCCESS_WITH_WARNINGS
                    if warnings
                    else ProcessingStatus.SUCCESS
                ),
                "package_info": package_info.dict(),
                "directory_structure": directory_structure.dict(),
                "files": [f.dict() for f in files_info],
                "file_patterns": file_patterns,
                "largest_files": [f.dict() for f in largest_files],
                "analysis_metadata": {
                    "analysis_duration_seconds": (
                        datetime.now() - start_time
                    ).total_seconds(),
                    "download_duration_seconds": download_time,
                    "extraction_duration_seconds": extract_time,
                    "files_analyzed": len(files_info),
                    "extraction_stats": self.extractor.get_extraction_stats(),
                },
                "warnings": [w.dict() for w in warnings] if warnings else [],
            }

            logger.info(
                "单个构建分析完成",
                b_version_id=b_version_id,
                total_size=directory_structure.total_size,
                files_count=directory_structure.total_files,
                warnings_count=len(warnings),
            )

            return analysis_result

        except Exception as e:
            error_msg = f"分析过程异常: {str(e)}"
            logger.error(error_msg, b_version_id=b_version_id)
            return self._create_error_response(
                "ANALYSIS_FAILED", error_msg, b_version_id
            )

        finally:
            # 清理临时文件
            if temp_dir:
                try:
                    await self.cleanup_service.cleanup_path(temp_dir, force=True)
                    logger.info("临时文件清理完成", temp_dir=str(temp_dir))
                except Exception as e:
                    logger.warning(
                        "临时文件清理失败", temp_dir=str(temp_dir), error=str(e)
                    )

    def _check_anomalies(
        self, directory_structure: Any, files_info: List[FileInfo]
    ) -> List[WarningInfo]:
        """
        智能检测CMC包结构中的异常情况

        基于预定义的规则和阈值检测CMC包中可能存在的质量问题。
        这些检测规则基于历史经验和常见的包结构问题。

        Args:
            directory_structure: 目录结构统计信息
            files_info: 详细的文件信息列表

        Returns:
            List[WarningInfo]: 检测到的警告信息列表，每个警告包含：
                - type: 警告类型标识
                - message: 人类可读的警告描述
                - affected_path: 受影响的路径（如果适用）
                - severity: 警告严重程度

        检测规则：
        1. 文件数量异常：超过5000个文件可能影响性能
        2. 大文件检测：超过100MB的文件需要特别关注
        3. 目录深度：超过15层可能存在结构问题

        设计考虑：
        - 阈值可配置化：未来可以将阈值移到配置文件
        - 渐进式警告：大文件只报告前5个，避免信息过载
        - 分级严重程度：INFO级别用于提醒，WARNING级别需要关注

        扩展建议：
        - 可添加文件类型分布异常检测
        - 可添加命名规范检查
        - 可添加敏感文件检测
        - 可添加重复文件检测

        Usage:
            warnings = analyzer._check_anomalies(structure, files)
            for warning in warnings:
                print(f"{warning.severity}: {warning.message}")
        """
        warnings = []

        # 检测1: 文件数量异常 - 过多文件可能影响处理性能
        if directory_structure.total_files > 5000:
            warnings.append(
                WarningInfo(
                    type="UNUSUAL_FILE_COUNT",
                    message=f"文件数量异常多: {directory_structure.total_files}，可能影响处理性能",
                    severity="WARNING",
                )
            )

        # 检测2: 大文件检测 - 超大文件可能存在打包错误或包含不当内容
        large_files = [f for f in files_info if f.size > 100 * 1024 * 1024]  # 100MB阈值
        if large_files:
            # 只报告前5个最大的文件，避免信息过载
            for large_file in large_files[:5]:
                size_mb = large_file.size / (1024 * 1024)
                warnings.append(
                    WarningInfo(
                        type="LARGE_FILE_DETECTED",
                        message=f"发现大文件: {size_mb:.2f}MB，请确认是否为预期内容",
                        affected_path=large_file.path,
                        severity="INFO",  # 大文件不一定是问题，只是需要关注
                    )
                )

        # 检测3: 目录深度检测 - 过深的目录结构可能存在设计问题
        if directory_structure.max_depth > 15:
            warnings.append(
                WarningInfo(
                    type="DEEP_DIRECTORY_STRUCTURE",
                    message=f"目录层次过深: {directory_structure.max_depth}层，可能存在结构设计问题",
                    severity="WARNING",
                )
            )

        return warnings

    def _create_error_response(
        self, error_type: str, error_message: str, b_version_id: str
    ) -> Dict[str, Any]:
        """
        创建标准化的错误响应格式

        当分析过程中发生致命错误时，生成统一格式的错误响应。
        确保所有错误响应都包含必要的诊断信息。

        Args:
            error_type: 错误类型标识，来自Constants.ERROR_TYPES
            error_message: 详细的错误描述信息
            b_version_id: 发生错误的B版本号

        Returns:
            Dict[str, Any]: 标准化的错误响应字典，包含：
                - status: 固定为FATAL_ERROR
                - error_type: 错误分类，便于自动化处理
                - error_message: 人类可读的错误描述
                - b_version_id: 错误相关的版本号
                - timestamp: 错误发生时间
                - retry_possible: 是否建议重试

        错误分类：
        - DOWNLOAD_FAILED: 下载失败，通常可以重试
        - SCAN_FAILED: 扫描失败，通常是数据问题，不建议重试
        - ANALYSIS_FAILED: 分析过程异常，可能是系统问题

        重试建议：
        - 网络相关错误建议重试
        - 数据格式错误不建议重试
        - 系统异常可以考虑重试

        Note:
            这是内部方法，用于统一错误响应格式。
            所有致命错误都应该通过此方法生成响应。
        """
        return {
            "status": ProcessingStatus.FATAL_ERROR,
            "error_type": error_type,
            "error_message": error_message,
            "b_version_id": b_version_id,
            "timestamp": datetime.now().isoformat(),
            # 根据错误类型判断是否建议重试
            "retry_possible": error_type in ["DOWNLOAD_FAILED", "NETWORK_ERROR"],
        }
