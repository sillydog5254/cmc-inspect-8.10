"""CMC软件包质量检查MCP服务"""

__version__ = "0.1.0"
__description__ = "基于MCP协议的CMC软件包质量检查服务，提供构建分析和基准生成功能"

from .main import main
from .server import get_server_info, run_server
from .tools.baseline_generator import BaselineGenerator

# 导出主要组件
from .tools.single_build_analyzer import SingleBuildAnalyzer

__all__ = [
    "main",
    "SingleBuildAnalyzer",
    "BaselineGenerator",
    "run_server",
    "get_server_info",
]
