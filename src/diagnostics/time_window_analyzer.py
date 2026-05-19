"""诊断规则引擎 - 时段分析器"""

from datetime import datetime, time
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from collections import defaultdict


@dataclass
class TimeWindow:
    """时间段"""
    name: str
    start_hour: int
    end_hour: int
    description: str = ""


@dataclass
class WindowPersonality:
    """时间段人格特征"""
    window_name: str
    message_count: int
    anomaly_count: int
    anomaly_rate: float
    common_systems: List[str] = field(default_factory=list)
    traits: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TimeWindowReport:
    """时段报告"""
    windows: Dict[str, WindowPersonality]
    most_anomalous_window: Optional[str]
    personality_shifts: List[Dict[str, Any]]
    suspected_culprits: List[Dict[str, Any]]


class TimeWindowAnalyzer:
    """时段分析器

    分析不同时间窗口的接口人格特征，识别夜间高峰期的人格分裂现象。
    """

    def __init__(self):
        self.windows = self._define_windows()

    def _define_windows(self) -> Dict[str, TimeWindow]:
        """定义时间窗口

        Returns:
            Dict: 时间窗口字典
        """
        return {
            "morning": TimeWindow(
                name="morning",
                start_hour=6,
                end_hour=12,
                description="上午高峰期 (6:00-12:00)"
            ),
            "afternoon": TimeWindow(
                name="afternoon",
                start_hour=12,
                end_hour=18,
                description="下午高峰期 (12:00-18:00)"
            ),
            "evening": TimeWindow(
                name="evening",
                start_hour=18,
                end_hour=22,
                description="晚间高峰期 (18:00-22:00)"
            ),
            "night": TimeWindow(
                name="night",
                start_hour=22,
                end_hour=6,
                description="夜间低谷期 (22:00-6:00)"
            ),
        }

    def define_windows(self) -> List[Dict[str, Any]]:
        """获取时间窗口定义（供外部调用）

        Returns:
            List: 时间窗口列表
        """
        return [
            {
                "name": w.name,
                "start_hour": w.start_hour,
                "end_hour": w.end_hour,
                "description": w.description
            }
            for w in self.windows.values()
        ]

    def _get_window_for_hour(self, hour: int) -> str:
        """根据小时获取时间窗口名称

        Args:
            hour: 小时 (0-23)

        Returns:
            str: 时间窗口名称
        """
        for window_name, window in self.windows.items():
            if window.name == "night":
                # 夜间窗口特殊处理 (22-6)
                if hour >= 22 or hour < 6:
                    return window_name
            elif window.start_hour <= hour < window.end_hour:
                return window_name
        return "night"  # 默认

    def analyze_window_personality(self, messages: List[Any]) -> Dict[str, WindowPersonality]:
        """分析窗口内人格特征

        Args:
            messages: 消息列表

        Returns:
            Dict: 窗口人格字典
        """
        window_stats = defaultdict(lambda: {
            "message_count": 0,
            "anomaly_count": 0,
            "systems": defaultdict(int)
        })

        for msg in messages:
            if not hasattr(msg, 'timestamp') or msg.timestamp is None:
                continue

            hour = msg.timestamp.hour
            window_name = self._get_window_for_hour(hour)
            stats = window_stats[window_name]

            stats["message_count"] += 1

            # 统计系统
            if hasattr(msg, 'headers') and 'MSH' in msg.headers:
                msh_fields = msg.headers['MSH'].split('|')
                if len(msh_fields) > 2:
                    system = msh_fields[2].strip()
                    stats["systems"][system] += 1

        # 转换为 WindowPersonality 对象
        personalities = {}
        for window_name, stats in window_stats.items():
            anomaly_rate = stats["anomaly_count"] / stats["message_count"] if stats["message_count"] > 0 else 0
            common_systems = sorted(
                stats["systems"].items(),
                key=lambda x: x[1],
                reverse=True
            )[:3]
            common_systems = [s[0] for s in common_systems]

            personalities[window_name] = WindowPersonality(
                window_name=window_name,
                message_count=stats["message_count"],
                anomaly_count=stats["anomaly_count"],
                anomaly_rate=anomaly_rate,
                common_systems=common_systems,
                traits=self._infer_traits(window_name, stats)
            )

        return personalities

    def _infer_traits(self, window_name: str, stats: Dict) -> Dict[str, Any]:
        """推断人格特征

        Args:
            window_name: 窗口名称
            stats: 统计数据

        Returns:
            Dict: 特征字典
        """
        traits = {}

        if window_name == "night":
            traits["character"] = "孤僻型"
            traits["description"] = "夜间接口倾向独自运作，切换较少"
        elif window_name == "morning":
            traits["character"] = "勤奋型"
            traits["description"] = "上午接口活跃度高，切换频繁"
        elif window_name == "afternoon":
            traits["character"] = "稳定型"
            traits["description"] = "下午接口相对稳定，切换较少"
        elif window_name == "evening":
            traits["character"] = "过渡型"
            traits["description"] = "晚间接口处于过渡状态，切换中等"

        traits["system_diversity"] = len(stats.get("systems", {}))
        traits["message_density"] = stats.get("message_count", 0) / 6  # 每小时消息数

        return traits

    def detect_window_pattern(self, messages: List[Any]) -> Dict[str, Any]:
        """检测时间窗口切换模式

        Args:
            messages: 消息列表

        Returns:
            Dict: 检测结果
        """
        result = {
            "has_pattern": False,
            "pattern_type": None,
            "window_sequence": [],
            "shift_points": [],
            "confidence": 0.0
        }

        if not messages:
            return result

        # 按时间排序
        sorted_messages = sorted(
            messages,
            key=lambda m: m.timestamp if hasattr(m, 'timestamp') and m.timestamp else datetime.min
        )

        # 生成窗口序列
        window_sequence = []
        for msg in sorted_messages:
            if hasattr(msg, 'timestamp') and msg.timestamp:
                window = self._get_window_for_hour(msg.timestamp.hour)
                window_sequence.append(window)

        # 检测窗口切换
        shift_points = []
        for i in range(1, len(window_sequence)):
            if window_sequence[i] != window_sequence[i - 1]:
                shift_points.append({
                    "index": i,
                    "from": window_sequence[i - 1],
                    "to": window_sequence[i]
                })

        result["window_sequence"] = window_sequence
        result["shift_points"] = shift_points

        # 判断模式
        if len(shift_points) > 3:
            result["has_pattern"] = True
            result["pattern_type"] = "frequent_shift"
            result["confidence"] = 0.7
        elif len(shift_points) > 0:
            result["has_pattern"] = True
            result["pattern_type"] = "occasional_shift"
            result["confidence"] = 0.5

        return result

    def generate_window_report(self, messages: List[Any]) -> TimeWindowReport:
        """生成时段报告

        Args:
            messages: 消息列表

        Returns:
            TimeWindowReport: 时段报告
        """
        personalities = self.analyze_window_personality(messages)

        # 找出异常率最高的窗口
        most_anomalous = None
        max_anomaly_rate = -1
        for window_name, personality in personalities.items():
            if personality.anomaly_rate > max_anomaly_rate:
                max_anomaly_rate = personality.anomaly_rate
                most_anomalous = window_name

        # 检测人格切换
        window_pattern = self.detect_window_pattern(messages)
        personality_shifts = []
        if window_pattern.get("shift_points"):
            for shift in window_pattern["shift_points"]:
                personality_shifts.append({
                    "shift_type": "window_change",
                    "from": shift["from"],
                    "to": shift["to"],
                    "description": f"从 {shift['from']} 窗口切换到 {shift['to']} 窗口"
                })

        # 生成可疑方
        suspected_culprits = []
        system_anomalies = defaultdict(int)
        for msg in messages:
            if hasattr(msg, 'headers') and 'MSH' in msg.headers:
                msh_fields = msg.headers['MSH'].split('|')
                if len(msh_fields) > 2:
                    system = msh_fields[2].strip()
                    system_anomalies[system] += 1

        for system, count in system_anomalies.items():
            if count > 3:  # 只报告消息数超过3的系统
                suspected_culprits.append({
                    "system": system,
                    "message_count": count,
                    "severity": min(0.9, count / 20)
                })

        suspected_culprits.sort(key=lambda x: x.get("severity", 0), reverse=True)

        return TimeWindowReport(
            windows=personalities,
            most_anomalous_window=most_anomalous,
            personality_shifts=personality_shifts,
            suspected_culprits=suspected_culprits[:5]
        )

    def get_night_shift_statistics(self, messages: List[Any]) -> Dict[str, Any]:
        """获取夜间班统计

        Args:
            messages: 消息列表

        Returns:
            Dict: 夜间班统计
        """
        night_messages = []
        for msg in messages:
            if hasattr(msg, 'timestamp') and msg.timestamp:
                if msg.timestamp.hour >= 22 or msg.timestamp.hour < 6:
                    night_messages.append(msg)

        result = {
            "night_message_count": len(night_messages),
            "total_message_count": len(messages),
            "night_ratio": len(night_messages) / len(messages) if messages else 0,
            "night_systems": defaultdict(int)
        }

        for msg in night_messages:
            if hasattr(msg, 'headers') and 'MSH' in msg.headers:
                msh_fields = msg.headers['MSH'].split('|')
                if len(msh_fields) > 2:
                    system = msh_fields[2].strip()
                    result["night_systems"][system] += 1

        result["night_systems"] = dict(result["night_systems"])

        return result

    def compare_windows(self, messages: List[Any]) -> Dict[str, Any]:
        """比较不同时间窗口

        Args:
            messages: 消息列表

        Returns:
            Dict: 比较结果
        """
        personalities = self.analyze_window_personality(messages)

        result = {
            "windows": {},
            "most_active": None,
            "most_anomalous": None,
            "comparison": {}
        }

        # 找出最活跃和最异常的窗口
        max_messages = 0
        max_anomaly_rate = 0

        for window_name, personality in personalities.items():
            if personality.message_count > max_messages:
                max_messages = personality.message_count
                result["most_active"] = window_name

            if personality.anomaly_rate > max_anomaly_rate:
                max_anomaly_rate = personality.anomaly_rate
                result["most_anomalous"] = window_name

            result["windows"][window_name] = {
                "message_count": personality.message_count,
                "anomaly_count": personality.anomaly_count,
                "anomaly_rate": personality.anomaly_rate,
                "common_systems": personality.common_systems
            }

        # 计算窗口间的差异
        window_names = list(personalities.keys())
        for i in range(len(window_names)):
            for j in range(i + 1, len(window_names)):
                w1 = window_names[i]
                w2 = window_names[j]
                p1 = personalities[w1]
                p2 = personalities[w2]

                result["comparison"][f"{w1}_vs_{w2}"] = {
                    "message_count_diff": abs(p1.message_count - p2.message_count),
                    "anomaly_rate_diff": abs(p1.anomaly_rate - p2.anomaly_rate),
                    "common_systems_diff": len(set(p1.common_systems) ^ set(p2.common_systems))
                }

        return result