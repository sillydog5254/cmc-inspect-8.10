"""MCP服务器实现"""

from typing import Any, Dict

from fastmcp import FastMCP

from .config.constants import Constants
from .tools.baseline_generator import BaselineGenerator
from .tools.single_build_analyzer import SingleBuildAnalyzer
from .utils.json_formatter import JSONFormatter
from .utils.logger import get_logger

logger = get_logger(__name__)

# 创建MCP服务器实例
mcp = FastMCP("CMC包质量检查服务")

# 工具实例
single_analyzer = SingleBuildAnalyzer()
baseline_generator = BaselineGenerator()


@mcp.tool(Constants.MCP_TOOLS["ANALYZE_SINGLE_BUILD"])
async def analyze_single_build(b_version_id: str) -> str:
    """
    分析单个CMC B版本的详细结构和文件信息

    Args:
        b_version_id: CMC B版本号 (例如: "B123456")

    Returns:
        JSON格式的详细分析报告，包含:
        - package_info: 包基础信息(版本号、大小、下载时间等)
        - directory_structure: 目录结构统计(文件数、目录数、总大小等)
        - files: 详细的文件列表(路径、大小、类型等)
        - file_patterns: 文件模式分析(按扩展名、目录、深度统计)
        - largest_files: 最大文件列表
        - analysis_metadata: 分析元数据(耗时、统计信息等)
        - warnings: 警告信息列表(如有异常情况)
    """
    try:
        logger.info("开始执行单个构建分析", b_version_id=b_version_id)

        # 验证版本号格式
        if not b_version_id or not isinstance(b_version_id, str):
            return JSONFormatter.create_error_response(
                "INVALID_INPUT", "B版本号不能为空且必须是字符串"
            )

        # 执行分析
        result = await single_analyzer.analyze(b_version_id)

        # 格式化返回结果
        response = JSONFormatter.format_response(result, ensure_ascii=False, indent=2)

        logger.info(
            "单个构建分析完成", b_version_id=b_version_id, status=result.get("status")
        )
        return response

    except Exception as e:
        error_msg = f"单个构建分析异常: {str(e)}"
        logger.error(error_msg, b_version_id=b_version_id, error=str(e))
        return JSONFormatter.create_error_response(
            "ANALYSIS_EXCEPTION", error_msg, b_version_id=b_version_id
        )


@mcp.tool(Constants.MCP_TOOLS["GENERATE_BASELINE_PROFILE"])
async def generate_baseline_profile(b_version_id: str) -> str:
    """
    为指定的B版本生成基准画像，基于同C版本的历史B版本数据

    Args:
        b_version_id: 目标CMC B版本号 (例如: "B123456")

    Returns:
        JSON格式的基准画像报告，包含:
        - baseline_profile: 基准画像数据
          - baseline_info: 基准基础信息(C版本号、参考版本列表、生成时间等)
          - size_profile: 大小特征(总大小、文件数、目录数的统计范围)
          - core_files: 核心文件列表(高频出现的重要文件及其大小范围)
          - directory_patterns: 目录模式(预期的目录结构模式)
          - file_extension_stats: 文件扩展名统计
          - quality_thresholds: 质量阈值配置
        - generation_metadata: 生成元数据(目标版本、样本数、耗时等)
        - warnings: 警告信息列表(如样本不足等情况)
    """
    try:
        logger.info("开始生成基准画像", b_version_id=b_version_id)

        # 验证版本号格式
        if not b_version_id or not isinstance(b_version_id, str):
            return JSONFormatter.create_error_response(
                "INVALID_INPUT", "B版本号不能为空且必须是字符串"
            )

        # 执行基准生成
        result = await baseline_generator.generate(b_version_id)

        # 格式化返回结果
        response = JSONFormatter.format_response(result, ensure_ascii=False, indent=2)

        logger.info(
            "基准画像生成完成", b_version_id=b_version_id, status=result.get("status")
        )
        return response

    except Exception as e:
        error_msg = f"基准画像生成异常: {str(e)}"
        logger.error(error_msg, b_version_id=b_version_id, error=str(e))
        return JSONFormatter.create_error_response(
            "BASELINE_GENERATION_EXCEPTION", error_msg, b_version_id=b_version_id
        )


async def run_server() -> None:
    """启动MCP服务器"""
    try:
        logger.info("=== CMC质量检查MCP服务器启动 ===")
        logger.info("可用工具:")
        logger.info(f"  - {Constants.MCP_TOOLS['ANALYZE_SINGLE_BUILD']}: 分析单个构建")
        logger.info(
            f"  - {Constants.MCP_TOOLS['GENERATE_BASELINE_PROFILE']}: 生成基准画像"
        )
        logger.info("服务器正在运行，等待客户端连接...")

        # 启动MCP服务器
        await mcp.run()

    except KeyboardInterrupt:
        logger.info("收到停止信号，正在关闭服务器...")
    except Exception as e:
        logger.error("MCP服务器运行异常", error=str(e))
        raise
    finally:
        logger.info("MCP服务器已停止")


def get_server_info() -> Dict[str, Any]:
    """获取服务器信息"""
    return {
        "name": "CMC包质量检查服务",
        "version": "0.1.0",
        "description": "基于MCP协议的CMC软件包质量检查服务，提供构建分析和基准生成功能",
        "tools": [
            {
                "name": Constants.MCP_TOOLS["ANALYZE_SINGLE_BUILD"],
                "description": "分析单个CMC B版本的详细结构和文件信息",
                "parameters": [
                    {
                        "name": "b_version_id",
                        "type": "string",
                        "description": "CMC B版本号",
                        "required": True,
                        "example": "B123456",
                    }
                ],
            },
            {
                "name": Constants.MCP_TOOLS["GENERATE_BASELINE_PROFILE"],
                "description": "为指定的B版本生成基准画像",
                "parameters": [
                    {
                        "name": "b_version_id",
                        "type": "string",
                        "description": "目标CMC B版本号",
                        "required": True,
                        "example": "B123456",
                    }
                ],
            },
        ],
        "capabilities": [
            "CMC软件包下载",
            "递归压缩文件解压",
            "目录结构分析",
            "文件大小统计",
            "基准画像生成",
            "版本关系解析",
            "异常检测和警告",
        ],
        "supported_platforms": ["Windows", "Linux", "macOS"],
        "requirements": [
            "Python >= 3.13",
            "公司内部CMC命令行工具",
            "网络连接(用于下载CMC包)",
        ],
    }
