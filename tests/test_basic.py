"""基础功能测试"""

import pytest
from pathlib import Path
import tempfile
from src.cmc_inspect_8_10.utils.logger import setup_logging, get_logger
from src.cmc_inspect_8_10.config.settings import settings
from src.cmc_inspect_8_10.services.cleanup_service import CleanupService
from src.cmc_inspect_8_10.core.version_resolver import VersionResolver


class TestBasicFunctionality:
    """基础功能测试类"""

    def setup_method(self):
        """测试前设置"""
        setup_logging("DEBUG")
        self.logger = get_logger("test")

    def test_logger_setup(self):
        """测试日志设置"""
        logger = get_logger("test_logger")
        logger.info("测试日志信息")
        logger.warning("测试警告信息")
        logger.error("测试错误信息")
        # 如果没有异常，说明日志系统正常
        assert True

    def test_settings_configuration(self):
        """测试配置系统"""
        # 测试默认配置
        assert settings.max_file_count > 0
        assert settings.max_extraction_rounds > 0
        assert settings.baseline_sample_count > 0

        # 测试临时目录创建
        temp_dir = settings.get_temp_dir("test_")
        assert temp_dir.exists()

        # 清理测试目录
        temp_dir.rmdir()

    @pytest.mark.asyncio
    async def test_cleanup_service(self):
        """测试清理服务"""
        cleanup_service = CleanupService()

        # 创建测试文件
        test_dir = Path(tempfile.mkdtemp(prefix="test_cleanup_"))
        test_file = test_dir / "test.txt"
        test_file.write_text("test content")

        # 注册清理
        cleanup_service.register_for_cleanup(test_dir)

        # 验证文件存在
        assert test_dir.exists()
        assert test_file.exists()

        # 执行清理
        success = await cleanup_service.cleanup_path(test_dir)
        assert success
        assert not test_dir.exists()

    def test_version_resolver(self):
        """测试版本解析器"""
        resolver = VersionResolver()

        # 测试版本格式验证
        assert resolver.validate_version_format("B123456", "B")
        assert resolver.validate_version_format("C789", "C")
        assert not resolver.validate_version_format("invalid", "B")

        # 测试版本信息获取
        info = resolver.get_version_info("B123456")
        assert info["is_valid"]
        assert info["type"] == "B"
        assert info["number"] == 123456

    def test_server_info(self):
        """测试服务器信息"""
        from src.cmc_inspect_8_10.server import get_server_info

        info = get_server_info()
        assert "name" in info
        assert "version" in info
        assert "tools" in info
        assert len(info["tools"]) == 2  # 应该有两个工具


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
