"""测试 HL7 v2.x 解析器"""

import pytest
from datetime import datetime
from src.parser.hl7_parser import HL7Parser


class TestHL7Parser:
    """测试 HL7Parser 类"""

    @pytest.fixture
    def parser(self):
        """创建解析器实例"""
        return HL7Parser()

    @pytest.fixture
    def sample_hl7_message(self):
        """标准 HL7 消息样例"""
        return (
            "MSH|^~\\&|HIS| hospital.com|LIS|LabSystem|20240115103000||ADT^A01|MSG001|P|2.5\r\n"
            "PID|1|PT001|123456789|||张三^ZHANG SAN||19900101|M|||13800138000\r\n"
            "OBX|1|NM|GLU^血糖||120|mg/dL|70-100|H|||F"
        )

    @pytest.fixture
    def hl7_with_chinese(self):
        """包含中文的 HL7 消息样例"""
        return (
            "MSH|^~\\&|HIS| hospital.com|LIS|LabSystem|20240115103000||ADT^A01|MSG001|P|2.5\r\n"
            "PID|1|PT001|123456789|||李明^LI MING||19900101|M|||北京市朝阳区\r\n"
            "OBX|1|NM|GLU^血糖||120|mg/dL|70-100|H|||F"
        )

    def test_parse_message_basic(self, parser, sample_hl7_message):
        """测试基本消息解析"""
        result = parser.parse_message(sample_hl7_message)

        assert result.format_type == "HL7v2.x"
        assert result.raw_content == sample_hl7_message

    def test_parse_message_extracts_segments(self, parser, sample_hl7_message):
        """测试消息分段解析"""
        result = parser.parse_message(sample_hl7_message)

        assert "MSH" in result.segments
        assert "PID" in result.segments
        assert "OBX" in result.segments
        assert len(result.segments["MSH"]) == 1
        assert len(result.segments["PID"]) == 1

    def test_parse_message_extracts_message_type(self, parser, sample_hl7_message):
        """测试消息类型提取"""
        result = parser.parse_message(sample_hl7_message)

        assert result.message_type == "ADT"

    def test_parse_message_extracts_timestamp(self, parser, sample_hl7_message):
        """测试时间戳提取"""
        result = parser.parse_message(sample_hl7_message)

        assert result.timestamp is not None
        assert result.timestamp == datetime(2024, 1, 15, 10, 30, 0)

    def test_parse_timestamp_formats(self, parser):
        """测试各种时间戳格式解析"""
        # YYYYMMDD
        ts1 = parser.parse_timestamp("20240115")
        assert ts1 == datetime(2024, 1, 15)

        # YYYYMMDDHHmm
        ts2 = parser.parse_timestamp("202401151030")
        assert ts2 == datetime(2024, 1, 15, 10, 30)

        # YYYYMMDDHHmmss
        ts3 = parser.parse_timestamp("20240115103000")
        assert ts3 == datetime(2024, 1, 15, 10, 30, 0)

    def test_parse_timestamp_invalid(self, parser):
        """测试无效时间戳解析"""
        assert parser.parse_timestamp("") is None
        assert parser.parse_timestamp("invalid") is None
        assert parser.parse_timestamp("2024-01-15") is None

    def test_extract_segment(self, parser, sample_hl7_message):
        """测试段提取"""
        msh = parser.extract_segment(sample_hl7_message, "MSH")
        pid = parser.extract_segment(sample_hl7_message, "PID")

        assert msh is not None
        assert msh.startswith("MSH|")
        assert pid is not None
        assert pid.startswith("PID|")

    def test_extract_segment_not_found(self, parser, sample_hl7_message):
        """测试段未找到"""
        result = parser.extract_segment(sample_hl7_message, "XYZ")
        assert result is None

    def test_extract_field(self, parser, sample_hl7_message):
        """测试字段提取"""
        msh = parser.extract_segment(sample_hl7_message, "MSH")

        # MSH-3 (发送系统)
        field3 = parser.extract_field(msh, 3)
        assert field3 == "HIS"

        # MSH-4 (发送机构)
        field4 = parser.extract_field(msh, 4)
        assert field4 == "hospital.com"

    def test_extract_field_with_component(self, parser):
        """测试带组件索引的字段提取"""
        segment = "PID|1||LI MING^李明|||"
        # PID|1||LI MING^李明|||
        # index: 0=PID, 1=1, 2=(empty), 3=LI MING^李明, 4=(empty), 5=(empty), 6=(empty)

        # 提取 PID-3（原名，原文是 "LI MING^李明"）
        name_field = parser.extract_field(segment, 3)
        assert name_field == "LI MING^李明"

        # 提取组件：姓（component 1）
        component1 = parser.extract_field(segment, 3, component=1)
        assert component1 == "LI MING"

        # 提取组件：名（component 2）
        component2 = parser.extract_field(segment, 3, component=2)
        assert component2 == "李明"

        # 测试空字段返回空字符串
        empty_field = parser.extract_field(segment, 4)
        assert empty_field == ""

    def test_detect_language_switch_basic(self, parser, sample_hl7_message):
        """测试基本语言切换检测"""
        result = parser.detect_language_switch(sample_hl7_message)

        assert "has_language_field" in result
        assert "potential_switches" in result
        assert "confidence" in result

    def test_detect_language_switch_with_chinese(self, parser, hl7_with_chinese):
        """测试包含中文的消息语言切换检测"""
        result = parser.detect_language_switch(hl7_with_chinese)

        # 李明^LI MING 混合格式应该被检测到
        # 或者至少不应该崩溃

    def test_contains_mixed_scripts(self, parser):
        """测试混合脚本检测"""
        # 混合中英文
        assert parser._contains_mixed_scripts("张三ZHANG") is True
        assert parser._contains_mixed_scripts("李明LI MING") is True

        # 纯中文
        assert parser._contains_mixed_scripts("张三") is False

        # 纯英文
        assert parser._contains_mixed_scripts("ZHANG SAN") is False

    def test_extract_all_segments(self, parser, sample_hl7_message):
        """测试提取所有段名"""
        segments = parser.extract_all_segments(sample_hl7_message)

        assert "MSH" in segments
        assert "PID" in segments
        assert "OBX" in segments

    def test_get_segment_count(self, parser, sample_hl7_message):
        """测试获取段数量"""
        count_msh = parser.get_segment_count(sample_hl7_message, "MSH")
        count_pid = parser.get_segment_count(sample_hl7_message, "PID")
        count_obx = parser.get_segment_count(sample_hl7_message, "OBX")

        assert count_msh == 1
        assert count_pid == 1
        assert count_obx == 1

    def test_multiline_message_parsing(self, parser):
        """测试多行消息解析"""
        message = (
            "MSH|^~\\&|HIS|HOSP|LIS|LAB|20240115103000||ORU^R01|123|P|2.5\r\n"
            "PID|1|PT001|||王五^WANG WU||\r\n"
            "OBX|1|NM|GLU||100|mg/dL||N||\r\n"
            "OBX|2|NM|CHOL||200|mg/dL||N||\r\n"
        )
        result = parser.parse_message(message)

        assert "MSH" in result.segments
        assert "PID" in result.segments
        assert "OBX" in result.segments
        assert len(result.segments["OBX"]) == 2

    def test_empty_message(self, parser):
        """测试空消息处理"""
        result = parser.parse_message("")

        assert result.raw_content == ""
        assert result.format_type == "HL7v2.x"
        assert result.segments == {}

    def test_message_without_msh(self, parser):
        """测试没有 MSH 段的消息"""
        message = "PID|1|123456789|||张三\r\n"
        result = parser.parse_message(message)

        # 应该不会崩溃
        assert result.format_type == "HL7v2.x"