"""基础消息解析器 - 定义统一的消息解析接口"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from datetime import datetime


@dataclass
class ParsedMessage:
    """解析后的消息结构"""
    raw_content: str
    format_type: str
    message_type: Optional[str] = None
    timestamp: Optional[datetime] = None
    language: Optional[str] = None
    headers: Dict[str, Any] = field(default_factory=dict)
    segments: Dict[str, List[str]] = field(default_factory=dict)
    fields: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "raw_content": self.raw_content,
            "format_type": self.format_type,
            "message_type": self.message_type,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "language": self.language,
            "headers": self.headers,
            "segments": self.segments,
            "fields": self.fields,
            "metadata": self.metadata,
        }


class MessageParser(ABC):
    """消息解析器基类，定义统一的解析接口"""

    def __init__(self):
        self.supported_formats: List[str] = []

    @abstractmethod
    def parse_message(self, raw_message: str) -> ParsedMessage:
        """解析消息

        Args:
            raw_message: 原始消息字符串

        Returns:
            ParsedMessage: 解析后的消息对象
        """
        pass

    def extract_header(self, raw_message: str) -> Dict[str, Any]:
        """提取消息头信息

        Args:
            raw_message: 原始消息

        Returns:
            Dict: 头部字段字典
        """
        parsed = self.parse_message(raw_message)
        return parsed.headers

    def extract_timestamp(self, raw_message: str) -> Optional[datetime]:
        """提取时间戳

        Args:
            raw_message: 原始消息

        Returns:
            datetime: 消息时间戳
        """
        parsed = self.parse_message(raw_message)
        return parsed.timestamp

    def extract_language(self, raw_message: str) -> Optional[str]:
        """提取语言标记

        Args:
            raw_message: 原始消息

        Returns:
            str: 语言代码
        """
        parsed = self.parse_message(raw_message)
        return parsed.language

    def validate_message(self, raw_message: str) -> bool:
        """验证消息格式是否有效

        Args:
            raw_message: 原始消息

        Returns:
            bool: 是否有效
        """
        try:
            self.parse_message(raw_message)
            return True
        except Exception:
            return False

    def get_supported_formats(self) -> List[str]:
        """获取支持的格式类型"""
        return self.supported_formats

    def _extract_raw_segment(self, raw_message: str, segment_name: str) -> Optional[str]:
        """从消息中提取原始段

        Args:
            raw_message: 原始消息
            segment_name: 段名称（如MSH、PID）

        Returns:
            str: 段内容，未找到返回None
        """
        lines = raw_message.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        for line in lines:
            if line.startswith(f"{segment_name}|"):
                return line
        return None

    def _extract_field_value(self, segment: str, field_index: int, delimiter: str = "|") -> Optional[str]:
        """从段中提取字段值

        Args:
            segment: 段内容
            field_index: 字段索引（从1开始）
            delimiter: 分隔符

        Returns:
            str: 字段值
        """
        parts = segment.split(delimiter)
        if 0 <= field_index < len(parts):
            return parts[field_index]
        return None