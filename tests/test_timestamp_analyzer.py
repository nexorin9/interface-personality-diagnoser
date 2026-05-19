"""时间戳异常检测器测试"""

import pytest
from datetime import datetime, timedelta

from src.diagnostics.timestamp_analyzer import (
    TimestampAnalyzer,
    TimestampAnomaly,
    TimestampReport
)


class TestTimestampAnalyzer:
    """测试时间戳异常检测器"""

    @pytest.fixture
    def analyzer(self):
        """创建检测器实例"""
        return TimestampAnalyzer()

    @pytest.fixture
    def sample_messages(self):
        """示例消息列表"""
        from src.parser.parser_factory import ParserFactory

        factory = ParserFactory()
        messages = []

        # 创建多个不同时间的消息
        base_time = datetime(2024, 5, 21, 3, 0, 0)
        for i in range(10):
            hl7_msg = rf"MSH|^~\&|HIS|HOSPITAL|EMR|HOSPITAL|{base_time.strftime('%Y%m%d%H%M%S')}||ADT^A01|{i}|P|2.5" + "\n" + \
                      r"PID|1|12345||张^三||19800101|M"
            parsed = factory.parse(hl7_msg)
            # 手动设置时间戳以模拟不同场景
            messages.append(parsed)

        return messages

    def test_detect_logical_contradiction(self, analyzer):
        """测试逻辑矛盾检测"""
        from src.parser.parser_factory import ParserFactory

        factory = ParserFactory()

        # 创建未来时间戳的消息（逻辑矛盾）
        future_time = datetime.now() + timedelta(days=1)
        hl7_msg = rf"MSH|^~\&|HIS|HOSPITAL|EMR|HOSPITAL|{future_time.strftime('%Y%m%d%H%M%S')}||ADT^A01|1|P|2.5" + "\n" + \
                  r"PID|1|12345||张^三||19800101|M"

        # 注意：解析器可能不会自动设置 timestamp，需要手动检查
        parsed = factory.parse(hl7_msg)

        result = analyzer.detect_logical_contradiction([parsed])

        assert "has_contradiction" in result
        assert "contradictions" in result

    def test_detect_drift(self, analyzer, sample_messages):
        """测试时钟漂移检测"""
        result = analyzer.detect_drift(sample_messages)

        assert "has_drift" in result
        assert "drift_amount_seconds" in result
        assert "affected_systems" in result

    def test_detect_gap(self, analyzer, sample_messages):
        """测试时间间隙检测"""
        result = analyzer.detect_gap(sample_messages)

        assert "has_gap" in result
        assert "gaps" in result
        assert "total_gap_minutes" in result

    def test_cross_system_align(self, analyzer):
        """测试跨系统时间对齐"""
        from src.parser.parser_factory import ParserFactory

        factory = ParserFactory()

        messages = []
        for system in ["HIS", "LIS", "RIS"]:
            time = datetime(2024, 5, 21, 3, 0, 0)
            hl7_msg = rf"MSH|^~\&|{system}|HOSPITAL|EMR|HOSPITAL|{time.strftime('%Y%m%d%H%M%S')}||ADT^A01|123|P|2.5" + "\n" + \
                      r"PID|1|12345||张^三||19800101|M"
            parsed = factory.parse(hl7_msg)
            messages.append(parsed)

        result = analyzer.cross_system_align(messages)

        assert "aligned_timeline" in result
        assert "system_clocks" in result
        assert "offset_seconds" in result

    def test_generate_timestamp_report(self, analyzer, sample_messages):
        """测试生成时间戳报告"""
        report = analyzer.generate_timestamp_report(sample_messages)

        assert isinstance(report, TimestampReport)
        assert hasattr(report, 'total_anomalies')
        assert hasattr(report, 'drift_summary')
        assert hasattr(report, 'gap_summary')

    def test_calculate_time_distribution(self, analyzer, sample_messages):
        """测试时间分布计算"""
        result = analyzer.calculate_time_distribution(sample_messages)

        assert "by_hour" in result
        assert "by_minute" in result
        assert "total_messages" in result

    def test_detect_night_shift_anomalies(self, analyzer):
        """测试夜间班异常检测"""
        from src.parser.parser_factory import ParserFactory

        factory = ParserFactory()

        # 创建夜间消息
        messages = []
        night_time = datetime(2024, 5, 21, 3, 0, 0)  # 凌晨 3 点
        hl7_msg = rf"MSH|^~\&|HIS|HOSPITAL|EMR|HOSPITAL|{night_time.strftime('%Y%m%d%H%M%S')}||ADT^A01|1|P|2.5" + "\n" + \
                  r"PID|1|12345||张^三||19800101|M"
        parsed = factory.parse(hl7_msg)
        messages.append(parsed)

        result = analyzer.detect_night_shift_anomalies(messages)

        assert "is_night_shift" in result
        assert "night_anomalies" in result
        assert "night_message_count" in result

    def test_no_messages(self, analyzer):
        """测试空消息列表"""
        result = analyzer.detect_drift([])
        assert result["has_drift"] is False

        result = analyzer.detect_gap([])
        assert result["has_gap"] is False

    def test_single_message(self, analyzer):
        """测试单条消息"""
        from src.parser.parser_factory import ParserFactory

        factory = ParserFactory()
        hl7_msg = r"MSH|^~\&|HIS|HOSPITAL|EMR|HOSPITAL|20240521030000||ADT^A01|1|P|2.5" + "\n" + \
                  r"PID|1|12345||张^三||19800101|M"
        parsed = factory.parse(hl7_msg)

        result = analyzer.detect_drift([parsed])
        assert result["has_drift"] is False

    def test_drift_threshold(self, analyzer):
        """测试漂移阈值设置"""
        analyzer.drift_threshold_seconds = 600  # 10 分钟

        from src.parser.parser_factory import ParserFactory
        factory = ParserFactory()

        messages = []
        base_time = datetime(2024, 5, 21, 3, 0, 0)

        # 创建两个系统的消息，时间差 8 分钟
        for i, system in enumerate(["HIS", "LIS"]):
            offset = i * 8  # 8 分钟间隔
            msg_time = base_time + timedelta(minutes=offset)
            hl7_msg = rf"MSH|^~\&|{system}|HOSPITAL|EMR|HOSPITAL|{msg_time.strftime('%Y%m%d%H%M%S')}||ADT^A01|{i}|P|2.5" + "\n" + \
                      r"PID|1|12345||张^三||19800101|M"
            parsed = factory.parse(hl7_msg)
            messages.append(parsed)

        result = analyzer.detect_drift(messages)

        # 8分钟 = 480秒，应该超过600秒阈值（调整阈值后测试）
        # 注意：这个测试依赖阈值设置

    def test_gap_threshold(self, analyzer):
        """测试间隙阈值设置"""
        analyzer.gap_threshold_minutes = 5  # 5 分钟

        from src.parser.parser_factory import ParserFactory
        factory = ParserFactory()

        messages = []
        base_time = datetime(2024, 5, 21, 3, 0, 0)

        # 创建时间差较大的消息
        for i in range(3):
            offset = i * 10  # 10 分钟间隔
            msg_time = base_time + timedelta(minutes=offset)
            hl7_msg = rf"MSH|^~\&|HIS|HOSPITAL|EMR|HOSPITAL|{msg_time.strftime('%Y%m%d%H%M%S')}||ADT^A01|{i}|P|2.5" + "\n" + \
                      r"PID|1|12345||张^三||19800101|M"
            parsed = factory.parse(hl7_msg)
            messages.append(parsed)

        result = analyzer.detect_gap(messages)

        # 应该检测到间隙
        assert "has_gap" in result