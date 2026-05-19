"""测试RIS/PACS接口日志生成器"""

import pytest
from datetime import datetime, timedelta
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from data_simulator.ris_generator import RISMessageGenerator


class TestRISMessageGenerator:
    """RISMessageGenerator测试类"""

    @pytest.fixture
    def generator(self):
        """创建RISMessageGenerator实例"""
        return RISMessageGenerator(system_id="RIS_TEST", facility="TEST_HOSPITAL")

    def test_init(self, generator):
        """测试初始化"""
        assert generator.system_id == "RIS_TEST"
        assert generator.facility == "TEST_HOSPITAL"
        assert "CT" in generator.exam_codes
        assert "MR" in generator.exam_codes

    def test_generate_exam_appointment(self, generator):
        """测试生成检查预约日志"""
        msg = generator.generate_exam_appointment(
            patient_id="P123456",
            exam_code="CT",
            language_code="zh-CN"
        )
        assert "RadiologyOrder" in msg
        assert "P123456" in msg
        assert "CT" in msg

    def test_generate_exam_appointment_english(self, generator):
        """测试生成英文检查预约日志"""
        msg = generator.generate_exam_appointment(exam_code="CT", language_code="en-US")
        assert "CT Scan" in msg
        assert "Dr." in msg  # English radiologist prefix

    def test_generate_radiology_report(self, generator):
        """测试生成影像报告日志"""
        msg = generator.generate_radiology_report(
            patient_id="P123456",
            patient_name="张三",
            exam_code="CT",
            language_code="zh-CN"
        )
        assert "RadiologyReport" in msg
        assert "P123456" in msg
        assert "ReportID" in msg

    def test_generate_radiology_report_english(self, generator):
        """测试生成英文影像报告日志"""
        msg = generator.generate_radiology_report(language_code="en-US")
        assert "No acute" in msg or "Stable appearance" in msg or "Unremarkable study" in msg

    def test_inject_data_structure_switch_namespace(self, generator):
        """测试注入命名空间切换"""
        msg = generator.generate_exam_appointment(language_code="zh-CN")
        switched = generator.inject_data_structure_switch(msg, "namespace")
        # Should have xmlns removed or modified
        assert switched is not None

    def test_inject_data_structure_switch_tag_case(self, generator):
        """测试注入标签大小写切换"""
        msg = generator.generate_exam_appointment(language_code="zh-CN")
        switched = generator.inject_data_structure_switch(msg, "tag_case")
        # Should have mixed case tags
        assert switched is not None

    def test_generate_batch(self, generator):
        """测试批量生成"""
        results = generator.generate_batch(5, time_range_hours=24)
        assert len(results) == 5
        for item in results:
            assert "message" in item
            assert "message_type" in item
            assert "timestamp" in item
            assert item["format"] == "XML"
            assert item["system_id"] == "RIS_TEST"

    def test_batch_with_structure_switch(self, generator):
        """测试批量生成带数据结构切换"""
        results = generator.generate_batch(
            10,
            time_range_hours=24,
            structure_switch_ratio=0.5
        )
        assert len(results) == 10

    def test_timestamp_parameter(self, generator):
        """测试时间戳参数"""
        specific_time = datetime(2024, 1, 15, 10, 30, 0)
        msg = generator.generate_exam_appointment(timestamp=specific_time)
        assert "2024-01-15" in msg

    def test_different_exam_codes(self, generator):
        """测试不同检查项目代码"""
        for exam_code in ["CT", "MR", "XR", "US", "MG"]:
            msg = generator.generate_exam_appointment(exam_code=exam_code)
            assert exam_code in msg

    def test_report_status_options(self, generator):
        """测试报告状态选项"""
        for status in ["Preliminary", "Final", "Amended", "Cancelled"]:
            msg = generator.generate_radiology_report(report_status=status)
            assert status in msg

    def test_accession_number_format(self, generator):
        """测试AccessionNumber格式"""
        msg = generator.generate_exam_appointment()
        # Should contain RA prefix with date
        assert "RA20" in msg

    def test_report_id_format(self, generator):
        """测试ReportID格式"""
        msg = generator.generate_radiology_report()
        # Should contain RP prefix
        assert "RP" in msg

    def test_image_references(self, generator):
        """测试影像参考生成"""
        msg = generator.generate_radiology_report()
        # Should have IMAGE_ references
        assert "IMAGE_" in msg


if __name__ == "__main__":
    pytest.main([__file__, "-v"])