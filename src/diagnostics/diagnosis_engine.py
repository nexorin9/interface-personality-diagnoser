"""诊断规则引擎 - 综合诊断引擎"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from collections import defaultdict

from .language_detector import LanguageSwitchDetector, LanguageSwitchReport
from .timestamp_analyzer import TimestampAnalyzer, TimestampReport
from .structure_detector import StructureDetector, StructureReport
from .time_window_analyzer import TimeWindowAnalyzer, TimeWindowReport


@dataclass
class DiagnosisResult:
    """诊断结果"""
    interface_id: str
    total_anomalies: int
    anomaly_score: float  # 0-1
    language_report: Optional[LanguageSwitchReport] = None
    timestamp_report: Optional[TimestampReport] = None
    structure_report: Optional[StructureReport] = None
    window_report: Optional[TimeWindowReport] = None
    suspected_culprits: List[Dict[str, Any]] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)


@dataclass
class CrossInterfaceDiagnosis:
    """跨接口诊断结果"""
    total_interfaces: int
    interfaces_with_anomalies: int
    cross_interface_anomalies: List[Dict[str, Any]]
    personality_shifts: List[Dict[str, Any]]
    suspected_culprits: List[Dict[str, Any]]
    recommendations: List[str]


class DiagnosisEngine:
    """综合诊断引擎

    整合三个检测器，输出综合诊断报告，识别夜间高峰期的人格分裂现象。
    """

    def __init__(self):
        self.language_detector = LanguageSwitchDetector()
        self.timestamp_analyzer = TimestampAnalyzer()
        self.structure_detector = StructureDetector()
        self.time_window_analyzer = TimeWindowAnalyzer()

    def diagnose_interface(self, interface_id: str, messages: List[Any]) -> DiagnosisResult:
        """诊断单个接口

        Args:
            interface_id: 接口标识
            messages: 消息列表

        Returns:
            DiagnosisResult: 诊断结果
        """
        if not messages:
            return DiagnosisResult(
                interface_id=interface_id,
                total_anomalies=0,
                anomaly_score=0.0
            )

        # 执行各维度诊断
        language_report = self.language_detector.generate_switch_report(messages)
        timestamp_report = self.timestamp_analyzer.generate_timestamp_report(messages)
        structure_report = self.structure_detector.generate_structure_report(messages)
        window_report = self.time_window_analyzer.generate_window_report(messages)

        # 汇总异常
        total_anomalies = (
            language_report.total_switches +
            timestamp_report.total_anomalies +
            structure_report.total_inconsistencies
        )

        # 计算综合异常分数
        anomaly_score = self._calculate_anomaly_score(
            language_report.total_switches,
            timestamp_report.total_anomalies,
            structure_report.total_inconsistencies,
            len(messages)
        )

        # 汇总可疑方
        suspected_culprits = self._aggregate_suspects(
            language_report.suspected_culprits,
            timestamp_report.suspected_culprits,
            structure_report.suspected_culprits,
            window_report.suspected_culprits
        )

        # 生成建议
        recommendations = self._generate_recommendations(
            language_report,
            timestamp_report,
            structure_report,
            window_report
        )

        return DiagnosisResult(
            interface_id=interface_id,
            total_anomalies=total_anomalies,
            anomaly_score=anomaly_score,
            language_report=language_report,
            timestamp_report=timestamp_report,
            structure_report=structure_report,
            window_report=window_report,
            suspected_culprits=suspected_culprits,
            recommendations=recommendations
        )

    def diagnose_cross_interface(self, interfaces: Dict[str, List[Any]]) -> CrossInterfaceDiagnosis:
        """诊断跨接口人格分裂

        Args:
            interfaces: 接口字典 {接口ID: 消息列表}

        Returns:
            CrossInterfaceDiagnosis: 跨接口诊断结果
        """
        if not interfaces:
            return CrossInterfaceDiagnosis(
                total_interfaces=0,
                interfaces_with_anomalies=0,
                cross_interface_anomalies=[],
                personality_shifts=[],
                suspected_culprits=[],
                recommendations=[]
            )

        cross_anomalies = []
        all_suspects = []
        personality_shifts = []

        # 分别诊断每个接口
        interface_results = {}
        for interface_id, messages in interfaces.items():
            result = self.diagnose_interface(interface_id, messages)
            interface_results[interface_id] = result

            if result.total_anomalies > 0:
                cross_anomalies.append({
                    "interface_id": interface_id,
                    "total_anomalies": result.total_anomalies,
                    "anomaly_score": result.anomaly_score
                })

            all_suspects.extend(result.suspected_culprits)

            # 收集人格切换
            if result.window_report and result.window_report.personality_shifts:
                personality_shifts.extend(result.window_report.personality_shifts)

        # 检测跨接口的异常模式
        cross_interface_anomalies = self._detect_cross_interface_patterns(interface_results)

        # 汇总可疑方
        suspected_culprits = self._aggregate_interface_suspects(all_suspects)

        # 生成建议
        recommendations = self._generate_cross_recommendations(
            cross_interface_anomalies,
            personality_shifts
        )

        interfaces_with_anomalies = sum(
            1 for r in interface_results.values() if r.total_anomalies > 0
        )

        return CrossInterfaceDiagnosis(
            total_interfaces=len(interfaces),
            interfaces_with_anomalies=interfaces_with_anomalies,
            cross_interface_anomalies=cross_interface_anomalies,
            personality_shifts=personality_shifts,
            suspected_culprits=suspected_culprits,
            recommendations=recommendations
        )

    def generate_diagnosis_report(self, interfaces: Dict[str, List[Any]]) -> Dict[str, Any]:
        """生成综合诊断报告

        Args:
            interfaces: 接口字典

        Returns:
            Dict: 诊断报告
        """
        cross_diagnosis = self.diagnose_cross_interface(interfaces)

        # 构建报告
        report = {
            "summary": {
                "total_interfaces": cross_diagnosis.total_interfaces,
                "interfaces_with_anomalies": cross_diagnosis.interfaces_with_anomalies,
                "total_cross_anomalies": len(cross_diagnosis.cross_interface_anomalies),
                "personality_shift_count": len(cross_diagnosis.personality_shifts)
            },
            "cross_interface_anomalies": cross_diagnosis.cross_interface_anomalies,
            "personality_shifts": cross_diagnosis.personality_shifts,
            "suspected_culprits": cross_diagnosis.suspected_culprits,
            "recommendations": cross_diagnosis.recommendations,
            "diagnosis_details": {}
        }

        # 添加每个接口的详细诊断
        for interface_id, messages in interfaces.items():
            result = self.diagnose_interface(interface_id, messages)
            report["diagnosis_details"][interface_id] = {
                "total_anomalies": result.total_anomalies,
                "anomaly_score": result.anomaly_score,
                "language_switches": result.language_report.total_switches if result.language_report else 0,
                "timestamp_anomalies": result.timestamp_report.total_anomalies if result.timestamp_report else 0,
                "structure_inconsistencies": result.structure_report.total_inconsistencies if result.structure_report else 0,
                "window": result.window_report.most_anomalous_window if result.window_report else None
            }

        return report

    def rank_suspects(self, interfaces: Dict[str, List[Any]]) -> List[Dict[str, Any]]:
        """输出责任排查顺序

        Args:
            interfaces: 接口字典

        Returns:
            List: 可疑方列表（按责任排序）
        """
        cross_diagnosis = self.diagnose_cross_interface(interfaces)
        return cross_diagnosis.suspected_culprits

    def _calculate_anomaly_score(
        self,
        language_switches: int,
        timestamp_anomalies: int,
        structure_inconsistencies: int,
        total_messages: int
    ) -> float:
        """计算综合异常分数

        Args:
            language_switches: 语言切换次数
            timestamp_anomalies: 时间戳异常次数
            structure_inconsistencies: 结构不一致次数
            total_messages: 消息总数

        Returns:
            float: 异常分数 (0-1)
        """
        if total_messages == 0:
            return 0.0

        # 归一化各维度
        language_score = min(1.0, language_switches / max(1, total_messages * 0.3))
        timestamp_score = min(1.0, timestamp_anomalies / max(1, total_messages * 0.2))
        structure_score = min(1.0, structure_inconsistencies / max(1, total_messages * 0.2))

        # 加权平均（语言切换权重更高，因为更可能是人为切换）
        anomaly_score = (language_score * 0.4 + timestamp_score * 0.3 + structure_score * 0.3)

        return anomaly_score

    def _aggregate_suspects(
        self,
        *suspect_lists: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """汇总可疑方

        Args:
            suspect_lists: 可疑方列表

        Returns:
            List: 汇总后的可疑方列表
        """
        suspect_aggregated = defaultdict(lambda: {
            "system": None,
            "occurrences": 0,
            "max_severity": 0.0,
            "anomaly_types": set()
        })

        for suspect_list in suspect_lists:
            for suspect in suspect_list:
                system = suspect.get("system", "UNKNOWN")
                severity = suspect.get("severity", 0.0)
                anomaly_type = suspect.get("anomaly_type", suspect.get("type", "unknown"))

                if system != "UNKNOWN":
                    suspect_aggregated[system]["system"] = system
                    suspect_aggregated[system]["occurrences"] += 1
                    suspect_aggregated[system]["max_severity"] = max(
                        suspect_aggregated[system]["max_severity"],
                        severity
                    )
                    suspect_aggregated[system]["anomaly_types"].add(anomaly_type)

        # 转换为列表并排序
        suspects = []
        for system, data in suspect_aggregated.items():
            suspects.append({
                "system": system,
                "occurrences": data["occurrences"],
                "severity": data["max_severity"],
                "anomaly_types": list(data["anomaly_types"])
            })

        suspects.sort(key=lambda x: (x["occurrences"], x["severity"]), reverse=True)

        return suspects[:10]

    def _aggregate_interface_suspects(self, suspects: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """汇总接口级可疑方

        Args:
            suspects: 可疑方列表

        Returns:
            List: 汇总后的可疑方列表
        """
        return self._aggregate_suspects(suspects)

    def _detect_cross_interface_patterns(
        self,
        interface_results: Dict[str, DiagnosisResult]
    ) -> List[Dict[str, Any]]:
        """检测跨接口异常模式

        Args:
            interface_results: 接口诊断结果

        Returns:
            List: 跨接口异常列表
        """
        anomalies = []

        # 检测同时出现异常的接口
        interfaces_with_high_score = [
            (interface_id, result.anomaly_score)
            for interface_id, result in interface_results.items()
            if result.anomaly_score > 0.5
        ]

        if len(interfaces_with_high_score) > 1:
            anomalies.append({
                "type": "simultaneous_anomalies",
                "description": f"多个接口同时出现高异常分数",
                "affected_interfaces": [i[0] for i in interfaces_with_high_score],
                "severity": len(interfaces_with_high_score) / len(interface_results)
            })

        # 检测时间窗口集中异常
        window_anomalies = defaultdict(list)
        for interface_id, result in interface_results.items():
            if result.window_report and result.window_report.most_anomalous_window:
                window = result.window_report.most_anomalous_window
                window_anomalies[window].append(interface_id)

        for window, interfaces in window_anomalies.items():
            if len(interfaces) > 1:
                anomalies.append({
                    "type": "window_concentration",
                    "description": f"{window} 窗口异常集中",
                    "affected_interfaces": interfaces,
                    "severity": len(interfaces) / len(interface_results)
                })

        return anomalies

    def _generate_recommendations(
        self,
        language_report: LanguageSwitchReport,
        timestamp_report: TimestampReport,
        structure_report: StructureReport,
        window_report: TimeWindowReport
    ) -> List[str]:
        """生成诊断建议

        Args:
            language_report: 语言切换报告
            timestamp_report: 时间戳报告
            structure_report: 结构报告
            window_report: 时段报告

        Returns:
            List: 建议列表
        """
        recommendations = []

        # 基于语言切换的建议
        if language_report.total_switches > 5:
            recommendations.append(
                f"语言切换频繁（{language_report.total_switches}次），建议检查接口配置和编码设置"
            )

        if language_report.frequency > 2:
            recommendations.append(
                f"切换频率过高（{language_report.frequency:.1f}/小时），可能存在系统间通信问题"
            )

        # 基于时间戳的建议
        if timestamp_report.drift_summary.get("has_drift"):
            drift_seconds = abs(timestamp_report.drift_summary.get("drift_amount_seconds", 0))
            recommendations.append(
                f"检测到时钟漂移（{drift_seconds:.1f}秒），建议同步系统时钟"
            )

        if timestamp_report.gap_summary.get("has_gap"):
            gap_minutes = timestamp_report.gap_summary.get("total_gap_minutes", 0)
            recommendations.append(
                f"检测到消息间隙（{gap_minutes:.1f}分钟），建议检查网络和接口稳定性"
            )

        # 基于结构的建议
        if structure_report.total_inconsistencies > 3:
            recommendations.append(
                f"数据结构不一致较多（{structure_report.total_inconsistencies}处），建议统一接口规范"
            )

        # 基于时段的建议
        if window_report.most_anomalous_window == "night":
            recommendations.append(
                "夜间窗口异常率最高，建议关注夜间运维和监控"
            )

        # 基于可疑方的建议
        if language_report.suspected_culprits:
            top_suspect = language_report.suspected_culprits[0]
            recommendations.append(
                f"重点关注系统：{top_suspect.get('system', 'UNKNOWN')}，可能需要优先排查"
            )

        return recommendations

    def _generate_cross_recommendations(
        self,
        cross_anomalies: List[Dict[str, Any]],
        personality_shifts: List[Dict[str, Any]]
    ) -> List[str]:
        """生成跨接口诊断建议

        Args:
            cross_anomalies: 跨接口异常列表
            personality_shifts: 人格切换列表

        Returns:
            List: 建议列表
        """
        recommendations = []

        for anomaly in cross_anomalies:
            if anomaly["type"] == "simultaneous_anomalies":
                recommendations.append(
                    f"多个接口同时异常，建议检查是否存在共享依赖（如网络、数据库）"
                )
            elif anomaly["type"] == "window_concentration":
                recommendations.append(
                    f"{anomaly['description']}，建议检查该时段的批量任务和调度配置"
                )

        if len(personality_shifts) > 3:
            recommendations.append(
                f"人格切换频繁（{len(personality_shifts)}次），可能存在系统配置变更"
            )

        return recommendations

    def get_interface_personality_summary(self, interface_id: str, messages: List[Any]) -> Dict[str, Any]:
        """获取接口人格摘要

        Args:
            interface_id: 接口标识
            messages: 消息列表

        Returns:
            Dict: 人格摘要
        """
        result = self.diagnose_interface(interface_id, messages)

        # 确定主要人格类型
        primary_anomaly = "无异常"
        if result.language_report and result.language_report.total_switches > 0:
            primary_anomaly = "语言切换型"
        if result.timestamp_report and result.timestamp_report.total_anomalies > 0:
            primary_anomaly = "时间异常型"
        if result.structure_report and result.structure_report.total_inconsistencies > 0:
            primary_anomaly = "结构变异型"

        # 夜间特征
        night_personality = "未知"
        if result.window_report:
            if result.window_report.most_anomalous_window == "night":
                night_personality = "夜间分裂型"
            elif result.window_report.most_anomalous_window == "morning":
                night_personality = "晨间活跃型"

        return {
            "interface_id": interface_id,
            "primary_personality": primary_anomaly,
            "night_personality": night_personality,
            "anomaly_score": result.anomaly_score,
            "severity": self._score_to_severity(result.anomaly_score),
            "top_suspect": result.suspected_culprits[0]["system"] if result.suspected_culprits else "未知"
        }

    def _score_to_severity(self, score: float) -> str:
        """将分数转换为严重度描述

        Args:
            score: 异常分数

        Returns:
            str: 严重度描述
        """
        if score < 0.2:
            return "正常"
        elif score < 0.4:
            return "轻微异常"
        elif score < 0.6:
            return "中度异常"
        elif score < 0.8:
            return "严重异常"
        else:
            return "极度异常"