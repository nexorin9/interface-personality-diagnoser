"""HL7 v2.x 消息解析器"""

from datetime import datetime
from typing import Optional, Dict, List, Any
import re

from .base import MessageParser, ParsedMessage


class HL7Parser(MessageParser):
    """HL7 v2.x 消息解析器"""

    def __init__(self):
        super().__init__()
        self.supported_formats = ["HL7", "HL7v2", "HL7v2.x"]
        self.delimiters = {
            'field': '|',
            'component': '^',
            'repetition': '~',
            'escape': '\\',
            'subcomponent': '&'
        }
        self.encoding_chars = ('^', '~', '\\', '&')

    def parse_message(self, raw_message: str) -> ParsedMessage:
        """解析 HL7 消息

        Args:
            raw_message: 原始 HL7 消息字符串

        Returns:
            ParsedMessage: 解析后的消息对象
        """
        # 标准化换行符
        normalized = raw_message.replace("\r\n", "\n").replace("\r", "\n")
        lines = normalized.split("\n")

        # 提取 MSH 段获取编码字符
        encoding_chars = self._extract_encoding_chars(normalized)

        # 解析所有段
        segments = {}
        headers = {}
        message_type = None
        timestamp = None
        language = None

        for line in lines:
            if not line.strip():
                continue

            segment_type = line.split('|')[0] if '|' in line else line[:3]
            if segment_type not in segments:
                segments[segment_type] = []
            segments[segment_type].append(line)

            # 从 MSH 段提取关键信息
            if segment_type == "MSH":
                headers["MSH"] = line
                message_type = self._extract_message_type(line, encoding_chars)
                timestamp = self._parse_timestamp_field(line, encoding_chars)
                language = self._extract_language_from_msh(line, encoding_chars)

        return ParsedMessage(
            raw_content=raw_message,
            format_type="HL7v2.x",
            message_type=message_type,
            timestamp=timestamp,
            language=language,
            headers=headers,
            segments=segments,
            fields=self._extract_all_fields(lines, encoding_chars),
            metadata={
                "encoding_chars": encoding_chars,
                "delimiters": self.delimiters,
                "segment_count": len(segments)
            }
        )

    def _extract_encoding_chars(self, raw_message: str) -> Dict[str, str]:
        """从 MSH 段提取编码字符"""
        if "MSH|" not in raw_message:
            return {'field': '|', 'component': '^', 'repetition': '~',
                    'escape': '\\', 'subcomponent': '&'}

        msh_line = raw_message.split("\n")[0]
        if len(msh_line) < 8:
            return {'field': '|', 'component': '^', 'repetition': '~',
                    'escape': '\\', 'subcomponent': '&'}

        # MSH|^~\&  -> 位置 3-7 是编码字符
        chars = msh_line[3:8]
        return {
            'field': chars[0] if len(chars) > 0 else '|',
            'component': chars[1] if len(chars) > 1 else '^',
            'repetition': chars[2] if len(chars) > 2 else '~',
            'escape': chars[3] if len(chars) > 3 else '\\',
            'subcomponent': chars[4] if len(chars) > 4 else '&'
        }

    def _extract_message_type(self, msh_segment: str, encoding_chars: Dict) -> Optional[str]:
        """提取消息类型（MSH-9）"""
        fields = msh_segment.split(encoding_chars['field'])
        if len(fields) > 8:
            # MSH-9 是消息类型字段
            msg_type = fields[8] if len(fields) > 8 else ""
            # 可能包含编码字符，需要进一步解析
            return msg_type.split(encoding_chars['component'])[0] if msg_type else None
        return None

    def _parse_timestamp_field(self, msh_segment: str, encoding_chars: Dict) -> Optional[datetime]:
        """提取并解析时间戳（MSH-7）"""
        fields = msh_segment.split(encoding_chars['field'])
        if len(fields) > 6:
            ts_str = fields[6].strip()
            return self.parse_timestamp(ts_str)
        return None

    def _extract_language_from_msh(self, msh_segment: str, encoding_chars: Dict) -> Optional[str]:
        """从 MSH 段提取语言信息（通常在 MSH-35 或特定字段）"""
        fields = msh_segment.split(encoding_chars['field'])
        # HL7 v2.x 中语言代码可能在不同位置
        # 常见位置是 MSH-35 或通过自定义字段
        # 简单实现：尝试从字段末尾提取
        for i in range(min(len(fields), 40), max(0, len(fields) - 5), -1):
            field_value = fields[i].strip() if i < len(fields) else ""
            if field_value and len(field_value) <= 10:
                # 检查是否符合语言代码格式（如 zh-CN, en-US）
                if re.match(r'^[a-z]{2}-[A-Z]{2}$', field_value):
                    return field_value
        return None

    def parse_timestamp(self, ts_str: str) -> Optional[datetime]:
        """解析 HL7 时间戳格式

        HL7 时间戳格式：
        - YYYYMMDD
        - YYYYMMDDHHmm
        - YYYYMMDDHHmmss
        - YYYYMMDDHHmmss.SSSS
        - YYYYMMDDHHmmss+ZZZZ

        Args:
            ts_str: 时间戳字符串

        Returns:
            datetime: 解析后的时间戳，解析失败返回 None
        """
        if not ts_str:
            return None

        # 清理可能的时区信息
        ts_str = ts_str.split('+')[0].split('-')[0]
        ts_str = ts_str.split('.')[0]  # 移除毫秒

        length = len(ts_str)
        fmt = None

        if length == 8:
            fmt = "%Y%m%d"
        elif length == 10:
            fmt = "%Y%m%d%H"
        elif length == 12:
            fmt = "%Y%m%d%H%M"
        elif length == 14:
            fmt = "%Y%m%d%H%M%S"
        else:
            return None

        try:
            return datetime.strptime(ts_str, fmt)
        except ValueError:
            return None

    def extract_segment(self, raw_message: str, segment_name: str) -> Optional[str]:
        """提取指定名称的段

        Args:
            raw_message: 原始消息
            segment_name: 段名称（如 MSH、PID、OBX）

        Returns:
            str: 段内容，未找到返回 None
        """
        return self._extract_raw_segment(raw_message, segment_name)

    def extract_field(self, segment: str, field_index: int,
                      component: Optional[int] = None) -> Optional[str]:
        """从段中提取字段值

        Args:
            segment: 段内容
            field_index: 字段索引（从1开始，与HL7标准一致）
            component: 可选，提取的组件索引（从1开始）

        Returns:
            str: 字段值
        """
        delimiter = self.delimiters['field']
        fields = segment.split(delimiter)

        # MSH段特殊处理：
        # split后 "MSH|^~\&|HIS|..." -> index 0="MSH", 1="^~\&", 2="HIS", 3=" hospital.com"...
        # MSH-3 (field_index=3) should return index 2 = field_index - 1
        # MSH-4 (field_index=4) should return index 3 = field_index - 1
        # MSH-n should return index n-1
        is_msh = segment.startswith("MSH|")
        if is_msh and field_index > 1:
            field_index -= 1

        if field_index >= len(fields):
            return None

        field_value = fields[field_index].strip()

        if component is not None:
            component_delimiter = self.delimiters['component']
            components = field_value.split(component_delimiter)
            if component > 0 and component <= len(components):
                return components[component - 1]

        # Return the value as-is (even if empty string), only None if index was invalid
        return field_value if field_index < len(fields) else None

    def detect_language_switch(self, raw_message: str) -> Dict[str, Any]:
        """检测消息中的语言切换

        Args:
            raw_message: 原始消息

        Returns:
            Dict: 包含检测结果的字典
        """
        parsed = self.parse_message(raw_message)
        result = {
            "has_language_field": parsed.language is not None,
            "language": parsed.language,
            "potential_switches": [],
            "confidence": 0.0
        }

        # 检查 MSH 段中是否包含多种语言标记
        if "MSH" in parsed.segments:
            for segment_line in parsed.segments["MSH"]:
                # 检查字段中是否包含语言切换模式
                fields = segment_line.split('|')
                for i, field in enumerate(fields):
                    # 常见的中英文切换模式
                    if any(pattern in field for pattern in ['CN:', 'EN:', '[CN]', '[EN]', '中文', 'English']):
                        result["potential_switches"].append({
                            "segment": "MSH",
                            "field_index": i,
                            "value": field
                        })

        # 检查 PID 段中的患者姓名/地址字段（常见语言切换位置）
        if "PID" in parsed.segments:
            for segment_line in parsed.segments["PID"]:
                fields = segment_line.split('|')
                # PID-5 是患者姓名，PID-11 是地址
                for field_idx in [5, 11]:
                    if field_idx < len(fields):
                        field = fields[field_idx]
                        if self._contains_mixed_scripts(field):
                            result["potential_switches"].append({
                                "segment": "PID",
                                "field_index": field_idx,
                                "value": field[:50] + "..." if len(field) > 50 else field
                            })

        if result["potential_switches"]:
            result["confidence"] = min(0.9, len(result["potential_switches"]) * 0.3)

        return result

    def _contains_mixed_scripts(self, text: str) -> bool:
        """检测文本是否包含混合脚本（中文和拉丁字母混合）"""
        has_chinese = bool(re.search(r'[\u4e00-\u9fff]', text))
        has_latin = bool(re.search(r'[a-zA-Z]', text))
        return has_chinese and has_latin

    def extract_all_segments(self, raw_message: str) -> List[str]:
        """提取消息中的所有段名

        Args:
            raw_message: 原始消息

        Returns:
            List[str]: 段名列表
        """
        parsed = self.parse_message(raw_message)
        return list(parsed.segments.keys())

    def _extract_all_fields(self, lines: List[str], encoding_chars: Dict) -> Dict[str, Any]:
        """提取所有字段（扁平化结构）

        Args:
            lines: 消息行列表
            encoding_chars: 编码字符字典

        Returns:
            Dict: 字段字典
        """
        fields = {}
        for line in lines:
            if not line.strip():
                continue
            segment_type = line.split(encoding_chars['field'])[0]
            field_list = line.split(encoding_chars['field'])
            for idx, value in enumerate(field_list):
                key = f"{segment_type}-{idx}"
                fields[key] = value
        return fields

    def get_segment_count(self, raw_message: str, segment_name: str) -> int:
        """获取指定段的数量

        Args:
            raw_message: 原始消息
            segment_name: 段名称

        Returns:
            int: 段数量
        """
        parsed = self.parse_message(raw_message)
        return len(parsed.segments.get(segment_name, []))