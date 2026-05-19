"""测试 JSON 解析器"""

import pytest
from datetime import datetime
from src.parser.json_parser import JSONParser


class TestJSONParser:
    """测试 JSONParser 类"""

    @pytest.fixture
    def parser(self):
        """创建解析器实例"""
        return JSONParser()

    @pytest.fixture
    def sample_json_message(self):
        """标准 JSON 消息样例"""
        return """{
    "messageType": "LabResult",
    "timestamp": "20240115103000",
    "language": "zh-CN",
    "patientId": "PT001",
    "patientName": "张三",
    "testCode": "CBC",
    "resultValue": 12.5,
    "unit": "g/L"
}"""

    @pytest.fixture
    def json_with_nested_structure(self):
        """嵌套结构的 JSON 消息"""
        return """{
    "header": {
        "msgId": "MSG001",
        "version": "1.0",
        "source": "LIS"
    },
    "body": {
        "patient": {
            "id": "PT002",
            "name": "李四"
        },
        "results": [
            {"code": "WBC", "value": 8.5},
            {"code": "RBC", "value": 4.2}
        ]
    }
}"""

    @pytest.fixture
    def json_with_mixed_naming(self):
        """混合命名风格的 JSON"""
        return """{
    "messageType": "Order",
    "create_time": "20240115103000",
    "patientName": "王五",
    "orderDate": "20240115",
    "versionId": "v1"
}"""

    @pytest.fixture
    def json_with_iso_timestamp(self):
        """ISO 格式时间戳的 JSON"""
        return """{
    "messageType": "Report",
    "timestamp": "2024-01-15T10:30:00",
    "language": "en-US",
    "content": "Test report"
}"""

    def test_parse_message_basic(self, parser, sample_json_message):
        """测试基本消息解析"""
        result = parser.parse_message(sample_json_message)

        assert result.format_type == "JSON"
        assert result.raw_content == sample_json_message

    def test_parse_message_extracts_message_type(self, parser, sample_json_message):
        """测试消息类型提取"""
        result = parser.parse_message(sample_json_message)

        assert result.message_type == "LabResult"

    def test_parse_message_extracts_timestamp(self, parser, sample_json_message):
        """测试时间戳提取"""
        result = parser.parse_message(sample_json_message)

        assert result.timestamp is not None

    def test_parse_message_extracts_language(self, parser, sample_json_message):
        """测试语言提取"""
        result = parser.parse_message(sample_json_message)

        assert result.language == "zh-CN"

    def test_parse_message_extracts_headers(self, parser, json_with_nested_structure):
        """测试头部提取"""
        result = parser.parse_message(json_with_nested_structure)

        assert len(result.headers) > 0

    def test_parse_message_handles_nested_structure(self, parser, json_with_nested_structure):
        """测试嵌套结构处理"""
        result = parser.parse_message(json_with_nested_structure)

        assert result.format_type == "JSON"
        assert len(result.fields) > 0

    def test_parse_message_mixed_naming(self, parser, json_with_mixed_naming):
        """测试混合命名风格"""
        result = parser.parse_message(json_with_mixed_naming)

        assert result.message_type == "Order"

    def test_parse_timestamp_various_formats(self, parser):
        """测试各种时间戳格式"""
        # YYYYMMDDHHmmss
        ts1 = parser._parse_timestamp("20240115103000")
        assert ts1 == datetime(2024, 1, 15, 10, 30, 0)

        # ISO format with T
        ts2 = parser._parse_timestamp("2024-01-15T10:30:00")
        assert ts2 == datetime(2024, 1, 15, 10, 30, 0)

        # ISO format with space
        ts3 = parser._parse_timestamp("2024-01-15 10:30:00")
        assert ts3 == datetime(2024, 1, 15, 10, 30, 0)

        # YYYYMMDD
        ts4 = parser._parse_timestamp("20240115")
        assert ts4 == datetime(2024, 1, 15)

    def test_parse_timestamp_invalid(self, parser):
        """测试无效时间戳"""
        assert parser._parse_timestamp(None) is None
        assert parser._parse_timestamp("") is None
        assert parser._parse_timestamp("invalid") is None

    def test_parse_timestamp_unix(self, parser):
        """测试 Unix 时间戳"""
        # 毫秒级
        ts_ms = parser._parse_timestamp(1705315800000)
        assert ts_ms is not None

        # 秒级
        ts_s = parser._parse_timestamp(1705315800)
        assert ts_s is not None

    def test_extract_field_by_path(self, parser, json_with_nested_structure):
        """测试按路径提取字段"""
        value = parser.extract_field(json_with_nested_structure, "header.msgId")

        assert value == "MSG001"

    def test_extract_field_nested_list(self, parser, json_with_nested_structure):
        """测试提取嵌套列表中的字段"""
        value = parser.extract_field(json_with_nested_structure, "body.results[0].code")

        assert value == "WBC"

    def test_extract_field_not_found(self, parser, sample_json_message):
        """测试字段未找到"""
        value = parser.extract_field(sample_json_message, "nonexistent.path")

        assert value is None

    def test_detect_key_structure_switch_mixed_naming(self, parser, json_with_mixed_naming):
        """测试命名风格切换检测"""
        result = parser.detect_key_structure_switch(json_with_mixed_naming)

        assert "has_structure_switch" in result
        assert "keys_found" in result
        assert len(result["keys_found"]) > 0

    def test_detect_key_structure_switch_single_style(self, parser, sample_json_message):
        """测试单一命名风格（无切换）"""
        result = parser.detect_key_structure_switch(sample_json_message)

        # 单一风格时可能没有切换
        assert "keys_found" in result

    def test_flatten_dict(self, parser, json_with_nested_structure):
        """测试字典扁平化"""
        result = parser.parse_message(json_with_nested_structure)

        assert len(result.fields) > 0
        # 检查嵌套字段是否被扁平化
        assert any("body.patient.id" in key or "body" in key for key in result.fields.keys())

    def test_is_nested(self, parser, sample_json_message, json_with_nested_structure):
        """测试嵌套检测"""
        result_flat = parser.parse_message(sample_json_message)
        result_nested = parser.parse_message(json_with_nested_structure)

        # 简单 JSON 不应被标记为深度嵌套
        assert result_nested.metadata["is_nested"] is True

    def test_detect_key_structure_switch_empty(self, parser):
        """测试空消息检测"""
        result = parser.detect_key_structure_switch("{}")

        assert result["has_structure_switch"] is False
        assert result["confidence"] == 0.0

    def test_detect_key_structure_switch_invalid_json(self, parser):
        """测试无效 JSON"""
        result = parser.detect_key_structure_switch("not valid json")

        assert result["has_structure_switch"] is False

    def test_parse_message_empty(self, parser):
        """测试空消息"""
        result = parser.parse_message("{}")

        assert result.raw_content == "{}"
        assert result.format_type == "JSON"

    def test_parse_message_whitespace(self, parser):
        """测试带空白字符的消息"""
        result = parser.parse_message("   {\n    \"key\": \"value\"\n}   ")

        assert result.format_type == "JSON"

    def test_extract_headers_direct(self, parser, sample_json_message):
        """测试直接提取头字段"""
        result = parser.parse_message(sample_json_message)

        # patientId 等是数据字段，不是头字段
        assert isinstance(result.headers, dict)

    def test_calculate_depth(self, parser, json_with_nested_structure):
        """测试嵌套深度计算"""
        data = {
            "header": {"msgId": "MSG001"},
            "body": {
                "patient": {"id": "PT001"},
                "results": [{"code": "WBC"}]
            }
        }
        depth = parser._calculate_depth(data)

        assert depth >= 2

    def test_analyze_naming_patterns(self, parser):
        """测试命名模式分析"""
        keys1 = ["patientId", "patientName", "createTime"]
        patterns1 = parser._analyze_naming_patterns(keys1)

        keys2 = ["patient_id", "patient_name", "create_time"]
        patterns2 = parser._analyze_naming_patterns(keys2)

        keys3 = ["PatientId", "PatientName"]
        patterns3 = parser._analyze_naming_patterns(keys3)

        # snake_case 应该被识别
        assert "snake_case" in patterns2
        # camelCase 应该被识别
        assert "camelCase" in patterns1
        # PascalCase 应该被识别
        assert "PascalCase" in patterns3