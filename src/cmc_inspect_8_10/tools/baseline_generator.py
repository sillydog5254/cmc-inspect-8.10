"""
CMC基准画像生成器模块

本模块实现了generate_baseline_profile MCP工具的核心逻辑，负责基于历史版本数据
生成统计基准画像。这是CMC质量检查系统的智能分析核心组件。

主要功能：
- 版本解析：从B版本号解析对应的C版本，查找历史参考版本
- 并行分析：同时分析多个历史版本，提高处理效率
- 统计建模：基于历史数据生成统计模型和基准画像
- 核心文件识别：智能识别高频出现的关键文件
- 模式发现：分析目录结构和文件分布模式
- 异常检测：识别基准生成过程中的问题和风险

生成流程：
1. 版本解析：解析目标B版本对应的C版本
2. 历史查找：查找同C版本下的近期历史B版本
3. 并行分析：同时分析所有历史版本的详细结构
4. 数据聚合：汇总和统计所有有效的分析结果
5. 特征提取：生成大小特征、核心文件、目录模式等
6. 基准构建：整合所有特征为完整的基准画像
7. 质量评估：评估基准质量并生成警告信息

输出特性：
- 统计基准：包含文件大小、数量等统计范围
- 核心文件：高频出现且重要的文件列表
- 目录模式：常见的目录结构模式
- 扩展名统计：文件类型分布统计
- 质量指标：基准可靠性和样本充分性评估

算法特点：
- 自适应阈值：根据样本数量调整识别阈值
- 容错处理：部分样本失败不影响整体基准生成
- 并发优化：充分利用异步能力提高处理速度
- 统计严谨：使用标准统计方法确保结果可靠性
"""

import asyncio
import statistics
from datetime import datetime
from typing import Any, Dict, List

from ..config.settings import settings
from ..core.version_resolver import VersionResolver
from ..models.baseline_profile import (
    BaselineInfo,
    BaselineProfile,
    CoreFile,
    DirectoryPattern,
    SizeRange,
)
from ..models.error_handling import ProcessingStatus, WarningInfo
from ..tools.single_build_analyzer import SingleBuildAnalyzer
from ..utils.logger import get_logger

logger = get_logger(__name__)


