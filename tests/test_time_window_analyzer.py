"""时段分析器测试"""

import pytest
from datetime import datetime

from src.diagnostics.time_window_analyzer import (
    TimeWindowAnalyzer,
    TimeWindow,
    WindowPersonality,
    TimeWindowReport
)


class TestTimeWindowAnalyzer:
    """测试时段分析器"""

    @pytest.fixture
    def analyzer(self):
        """创建分析器实例"""
        return TimeWindowAnalyzer()

    @pytest.fixture
    def sample_messages(self):
        """示例消息列表"""
        from src.parser.parser_factory import ParserFactory

        factory = ParserFactory()
        messages = []

        # 创建不同时段的消息
        times = [
            datetime(2024, 5, 21, 3, 0, 0),   # 凌晨 - night
            datetime(2024, 5, 21, 8, 0, 0),   # 上午 - morning
            datetime(2024, 5, 21, 14, 0, 0),  # 下午 - afternoon
            datetime(2024, 5, 21, 20, 0, 0),  # 晚间 - evening
        ]

        systems = ["HIS", "LIS", "RIS", "PACS"]

        for i, t in enumerate(times):
            system = systems[i % len(systems)]
            hl7_msg = rf"MSH|^~\&|{system}|HOSPITAL|EMR|HOSPITAL|{t.strftime('%Y%m%d%H%M%S')}||ADT^A01|{i}|P|2.5" + "\n" + \
                      r"PID|1|12345||张^三||19800101|M"
            parsed = factory.parse(hl7_msg)
            messages.append(parsed)

        return messages

    def test_define_windows(self, analyzer):
        """测试时间窗口定义"""
        windows = analyzer.define_windows()

        assert len(windows) == 4
        assert any(w["name"] == "morning" for w in windows)
        assert any(w["name"] == "afternoon" for w in windows)
        assert any(w["name"] == "evening" for w in windows)
        assert any(w["name"] == "night" for w in windows)

    def test_get_window_for_hour(self, analyzer):
        """测试根据小时获取时间窗口"""
        assert analyzer._get_window_for_hour(3) == "night"
        assert analyzer._get_window_for_hour(8) == "morning"
        assert analyzer._get_window_for_hour(14) == "afternoon"
        assert analyzer._get_window_for_hour(20) == "evening"
        assert analyzer._get_window_for_hour(23) == "night"
        assert analyzer._get_window_for_hour(0) == "night"

    def test_analyze_window_personality(self, analyzer, sample_messages):
        """测试分析窗口内人格特征"""
        personalities = analyzer.analyze_window_personality(sample_messages)

        assert len(personalities) > 0
        for window_name, personality in personalities.items():
            assert hasattr(personality, 'window_name')
            assert hasattr(personality, 'message_count')
            assert hasattr(personality, 'anomaly_rate')
            assert hasattr(personality, 'traits')

    def test_detect_window_pattern(self, analyzer, sample_messages):
        """测试检测时间窗口切换模式"""
        result = analyzer.detect_window_pattern(sample_messages)

        assert "has_pattern" in result
        assert "pattern_type" in result
        assert "window_sequence" in result
        assert "shift_points" in result

    def test_generate_window_report(self, analyzer, sample_messages):
        """测试生成时段报告"""
        report = analyzer.generate_window_report(sample_messages)

        assert isinstance(report, TimeWindowReport)
        assert hasattr(report, 'windows')
        assert hasattr(report, 'most_anomalous_window')
        assert hasattr(report, 'personality_shifts')
        assert hasattr(report, 'suspected_culprits')

    def test_get_night_shift_statistics(self, analyzer, sample_messages):
        """测试获取夜间班统计"""
        result = analyzer.get_night_shift_statistics(sample_messages)

        assert "night_message_count" in result
        assert "total_message_count" in result
        assert "night_ratio" in result
        assert "night_systems" in result

    def test_compare_windows(self, analyzer, sample_messages):
        """测试比较不同时间窗口"""
        result = analyzer.compare_windows(sample_messages)

        assert "windows" in result
        assert "most_active" in result
        assert "most_anomalous" in result
        assert "comparison" in result

    def test_empty_messages(self, analyzer):
        """测试空消息列表"""
        personalities = analyzer.analyze_window_personality([])
        assert len(personalities) == 0

        result = analyzer.detect_window_pattern([])
        assert result["has_pattern"] is False

    def test_single_window_messages(self, analyzer):
        """测试单窗口消息"""
        from src.parser.parser_factory import ParserFactory

        factory = ParserFactory()

        messages = []
        for i in range(5):
            t = datetime(2024, 5, 21, 8, i, 0)  # 全部在上午
            hl7_msg = rf"MSH|^~\&|HIS|HOSPITAL|EMR|HOSPITAL|{t.strftime('%Y%m%d%H%M%S')}||ADT^A01|{i}|P|2.5" + "\n" + \
                      r"PID|1|12345||张^三||19800101|M"
            parsed = factory.parse(hl7_msg)
            messages.append(parsed)

        result = analyzer.detect_window_pattern(messages)

        # 单窗口应该没有切换点
        assert len(result["shift_points"]) == 0

    def test_mixed_window_messages(self, analyzer):
        """测试多窗口消息"""
        from src.parser.parser_factory import ParserFactory

        factory = ParserFactory()

        messages = []
        # 跨越多个时间窗口
        times = [
            datetime(2024, 5, 21, 7, 0, 0),   # morning
            datetime(2024, 5, 21, 12, 0, 0),  # afternoon
            datetime(2024, 5, 21, 18, 0, 0),  # evening
            datetime(2024, 5, 21, 23, 0, 0),  # night
        ]

        for i, t in enumerate(times):
            hl7_msg = rf"MSH|^~\&|HIS|HOSPITAL|EMR|HOSPITAL|{t.strftime('%Y%m%d%H%M%S')}||ADT^A01|{i}|P|2.5" + "\n" + \
                      r"PID|1|12345||张^三||19800101|M"
            parsed = factory.parse(hl7_msg)
            messages.append(parsed)

        result = analyzer.detect_window_pattern(messages)

        # 应该有切换点
        assert result["has_pattern"] is True
        assert len(result["shift_points"]) > 0

    def test_night_window_special_case(self, analyzer):
        """测试夜间窗口特殊处理"""
        # 测试夜间边界
        assert analyzer._get_window_for_hour(22) == "night"
        assert analyzer._get_window_for_hour(23) == "night"
        assert analyzer._get_window_for_hour(0) == "night"
        assert analyzer._get_window_for_hour(5) == "night"
        assert analyzer._get_window_for_hour(6) == "morning"

    def test_infer_traits(self, analyzer):
        """测试推断人格特征"""
        stats = {
            "message_count": 10,
            "anomaly_count": 2,
            "systems": {"HIS": 5, "LIS": 3, "RIS": 2}
        }

        traits = analyzer._infer_traits("night", stats)

        assert "character" in traits
        assert "description" in traits
        assert "system_diversity" in traits
        assert "message_density" in traits

        # 夜间应该有"孤僻型"特征
        assert traits["character"] == "孤僻型"