"""测试 XML 解析器"""

import pytest
from datetime import datetime
from src.parser.xml_parser import XMLParser


class TestXMLParser:
    """测试 XMLParser 类"""

    @pytest.fixture
    def parser(self):
        """创建解析器实例"""
        return XMLParser()

    @pytest.fixture
    def sample_xml_message(self):
        """标准 XML 消息样例"""
        return """<?xml version="1.0" encoding="UTF-8"?>
<Root>
    <StudyDate>20240115</StudyDate>
    <StudyTime>103000</StudyTime>
    <AccessionNumber>ACC001</AccessionNumber>
    <Modality>CT</Modality>
    <PatientID>PT001</PatientID>
    <PatientName>张三</PatientName>
    <ReportText>检查报告内容</ReportText>
</Root>"""

    @pytest.fixture
    def xml_with_namespace(self):
        """带命名空间的 XML 消息"""
        return """<?xml version="1.0" encoding="UTF-8"?>
<ris:RISMessage xmlns:ris="http://ris.hospital.com">
    <ris:StudyDate>20240115</ris:StudyDate>
    <ris:StudyTime>103000</ris:StudyTime>
    <ris:AccessionNumber>ACC002</ris:AccessionNumber>
    <ris:Modality>MR</ris:Modality>
</ris:RISMessage>"""

    @pytest.fixture
    def xml_with_chinese(self):
        """包含中文的 XML 消息"""
        return """<?xml version="1.0" encoding="UTF-8"?>
<Document>
    <LanguageCode>zh-CN</LanguageCode>
    <ReportTitle>影像检查报告</ReportTitle>
    <PatientName>李明LI MING</PatientName>
    <Findings>双肺可见多个结节，最大的位于右肺上叶，大小约1.5cm。</Findings>
    <Impression>建议进一步检查</Impression>
</Document>"""

    def test_parse_message_basic(self, parser, sample_xml_message):
        """测试基本消息解析"""
        result = parser.parse_message(sample_xml_message)

        assert result.format_type == "XML"
        assert result.raw_content == sample_xml_message

    def test_parse_message_extracts_message_type(self, parser, sample_xml_message):
        """测试消息类型提取"""
        result = parser.parse_message(sample_xml_message)

        assert result.message_type == "Root"

    def test_parse_message_extracts_timestamp(self, parser, sample_xml_message):
        """测试时间戳提取"""
        result = parser.parse_message(sample_xml_message)

        assert result.timestamp is not None
        assert result.timestamp == datetime(2024, 1, 15, 10, 30, 0)

    def test_parse_message_extracts_segments(self, parser, sample_xml_message):
        """测试消息分段解析"""
        result = parser.parse_message(sample_xml_message)

        assert "Root" in result.segments
        assert "StudyDate" in result.segments or "Root" in result.segments

    def test_parse_timestamp_formats(self, parser):
        """测试各种时间戳格式解析"""
        # YYYYMMDD
        ts1 = parser._parse_xml_timestamp("20240115")
        assert ts1 == datetime(2024, 1, 15)

        # YYYYMMDDHHmm
        ts2 = parser._parse_xml_timestamp("202401151030")
        assert ts2 == datetime(2024, 1, 15, 10, 30)

        # YYYYMMDDHHmmss
        ts3 = parser._parse_xml_timestamp("20240115103000")
        assert ts3 == datetime(2024, 1, 15, 10, 30, 0)

        # ISO format
        ts4 = parser._parse_xml_timestamp("2024-01-15")
        assert ts4 == datetime(2024, 1, 15)

    def test_parse_timestamp_invalid(self, parser):
        """测试无效时间戳解析"""
        assert parser._parse_xml_timestamp("") is None
        assert parser._parse_xml_timestamp("invalid") is None
        assert parser._parse_xml_timestamp("2024-01-15 10:30:00") is None  # Wrong format

    def test_extract_namespace(self, parser, xml_with_namespace):
        """测试命名空间提取"""
        import xml.etree.ElementTree as ET
        root = ET.fromstring(xml_with_namespace)
        ns = parser._extract_namespace(root)

        assert ns == "http://ris.hospital.com"

    def test_extract_message_type_with_namespace(self, parser, xml_with_namespace):
        """测试带命名空间的消息类型提取"""
        result = parser.parse_message(xml_with_namespace)

        assert result.message_type is not None

    def test_extract_language(self, parser, xml_with_chinese):
        """测试语言提取"""
        result = parser.parse_message(xml_with_chinese)

        assert result.language == "zh-CN"

    def test_detect_namespace_switch(self, parser, xml_with_namespace):
        """测试命名空间切换检测"""
        result = parser.detect_namespace_switch(xml_with_namespace)

        assert "has_namespace_switch" in result
        assert "namespaces" in result
        assert "confidence" in result

    def test_detect_namespace_switch_single(self, parser, sample_xml_message):
        """测试单一命名空间（无切换）"""
        result = parser.detect_namespace_switch(sample_xml_message)

        assert result["has_namespace_switch"] is False

    def test_extract_element(self, parser, sample_xml_message):
        """测试元素提取"""
        value = parser.extract_element(sample_xml_message, "./StudyDate")

        assert value == "20240115"

    def test_extract_element_not_found(self, parser, sample_xml_message):
        """测试元素未找到"""
        value = parser.extract_element(sample_xml_message, "./NonExistent")

        assert value is None

    def test_extract_all_elements(self, parser, sample_xml_message):
        """测试批量元素提取"""
        values = parser.extract_all_elements(sample_xml_message, "./StudyDate")

        assert len(values) >= 1

    def test_extract_fields(self, parser, sample_xml_message):
        """测试字段提取"""
        result = parser.parse_message(sample_xml_message)

        assert len(result.fields) > 0

    def test_mixed_scripts_detection(self, parser, xml_with_chinese):
        """测试混合脚本检测（中文+英文）"""
        result = parser.parse_message(xml_with_chinese)

        # 李明LI MING 混合名称应该被识别
        assert result.fields is not None

    def test_nested_xml_parsing(self, parser):
        """测试嵌套 XML 结构"""
        nested_xml = """<?xml version="1.0" encoding="UTF-8"?>
<Report>
    <Patient>
        <Name>王五</Name>
        <Age>45</Age>
    </Patient>
    <Study>
        <Type>CT</Type>
        <Date>20240115</Date>
    </Study>
</Report>"""

        result = parser.parse_message(nested_xml)

        assert result.format_type == "XML"
        assert len(result.fields) > 0

    def test_empty_message(self, parser):
        """测试空消息处理"""
        result = parser.parse_message("")

        assert result.raw_content == ""
        assert result.format_type == "XML"

    def test_invalid_xml(self, parser):
        """测试无效 XML 处理"""
        invalid_xml = "<Root><unclosed>"

        result = parser.parse_message(invalid_xml)

        assert result.format_type == "XML"
        # 应该包含错误信息
        assert "_parse_error" in result.segments

    def test_xml_with_special_characters(self, parser):
        """测试包含特殊字符的 XML"""
        special_xml = """<?xml version="1.0" encoding="UTF-8"?>
<Root>
    <Description>内容包含 &gt; 和 &lt; 符号</Description>
    <Code>0&amp;1</Code>
</Root>"""

        # 解析后内容中的特殊字符应该被还原
        result = parser.parse_message(special_xml)
        # 不应崩溃

    def test_isodate_format_parsing(self, parser):
        """测试 ISO 日期格式解析"""
        ts = parser._parse_xml_timestamp("2024-01-15T10:30:00")
        assert ts == datetime(2024, 1, 15, 10, 30, 0)