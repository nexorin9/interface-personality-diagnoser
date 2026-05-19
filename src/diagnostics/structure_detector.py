"""诊断规则引擎 - 数据结构不一致检测器"""

from typing import Dict, List, Any, Optional, Set
from dataclasses import dataclass, field
from collections import defaultdict


@dataclass
class StructureInconsistency:
    """数据结构不一致事件"""
    message_index: int
    inconsistency_type: str  # field_presence, nested_structure, value_format
    severity: float
    description: str
    affected_fields: List[str] = field(default_factory=list)


@dataclass
class StructureReport:
    """结构报告"""
    total_inconsistencies: int
    inconsistencies: List[StructureInconsistency]
    field_presence_summary: Dict[str, Any]
    nested_structure_summary: Dict[str, Any]
    value_format_summary: Dict[str, Any]
    suspected_culprits: List[Dict[str, Any]]


class StructureDetector:
    """数据结构不一致检测器

    检测消息数据结构的不一致性，识别夜间高峰期的人格分裂现象。
    """

    def __init__(self):
        self.common_fields = [
            "MSH-3", "MSH-4", "MSH-5", "MSH-6", "MSH-7", "MSH-8",
            "PID-3", "PID-5", "PID-7", "PID-8",
            "OBR-3", "OBR-4", "OBR-7",
        ]

    def detect_field_presence_switch(self, messages: List[Any]) -> Dict[str, Any]:
        """检测字段存在性切换

        Args:
            messages: 消息列表

        Returns:
            Dict: 检测结果
        """
        result = {
            "has_switch": False,
            "field_statistics": {},
            "affected_messages": [],
            "severity": 0.0
        }

        if not messages:
            return result

        # 收集每个位置字段的出现情况
        field_presence: Dict[int, Dict[str, int]] = defaultdict(lambda: defaultdict(int))

        for idx, msg in enumerate(messages):
            if not hasattr(msg, 'segments'):
                continue

            # 检查每个段中的字段
            for segment_name, segments in msg.segments.items():
                for segment in segments:
                    fields = segment.split('|')
                    for field_idx in range(min(len(fields), 40)):  # 最多检查40个字段
                        field_value = fields[field_idx].strip() if field_idx < len(fields) else ""
                        key = f"{segment_name}-{field_idx}"
                        if field_value:
                            field_presence[idx][key] += 1

        # 分析字段存在性变化
        all_fields = set()
        for msg_fields in field_presence.values():
            all_fields.update(msg_fields.keys())

        field_stats = {}
        for field_key in all_fields:
            presence_count = sum(1 for msg_fields in field_presence.values() if field_key in msg_fields)
            field_stats[field_key] = {
                "presence_count": presence_count,
                "total_messages": len(messages),
                "presence_ratio": presence_count / len(messages)
            }

            # 如果存在性比例在 30%-70% 之间，认为是切换
            ratio = presence_count / len(messages)
            if 0.3 <= ratio <= 0.7:
                result["has_switch"] = True
                result["affected_messages"].append(field_key)

        result["field_statistics"] = field_stats

        if result["affected_messages"]:
            result["severity"] = min(0.9, len(result["affected_messages"]) * 0.1)

        return result

    def detect_nested_structure_switch(self, messages: List[Any]) -> Dict[str, Any]:
        """检测嵌套结构切换

        Args:
            messages: 消息列表

        Returns:
            Dict: 检测结果
        """
        result = {
            "has_switch": False,
            "structure_depths": {},
            "affected_messages": [],
            "severity": 0.0
        }

        if not messages:
            return result

        depth_stats = []

        for idx, msg in enumerate(messages):
            if hasattr(msg, 'metadata') and 'is_nested' in msg.metadata:
                is_nested = msg.metadata['is_nested']
                depth = msg.metadata.get('depth', 0) if hasattr(msg, 'metadata') else 0

                depth_stats.append({
                    "index": idx,
                    "is_nested": is_nested,
                    "depth": depth
                })

        # 分析嵌套结构变化
        nested_count = sum(1 for s in depth_stats if s.get("is_nested"))
        if nested_count > 0 and nested_count < len(depth_stats):
            result["has_switch"] = True
            result["affected_messages"] = [
                s["index"] for s in depth_stats if s.get("is_nested")
            ]

        result["structure_depths"] = {
            "nested_count": nested_count,
            "flat_count": len(depth_stats) - nested_count,
            "total": len(depth_stats)
        }

        if result["has_switch"]:
            result["severity"] = 0.5

        return result

    def detect_value_format_switch(self, messages: List[Any]) -> Dict[str, Any]:
        """检测值格式切换

        Args:
            messages: 消息列表

        Returns:
            Dict: 检测结果
        """
        result = {
            "has_switch": False,
            "format_statistics": {},
            "affected_messages": [],
            "severity": 0.0
        }

        if not messages:
            return result

        # 分析字段值的格式
        value_formats: Dict[str, Set[str]] = defaultdict(set)

        for idx, msg in enumerate(messages):
            if not hasattr(msg, 'fields'):
                continue

            for field_key, field_value in msg.fields.items():
                if field_value is None:
                    continue

                # 分析值的格式
                value_type = self._classify_value_format(str(field_value))
                value_formats[field_key].add(value_type)

        # 检测格式切换
        format_switch_fields = []
        for field_key, formats in value_formats.items():
            if len(formats) > 1:
                format_switch_fields.append(field_key)
                result["has_switch"] = True

        result["format_statistics"] = {
            field: list(formats)
            for field, formats in value_formats.items()
            if len(formats) > 1
        }
        result["affected_messages"] = format_switch_fields

        if format_switch_fields:
            result["severity"] = min(0.9, len(format_switch_fields) * 0.15)

        return result

    def _classify_value_format(self, value: str) -> str:
        """分类值格式

        Args:
            value: 值字符串

        Returns:
            str: 格式类型
        """
        import re

        # 日期格式优先（8位数字可能既是日期也是整数）
        if re.match(r'^\d{8}$', value):
            return "date_yyyymmdd"
        if re.match(r'^\d{4}-\d{2}-\d{2}$', value):
            return "date_iso"

        # 纯数字（整数）
        if re.match(r'^-?\d+$', value):
            return "integer"

        # 小数
        if re.match(r'^-?\d+\.\d+$', value):
            return "decimal"

        # 时间格式
        if re.match(r'^\d{6}$', value):
            return "time_hhmmss"
        if re.match(r'^\d{2}:\d{2}:\d{2}$', value):
            return "time_iso"

        # 中文文本
        if re.search(r'[\u4e00-\u9fff]', value):
            return "chinese_text"

        # 英文文本
        if re.match(r'^[a-zA-Z\s]+$', value):
            return "english_text"

        # 混合文本
        if re.search(r'[a-zA-Z]', value) and re.search(r'[\u4e00-\u9fff]', value):
            return "mixed_text"

        # ID 格式（如 P12345）
        if re.match(r'^[A-Z]\d+$', value):
            return "id_format"

        return "other"

    def generate_structure_report(self, messages: List[Any]) -> StructureReport:
        """生成结构报告

        Args:
            messages: 消息列表

        Returns:
            StructureReport: 结构报告
        """
        inconsistencies = []

        # 检测字段存在性切换
        field_result = self.detect_field_presence_switch(messages)
        if field_result.get("affected_messages"):
            for field in field_result["affected_messages"]:
                inconsistencies.append(StructureInconsistency(
                    message_index=-1,
                    inconsistency_type="field_presence",
                    severity=0.5,
                    description=f"字段 {field} 存在性不稳定",
                    affected_fields=[field]
                ))

        # 检测嵌套结构切换
        nested_result = self.detect_nested_structure_switch(messages)
        if nested_result.get("has_switch"):
            for idx in nested_result.get("affected_messages", []):
                inconsistencies.append(StructureInconsistency(
                    message_index=idx,
                    inconsistency_type="nested_structure",
                    severity=0.4,
                    description="嵌套结构与平面结构混用",
                    affected_fields=[]
                ))

        # 检测值格式切换
        value_result = self.detect_value_format_switch(messages)
        if value_result.get("affected_messages"):
            for field in value_result["affected_messages"]:
                inconsistencies.append(StructureInconsistency(
                    message_index=-1,
                    inconsistency_type="value_format",
                    severity=0.3,
                    description=f"字段 {field} 值格式不一致",
                    affected_fields=[field]
                ))

        # 生成可疑方列表（按严重度排序）
        suspected_culprits = []
        if hasattr(messages[0], 'headers') and 'MSH' in messages[0].headers if messages else False:
            msh_fields = messages[0].headers['MSH'].split('|')
            if len(msh_fields) > 2:
                system = msh_fields[2].strip()
                if inconsistencies:
                    suspected_culprits.append({
                        "system": system,
                        "inconsistency_count": len(inconsistencies),
                        "severity": min(0.9, len(inconsistencies) * 0.15)
                    })

        suspected_culprits.sort(key=lambda x: x.get("severity", 0), reverse=True)

        return StructureReport(
            total_inconsistencies=len(inconsistencies),
            inconsistencies=inconsistencies,
            field_presence_summary=field_result,
            nested_structure_summary=nested_result,
            value_format_summary=value_result,
            suspected_culprits=suspected_culprits[:5]
        )

    def compare_message_structures(self, msg1: Any, msg2: Any) -> Dict[str, Any]:
        """比较两条消息的结构差异

        Args:
            msg1: 第一条消息
            msg2: 第二条消息

        Returns:
            Dict: 结构差异
        """
        result = {
            "has_difference": False,
            "differences": [],
            "similarity_score": 1.0
        }

        if not hasattr(msg1, 'segments') or not hasattr(msg2, 'segments'):
            return result

        # 比较段
        segments1 = set(msg1.segments.keys())
        segments2 = set(msg2.segments.keys())

        missing_in_msg2 = segments1 - segments2
        missing_in_msg1 = segments2 - segments1

        if missing_in_msg2:
            result["has_difference"] = True
            result["differences"].append({
                "type": "missing_segment_in_msg2",
                "segments": list(missing_in_msg2)
            })

        if missing_in_msg1:
            result["has_difference"] = True
            result["differences"].append({
                "type": "missing_segment_in_msg1",
                "segments": list(missing_in_msg1)
            })

        # 计算相似度
        if segments1 or segments2:
            common = segments1 & segments2
            total = segments1 | segments2
            result["similarity_score"] = len(common) / len(total) if total else 1.0

        return result

    def detect_structure_anomalies(self, messages: List[Any]) -> Dict[str, Any]:
        """检测结构异常

        Args:
            messages: 消息列表

        Returns:
            Dict: 检测结果
        """
        result = {
            "total_anomalies": 0,
            "anomaly_types": defaultdict(int),
            "affected_messages": [],
            "severity": 0.0
        }

        if not messages:
            return result

        # 检测字段存在性
        field_switch = self.detect_field_presence_switch(messages)
        if field_switch.get("has_switch"):
            result["anomaly_types"]["field_presence"] += len(field_switch.get("affected_messages", []))

        # 检测嵌套结构
        nested_switch = self.detect_nested_structure_switch(messages)
        if nested_switch.get("has_switch"):
            result["anomaly_types"]["nested_structure"] += len(nested_switch.get("affected_messages", []))

        # 检测值格式
        value_switch = self.detect_value_format_switch(messages)
        if value_switch.get("has_switch"):
            result["anomaly_types"]["value_format"] += len(value_switch.get("affected_messages", []))

        result["total_anomalies"] = sum(result["anomaly_types"].values())
        result["severity"] = min(0.9, result["total_anomalies"] / len(messages)) if messages else 0

        return result