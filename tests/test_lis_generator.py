"""LIS生成器测试"""

import pytest
import json
from datetime import datetime, timedelta
from src.data_simulator.lis_generator import LISMessageGenerator


class TestLISMessageGenerator:
    """LIS消息生成器测试类"""

    @pytest.fixture
    def generator(self):
        """创建LIS消息生成器实例"""
        return LISMessageGenerator()

    def test_initialization(self, generator):
        """测试生成器初始化"""
        assert generator.system_id == "LIS01"
        assert generator.facility == "STANDARD_HOSPITAL"
        assert len(generator.test_codes) > 0
        assert len(generator.departments) > 0

    def test_generate_test_order(self, generator):
        """测试生成检验申请日志"""
        order_msg = generator.generate_test_order()
        assert order_msg is not None

        # 解析JSON
        msg_dict = json.loads(order_msg)
        assert "header" in msg_dict
        assert "patient" in msg_dict
        assert "order" in msg_dict

        # 验证消息头
        assert msg_dict["header"]["msg_type"] == "LAB_ORDER"
        assert "msg_id" in msg_dict["header"]
        assert "timestamp" in msg_dict["header"]

        # 验证患者信息
        assert "patient_id" in msg_dict["patient"]
        assert "name" in msg_dict["patient"]

        # 验证订单信息
        assert "order_id" in msg_dict["order"]
        assert "tests" in msg_dict["order"]
        assert len(msg_dict["order"]["tests"]) > 0

    def test_generate_test_order_with_params(self, generator):
        """测试带参数的检验申请生成"""
        patient_id = "P123456"
        test_codes = ["CBC", "BMP", "LFT"]
        language_code = "en-US"

        order_msg = generator.generate_test_order(
            patient_id=patient_id,
            test_codes=test_codes,
            language_code=language_code
        )

        msg_dict = json.loads(order_msg)
        assert msg_dict["patient"]["patient_id"] == patient_id
        assert msg_dict["header"]["language_code"] == language_code

        # 验证指定的检验项目
        for test in msg_dict["order"]["tests"]:
            assert test["code"] in test_codes

    def test_generate_test_result(self, generator):
        """测试生成检验结果日志"""
        result_msg = generator.generate_test_result()
        assert result_msg is not None

        msg_dict = json.loads(result_msg)
        assert "header" in msg_dict
        assert "patient" in msg_dict
        assert "results" in msg_dict

        # 验证消息类型
        assert msg_dict["header"]["msg_type"] == "LAB_RESULT"

        # 验证结果数据
        assert len(msg_dict["results"]) > 0
        for result in msg_dict["results"]:
            assert "code" in result
            assert "value" in result
            assert "unit" in result

    def test_generate_test_result_with_params(self, generator):
        """测试带参数的检验结果生成"""
        patient_id = "P789012"
        patient_name = "测试患者"
        results = {
            "WBC": ("7.5", "10^9/L", "4.0-10.0"),
            "RBC": ("4.5", "10^12/L", "4.0-5.5"),
        }

        result_msg = generator.generate_test_result(
            patient_id=patient_id,
            patient_name=patient_name,
            results=results
        )

        msg_dict = json.loads(result_msg)
        assert msg_dict["patient"]["patient_id"] == patient_id
        assert msg_dict["patient"]["name"] == patient_name

    def test_inject_format_inconsistency_field_name(self, generator):
        """测试注入字段名不一致"""
        base_msg = generator.generate_test_order()
        inconsistent_msg = generator.inject_format_inconsistency(base_msg, "field_name")

        msg_dict = json.loads(inconsistent_msg)
        # 注入后可能包含patientName或orderId
        assert "patient" in msg_dict or "patientName" in msg_dict

    def test_inject_format_inconsistency_nested_structure(self, generator):
        """测试注入嵌套结构不一致"""
        base_msg = generator.generate_test_result()
        inconsistent_msg = generator.inject_format_inconsistency(base_msg, "nested_structure")

        # 应该仍能解析
        msg_dict = json.loads(inconsistent_msg)
        assert "results" in msg_dict

    def test_inject_format_inconsistency_value_format(self, generator):
        """测试注入数值格式不一致"""
        base_msg = generator.generate_test_result()
        inconsistent_msg = generator.inject_format_inconsistency(base_msg, "value_format")

        msg_dict = json.loads(inconsistent_msg)
        assert "results" in msg_dict

    def test_generate_batch(self, generator):
        """测试批量生成"""
        count = 5
        batch = generator.generate_batch(count, time_range_hours=24)

        assert len(batch) == count
        for item in batch:
            assert "message" in item
            assert "message_type" in item
            assert "timestamp" in item
            assert "system_id" in item
            assert item["system_id"] == "LIS01"

    def test_generate_batch_with_ratios(self, generator):
        """测试带比例参数的批量生成"""
        count = 10
        batch = generator.generate_batch(
            count,
            time_range_hours=48,
            format_inconsistency_ratio=0.5
        )

        assert len(batch) == count

    def test_timestamp_in_batch(self, generator):
        """测试批量生成中的时间戳"""
        count = 10
        time_range_hours = 24
        batch = generator.generate_batch(count, time_range_hours=time_range_hours)

        base_time = datetime.now()
        for item in batch:
            ts = item["timestamp"]
            # 验证时间戳在预期范围内
            assert ts <= base_time
            assert ts >= base_time - timedelta(hours=time_range_hours + 1)

    def test_language_code_in_messages(self, generator):
        """测试消息中的语言代码"""
        for lang in ["zh-CN", "en-US", "zh-TW"]:
            order_msg = generator.generate_test_order(language_code=lang)
            msg_dict = json.loads(order_msg)
            assert msg_dict["header"]["language_code"] == lang

    def test_message_is_valid_json(self, generator):
        """测试生成的消息都是有效的JSON"""
        for _ in range(10):
            order_msg = generator.generate_test_order()
            result_msg = generator.generate_test_result()

            # 验证能解析为JSON
            assert json.loads(order_msg)
            assert json.loads(result_msg)

    def test_result_flag_interpretation(self, generator):
        """测试结果标志解释"""
        # WBC正常值
        flag = generator._interpret_result_flag(5.5, "WBC")
        assert flag == "N"

        # WBC偏高
        flag = generator._interpret_result_flag(12.0, "WBC")
        assert flag == "H"

        # WBC偏低
        flag = generator._interpret_result_flag(3.0, "WBC")
        assert flag == "L"

    def test_multiple_test_codes(self, generator):
        """测试多种检验项目代码"""
        test_codes_list = [
            ["CBC"],
            ["CBC", "BMP"],
            ["CBC", "BMP", "LFT", "UA", "GLU", "CHOL"],
        ]

        for test_codes in test_codes_list:
            order_msg = generator.generate_test_order(test_codes=test_codes)
            msg_dict = json.loads(order_msg)

            generated_codes = [t["code"] for t in msg_dict["order"]["tests"]]
            assert generated_codes == test_codes


if __name__ == "__main__":
    pytest.main([__file__, "-v"])