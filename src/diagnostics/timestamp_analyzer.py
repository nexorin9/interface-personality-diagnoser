"""诊断规则引擎 - 时间戳异常检测器"""

from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from collections import defaultdict


@dataclass
class TimestampAnomaly:
    """时间戳异常事件"""
    timestamp: datetime
    anomaly_type: str  # logical_contradiction, drift, gap
    severity: float  # 0-1
    description: str
    suspected_system: Optional[str] = None


@dataclass
class TimestampReport:
    """时间戳报告"""
    total_anomalies: int
    anomalies: List[TimestampAnomaly]
    drift_summary: Dict[str, Any]
    gap_summary: Dict[str, Any]
    logical_contradictions: List[Dict[str, Any]]
    suspected_culprits: List[Dict[str, Any]]


class TimestampAnalyzer:
    """时间戳异常检测器

    检测时间戳逻辑矛盾和漂移，识别夜间高峰期的人格分裂现象。
    """

    def __init__(self):
        # 系统参考时间（用于计算漂移）
        self.reference_time: Optional[datetime] = None
        self.drift_threshold_seconds = 300  # 5分钟
        self.gap_threshold_minutes = 30  # 30分钟

    def detect_logical_contradiction(self, messages: List[Any]) -> Dict[str, Any]:
        """检测逻辑矛盾

        Args:
            messages: 消息列表

        Returns:
            Dict: 检测结果
        """
        result = {
            "has_contradiction": False,
            "contradictions": [],
            "severity": 0.0
        }

        for i, msg in enumerate(messages):
            if not hasattr(msg, 'timestamp') or msg.timestamp is None:
                continue

            # 检查消息时间是否在未来（可能是系统时钟错误）
            if msg.timestamp > datetime.now():
                result["contradictions"].append({
                    "type": "future_timestamp",
                    "message_index": i,
                    "timestamp": msg.timestamp.isoformat(),
                    "description": "消息时间戳在未来，可能存在时钟配置错误"
                })
                result["has_contradiction"] = True

            # 检查时间戳是否早于合理范围（如早于 2000 年）
            if msg.timestamp.year < 2000:
                result["contradictions"].append({
                    "type": "ancient_timestamp",
                    "message_index": i,
                    "timestamp": msg.timestamp.isoformat(),
                    "description": "消息时间戳早于 2000 年，可能存在数据错误或时钟问题"
                })
                result["has_contradiction"] = True

            # 检查同一消息中的时间顺序
            if hasattr(msg, 'segments'):
                # 消息内时间戳顺序检查（如 MSH 时间早于 PID 时间）
                pass

        if result["contradictions"]:
            result["severity"] = min(0.9, len(result["contradictions"]) * 0.3)

        return result

    def detect_drift(self, messages: List[Any], reference_system: Optional[str] = None) -> Dict[str, Any]:
        """检测时钟漂移

        Args:
            messages: 消息列表
            reference_system: 参考系统（用于计算相对漂移）

        Returns:
            Dict: 检测结果
        """
        result = {
            "has_drift": False,
            "drift_amount_seconds": 0.0,
            "affected_systems": [],
            "severity": 0.0
        }

        if not messages or len(messages) < 2:
            return result

        # 按系统分组
        system_messages: Dict[str, List[Any]] = defaultdict(list)
        for msg in messages:
            if hasattr(msg, 'headers') and 'MSH' in msg.headers:
                msh_fields = msg.headers['MSH'].split('|')
                if len(msh_fields) > 2:
                    system = msh_fields[2].strip()
                    system_messages[system].append(msg)

        if len(system_messages) < 2:
            # 无法比较，返回无漂移
            return result

        # 计算每个系统的时间分布
        system_medians: Dict[str, datetime] = {}
        for system, msgs in system_messages.items():
            timestamps = [m.timestamp for m in msgs if hasattr(m, 'timestamp') and m.timestamp]
            if timestamps:
                sorted_ts = sorted(timestamps)
                mid = len(sorted_ts) // 2
                system_medians[system] = sorted_ts[mid]

        # 计算系统间的时间差异
        if len(system_medians) >= 2:
            sorted_systems = sorted(system_medians.items(), key=lambda x: x[1])
            min_time = sorted_systems[0][1]
            max_time = sorted_systems[-1][1]
            drift_seconds = (max_time - min_time).total_seconds()

            if abs(drift_seconds) > self.drift_threshold_seconds:
                result["has_drift"] = True
                result["drift_amount_seconds"] = drift_seconds
                result["affected_systems"] = [s for s in system_medians.keys()]
                result["severity"] = min(0.9, abs(drift_seconds) / 3600)  # 每小时增加严重度

        return result

    def detect_gap(self, messages: List[Any]) -> Dict[str, Any]:
        """检测时间间隙

        Args:
            messages: 消息列表

        Returns:
            Dict: 检测结果
        """
        result = {
            "has_gap": False,
            "gaps": [],
            "total_gap_minutes": 0.0
        }

        if not messages or len(messages) < 2:
            return result

        # 按时间排序
        timestamps = [
            (i, msg.timestamp)
            for i, msg in enumerate(messages)
            if hasattr(msg, 'timestamp') and msg.timestamp
        ]
        timestamps.sort(key=lambda x: x[1])

        # 检查相邻消息的时间差
        for i in range(1, len(timestamps)):
            prev_idx, prev_ts = timestamps[i - 1]
            curr_idx, curr_ts = timestamps[i]
            gap_minutes = (curr_ts - prev_ts).total_seconds() / 60

            if gap_minutes > self.gap_threshold_minutes:
                result["gaps"].append({
                    "start_index": prev_idx,
                    "end_index": curr_idx,
                    "gap_minutes": gap_minutes,
                    "start_time": prev_ts.isoformat(),
                    "end_time": curr_ts.isoformat()
                })
                result["has_gap"] = True

        if result["gaps"]:
            result["total_gap_minutes"] = sum(g["gap_minutes"] for g in result["gaps"])

        return result

    def cross_system_align(self, messages: List[Any]) -> Dict[str, Any]:
        """跨系统时间对齐

        将不同系统的消息时间线对齐，以便检测跨系统的时间异常。

        Args:
            messages: 消息列表

        Returns:
            Dict: 对齐结果
        """
        result = {
            "aligned_timeline": [],
            "system_clocks": {},
            "offset_seconds": {},
            "alignment_confidence": 0.0
        }

        if not messages:
            return result

        # 收集所有时间戳和系统信息
        timeline = []
        system_times: Dict[str, List[datetime]] = defaultdict(list)

        for i, msg in enumerate(messages):
            if not hasattr(msg, 'timestamp') or msg.timestamp is None:
                continue

            system = "UNKNOWN"
            if hasattr(msg, 'headers') and 'MSH' in msg.headers:
                msh_fields = msg.headers['MSH'].split('|')
                if len(msh_fields) > 2:
                    system = msh_fields[2].strip()

            timeline.append({
                "index": i,
                "timestamp": msg.timestamp,
                "system": system,
                "raw": msg.raw_content[:100] if hasattr(msg, 'raw_content') else ""
            })
            system_times[system].append(msg.timestamp)

        # 按时间排序
        timeline.sort(key=lambda x: x["timestamp"])

        # 计算每个系统相对于全局参考的时间偏移
        if timeline:
            global_reference = timeline[len(timeline) // 2]["timestamp"]

            for system, times in system_times.items():
                if times:
                    median_time = sorted(times)[len(times) // 2]
                    offset = (median_time - global_reference).total_seconds()
                    result["offset_seconds"][system] = offset

            result["system_clocks"] = {
                system: {
                    "median": median_time.isoformat() if times else None,
                    "count": len(times)
                }
                for system, times in system_times.items()
            }

        result["aligned_timeline"] = timeline
        result["alignment_confidence"] = 0.8 if timeline else 0.0

        return result

    def generate_timestamp_report(self, messages: List[Any]) -> TimestampReport:
        """生成时间戳报告

        Args:
            messages: 消息列表

        Returns:
            TimestampReport: 时间戳报告
        """
        anomalies = []
        suspected_culprits = []

        # 检测逻辑矛盾
        contradiction_result = self.detect_logical_contradiction(messages)
        for c in contradiction_result.get("contradictions", []):
            anomalies.append(TimestampAnomaly(
                timestamp=datetime.now(),
                anomaly_type=c["type"],
                severity=0.5,
                description=c["description"]
            ))

        # 检测漂移
        drift_result = self.detect_drift(messages)
        if drift_result.get("has_drift"):
            drift_seconds = abs(drift_result["drift_amount_seconds"])
            for system in drift_result.get("affected_systems", []):
                anomalies.append(TimestampAnomaly(
                    timestamp=datetime.now(),
                    anomaly_type="clock_drift",
                    severity=min(0.9, drift_seconds / 3600),
                    description=f"系统 {system} 时钟漂移 {drift_seconds:.1f} 秒",
                    suspected_system=system
                ))
                suspected_culprits.append({
                    "system": system,
                    "anomaly_type": "clock_drift",
                    "severity": min(0.9, drift_seconds / 3600)
                })

        # 检测间隙
        gap_result = self.detect_gap(messages)

        # 计算可疑方（按严重度排序）
        suspected_culprits.sort(key=lambda x: x.get("severity", 0), reverse=True)

        return TimestampReport(
            total_anomalies=len(anomalies),
            anomalies=anomalies,
            drift_summary=drift_result,
            gap_summary=gap_result,
            logical_contradictions=contradiction_result.get("contradictions", []),
            suspected_culprits=suspected_culprits[:5]
        )

    def calculate_time_distribution(self, messages: List[Any]) -> Dict[str, Any]:
        """计算时间分布

        Args:
            messages: 消息列表

        Returns:
            Dict: 时间分布统计
        """
        result = {
            "by_hour": defaultdict(int),
            "by_minute": defaultdict(int),
            "total_messages": 0,
            "time_range_hours": 0.0
        }

        timestamps = []
        for msg in messages:
            if hasattr(msg, 'timestamp') and msg.timestamp:
                ts = msg.timestamp
                timestamps.append(ts)
                result["by_hour"][ts.hour] += 1
                result["by_minute"][ts.hour * 60 + ts.minute] += 1

        result["total_messages"] = len(timestamps)

        if len(timestamps) >= 2:
            sorted_ts = sorted(timestamps)
            time_range = (sorted_ts[-1] - sorted_ts[0]).total_seconds() / 3600
            result["time_range_hours"] = time_range

        return result

    def detect_night_shift_anomalies(self, messages: List[Any]) -> Dict[str, Any]:
        """检测夜间班异常

        Args:
            messages: 消息列表

        Returns:
            Dict: 检测结果
        """
        result = {
            "is_night_shift": False,
            "night_anomalies": [],
            "night_message_count": 0,
            "total_message_count": 0
        }

        night_hours = [22, 23, 0, 1, 2, 3, 4, 5]
        night_messages = []

        for msg in messages:
            if hasattr(msg, 'timestamp') and msg.timestamp:
                result["total_message_count"] += 1
                if msg.timestamp.hour in night_hours:
                    night_messages.append(msg)
                    result["night_message_count"] += 1

        if night_messages:
            result["is_night_shift"] = True

            # 检测夜间消息的异常
            drift_result = self.detect_drift(night_messages)
            if drift_result.get("has_drift"):
                result["night_anomalies"].append({
                    "type": "drift",
                    "details": drift_result
                })

            contradiction_result = self.detect_logical_contradiction(night_messages)
            if contradiction_result.get("has_contradiction"):
                result["night_anomalies"].append({
                    "type": "contradiction",
                    "details": contradiction_result
                })

        return result