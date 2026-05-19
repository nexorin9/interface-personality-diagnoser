"""解析器工厂 - 根据消息格式自动选择解析器"""

from typing import Optional, Dict, List

from .base import MessageParser, ParsedMessage
from .hl7_parser import HL7Parser
from .xml_parser import XMLParser
from .json_parser import JSONParser


class ParserFactory:
    """解析器工厂，根据消息格式自动选择解析器"""

    def __init__(self):
        self._parsers: Dict[str, MessageParser] = {}
        self._initialized = False
        self._init_parsers()

    def _init_parsers(self):
        """初始化所有解析器"""
        self._parsers = {
            'HL7': HL7Parser(),
            'HL7v2': HL7Parser(),
            'HL7v2.x': HL7Parser(),
            'JSON': JSONParser(),
            'json': JSONParser(),
            'XML': XMLParser(),
            'RIS': XMLParser(),
            'PACS': XMLParser(),
        }
        self._initialized = True

    def detect_format(self, raw_message: str) -> str:
        """自动检测消息格式

        Args:
            raw_message: 原始消息字符串

        Returns:
            str: 检测到的格式类型（HL7v2.x, JSON, XML）
        """
        if not raw_message or not raw_message.strip():
            return 'UNKNOWN'

        message = raw_message.strip()

        # 检测 HL7 v2.x 格式
        # HL7 消息通常以 MSH| 开头
        if self._is_hl7_format(message):
            return 'HL7v2.x'

        # 检测 JSON 格式
        if self._is_json_format(message):
            return 'JSON'

        # 检测 XML 格式
        if self._is_xml_format(message):
            return 'XML'

        return 'UNKNOWN'

    def _is_hl7_format(self, message: str) -> bool:
        """检测是否为 HL7 格式

        Args:
            message: 原始消息

        Returns:
            bool: 是否为 HL7 格式
        """
        lines = message.split('\n')
        if not lines:
            return False

        first_line = lines[0].strip()

        # HL7 消息特征：
        # 1. 以 MSH| 开头
        # 2. 包含标准 HL7 字段分隔符 |
        # 3. MSH-3 到 MSH-7 包含编码字符 ^~\&
        if first_line.startswith('MSH|'):
            return True

        # 可能是以 \r\n 分隔的 HL7 消息
        if first_line.startswith('MSH\r'):
            return True

        # 检查是否包含 HL7 特征字段
        if '|' in message and ('MSH' in message[:100] or 'PID' in message[:100] or 'OBR' in message[:100]):
            # 进一步验证：MSH 段应该在开头
            first_segment = message.split('\n')[0] if '\n' in message else message.split('\r')[0]
            if '|' in first_segment[:50]:
                return True

        return False

    def _is_json_format(self, message: str) -> bool:
        """检测是否为 JSON 格式

        Args:
            message: 原始消息

        Returns:
            bool: 是否为 JSON 格式
        """
        trimmed = message.strip()
        return (trimmed.startswith('{') and trimmed.endswith('}')) or \
               (trimmed.startswith('[') and trimmed.endswith(']'))

    def _is_xml_format(self, message: str) -> bool:
        """检测是否为 XML 格式

        Args:
            message: 原始消息

        Returns:
            bool: 是否为 XML 格式
        """
        trimmed = message.strip()
        return trimmed.startswith('<') and trimmed.endswith('>')

    def get_parser(self, format_type: Optional[str] = None, raw_message: Optional[str] = None) -> MessageParser:
        """获取对应格式的解析器

        Args:
            format_type: 格式类型（如 HL7v2.x, JSON, XML）
            raw_message: 原始消息（可从中自动检测格式）

        Returns:
            MessageParser: 对应的解析器实例

        Raises:
            ValueError: 当格式无法识别时
        """
        # 如果提供了 raw_message，自动检测格式
        if raw_message is not None and (format_type is None or format_type == 'UNKNOWN'):
            format_type = self.detect_format(raw_message)

        if format_type is None:
            raise ValueError("必须提供 format_type 或 raw_message")

        parser = self._parsers.get(format_type)
        if parser is None:
            raise ValueError(f"不支持的格式类型: {format_type}")

        return parser

    def parse(self, raw_message: str, format_type: Optional[str] = None) -> ParsedMessage:
        """解析消息，自动路由到正确解析器

        Args:
            raw_message: 原始消息字符串
            format_type: 可选，指定格式类型

        Returns:
            ParsedMessage: 解析后的消息对象

        Raises:
            ValueError: 当格式无法识别时
        """
        # 自动检测格式
        detected_format = format_type if format_type else self.detect_format(raw_message)

        if detected_format == 'UNKNOWN':
            raise ValueError("无法识别消息格式，请手动指定 format_type")

        parser = self.get_parser(detected_format)
        return parser.parse_message(raw_message)

    def get_supported_formats(self) -> List[str]:
        """获取所有支持的格式类型

        Returns:
            List[str]: 支持的格式列表
        """
        return list(self._parsers.keys())

    def register_parser(self, format_type: str, parser: MessageParser):
        """注册自定义解析器

        Args:
            format_type: 格式类型
            parser: 解析器实例
        """
        self._parsers[format_type] = parser