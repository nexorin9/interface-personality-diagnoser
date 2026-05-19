"""HIS接口日志生成器测试"""

import pytest
from datetime import datetime, timedelta
from src.data_simulator.his_generator import HISMessageGenerator


class TestHISMessageGenerator:
    """测试HISMessageGenerator类"""

    def test_init(self):
        """测试初始化"""
        generator = HISMessageGenerator()
        assert generator.system_id == "HIS01"
        assert generator.facility == "STANDARD_HOSPITAL"

    def test_init_custom_params(self):
        """测试自定义参数初始化"""
        generator = HISMessageGenerator(system_id="TEST01", facility="TEST_FACILITY")
        assert generator.system_id == "TEST01"
        assert generator.facility == "TEST_FACILITY"

    def test_generate_admission_log(self):
        """测试生成入院日志"""
        generator = HISMessageGenerator()
        log = generator.generate_admission_log()

        assert "MSH" in log
        assert "PID" in log
        assert "PV1" in log
        assert "ADT^A01" in log
        assert "\r" in log

    def test_generate_admission_log_with_params(self):
        """测试带参数的入院日志生成"""
        generator = HISMessageGenerator()
        log = generator.generate_admission_log(
            patient_id="P123456",
            patient_name="测试患者",
            language_code="zh-CN"
        )

        assert "P123456" in log
        assert "测试患者" in log

    def test_generate_order_log(self):
        """测试生成医嘱日志"""
        generator = HISMessageGenerator()
        log = generator.generate_order_log()

        assert "MSH" in log
        assert "PID" in log
        assert "OBR" in log
        assert "ORM^O01" in log

    def test_generate_order_log_with_items(self):
        """测试带医嘱项目的日志"""
        generator = HISMessageGenerator()
        log = generator.generate_order_log(order_items=["CBC", "BMP"])

        assert "CBC" in log
        assert "BMP" in log

    def test_generate_result_log(self):
        """测试生成检查结果日志"""
        generator = HISMessageGenerator()
        log = generator.generate_result_log()

        assert "MSH" in log
        assert "OBX" in log
        assert "ORU^R01" in log

    def test_generate_result_log_with_custom_results(self):
        """测试带自定义结果的日志"""
        generator = HISMessageGenerator()
        results = {
            "WBC": ("6.5", "10^9/L", "4.0-10.0"),
            "RBC": ("4.8", "10^12/L", "4.0-5.5"),
        }
        log = generator.generate_result_log(results=results)

        assert "6.5" in log
        assert "4.8" in log

    def test_inject_language_switch(self):
        """测试语言切换注入"""
        generator = HISMessageGenerator()
        log = generator.generate_admission_log(language_code="zh-CN")
        switched = generator.inject_language_switch(log)

        lines_orig = log.split("\r")
        lines_switched = switched.split("\r")

        msh_orig = lines_orig[0].split("|")
        msh_switched = lines_switched[0].split("|")

        assert msh_orig[12] == "zh-CN"
        assert msh_switched[12] == "en-US"

    def test_inject_timestamp_drift_forward(self):
        """测试时间戳前向漂移"""
        generator = HISMessageGenerator()
        original_time = datetime(2024, 1, 1, 10, 0, 0)
        log = generator.generate_admission_log(timestamp=original_time)

        drifted = generator.inject_timestamp_drift(log, drift_seconds=3600, drift_direction="forward")

        orig_lines = log.split("\r")
        drift_lines = drifted.split("\r")

        orig_ts = orig_lines[0].split("|")[6]
        drift_ts = drift_lines[0].split("|")[6]

        orig_dt = datetime.strptime(orig_ts, "%Y%m%d%H%M%S")
        drift_dt = datetime.strptime(drift_ts, "%Y%m%d%H%M%S")

        assert (drift_dt - orig_dt).total_seconds() == 3600

    def test_inject_timestamp_drift_backward(self):
        """测试时间戳后向漂移"""
        generator = HISMessageGenerator()
        original_time = datetime(2024, 1, 1, 10, 0, 0)
        log = generator.generate_admission_log(timestamp=original_time)

        drifted = generator.inject_timestamp_drift(log, drift_seconds=3600, drift_direction="backward")

        orig_lines = log.split("\r")
        drift_lines = drifted.split("\r")

        orig_ts = orig_lines[0].split("|")[6]
        drift_ts = drift_lines[0].split("|")[6]

        orig_dt = datetime.strptime(orig_ts, "%Y%m%d%H%M%S")
        drift_dt = datetime.strptime(drift_ts, "%Y%m%d%H%M%S")

        assert (orig_dt - drift_dt).total_seconds() == 3600

    def test_generate_batch(self):
        """测试批量生成"""
        generator = HISMessageGenerator()
        batch = generator.generate_batch(count=5)

        assert len(batch) == 5
        for item in batch:
            assert "message" in item
            assert "message_type" in item
            assert "timestamp" in item
            assert "system_id" in item
            assert item["format"] == "HL7 v2.x"

    def test_generate_batch_with_ratios(self):
        """测试带比例参数的批量生成"""
        generator = HISMessageGenerator()
        batch = generator.generate_batch(
            count=10,
            time_range_hours=12,
            language_switch_ratio=0.5,
            timestamp_drift_ratio=0.5
        )

        assert len(batch) == 10

    def test_message_format(self):
        """测试消息格式"""
        generator = HISMessageGenerator()
        log = generator.generate_admission_log()

        lines = log.split("\r")
        assert len(lines) >= 3

        assert lines[0].startswith("MSH|")
        assert lines[1].startswith("PID|")
        assert lines[2].startswith("PV1|")

    def test_multiple_language_switches(self):
        """测试多次语言切换"""
        generator = HISMessageGenerator()
        log = generator.generate_admission_log(language_code="zh-CN")

        for _ in range(3):
            log = generator.inject_language_switch(log)

        lines = log.split("\r")
        final_lang = lines[0].split("|")[12]

        assert final_lang == "en-US"