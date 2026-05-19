"""数据结构不一致检测器测试"""

import pytest
import json

from src.diagnostics.structure_detector import (
    StructureDetector,
    StructureInconsistency,
    StructureReport
)


class TestStructureDetector:
    """测试数据结构不一致检测器"""

    @pytest.fixture
    def detector(self):
        """创建检测器实例"""
        return StructureDetector()

    @pytest.fixture
    def sample_hl7_messages(self):
        """示例 HL7 消息列表"""
        from src.parser.parser_factory import ParserFactory

        factory = ParserFactory()
        messages = []

        # 创建多个结构略有不同的消息
        hl7_msg1 = r"MSH|^~\&|HIS|HOSPITAL|EMR|HOSPITAL|20240521030000||ADT^A01|1|P|2.5" + "\n" + \
                   r"PID|1|12345||张^三||19800101|M" + "\n" + \
                   r"OBR|1|12345|CBC"

        hl7_msg2 = r"MSH|^~\&|LIS|HOSPITAL|EMR|HOSPITAL|20240521030100||ADT^A01|2|P|2.5" + "\n" + \
                   r"PID|1|12346||李^四||19800202|M"

        hl7_msg3 = r"MSH|^~\&|RIS|HOSPITAL|EMR|HOSPITAL|20240521030200||ADT^A01|3|P|2.5" + "\n" + \
                   r"PID|1|12347||王^五||19800303|M" + "\n" + \
                   r"OBR|1|12347|CT" + "\n" + \
                   r"OBX|1|NM|CBC^血常规||10||||"

        for hl7_msg in [hl7_msg1, hl7_msg2, hl7_msg3]:
            parsed = factory.parse(hl7_msg)
            messages.append(parsed)

        return messages

    @pytest.fixture
    def sample_json_messages(self):
        """示例 JSON 消息列表"""
        from src.parser.json_parser import JSONParser

        parser = JSONParser()
        messages = []

        json_msg1 = '{"messageType": "lab", "timestamp": "20240521", "patient": {"name": "张三", "id": "12345"}, "result": {"code": "CBC"}}'
        json_msg2 = '{"messageType": "lab", "timestamp": "20240521", "name": "李四", "id": "12346"}'
        json_msg3 = '{"messageType": "lab", "time": "20240521", "patient": {"name": "王五", "id": "12347"}, "data": {"result": "CT"}}'

        for json_msg in [json_msg1, json_msg2, json_msg3]:
            parsed = parser.parse_message(json_msg)
            messages.append(parsed)

        return messages

    def test_detect_field_presence_switch(self, detector, sample_hl7_messages):
        """测试字段存在性切换检测"""
        result = detector.detect_field_presence_switch(sample_hl7_messages)

        assert "has_switch" in result
        assert "field_statistics" in result
        assert "affected_messages" in result

    def test_detect_nested_structure_switch(self, detector, sample_json_messages):
        """测试嵌套结构切换检测"""
        result = detector.detect_nested_structure_switch(sample_json_messages)

        assert "has_switch" in result
        assert "structure_depths" in result

    def test_detect_value_format_switch(self, detector, sample_hl7_messages):
        """测试值格式切换检测"""
        result = detector.detect_value_format_switch(sample_hl7_messages)

        assert "has_switch" in result
        assert "format_statistics" in result

    def test_classify_value_format(self, detector):
        """测试值格式分类"""
        assert detector._classify_value_format("12345") == "integer"
        assert detector._classify_value_format("123.45") == "decimal"
        assert detector._classify_value_format("20240521") == "date_yyyymmdd"
        assert detector._classify_value_format("张三") == "chinese_text"
        assert detector._classify_value_format("ABC") == "english_text"
        assert detector._classify_value_format("P12345") == "id_format"

    def test_generate_structure_report(self, detector, sample_hl7_messages):
        """测试生成结构报告"""
        report = detector.generate_structure_report(sample_hl7_messages)

        assert isinstance(report, StructureReport)
        assert hasattr(report, 'total_inconsistencies')
        assert hasattr(report, 'field_presence_summary')
        assert hasattr(report, 'nested_structure_summary')
        assert hasattr(report, 'value_format_summary')

    def test_compare_message_structures(self, detector, sample_hl7_messages):
        """测试比较消息结构"""
        if len(sample_hl7_messages) >= 2:
            result = detector.compare_message_structures(
                sample_hl7_messages[0],
                sample_hl7_messages[1]
            )

            assert "has_difference" in result
            assert "similarity_score" in result

    def test_detect_structure_anomalies(self, detector, sample_hl7_messages):
        """测试检测结构异常"""
        result = detector.detect_structure_anomalies(sample_hl7_messages)

        assert "total_anomalies" in result
        assert "anomaly_types" in result
        assert "severity" in result

    def test_empty_messages(self, detector):
        """测试空消息列表"""
        result = detector.detect_field_presence_switch([])
        assert result["has_switch"] is False

        result = detector.detect_nested_structure_switch([])
        assert result["has_switch"] is False

        result = detector.detect_value_format_switch([])
        assert result["has_switch"] is False

    def test_single_message(self, detector, sample_hl7_messages):
        """测试单条消息"""
        result = detector.detect_field_presence_switch([sample_hl7_messages[0]])
        assert "has_switch" in result

        result = detector.detect_nested_structure_switch([sample_hl7_messages[0]])
        assert "has_switch" in result

    def test_mixed_format_messages(self, detector, sample_hl7_messages, sample_json_messages):
        """测试混合格式消息"""
        all_messages = sample_hl7_messages + sample_json_messages
        result = detector.detect_structure_anomalies(all_messages)

        assert "total_anomalies" in result
        assert "anomaly_types" in result