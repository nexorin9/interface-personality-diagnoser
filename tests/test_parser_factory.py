"""解析器工厂测试"""

import pytest

from src.parser.parser_factory import ParserFactory
from src.parser.base import ParsedMessage


class TestParserFactory:
    """测试解析器工厂"""

    @pytest.fixture
    def factory(self):
        """创建解析器工厂实例"""
        return ParserFactory()

    def test_hl7_detection(self, factory):
        """测试 HL7 格式检测"""
        hl7_message = "MSH|^~\\&|HIS|HOSPITAL|EMR|HOSPITAL|20240521103000||ADT^A01|123456|P|2.5\r\nPID|1|12345||张^三||19800101|M"
        assert factory.detect_format(hl7_message) == "HL7v2.x"

    def test_json_detection(self, factory):
        """测试 JSON 格式检测"""
        json_message = '{"messageType": "lab_result", "timestamp": "20240521103000", "data": {"patientId": "12345"}}'
        assert factory.detect_format(json_message) == "JSON"

    def test_xml_detection(self, factory):
        """测试 XML 格式检测"""
        xml_message = '<?xml version="1.0"?><Root><MessageType>imaging_report</MessageType></Root>'
        assert factory.detect_format(xml_message) == "XML"

    def test_unknown_format(self, factory):
        """测试未知格式"""
        unknown_message = "This is not a recognized format"
        assert factory.detect_format(unknown_message) == "UNKNOWN"

    def test_empty_message(self, factory):
        """测试空消息"""
        assert factory.detect_format("") == "UNKNOWN"
        assert factory.detect_format("   ") == "UNKNOWN"

    def test_get_parser_hl7(self, factory):
        """测试获取 HL7 解析器"""
        parser = factory.get_parser("HL7v2.x")
        assert parser is not None
        assert "HL7" in parser.supported_formats

    def test_get_parser_json(self, factory):
        """测试获取 JSON 解析器"""
        parser = factory.get_parser("JSON")
        assert parser is not None
        assert "JSON" in parser.supported_formats

    def test_get_parser_xml(self, factory):
        """测试获取 XML 解析器"""
        parser = factory.get_parser("XML")
        assert parser is not None
        assert "XML" in parser.supported_formats

    def test_get_parser_invalid(self, factory):
        """测试获取无效解析器"""
        with pytest.raises(ValueError):
            factory.get_parser("INVALID_FORMAT")

    def test_parse_hl7(self, factory):
        """测试解析 HL7 消息"""
        hl7_message = "MSH|^~\\&|HIS|HOSPITAL|EMR|HOSPITAL|20240521103000||ADT^A01|123456|P|2.5\r\nPID|1|12345"
        parsed = factory.parse(hl7_message)
        assert isinstance(parsed, ParsedMessage)
        assert parsed.format_type == "HL7v2.x"
        assert parsed.message_type == "ADT"

    def test_parse_json(self, factory):
        """测试解析 JSON 消息"""
        json_message = '{"messageType": "lab_result", "timestamp": "20240521", "patient": {"id": "12345"}}'
        parsed = factory.parse(json_message)
        assert isinstance(parsed, ParsedMessage)
        assert parsed.format_type == "JSON"
        assert parsed.message_type == "lab_result"

    def test_parse_xml(self, factory):
        """测试解析 XML 消息"""
        xml_message = '<?xml version="1.0"?><Message><MessageType>imaging_report</MessageType><StudyDate>20240521</StudyDate></Message>'
        parsed = factory.parse(xml_message)
        assert isinstance(parsed, ParsedMessage)
        assert parsed.format_type == "XML"

    def test_parse_with_format_hint(self, factory):
        """测试指定格式解析"""
        json_message = '{"messageType": "test"}'
        parsed = factory.parse(json_message, format_type="JSON")
        assert isinstance(parsed, ParsedMessage)
        assert parsed.format_type == "JSON"

    def test_parse_unknown_auto_detection(self, factory):
        """测试无法自动识别时的错误处理"""
        unknown_message = "This is not recognizable"
        with pytest.raises(ValueError):
            factory.parse(unknown_message)

    def test_get_supported_formats(self, factory):
        """测试获取支持的格式列表"""
        formats = factory.get_supported_formats()
        assert "HL7v2.x" in formats
        assert "JSON" in formats
        assert "XML" in formats
        assert len(formats) >= 3

    def test_register_parser(self, factory):
        """测试注册自定义解析器"""
        from src.parser.base import MessageParser

        class CustomParser(MessageParser):
            def __init__(self):
                super().__init__()
                self.supported_formats = ["CUSTOM"]

            def parse_message(self, raw_message):
                return ParsedMessage(raw_content=raw_message, format_type="CUSTOM")

        custom_parser = CustomParser()
        factory.register_parser("CUSTOM", custom_parser)

        parser = factory.get_parser("CUSTOM")
        assert parser is not None
        assert "CUSTOM" in parser.supported_formats

    def test_auto_detect_and_parse(self, factory):
        """测试自动检测并解析"""
        # HL7
        hl7_msg = "MSH|^~\\&|HIS|HOSP|20240521103000||ORU^R01|1|P|2.5"
        parsed = factory.parse(hl7_msg)
        assert parsed.format_type == "HL7v2.x"

        # JSON
        json_msg = '{"msgType": "lab", "time": "20240521"}'
        parsed = factory.parse(json_msg)
        assert parsed.format_type == "JSON"

        # XML
        xml_msg = "<Report><Type>影像</Type><Date>20240521</Date></Report>"
        parsed = factory.parse(xml_msg)
        assert parsed.format_type == "XML"

    def test_whitespace_handling(self, factory):
        """测试空白字符处理"""
        json_msg = '  \n  {"messageType": "test"}\n  '
        assert factory.detect_format(json_msg) == "JSON"

        xml_msg = '  \n  <Message></Message>\n  '
        assert factory.detect_format(xml_msg) == "XML"

    def test_malformed_json(self, factory):
        """测试格式错误的 JSON（以 { 开头但不是有效 JSON）"""
        # 这种应该被识别为 UNKNOWN 或尝试解析失败
        # detect_format 只检查首尾字符，不验证 JSON 有效性
        invalid_json = "{ this is not valid json }"
        # detect_format 会返回 JSON 但 parse 会失败
        assert factory.detect_format(invalid_json) == "JSON"

    def test_malformed_xml(self, factory):
        """测试格式错误的 XML"""
        invalid_xml = "<Message><unclosed>"
        assert factory.detect_format(invalid_xml) == "XML"

    def test_ris_format_detection(self, factory):
        """测试 RIS 格式检测（XML 变体）"""
        ris_message = '<?xml version="1.0"?><RIS><AccessionNumber>12345</AccessionNumber><StudyType>CT</StudyType></RIS>'
        detected = factory.detect_format(ris_message)
        assert detected == "XML"

        # 获取 RIS 专用解析器
        parser = factory.get_parser("RIS")
        assert parser is not None