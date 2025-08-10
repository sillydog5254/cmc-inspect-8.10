"""MCP服务器主入口"""

import asyncio
import sys
from pathlib import Path

import typer

from .config.settings import settings
from .server import get_server_info, run_server
from .services.cleanup_service import CleanupService
from .utils.logger import get_logger, setup_logging

# 创建命令行应用
app = typer.Typer(
    name="cmc-inspect-server", help="CMC软件包质量检查MCP服务器", add_completion=False
)

logger = get_logger(__name__)


@app.command()
def server(
    log_level: str = typer.Option(
        "INFO", "--log-level", "-l", help="日志级别 (DEBUG, INFO, WARNING, ERROR)"
    ),
    cleanup_on_start: bool = typer.Option(
        True, "--cleanup/--no-cleanup", help="启动时是否清理临时文件"
    ),
) -> None:
    """启动MCP服务器"""

    # 设置日志
    setup_logging(log_level)

    try:
        # 如果需要，执行启动清理
        if cleanup_on_start:
            asyncio.run(perform_startup_cleanup())

        # 启动服务器
        asyncio.run(run_server())

    except KeyboardInterrupt:
        logger.info("收到停止信号")
        sys.exit(0)
    except Exception as e:
        logger.error("服务器启动失败", error=str(e))
        sys.exit(1)


@app.command()
def info() -> None:
    """显示服务器信息"""
    server_info = get_server_info()

    print(f"\n🔧 {server_info['name']} v{server_info['version']}")
    print(f"📝 {server_info['description']}\n")

    print("🛠️  可用工具:")
    for tool in server_info["tools"]:
        print(f"   • {tool['name']}")
        print(f"     {tool['description']}")
        for param in tool["parameters"]:
            required = "必需" if param["required"] else "可选"
            print(
                f"     参数: {param['name']} ({param['type']}, {required}) - {param['description']}"
            )
        print()

    print("✨ 功能特性:")
    for capability in server_info["capabilities"]:
        print(f"   • {capability}")

    print(f"\n💻 支持平台: {', '.join(server_info['supported_platforms'])}")

    print("\n📋 系统要求:")
    for requirement in server_info["requirements"]:
        print(f"   • {requirement}")


@app.command()
def test_connection() -> None:
    """测试MCP服务器连接"""
    print("🔍 正在测试MCP服务器组件...")

    try:
        # 测试日志系统
        setup_logging("INFO")
        test_logger = get_logger("test")
        test_logger.info("日志系统测试")
        print("✅ 日志系统正常")

        # 测试配置
        temp_dir = settings.get_temp_dir("test_")
        print(f"✅ 配置系统正常 (临时目录: {temp_dir})")

        # 测试清理服务
        cleanup_service = CleanupService()
        cleanup_service.register_for_cleanup(temp_dir)
        print("✅ 清理服务正常")

        # 清理测试目录
        asyncio.run(cleanup_service.cleanup_all_registered())
        print("✅ 测试清理完成")

        print("\n🎉 所有组件测试通过，服务器可以正常启动！")

    except Exception as e:
        print(f"\n❌ 组件测试失败: {str(e)}")
        sys.exit(1)


@app.command()
def cleanup(
    force: bool = typer.Option(False, "--force", "-f", help="强制清理(忽略错误)"),
    all_temp: bool = typer.Option(False, "--all-temp", help="清理所有CMC相关临时文件"),
) -> None:
    """手动清理临时文件"""

    setup_logging("INFO")

    async def perform_cleanup():
        cleanup_service = CleanupService()

        if all_temp:
            print("🧹 清理所有CMC相关临时文件...")
            temp_base = Path(settings.temp_base_dir)
            await cleanup_service.emergency_cleanup(temp_base)
        else:
            print("🧹 清理已注册的临时文件...")
            results = await cleanup_service.cleanup_all_registered(force=force)

            success_count = sum(1 for success in results.values() if success)
            total_count = len(results)

            if total_count == 0:
                print("ℹ️  没有找到需要清理的文件")
            else:
                print(f"✅ 清理完成: {success_count}/{total_count} 成功")

                if success_count < total_count:
                    print("⚠️  部分文件清理失败，尝试使用 --force 参数")

    try:
        asyncio.run(perform_cleanup())
        print("🎉 清理操作完成")
    except Exception as e:
        print(f"❌ 清理操作失败: {str(e)}")
        sys.exit(1)


async def perform_startup_cleanup() -> None:
    """执行启动时的清理操作"""
    logger.info("执行启动时临时文件清理")

    try:
        cleanup_service = CleanupService()
        temp_base = Path(settings.temp_base_dir)
        await cleanup_service.emergency_cleanup(temp_base)
        logger.info("启动清理完成")
    except Exception as e:
        logger.warning("启动清理失败", error=str(e))


def main() -> None:
    """主入口函数"""
    app()


if __name__ == "__main__":
    main()
