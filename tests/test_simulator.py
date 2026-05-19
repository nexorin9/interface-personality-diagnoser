"""InterfaceSimulator 测试用例"""

import pytest
from datetime import datetime, timedelta
from src.data_simulator.simulator import InterfaceSimulator


class TestInterfaceSimulator:
    """InterfaceSimulator 测试类"""

    @pytest.fixture
    def simulator(self):
        """创建模拟器实例"""
        return InterfaceSimulator(facility="TEST_HOSPITAL")

    def test_init(self, simulator):
        """测试初始化"""
        assert simulator.facility == "TEST_HOSPITAL"
        assert simulator.his_generator is not None
        assert simulator.lis_generator is not None
        assert simulator.ris_generator is not None

    def test_generate_batch_returns_list(self, simulator):
        """测试批量生成返回列表"""
        batch = simulator.generate_batch(10)
        assert isinstance(batch, list)
        assert len(batch) >= 9  # 由于比例计算可能略有差异

    def test_generate_batch_has_required_fields(self, simulator):
        """测试批量生成的日志包含必要字段"""
        batch = simulator.generate_batch(20)
        for log in batch:
            assert "message" in log
            assert "message_type" in log
            assert "timestamp" in log
            assert "system_id" in log
            assert "format" in log

    def test_generate_batch_format_distribution(self, simulator):
        """测试批量生成的格式分布"""
        batch = simulator.generate_batch(100)
        stats = simulator.get_stats(batch)
        assert "HL7 v2.x" in stats["by_format"]
        assert "JSON" in stats["by_format"]
        assert "XML" in stats["by_format"]

    def test_generate_batch_system_distribution(self, simulator):
        """测试批量生成的系统分布"""
        batch = simulator.generate_batch(100)
        stats = simulator.get_stats(batch)
        assert "HIS01" in stats["by_system"]
        assert "LIS01" in stats["by_system"]
        assert "RIS01" in stats["by_system"]

    def test_generate_night_shift_returns_list(self, simulator):
        """测试夜间高峰期生成返回列表"""
        night_batch = simulator.generate_night_shift(20)
        assert isinstance(night_batch, list)
        assert len(night_batch) == 20

    def test_generate_night_shift_has_required_fields(self, simulator):
        """测试夜间高峰期生成的日志包含必要字段"""
        night_batch = simulator.generate_night_shift(10)
        for log in night_batch:
            assert "message" in log
            assert "message_type" in log
            assert "timestamp" in log
            assert "system_id" in log
            assert "format" in log

    def test_get_stats(self, simulator):
        """测试统计信息"""
        batch = simulator.generate_batch(30)
        stats = simulator.get_stats(batch)
        assert stats["total_count"] == len(batch)
        assert "by_format" in stats
        assert "by_system" in stats
        assert "by_message_type" in stats
        assert "time_range" in stats

    def test_get_stats_time_range(self, simulator):
        """测试统计信息时间范围"""
        batch = simulator.generate_batch(10)
        stats = simulator.get_stats(batch)
        assert stats["time_range"]["start"] is not None
        assert stats["time_range"]["end"] is not None
        assert stats["time_range"]["start"] <= stats["time_range"]["end"]

    def test_batch_sorted_by_timestamp(self, simulator):
        """测试批量生成的日志按时间戳排序"""
        batch = simulator.generate_batch(20)
        timestamps = [log["timestamp"] for log in batch]
        assert timestamps == sorted(timestamps)

    def test_night_shift_sorted_by_timestamp(self, simulator):
        """测试夜间高峰期生成的日志按时间戳排序"""
        night_batch = simulator.generate_night_shift(20)
        timestamps = [log["timestamp"] for log in night_batch]
        assert timestamps == sorted(timestamps)

    def test_generate_batch_custom_ratios(self, simulator):
        """测试自定义比例生成"""
        batch = simulator.generate_batch(
            count=100,
            his_ratio=0.5,
            lis_ratio=0.3,
            ris_ratio=0.2
        )
        stats = simulator.get_stats(batch)
        # 允许一定误差
        his_percent = stats["by_system"].get("HIS01", 0) / stats["total_count"]
        assert 0.3 < his_percent < 0.7

    def test_generate_night_shift_different_systems(self, simulator):
        """测试夜间高峰期生成不同系统的日志"""
        night_batch = simulator.generate_night_shift(50)
        systems = set(log["system_id"] for log in night_batch)
        assert len(systems) >= 2  # 至少有2种系统

    def test_generate_batch_empty(self, simulator):
        """测试生成0条日志"""
        batch = simulator.generate_batch(0)
        assert isinstance(batch, list)
        assert len(batch) == 0

    def test_get_stats_empty(self, simulator):
        """测试空日志统计"""
        stats = simulator.get_stats([])
        assert stats["total_count"] == 0
        assert len(stats["by_format"]) == 0
        assert len(stats["by_system"]) == 0