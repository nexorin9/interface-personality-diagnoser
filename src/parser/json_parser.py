"""JSON 消息解析器"""

import json
from datetime import datetime
from typing import Optional, Dict, List, Any

from .base import MessageParser, ParsedMessage


class JSONParser(MessageParser):
    """JSON 消息解析器"""

    def __init__(self):
        super().__init__()
        self.supported_formats = ["JSON", "json"]

    def parse_message(self, raw_message: str) -> ParsedMessage:
        """解析 JSON 消息

        Args:
            raw_message: 原始 JSON 消息字符串

        Returns:
            ParsedMessage: 解析后的消息对象
        """
        try:
            data = json.loads(raw_message)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON format: {e}")

        # 提取各字段
        message_type = self._extract_field(data, ["messageType", "message_type", "type", "MsgType"])
        timestamp = self._parse_timestamp(
            self._extract_field(data, ["timestamp", "time", "Timestamp", "createTime", "create_time"])
        )
        language = self._extract_field(data, ["language", "lang", "Language", "locale"])
        headers = self._extract_headers(data)
        fields = self._flatten_dict(data)

        # 提取嵌套结构作为 segments
        segments = self._extract_segments(data)

        return ParsedMessage(
            raw_content=raw_message,
            format_type="JSON",
            message_type=message_type,
            timestamp=timestamp,
            language=language,
            headers=headers,
            segments=segments,
            fields=fields,
            metadata={
                "original_keys": list(data.keys()) if isinstance(data, dict) else [],
                "is_nested": self._is_nested(data)
            }
        )

    def _extract_field(self, data: Any, keys: List[str]) -> Optional[str]:
        """从多个可能的键名中提取字段值

        Args:
            data: JSON 数据
            keys: 可能的键名列表

        Returns:
            str: 字段值，未找到返回 None
        """
        if isinstance(data, dict):
            for key in keys:
                if key in data:
                    value = data[key]
                    if isinstance(value, str):
                        return value
                    elif value is not None:
                        return str(value)
        return None

    def _extract_headers(self, data: Any) -> Dict[str, Any]:
        """提取消息头信息

        Args:
            data: JSON 数据

        Returns:
            Dict: 头部字段字典
        """
        headers = {}
        if isinstance(data, dict):
            # 常见头字段
            header_keys = ["header", "headers", "meta", "metadata", "system", "source"]
            for key in header_keys:
                if key in data:
                    headers[key] = data[key]
                    break

            # 直接提取顶层常见头字段
            direct_headers = ["msgId", "msg_id", "messageId", "message_id",
                              "version", "versionId", "version_id",
                              "source", "target", "sender", "receiver"]
            for key in direct_headers:
                if key in data:
                    headers[key] = data[key]
        return headers

    def _flatten_dict(self, data: Any, prefix: str = "") -> Dict[str, Any]:
        """将嵌套字典扁平化

        Args:
            data: JSON 数据
            prefix: 键名前缀

        Returns:
            Dict: 扁平化后的字典
        """
        result = {}
        if isinstance(data, dict):
            for key, value in data.items():
                new_key = f"{prefix}.{key}" if prefix else key
                if isinstance(value, dict):
                    result.update(self._flatten_dict(value, new_key))
                elif isinstance(value, list):
                    for i, item in enumerate(value):
                        if isinstance(item, dict):
                            result.update(self._flatten_dict(item, f"{new_key}[{i}]"))
                        else:
                            result[f"{new_key}[{i}]"] = item
                else:
                    result[new_key] = value
        return result

    def _extract_segments(self, data: Any) -> Dict[str, List[str]]:
        """提取嵌套结构作为 segments

        Args:
            data: JSON 数据

        Returns:
            Dict[str, List[str]]: 分段字典
        """
        segments = {}
        if isinstance(data, dict):
            # 常见的分段键
            segment_keys = ["segments", "sections", "parts", "body", "data"]
            for key in segment_keys:
                if key in data and isinstance(data[key], dict):
                    for sub_key, sub_value in data[key].items():
                        segments[sub_key] = [json.dumps(sub_value)] if isinstance(sub_value, (dict, list)) else [str(sub_value)]
                    break
        return segments

    def _is_nested(self, data: Any) -> bool:
        """判断数据是否嵌套

        Args:
            data: JSON 数据

        Returns:
            bool: 是否嵌套
        """
        if isinstance(data, dict):
            return any(isinstance(v, (dict, list)) for v in data.values())
        return False

    def _parse_timestamp(self, ts_value: Any) -> Optional[datetime]:
        """解析时间戳

        Args:
            ts_value: 时间戳值（可能是字符串或数字）

        Returns:
            datetime: 解析后的时间戳
        """
        if ts_value is None:
            return None

        # 如果是数字，尝试作为时间戳
        if isinstance(ts_value, (int, float)):
            try:
                # 毫秒级时间戳
                if ts_value > 1e12:
                    ts_value = ts_value / 1000
                return datetime.fromtimestamp(ts_value)
            except (ValueError, OSError):
                return None

        # 如果是字符串，解析常见格式
        if isinstance(ts_value, str):
            ts_str = ts_value.strip()
            formats = [
                "%Y-%m-%dT%H:%M:%S.%f",
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%d %H:%M:%S.%f",
                "%Y-%m-%d %H:%M:%S",
                "%Y/%m/%d %H:%M:%S",
                "%Y/%m/%dT%H:%M:%S",
                "%Y%m%d%H%M%S",
                "%Y%m%d",
            ]
            for fmt in formats:
                try:
                    return datetime.strptime(ts_str, fmt)
                except ValueError:
                    continue

            # ISO 格式
            try:
                return datetime.fromisoformat(ts_str.replace('Z', '+00:00'))
            except ValueError:
                pass

        return None

    def extract_field(self, raw_message: str, json_path: str) -> Optional[Any]:
        """使用点号路径提取嵌套字段

        Args:
            raw_message: 原始 JSON 消息
            json_path: 字段路径，如 "data.patient.name" 或 "data.items[0].name"

        Returns:
            Any: 字段值，未找到返回 None
        """
        try:
            data = json.loads(raw_message)
        except json.JSONDecodeError:
            return None

        # 处理数组索引，如 "body.results[0].code"
        import re
        array_pattern = re.compile(r'\[(\d+)\]')

        parts = json_path.split('.')
        value = data
        for part in parts:
            if value is None:
                return None

            # 检查是否有数组索引
            match = array_pattern.search(part)
            if match:
                # 提取键名和索引
                key = array_pattern.sub('', part)
                index = int(match.group(1))

                if isinstance(value, dict) and key:
                    value = value.get(key)
                if isinstance(value, list) and index < len(value):
                    value = value[index]
                else:
                    return None
            elif isinstance(value, dict):
                value = value.get(part)
            else:
                return None
        return value

    def detect_key_structure_switch(self, raw_message: str) -> Dict[str, Any]:
        """检测键结构切换

        Args:
            raw_message: 原始 JSON 消息

        Returns:
            Dict: 检测结果
        """
        try:
            data = json.loads(raw_message)
        except json.JSONDecodeError:
            return {"has_structure_switch": False, "details": [], "confidence": 0.0}

        result = {
            "has_structure_switch": False,
            "details": [],
            "confidence": 0.0,
            "keys_found": [],
            "depth": 0
        }

        if isinstance(data, dict):
            result["keys_found"] = list(data.keys())
            result["depth"] = self._calculate_depth(data)

            # 检测键命名风格切换 (camelCase vs snake_case vs PascalCase)
            naming_patterns = self._analyze_naming_patterns(list(data.keys()))
            if len(naming_patterns) > 1:
                result["has_structure_switch"] = True
                result["details"].append({
                    "type": "naming_convention_mix",
                    "patterns": naming_patterns,
                    "sample_keys": list(data.keys())[:5]
                })

            # 检测值类型切换
            value_types = [type(v).__name__ for v in data.values() if v is not None]
            unique_types = set(value_types)
            if len(unique_types) > 2:
                result["details"].append({
                    "type": "value_type_variety",
                    "types": list(unique_types)
                })

        if result["details"]:
            result["confidence"] = min(0.9, len(result["details"]) * 0.4)

        return result

    def _calculate_depth(self, data: Any, current_depth: int = 0) -> int:
        """计算嵌套深度"""
        if isinstance(data, dict):
            if not data:
                return current_depth
            depths = [self._calculate_depth(v, current_depth + 1) for v in data.values() if isinstance(v, (dict, list))]
            return max(depths) if depths else current_depth
        elif isinstance(data, list):
            if not data:
                return current_depth
            depths = [self._calculate_depth(item, current_depth + 1) for item in data if isinstance(item, (dict, list))]
            return max(depths) if depths else current_depth
        return current_depth

    def _analyze_naming_patterns(self, keys: List[str]) -> List[str]:
        """分析命名模式"""
        patterns = set()
        for key in keys:
            if '_' in key and key.lower() == key:
                patterns.add("snake_case")
            elif any(c.isupper() for c in key) and '_' not in key:
                # 检查是 PascalCase 还是 camelCase
                if key[0].isupper():
                    patterns.add("PascalCase")
                else:
                    patterns.add("camelCase")
        return list(patterns)