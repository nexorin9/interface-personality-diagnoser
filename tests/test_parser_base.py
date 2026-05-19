"""测试基础消息解析器"""

import pytest
from datetime import datetime
from src.parser.base import MessageParser, ParsedMessage


class ConcreteParser(MessageParser):
    """具体解析器实现，用于测试基类功能"""

    def __init__(self):
        super().__init__()
        self.supported_formats = ["test"]

    def parse_message(self, raw_message: str) -> ParsedMessage:
        """测试用解析实现"""
        return ParsedMessage(
            raw_content=raw_message,
            format_type="test",
            message_type="TEST",
            timestamp=datetime.now(),
            language="zh-CN",
            headers={"test": "value"},
            segments={},
            fields={},
            metadata={}
        )


class TestParsedMessage:
    """测试ParsedMessage数据结构"""

    def test_to_dict(self):
        """测试转换为字典"""
        msg = ParsedMessage(
            raw_content="test content",
            format_type="HL7",
            message_type="ADT^A01",
            timestamp=datetime(2024, 1, 15, 10, 30, 0),
            language="zh-CN",
            headers={"MSH": "value"},
            segments={"MSH": ["MSH|..."]},
            fields={"field1": "value1"},
            metadata={"source": "test"}
        )

        result = msg.to_dict()

        assert result["raw_content"] == "test content"
        assert result["format_type"] == "HL7"
        assert result["message_type"] == "ADT^A01"
        assert result["timestamp"] == "2024-01-15T10:30:00"
        assert result["language"] == "zh-CN"
        assert result["headers"]["MSH"] == "value"
        assert result["segments"]["MSH"] == ["MSH|..."]
        assert result["fields"]["field1"] == "value1"
        assert result["metadata"]["source"] == "test"

    def test_to_dict_without_timestamp(self):
        """测试timestamp为None时to_dict不报错"""
        msg = ParsedMessage(
            raw_content="test",
            format_type="test"
        )
        result = msg.to_dict()
        assert result["timestamp"] is None


class TestMessageParser:
    """测试MessageParser基类"""

    def test_concrete_parser_instantiation(self):
        """测试具体解析器可以实例化"""
        parser = ConcreteParser()
        assert parser is not None
        assert "test" in parser.get_supported_formats()

    def test_parse_message_returns_parsed_message(self):
        """测试parse_message返回ParsedMessage对象"""
        parser = ConcreteParser()
        result = parser.parse_message("test raw message")

        assert isinstance(result, ParsedMessage)
        assert result.raw_content == "test raw message"
        assert result.format_type == "test"

    def test_extract_header(self):
        """测试extract_header方法"""
        parser = ConcreteParser()
        result = parser.extract_header("test message")

        assert result == {"test": "value"}

    def test_extract_timestamp(self):
        """测试extract_timestamp方法"""
        parser = ConcreteParser()
        result = parser.extract_timestamp("test message")

        assert isinstance(result, datetime)

    def test_extract_language(self):
        """测试extract_language方法"""
        parser = ConcreteParser()
        result = parser.extract_language("test message")

        assert result == "zh-CN"

    def test_validate_message_valid(self):
        """测试validate_message对有效消息返回True"""
        parser = ConcreteParser()
        assert parser.validate_message("any message") is True

    def test_validate_message_invalid(self):
        """测试validate_message对无效消息返回False"""
        parser = ConcreteParser()

        class FailingParser(ConcreteParser):
            def parse_message(self, raw_message: str) -> ParsedMessage:
                raise ValueError("Parse error")

        failing_parser = FailingParser()
        assert failing_parser.validate_message("bad message") is False

    def test_extract_raw_segment(self):
        """测试_extract_raw_segment方法"""
        parser = ConcreteParser()
        raw = "MSH|...^~\\&\nPID|1|2|3\nOBX|..."

        result = parser._extract_raw_segment(raw, "PID")
        assert result == "PID|1|2|3"

    def test_extract_raw_segment_not_found(self):
        """测试_extract_raw_segment未找到时返回None"""
        parser = ConcreteParser()
        raw = "MSH|..."

        result = parser._extract_raw_segment(raw, "PID")
        assert result is None

    def test_extract_field_value(self):
        """测试_extract_field_value方法"""
        parser = ConcreteParser()
        segment = "PID|1|2|3|4|5"

        assert parser._extract_field_value(segment, 0) == "PID"
        assert parser._extract_field_value(segment, 1) == "1"
        assert parser._extract_field_value(segment, 5) == "5"

    def test_extract_field_value_out_of_range(self):
        """测试_extract_field_value索引越界返回None"""
        parser = ConcreteParser()
        segment = "PID|1|2"

        assert parser._extract_field_value(segment, 10) is None
        assert parser._extract_field_value(segment, -1) is None

    def test_get_supported_formats(self):
        """测试get_supported_formats方法"""
        parser = ConcreteParser()
        formats = parser.get_supported_formats()

        assert isinstance(formats, list)
        assert "test" in formats