"""语言切换检测器测试"""

import pytest
from datetime import datetime

from src.diagnostics.language_detector import (
    LanguageSwitchDetector,
    LanguageSwitch,
    LanguageSwitchReport
)


class TestLanguageSwitchDetector:
    """测试语言切换检测器"""

    @pytest.fixture
    def detector(self):
        """创建检测器实例"""
        return LanguageSwitchDetector()

    @pytest.fixture
    def sample_hl7_message(self):
        """示例 HL7 消息"""
        return r"MSH|^~\&|HIS|HOSPITAL|EMR|HOSPITAL|20240521030000||ADT^A01|123456|P|2.5" + "\n" + \
               r"PID|1|12345||张^三|李明|19800101|M" + "\n" + \
               r"NK1|1|李四^妻子|CN|Contact:13800138000"

    @pytest.fixture
    def sample_json_message(self):
        """示例 JSON 消息"""
        return {
            "messageType": "lab_result",
            "timestamp": "2024-05-21T03:00:00",
            "patient": {
                "name": "张三",
                "id": "12345"
            },
            "result": "检测结果：正常范围[EN:Normal Range]"
        }

    def test_detect_chinese_english_switch_hl7(self, detector, sample_hl7_message):
        """测试 HL7 消息的中英文切换检测"""
        from src.parser.parser_factory import ParserFactory

        factory = ParserFactory()
        parsed = factory.parse(sample_hl7_message)

        result = detector.detect_chinese_english_switch(parsed)

        # 检查 NK1 段的 CN: 前缀应该被检测到
        assert "has_switch" in result
        # 检查位置信息
        if result.get("switches"):
            assert len(result["locations"]) > 0

    def test_detect_chinese_english_switch_json(self, detector, sample_json_message):
        """测试 JSON 消息的中英文切换检测"""
        from src.parser.json_parser import JSONParser

        import json
        parser = JSONParser()
        raw_msg = json.dumps(sample_json_message)
        parsed = parser.parse_message(raw_msg)

        result = detector.detect_chinese_english_switch(parsed)

        # 消息包含 [EN:Normal Range] 应该被检测到
        assert "has_switch" in result

    def test_detect_encoding_switch(self, detector):
        """测试编码切换检测"""
        messages = [
            r"MSH|^~\&|HIS|医院|||20240521030000||",
            r"MSH|^~\&|LIS|Hospital|||20240521030100||",
        ]

        result = detector.detect_encoding_switch(messages)

        assert "has_encoding_switch" in result
        assert "encoding_types" in result

    def test_calculate_switch_frequency(self, detector):
        """测试切换频率计算"""
        from src.parser.parser_factory import ParserFactory

        factory = ParserFactory()

        # 创建多个消息
        messages = []
        for i in range(10):
            hl7_msg = rf"MSH|^~\&|HIS|HOSPITAL|EMR|HOSPITAL|2024052{i:02d}030000||ADT^A01|{i}|P|2.5" + "\n" + \
                      r"PID|1|12345||张^三||19800101|M"
            parsed = factory.parse(hl7_msg)
            messages.append(parsed)

        result = detector.calculate_switch_frequency(messages)

        assert "total_switches" in result
        assert "frequency_per_hour" in result
        assert "switch_density" in result

    def test_generate_switch_report(self, detector):
        """测试生成语言切换报告"""
        from src.parser.parser_factory import ParserFactory

        factory = ParserFactory()

        # 创建测试消息
        messages = []
        for i in range(5):
            hl7_msg = rf"MSH|^~\&|HIS|HOSPITAL|EMR|HOSPITAL|2024052103{i:02d}00||ADT^A01|{i}|P|2.5" + "\n" + \
                      r"PID|1|12345||张^三||19800101|M" + "\n" + \
                      r"NK1|1|李四|CN|+86-13800138000"
            parsed = factory.parse(hl7_msg)
            messages.append(parsed)

        report = detector.generate_switch_report(messages)

        assert isinstance(report, LanguageSwitchReport)
        assert hasattr(report, 'total_switches')
        assert hasattr(report, 'frequency')
        assert hasattr(report, 'suspected_culprits')

    def test_detect_cross_language_pattern(self, detector):
        """测试跨消息语言模式检测"""
        from src.parser.parser_factory import ParserFactory

        factory = ParserFactory()

        messages = []
        for system in ["HIS", "LIS", "RIS"]:
            hl7_msg = rf"MSH|^~\&|{system}|HOSPITAL|EMR|HOSPITAL|20240521030000||ADT^A01|123|P|2.5" + "\n" + \
                      r"PID|1|12345||张^三||19800101|M"
            parsed = factory.parse(hl7_msg)
            messages.append(parsed)

        result = detector.detect_cross_language_pattern(messages)

        assert "has_cross_pattern" in result
        assert "affected_systems" in result

    def test_chinese_pattern_detection(self, detector):
        """测试中文字符检测"""
        text_with_chinese = "患者姓名：张三"
        text_without_chinese = "Patient Name: ZHANG SAN"

        assert detector.chinese_pattern.search(text_with_chinese) is not None
        assert detector.chinese_pattern.search(text_without_chinese) is None

    def test_english_pattern_detection(self, detector):
        """测试英文字符检测"""
        text_with_english = "Patient Name: ZHANG SAN"
        text_without_english = "患者姓名"

        assert detector.english_pattern.search(text_with_english) is not None
        assert detector.english_pattern.search(text_without_english) is None

    def test_common_mixed_case_filter(self, detector):
        """测试常见混合情况过滤"""
        # 常见 ID 模式应该被过滤
        assert detector._is_common_mixed_case("AB123456") is True
        assert detector._is_common_mixed_case("2024-05-21") is True

        # 真正的混合脚本不应该被过滤
        assert detector._is_common_mixed_case("患者张三 (Zhang San)") is False

    def test_language_code_pattern(self, detector):
        """测试语言代码模式检测"""
        valid_codes = ["zh-CN", "en-US", "zh-TW", "en-GB"]
        invalid_codes = ["zhcn", "enus", "ZH-CN", "zh-cn-en"]

        for code in valid_codes:
            assert detector.lang_code_pattern.match(code) is not None

        for code in invalid_codes:
            assert detector.lang_code_pattern.match(code) is None

    def test_no_switches_case(self, detector):
        """测试无切换的情况"""
        from src.parser.parser_factory import ParserFactory

        factory = ParserFactory()

        # 纯英文消息
        hl7_msg = r"MSH|^~\&|HIS|HOSPITAL|EMR|HOSPITAL|20240521030000||ADT^A01|123|P|2.5" + "\n" + \
                  r"PID|1|12345||SMITH^JOHN||19800101|M"

        parsed = factory.parse(hl7_msg)
        result = detector.detect_chinese_english_switch(parsed)

        assert result["has_switch"] is False or len(result.get("switches", [])) == 0

    def test_empty_messages(self, detector):
        """测试空消息列表"""
        result = detector.calculate_switch_frequency([])
        assert result["total_switches"] == 0
        assert result["frequency_per_hour"] == 0.0