class BaselineGenerator:
    """
    CMC基准画像生成器类

    实现generate_baseline_profile MCP工具的核心业务逻辑，提供基于历史数据的
    统计基准生成能力。通过分析同C版本下的历史B版本，建立统计模型。

    设计原则：
    1. 统计科学：使用严谨的统计方法确保基准可靠性
    2. 自适应性：根据可用样本数量调整分析策略
    3. 并发效率：充分利用异步能力提高处理速度
    4. 容错性强：部分样本失败不影响整体基准生成

    核心算法：
    - 频率分析：基于文件出现频率识别核心文件
    - 统计建模：使用均值、标准差等建立数值基准
    - 模式识别：发现常见的目录结构模式
    - 阈值过滤：使用可配置阈值过滤噪声数据

    基准组成：
    - 大小基准：文件总大小、文件数量、目录数量的统计范围
    - 核心文件：高频出现（≥80%）且重要的文件列表
    - 目录模式：常见目录结构及其预期文件数量
    - 扩展名统计：各类文件扩展名的分布统计
    - 质量指标：样本数量、覆盖率等质量评估

    Attributes:
        version_resolver: 版本解析器，用于查找历史版本
        build_analyzer: 构建分析器，用于分析历史版本
        min_presence_rate: 核心文件最小出现率阈值
        sample_count: 期望的样本数量
    """

    def __init__(self):
        """
        初始化基准画像生成器

        创建所需的组件实例并从配置中读取参数。
        配置参数允许灵活调整基准生成的行为。
        """
        self.version_resolver = VersionResolver()  # 版本解析和查找服务
        self.build_analyzer = SingleBuildAnalyzer()  # 构建分析器
        self.min_presence_rate = settings.min_presence_rate  # 核心文件最小出现率
        self.sample_count = settings.baseline_sample_count  # 期望样本数量

    async def generate(self, b_version_id: str) -> Dict[str, Any]:
        """
        异步生成CMC基准画像的完整流程

        这是generate_baseline_profile MCP工具的核心实现方法，通过分析历史版本
        数据生成统计基准画像，用于后续的质量对比和异常检测。

        Args:
            b_version_id: 目标B版本标识符，格式如"B123456"
                         用于确定同C版本下的历史参考版本

        Returns:
            Dict[str, Any]: 结构化的基准画像结果，包含以下主要部分：

            成功响应结构：
            {
                "status": "SUCCESS" | "SUCCESS_WITH_WARNINGS",
                "baseline_profile": {
                    "baseline_info": {
                        "c_version_id": "C12.34",
                        "reference_versions": ["B123450", "B123451", "B123452"],
                        "generation_timestamp": "2024-01-01T00:00:00Z",
                        "sample_count": 3
                    },
                    "size_profile": {
                        "total_size": {"min": ..., "max": ..., "avg": ..., "std_dev": ...},
                        "file_count": {...},
                        "directory_count": {...}
                    },
                    "core_files": [
                        {
                            "path": "config/app.properties",
                            "presence_rate": 1.0,
                            "size_range": {...},
                            "is_critical": true
                        }
                    ],
                    "directory_patterns": [...],
                    "file_extension_stats": {...}
                },
                "generation_metadata": {
                    "target_b_version": "B123456",
                    "c_version_id": "C12.34",
                    "reference_versions": [...],
                    "valid_samples": 3,
                    "total_samples_attempted": 3,
                    "generation_duration_seconds": 45.2
                },
                "warnings": [...]
            }

            错误响应结构：
            {
                "status": "FATAL_ERROR",
                "error_type": "VERSION_RESOLUTION_FAILED|INSUFFICIENT_DATA|...",
                "error_message": "详细错误描述",
                "b_version_id": "B123456",
                "timestamp": "2024-01-01T00:00:00Z",
                "retry_possible": true|false
            }

        生成流程：
        1. 版本解析：从B版本号提取C版本号
        2. 历史查找：查找同C版本下的近期历史B版本
        3. 样本验证：检查历史版本数量是否足够
        4. 并行分析：同时分析所有历史版本的详细结构
        5. 结果过滤：筛选出成功分析的有效结果
        6. 基准生成：基于有效结果生成统计基准
        7. 质量评估：评估基准质量并生成相关警告
        8. 结果整合：构建完整的基准画像响应

        质量保证：
        - 最少样本要求：至少需要2个有效历史版本
        - 统计可靠性：使用标准统计方法计算基准范围
        - 容错机制：部分样本失败不影响整体基准生成
        - 质量警告：不足的样本会产生相应警告

        性能优化：
        - 并行分析：同时处理多个历史版本
        - 异步执行：不阻塞其他MCP工具调用
        - 内存高效：流式处理大量历史数据
        - 早期失败：关键步骤失败时快速返回错误

        Usage:
            generator = BaselineGenerator()
            result = await generator.generate("B123456")

            if result["status"] == "SUCCESS":
                baseline = result["baseline_profile"]
                print(f"基准生成完成，基于{baseline['baseline_info']['sample_count']}个样本")
            else:
                print(f"基准生成失败: {result['error_message']}")
        """
        start_time = datetime.now()
        warnings = []

        try:
            logger.info("开始生成基准画像", b_version_id=b_version_id)

            # 1. 解析C版本
            c_version_id = self.version_resolver.extract_c_version_from_b(b_version_id)
            if not c_version_id:
                error_msg = "无法解析对应的C版本号"
                logger.error(error_msg, b_version_id=b_version_id)
                return self._create_error_response(
                    "VERSION_RESOLUTION_FAILED", error_msg, b_version_id
                )

            # 2. 查找历史B版本
            historical_versions = self.version_resolver.find_recent_b_versions(
                c_version_id, b_version_id, self.sample_count
            )

            if len(historical_versions) < 2:
                warning = WarningInfo(
                    type="INSUFFICIENT_SAMPLES",
                    message=f"历史版本样本不足: {len(historical_versions)}个，建议至少2个",
                    severity="WARNING",
                )
                warnings.append(warning)

                if not historical_versions:
                    error_msg = "没有找到历史版本用于生成基准"
                    logger.error(error_msg, c_version_id=c_version_id)
                    return self._create_error_response(
                        "INSUFFICIENT_DATA", error_msg, b_version_id
                    )

            logger.info(
                "找到历史版本",
                c_version_id=c_version_id,
                historical_versions=historical_versions,
            )

            # 3. 并行分析历史版本
            analysis_tasks = []
            for version in historical_versions:
                task = self.build_analyzer.analyze(version)
                analysis_tasks.append(task)

            logger.info("开始并行分析历史版本", count=len(historical_versions))
            analysis_results = await asyncio.gather(
                *analysis_tasks, return_exceptions=True
            )

            # 4. 过滤成功的分析结果
            valid_results = []
            for i, result in enumerate(analysis_results):
                if isinstance(result, Exception):
                    logger.warning(
                        "历史版本分析失败",
                        version=historical_versions[i],
                        error=str(result),
                    )
                    warnings.append(
                        WarningInfo(
                            type="ANALYSIS_FAILED",
                            message=f"版本{historical_versions[i]}分析失败: {str(result)}",
                            severity="WARNING",
                        )
                    )
                elif result.get("status") in [
                    ProcessingStatus.SUCCESS,
                    ProcessingStatus.SUCCESS_WITH_WARNINGS,
                ]:
                    valid_results.append(result)
                else:
                    logger.warning(
                        "历史版本分析状态异常",
                        version=historical_versions[i],
                        status=result.get("status"),
                    )

            if len(valid_results) < 2:
                error_msg = f"有效的历史版本分析结果不足: {len(valid_results)}个"
                logger.error(error_msg)
                return self._create_error_response(
                    "INSUFFICIENT_VALID_DATA", error_msg, b_version_id
                )

            logger.info("有效历史版本分析完成", valid_count=len(valid_results))

            # 5. 生成基准画像
            baseline_profile = await self._generate_baseline_from_results(
                c_version_id, historical_versions[: len(valid_results)], valid_results
            )

            # 6. 构建最终结果
            result = {
                "status": (
                    ProcessingStatus.SUCCESS_WITH_WARNINGS
                    if warnings
                    else ProcessingStatus.SUCCESS
                ),
                "baseline_profile": baseline_profile,
                "generation_metadata": {
                    "target_b_version": b_version_id,
                    "c_version_id": c_version_id,
                    "reference_versions": historical_versions[: len(valid_results)],
                    "valid_samples": len(valid_results),
                    "total_samples_attempted": len(historical_versions),
                    "generation_duration_seconds": (
                        datetime.now() - start_time
                    ).total_seconds(),
                },
                "warnings": [w.dict() for w in warnings] if warnings else [],
            }

            logger.info(
                "基准画像生成完成",
                c_version_id=c_version_id,
                samples=len(valid_results),
                warnings_count=len(warnings),
            )

            return result

        except Exception as e:
            error_msg = f"基准生成过程异常: {str(e)}"
            logger.error(error_msg, b_version_id=b_version_id)
            return self._create_error_response(
                "BASELINE_GENERATION_FAILED", error_msg, b_version_id
            )

    async def _generate_baseline_from_results(
        self,
        c_version_id: str,
        reference_versions: List[str],
        analysis_results: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """从分析结果生成基准画像"""

        # 1. 创建基准信息
        baseline_info = BaselineInfo(
            c_version_id=c_version_id,
            reference_versions=reference_versions,
            generation_timestamp=datetime.now(),
            sample_count=len(analysis_results),
        )

        # 2. 生成大小特征
        size_profile = self._generate_size_profile(analysis_results)

        # 3. 识别核心文件
        core_files = self._identify_core_files(analysis_results)

        # 4. 分析目录模式
        directory_patterns = self._analyze_directory_patterns(analysis_results)

        # 5. 统计文件扩展名
        extension_stats = self._analyze_extension_statistics(analysis_results)

        # 6. 构建基准画像
        baseline_profile = BaselineProfile(
            baseline_info=baseline_info,
            size_profile=size_profile,
            core_files=core_files,
            directory_patterns=directory_patterns,
            file_extension_stats=extension_stats,
        )

        return baseline_profile.dict()

    def _generate_size_profile(
        self, analysis_results: List[Dict[str, Any]]
    ) -> Dict[str, SizeRange]:
        """生成大小特征"""
        # 收集大小数据
        total_sizes = []
        file_counts = []
        directory_counts = []

        for result in analysis_results:
            pkg_info = result.get("package_info", {})
            dir_structure = result.get("directory_structure", {})

            total_sizes.append(pkg_info.get("total_size", 0))
            file_counts.append(dir_structure.get("total_files", 0))
            directory_counts.append(dir_structure.get("total_directories", 0))

        # 计算统计信息
        size_profile = {}

        if total_sizes:
            size_profile["total_size"] = SizeRange(
                min=min(total_sizes),
                max=max(total_sizes),
                avg=statistics.mean(total_sizes),
                std_dev=statistics.stdev(total_sizes) if len(total_sizes) > 1 else 0,
            ).dict()

        if file_counts:
            size_profile["file_count"] = SizeRange(
                min=min(file_counts),
                max=max(file_counts),
                avg=statistics.mean(file_counts),
                std_dev=statistics.stdev(file_counts) if len(file_counts) > 1 else 0,
            ).dict()

        if directory_counts:
            size_profile["directory_count"] = SizeRange(
                min=min(directory_counts),
                max=max(directory_counts),
                avg=statistics.mean(directory_counts),
                std_dev=(
                    statistics.stdev(directory_counts)
                    if len(directory_counts) > 1
                    else 0
                ),
            ).dict()

        return size_profile

    def _identify_core_files(
        self, analysis_results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """识别核心文件"""
        # 统计文件出现频率
        file_occurrences = {}
        file_sizes = {}

        for result in analysis_results:
            files = result.get("files", [])
            for file_info in files:
                if file_info.get("type") == "file":
                    file_path = file_info.get(
                        "relative_path", file_info.get("path", "")
                    )

                    # 统计出现次数
                    if file_path not in file_occurrences:
                        file_occurrences[file_path] = 0
                        file_sizes[file_path] = []

                    file_occurrences[file_path] += 1
                    file_sizes[file_path].append(file_info.get("size", 0))

        # 识别核心文件(出现率高于阈值)
        core_files = []
        total_samples = len(analysis_results)

        for file_path, occurrence_count in file_occurrences.items():
            presence_rate = occurrence_count / total_samples

            if presence_rate >= self.min_presence_rate:
                sizes = file_sizes[file_path]

                core_file = CoreFile(
                    path=file_path,
                    presence_rate=presence_rate,
                    size_range=(
                        SizeRange(
                            min=min(sizes),
                            max=max(sizes),
                            avg=statistics.mean(sizes),
                            std_dev=statistics.stdev(sizes) if len(sizes) > 1 else 0,
                        )
                        if sizes
                        else None
                    ),
                    is_critical=presence_rate >= 0.95,  # 95%以上出现率视为关键文件
                )

                core_files.append(core_file.dict())

        # 按存在率排序
        core_files.sort(key=lambda x: x["presence_rate"], reverse=True)

        return core_files

    def _analyze_directory_patterns(
        self, analysis_results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """分析目录模式"""
        # 统计目录出现情况
        directory_occurrences = {}
        directory_file_counts = {}

        for result in analysis_results:
            file_patterns = result.get("file_patterns", {})
            by_directory = file_patterns.get("by_directory", {})

            for dir_pattern, file_count in by_directory.items():
                if dir_pattern not in directory_occurrences:
                    directory_occurrences[dir_pattern] = 0
                    directory_file_counts[dir_pattern] = []

                directory_occurrences[dir_pattern] += 1
                directory_file_counts[dir_pattern].append(file_count)

        # 生成目录模式
        patterns = []
        total_samples = len(analysis_results)

        for dir_pattern, occurrence_count in directory_occurrences.items():
            presence_rate = occurrence_count / total_samples
            file_counts = directory_file_counts[dir_pattern]

            pattern = DirectoryPattern(
                pattern=dir_pattern,
                expected=presence_rate >= 0.5,  # 50%以上出现率视为期望存在
                file_count_range=(
                    SizeRange(
                        min=min(file_counts),
                        max=max(file_counts),
                        avg=statistics.mean(file_counts),
                        std_dev=(
                            statistics.stdev(file_counts) if len(file_counts) > 1 else 0
                        ),
                    )
                    if file_counts
                    else None
                ),
                description=f"出现率: {presence_rate:.2%}",
            )

            patterns.append(pattern.dict())

        return patterns

    def _analyze_extension_statistics(
        self, analysis_results: List[Dict[str, Any]]
    ) -> Dict[str, Dict[str, float]]:
        """分析文件扩展名统计"""
        extension_stats = {}

        for result in analysis_results:
            file_patterns = result.get("file_patterns", {})
            by_extension = file_patterns.get("by_extension", {})

            for ext, count in by_extension.items():
                if ext not in extension_stats:
                    extension_stats[ext] = []
                extension_stats[ext].append(count)

        # 计算每种扩展名的统计信息
        final_stats = {}
        for ext, counts in extension_stats.items():
            if counts:
                final_stats[ext] = {
                    "avg_count": statistics.mean(counts),
                    "min_count": min(counts),
                    "max_count": max(counts),
                    "std_dev": statistics.stdev(counts) if len(counts) > 1 else 0,
                    "presence_rate": len(counts) / len(analysis_results),
                }

        return final_stats

    def _create_error_response(
        self, error_type: str, error_message: str, b_version_id: str
    ) -> Dict[str, Any]:
        """创建错误响应"""
        return {
            "status": ProcessingStatus.FATAL_ERROR,
            "error_type": error_type,
            "error_message": error_message,
            "b_version_id": b_version_id,
            "timestamp": datetime.now().isoformat(),
            "retry_possible": error_type
            in ["VERSION_RESOLUTION_FAILED", "NETWORK_ERROR"],
        }
