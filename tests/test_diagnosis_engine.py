"""综合诊断引擎测试"""

import pytest

from src.diagnostics.diagnosis_engine import (
    DiagnosisEngine,
    DiagnosisResult,
    CrossInterfaceDiagnosis
)


class TestDiagnosisEngine:
    """测试综合诊断引擎"""

    @pytest.fixture
    def engine(self):
        """创建诊断引擎实例"""
        return DiagnosisEngine()

    @pytest.fixture
    def sample_messages(self):
        """示例消息列表"""
        from src.parser.parser_factory import ParserFactory

        factory = ParserFactory()
        messages = []

        # 创建混合消息
        for i in range(5):
            t_str = f"20240521{3 + i:02d}0000"
            hl7_msg = rf"MSH|^~\&|HIS|HOSPITAL|EMR|HOSPITAL|{t_str}||ADT^A01|{i}|P|2.5" + "\n" + \
                      rf"PID|1|1234{i}||张^三||19800101|M" + "\n" + \
                      r"NK1|1|李四|CN|+86-13800138000"
            parsed = factory.parse(hl7_msg)
            messages.append(parsed)

        return messages

    def test_diagnose_interface(self, engine, sample_messages):
        """测试诊断单个接口"""
        result = engine.diagnose_interface("HIS", sample_messages)

        assert isinstance(result, DiagnosisResult)
        assert result.interface_id == "HIS"
        assert hasattr(result, 'total_anomalies')
        assert hasattr(result, 'anomaly_score')
        assert hasattr(result, 'language_report')
        assert hasattr(result, 'timestamp_report')
        assert hasattr(result, 'structure_report')
        assert hasattr(result, 'window_report')

    def test_diagnose_cross_interface(self, engine, sample_messages):
        """测试跨接口诊断"""
        interfaces = {
            "HIS": sample_messages,
            "LIS": sample_messages[:3],
            "RIS": sample_messages[2:]
        }

        result = engine.diagnose_cross_interface(interfaces)

        assert isinstance(result, CrossInterfaceDiagnosis)
        assert result.total_interfaces == 3
        assert hasattr(result, 'interfaces_with_anomalies')
        assert hasattr(result, 'cross_interface_anomalies')
        assert hasattr(result, 'personality_shifts')
        assert hasattr(result, 'suspected_culprits')
        assert hasattr(result, 'recommendations')

    def test_generate_diagnosis_report(self, engine, sample_messages):
        """测试生成综合诊断报告"""
        interfaces = {
            "HIS": sample_messages,
            "LIS": sample_messages[:2]
        }

        report = engine.generate_diagnosis_report(interfaces)

        assert "summary" in report
        assert "cross_interface_anomalies" in report
        assert "personality_shifts" in report
        assert "suspected_culprits" in report
        assert "recommendations" in report
        assert "diagnosis_details" in report

        assert report["summary"]["total_interfaces"] == 2

    def test_rank_suspects(self, engine, sample_messages):
        """测试可疑方排序"""
        interfaces = {
            "HIS": sample_messages,
            "LIS": sample_messages,
            "RIS": sample_messages
        }

        suspects = engine.rank_suspects(interfaces)

        assert isinstance(suspects, list)
        # 应该包含系统信息
        for suspect in suspects:
            assert "system" in suspect or "severity" in suspect

    def test_empty_interfaces(self, engine):
        """测试空接口字典"""
        result = engine.diagnose_cross_interface({})

        assert result.total_interfaces == 0
        assert result.interfaces_with_anomalies == 0
        assert len(result.cross_interface_anomalies) == 0

    def test_single_interface(self, engine, sample_messages):
        """测试单接口诊断"""
        result = engine.diagnose_interface("SINGLE", sample_messages)

        assert result.interface_id == "SINGLE"
        assert result.total_anomalies >= 0
        assert 0 <= result.anomaly_score <= 1

    def test_calculate_anomaly_score(self, engine):
        """测试异常分数计算"""
        # 正常情况
        score = engine._calculate_anomaly_score(1, 1, 1, 10)
        assert 0 <= score <= 1

        # 高异常情况
        score = engine._calculate_anomaly_score(10, 10, 10, 10)
        assert score > 0.5

        # 无消息
        score = engine._calculate_anomaly_score(0, 0, 0, 0)
        assert score == 0.0

    def test_aggregate_suspects(self, engine):
        """测试可疑方汇总"""
        suspects1 = [
            {"system": "HIS", "severity": 0.5, "anomaly_type": "language"},
            {"system": "LIS", "severity": 0.3, "anomaly_type": "timestamp"}
        ]
        suspects2 = [
            {"system": "HIS", "severity": 0.7, "anomaly_type": "structure"},
            {"system": "RIS", "severity": 0.4, "anomaly_type": "language"}
        ]

        aggregated = engine._aggregate_suspects(suspects1, suspects2)

        # HIS 应该出现最多（2次）且有最高严重度
        his_entry = next((s for s in aggregated if s["system"] == "HIS"), None)
        assert his_entry is not None
        assert his_entry["occurrences"] == 2
        assert his_entry["severity"] >= 0.7

    def test_detect_cross_interface_patterns(self, engine):
        """测试跨接口模式检测"""
        # 创建模拟的诊断结果
        from dataclasses import dataclass

        @dataclass
        class MockWindowReport:
            most_anomalous_window: str = None

        results = {
            "HIS": DiagnosisResult(
                interface_id="HIS",
                total_anomalies=10,
                anomaly_score=0.7,
                window_report=MockWindowReport(most_anomalous_window="night")
            ),
            "LIS": DiagnosisResult(
                interface_id="LIS",
                total_anomalies=8,
                anomaly_score=0.6,
                window_report=MockWindowReport(most_anomalous_window="night")
            ),
            "RIS": DiagnosisResult(
                interface_id="RIS",
                total_anomalies=2,
                anomaly_score=0.2,
                window_report=MockWindowReport(most_anomalous_window="morning")
            )
        }

        patterns = engine._detect_cross_interface_patterns(results)

        assert len(patterns) > 0
        # 应该有夜间集中异常
        night_patterns = [p for p in patterns if p.get("type") == "window_concentration"]
        assert len(night_patterns) >= 1

    def test_generate_recommendations(self, engine):
        """测试建议生成"""
        from src.diagnostics.language_detector import LanguageSwitchReport
        from src.diagnostics.timestamp_analyzer import TimestampReport
        from src.diagnostics.structure_detector import StructureReport
        from src.diagnostics.time_window_analyzer import TimeWindowReport

        # 创建高异常的报告
        language_report = LanguageSwitchReport(
            total_switches=10,
            switches=[],
            frequency=5.0,
            consistency_score=0.3,
            suspected_culprits=[{"system": "HIS", "severity": 0.8}]
        )

        timestamp_report = TimestampReport(
            total_anomalies=5,
            anomalies=[],
            drift_summary={"has_drift": True, "drift_amount_seconds": 600},
            gap_summary={"has_gap": True, "total_gap_minutes": 120},
            logical_contradictions=[],
            suspected_culprits=[]
        )

        structure_report = StructureReport(
            total_inconsistencies=10,
            inconsistencies=[],
            field_presence_summary={},
            nested_structure_summary={},
            value_format_summary={},
            suspected_culprits=[]
        )

        window_report = TimeWindowReport(
            windows={},
            most_anomalous_window="night",
            personality_shifts=[],
            suspected_culprits=[]
        )

        recommendations = engine._generate_recommendations(
            language_report,
            timestamp_report,
            structure_report,
            window_report
        )

        assert len(recommendations) > 0
        # 应该有针对高切换频率的建议
        assert any("语言切换" in r or "时钟" in r or "夜间" in r for r in recommendations)

    def test_get_interface_personality_summary(self, engine, sample_messages):
        """测试获取接口人格摘要"""
        summary = engine.get_interface_personality_summary("TEST", sample_messages)

        assert "interface_id" in summary
        assert "primary_personality" in summary
        assert "night_personality" in summary
        assert "anomaly_score" in summary
        assert "severity" in summary

        assert summary["interface_id"] == "TEST"

    def test_score_to_severity(self, engine):
        """测试分数到严重度的转换"""
        assert engine._score_to_severity(0.1) == "正常"
        assert engine._score_to_severity(0.3) == "轻微异常"
        assert engine._score_to_severity(0.5) == "中度异常"
        assert engine._score_to_severity(0.7) == "严重异常"
        assert engine._score_to_severity(0.9) == "极度异常"