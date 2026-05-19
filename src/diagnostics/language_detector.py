"""诊断规则引擎 - 语言切换检测器"""

import re
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from collections import defaultdict


@dataclass
class LanguageSwitch:
    """语言切换事件"""
    timestamp: Any
    segment: str
    field_index: int
    original_lang: Optional[str]
    switch_to: str
    confidence: float
    raw_value: str


@dataclass
class LanguageSwitchReport:
    """语言切换报告"""
    total_switches: int
    switches: List[LanguageSwitch]
    frequency: float  # 每小时切换次数
    consistency_score: float  # 一致性分数（0-1）
    suspected_culprits: List[Dict[str, Any]]  # 可疑方列表
    details: Dict[str, Any] = field(default_factory=dict)


class LanguageSwitchDetector:
    """语言切换检测器

    检测接口报文中语言/编码的切换模式，识别夜间高峰期的人格分裂现象。
    """

    def __init__(self):
        self.chinese_pattern = re.compile(r'[\u4e00-\u9fff]')
        self.english_pattern = re.compile(r'[a-zA-Z]')
        self.chinese_english_switch_patterns = [
            r'CN:', r'EN:', r'[CN]', r'[EN]',
            r'\(CN\)', r'\(EN\)',
            r'中文:', r'English:',
            r'中文版本', r'英文版本',
        ]
        # 语言代码模式（如 zh-CN, en-US）
        self.lang_code_pattern = re.compile(r'^[a-z]{2}-[A-Z]{2}$')

    def detect_chinese_english_switch(self, parsed_message: Any) -> Dict[str, Any]:
        """检测中英文切换

        Args:
            parsed_message: 解析后的消息对象（ParsedMessage）

        Returns:
            Dict: 检测结果
        """
        result = {
            "has_switch": False,
            "switches": [],
            "confidence": 0.0,
            "locations": []
        }

        if not hasattr(parsed_message, 'segments'):
            return result

        # 遍历所有段
        for segment_name, segments in parsed_message.segments.items():
            for segment_line in segments:
                switches_in_segment = self._find_switches_in_segment(
                    segment_line, segment_name
                )
                if switches_in_segment:
                    result["switches"].extend(switches_in_segment)
                    result["has_switch"] = True

        if result["switches"]:
            result["confidence"] = min(0.9, len(result["switches"]) * 0.3)
            result["locations"] = [
                {
                    "segment": s.segment,
                    "field": s.field_index,
                    "value": s.raw_value[:50]
                }
                for s in result["switches"]
            ]

        return result

    def _find_switches_in_segment(self, segment: str, segment_name: str) -> List[Dict[str, Any]]:
        """在段中查找语言切换

        Args:
            segment: 段内容
            segment_name: 段名称

        Returns:
            List: 切换位置列表
        """
        switches = []
        fields = segment.split('|')

        for field_idx, field_value in enumerate(fields):
            if not field_value or not isinstance(field_value, str):
                continue

            # 检查是否包含语言切换模式
            for pattern in self.chinese_english_switch_patterns:
                if pattern in field_value:
                    switches.append({
                        "segment": segment_name,
                        "field_index": field_idx,
                        "pattern": pattern,
                        "value": field_value
                    })

            # 检查混合脚本（同时包含中文和英文字符）
            has_chinese = bool(self.chinese_pattern.search(field_value))
            has_english = bool(self.english_pattern.search(field_value))
            if has_chinese and has_english:
                # 排除一些常见的混合（如代码、ID）
                if not self._is_common_mixed_case(field_value):
                    switches.append({
                        "segment": segment_name,
                        "field_index": field_idx,
                        "pattern": "mixed_script",
                        "value": field_value
                    })

        return switches

    def _is_common_mixed_case(self, text: str) -> bool:
        """检查是否是常见的混合情况（如代码、ID等）

        Args:
            text: 文本

        Returns:
            bool: 是否是常见混合情况
        """
        # 常见混合模式：ID、代码、日期等
        common_patterns = [
            r'^[A-Z]{2,}\d+$',  # 大写字母+数字，如 ID123
            r'^\d{4}-\d{2}-\d{2}$',  # 日期
            r'^[A-Z0-9]{8,}$',  # 纯大写字母数字组合
        ]
        for pattern in common_patterns:
            if re.match(pattern, text.strip()):
                return True
        return False

    def detect_encoding_switch(self, raw_messages: List[str]) -> Dict[str, Any]:
        """检测编码切换

        Args:
            raw_messages: 原始消息列表

        Returns:
            Dict: 检测结果
        """
        result = {
            "has_encoding_switch": False,
            "encoding_types": set(),
            "confidence": 0.0,
            "affected_messages": []
        }

        for idx, message in enumerate(raw_messages):
            # 检测消息的编码特征
            encoding_info = self._analyze_encoding(message)
            if encoding_info:
                result["encoding_types"].add(encoding_info)

                if len(result["encoding_types"]) > 1:
                    result["has_encoding_switch"] = True
                    result["affected_messages"].append(idx)

        if result["encoding_types"]:
            result["encoding_types"] = list(result["encoding_types"])
            result["confidence"] = 0.5 if result["has_encoding_switch"] else 0.1

        return result

    def _analyze_encoding(self, message: str) -> Optional[str]:
        """分析消息编码类型

        Args:
            message: 原始消息

        Returns:
            str: 编码类型描述
        """
        # 检测是否包含非 ASCII 字符
        try:
            message.encode('ascii')
            return 'ASCII'
        except UnicodeEncodeError:
            pass

        # 检测是否包含中文
        if self.chinese_pattern.search(message):
            return 'UTF-8/GBK(with Chinese)'
        else:
            return 'UTF-8(no Chinese)'

    def calculate_switch_frequency(self, messages: List[Any]) -> Dict[str, Any]:
        """计算切换频率

        Args:
            messages: 消息列表（ParsedMessage 或原始消息）

        Returns:
            Dict: 频率统计
        """
        if not messages:
            return {
                "total_switches": 0,
                "frequency_per_hour": 0.0,
                "switch_density": 0.0
            }

        switches_by_hour = defaultdict(int)
        total_switches = 0

        for msg in messages:
            # 如果是 ParsedMessage
            if hasattr(msg, 'timestamp') and hasattr(msg, 'segments'):
                switches = self._extract_switches_from_parsed(msg)
            else:
                continue

            total_switches += len(switches)

            # 按小时统计
            if hasattr(msg, 'timestamp') and msg.timestamp:
                hour_key = msg.timestamp.strftime('%Y-%m-%d %H:00')
                switches_by_hour[hour_key] += len(switches)

        # 计算时间跨度
        if hasattr(messages[0], 'timestamp') and messages[0].timestamp:
            time_range = self._calculate_time_range(messages)
            hours = max(1, time_range.total_seconds() / 3600)
            frequency_per_hour = total_switches / hours if hours > 0 else 0
        else:
            frequency_per_hour = total_switches

        return {
            "total_switches": total_switches,
            "frequency_per_hour": frequency_per_hour,
            "switch_density": total_switches / len(messages) if messages else 0,
            "switches_by_hour": dict(switches_by_hour)
        }

    def _extract_switches_from_parsed(self, parsed_message: Any) -> List[Dict]:
        """从解析后的消息中提取切换信息"""
        switches = []
        result = self.detect_chinese_english_switch(parsed_message)
        switches.extend(result.get("switches", []))
        return switches

    def _calculate_time_range(self, messages: List[Any]) -> Any:
        """计算消息时间跨度"""
        from datetime import timedelta

        timestamps = []
        for msg in messages:
            if hasattr(msg, 'timestamp') and msg.timestamp:
                timestamps.append(msg.timestamp)

        if len(timestamps) < 2:
            return timedelta(hours=1)

        sorted_ts = sorted(timestamps)
        return sorted_ts[-1] - sorted_ts[0]

    def generate_switch_report(self, messages: List[Any]) -> LanguageSwitchReport:
        """生成语言切换报告

        Args:
            messages: 消息列表

        Returns:
            LanguageSwitchReport: 切换报告
        """
        all_switches = []
        suspected_culprits = defaultdict(lambda: {
            "system": None,
            "switch_count": 0,
            "time_windows": [],
            "confidence": 0.0
        })

        for msg in messages:
            if not hasattr(msg, 'timestamp'):
                continue

            result = self.detect_chinese_english_switch(msg)
            for switch_info in result.get("switches", []):
                switch = LanguageSwitch(
                    timestamp=msg.timestamp if hasattr(msg, 'timestamp') else None,
                    segment=switch_info["segment"],
                    field_index=switch_info["field_index"],
                    original_lang=None,
                    switch_to="CN/EN mixed",
                    confidence=result["confidence"],
                    raw_value=switch_info.get("value", "")
                )
                all_switches.append(switch)

                # 统计可疑方
                # 从 MSH 段提取发送系统
                if hasattr(msg, 'headers') and 'MSH' in msg.headers:
                    msh_fields = msg.headers['MSH'].split('|')
                    if len(msh_fields) > 2:
                        system = msh_fields[2].strip()
                        suspected_culprits[system]["switch_count"] += 1
                        suspected_culprits[system]["system"] = system

        # 计算频率
        frequency_data = self.calculate_switch_frequency(messages)
        frequency = frequency_data["frequency_per_hour"]

        # 计算一致性分数
        consistency = self._calculate_consistency(all_switches)

        # 生成可疑方列表
        for system, data in suspected_culprits.items():
            if data["switch_count"] > 0:
                data["confidence"] = min(0.9, data["switch_count"] / 10)

        suspected_list = [
            {"system": system, **data}
            for system, data in suspected_culprits.items()
            if data["switch_count"] > 0
        ]
        suspected_list.sort(key=lambda x: x["switch_count"], reverse=True)

        return LanguageSwitchReport(
            total_switches=len(all_switches),
            switches=all_switches,
            frequency=frequency,
            consistency_score=consistency,
            suspected_culprits=suspected_list[:5],  # 最多5个可疑方
            details={
                "switches_by_hour": frequency_data.get("switches_by_hour", {}),
                "switch_density": frequency_data.get("switch_density", 0)
            }
        )

    def _calculate_consistency(self, switches: List[LanguageSwitch]) -> float:
        """计算一致性分数

        Args:
            switches: 切换列表

        Returns:
            float: 一致性分数（0-1）
        """
        if not switches:
            return 1.0

        # 统计每个段的切换次数
        segment_switches = defaultdict(int)
        for switch in switches:
            segment_switches[switch.segment] += 1

        # 如果切换集中在少数段，分数较低
        total_switches = len(switches)
        if total_switches == 0:
            return 1.0

        max_segment_switches = max(segment_switches.values()) if segment_switches else 0
        concentration = max_segment_switches / total_switches

        # 高集中度意味着可能是同一系统的问题，分数较高
        return concentration

    def detect_cross_language_pattern(self, messages: List[Any]) -> Dict[str, Any]:
        """检测跨消息的语言模式

        Args:
            messages: 消息列表

        Returns:
            Dict: 检测结果
        """
        result = {
            "has_cross_pattern": False,
            "pattern_type": None,
            "affected_systems": [],
            "confidence": 0.0
        }

        # 按发送系统分组
        systems_messages = defaultdict(list)
        for msg in messages:
            if hasattr(msg, 'headers') and 'MSH' in msg.headers:
                msh_fields = msg.headers['MSH'].split('|')
                if len(msh_fields) > 2:
                    system = msh_fields[2].strip()
                    systems_messages[system].append(msg)

        # 检查每个系统的语言切换
        system_switches = {}
        for system, msgs in systems_messages.items():
            switch_result = self.detect_chinese_english_switch(msgs[0]) if msgs else {}
            has_switch = switch_result.get("has_switch", False)
            system_switches[system] = has_switch

            if has_switch:
                result["affected_systems"].append(system)

        # 检测是否有特定模式
        switch_count = sum(1 for v in system_switches.values() if v)
        if switch_count > 1:
            result["has_cross_pattern"] = True
            result["pattern_type"] = "multi_system"
            result["confidence"] = 0.7
        elif switch_count == 1:
            result["has_cross_pattern"] = True
            result["pattern_type"] = "single_system"
            result["confidence"] = 0.5

        return result