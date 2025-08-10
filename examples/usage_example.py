"""使用示例"""

import asyncio

# 注意：这个示例展示了如何在代码中使用MCP工具
# 实际使用时，这些工具通过MCP协议由LLM客户端调用


async def example_single_build_analysis():
    """单个构建分析示例"""
    print("=== 单个构建分析示例 ===\n")

    from src.cmc_inspect_8_10.tools.single_build_analyzer import SingleBuildAnalyzer

    analyzer = SingleBuildAnalyzer()

    # 注意：这里使用模拟的版本号，实际使用时需要真实的B版本号
    test_version = "B123456"

    try:
        print(f"开始分析版本: {test_version}")
        result = await analyzer.analyze(test_version)

        print(f"分析状态: {result.get('status')}")

        if result.get("package_info"):
            pkg_info = result["package_info"]
            print(f"包大小: {pkg_info.get('total_size', 0)} 字节")
            print(f"版本号: {pkg_info.get('b_version_id')}")

        if result.get("directory_structure"):
            dir_info = result["directory_structure"]
            print(f"文件数量: {dir_info.get('total_files', 0)}")
            print(f"目录数量: {dir_info.get('total_directories', 0)}")

        print(f"警告数量: {len(result.get('warnings', []))}")

        return result

    except Exception as e:
        print(f"分析失败: {str(e)}")
        return None


async def example_baseline_generation():
    """基准生成示例"""
    print("\n=== 基准生成示例 ===\n")

    from src.cmc_inspect_8_10.tools.baseline_generator import BaselineGenerator

    generator = BaselineGenerator()

    # 注意：这里使用模拟的版本号
    test_version = "B123456"

    try:
        print(f"开始为版本 {test_version} 生成基准画像")
        result = await generator.generate(test_version)

        print(f"生成状态: {result.get('status')}")

        if result.get("generation_metadata"):
            metadata = result["generation_metadata"]
            print(f"目标版本: {metadata.get('target_b_version')}")
            print(f"C版本: {metadata.get('c_version_id')}")
            print(f"参考版本数: {metadata.get('valid_samples', 0)}")

        if result.get("baseline_profile"):
            baseline = result["baseline_profile"]
            baseline_info = baseline.get("baseline_info", {})
            print(f"基准生成时间: {baseline_info.get('generation_timestamp')}")
            print(f"核心文件数: {len(baseline.get('core_files', []))}")
            print(f"目录模式数: {len(baseline.get('directory_patterns', []))}")

        print(f"警告数量: {len(result.get('warnings', []))}")

        return result

    except Exception as e:
        print(f"基准生成失败: {str(e)}")
        return None


def example_mcp_client_usage():
    """MCP客户端使用示例"""
    print("\n=== MCP客户端使用示例 ===\n")

    print("在实际使用中，LLM客户端会通过MCP协议调用这些工具：")
    print()
    print("1. 分析单个构建:")
    print(
        '   result1 = await mcp_client.call_tool("analyze_single_build", {"b_version_id": "B123456"})'
    )
    print()
    print("2. 生成基准画像:")
    print(
        '   result2 = await mcp_client.call_tool("generate_baseline_profile", {"b_version_id": "B123456"})'
    )
    print()
    print("3. LLM分析比较:")
    print("   # LLM使用result1和result2进行智能分析")
    print("   # 生成包含PASS/WARN/FAIL状态的最终报告")
    print()
    print("4. 典型的工作流程:")
    print("   a) LLM接收用户请求：'分析B123456版本的质量'")
    print("   b) LLM调用analyze_single_build获取当前版本详细信息")
    print("   c) LLM调用generate_baseline_profile获取基准数据")
    print("   d) LLM对比分析两组数据，识别异常和问题")
    print("   e) LLM生成最终的质量评估报告和建议")


async def main():
    """主函数"""
    print("CMC质量检查MCP服务使用示例")
    print("=" * 50)

    # 设置日志
    from src.cmc_inspect_8_10.utils.logger import setup_logging

    setup_logging("INFO")

    try:
        # 注意：以下示例会尝试实际执行分析
        # 如果没有真实的CMC环境，会产生错误，这是正常的

        # 示例1：单个构建分析
        # result1 = await example_single_build_analysis()

        # 示例2：基准生成
        # result2 = await example_baseline_generation()

        # 示例3：MCP客户端使用说明
        example_mcp_client_usage()

        print("\n=== 服务器启动说明 ===\n")
        print("要启动MCP服务器，请运行：")
        print("  uv run cmc-inspect-server server")
        print()
        print("其他可用命令：")
        print("  uv run cmc-inspect-server info      # 显示服务器信息")
        print("  uv run cmc-inspect-server test-connection  # 测试连接")
        print("  uv run cmc-inspect-server cleanup   # 清理临时文件")

    except Exception as e:
        print(f"\n示例执行出错: {str(e)}")
        print("这通常是因为缺少真实的CMC环境，属于正常情况。")


if __name__ == "__main__":
    asyncio.run(main())
