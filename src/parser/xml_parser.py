"""XML 格式消息解析器"""

from datetime import datetime
from typing import Optional, Dict, List, Any
import xml.etree.ElementTree as ET
import re

from .base import MessageParser, ParsedMessage


class XMLParser(MessageParser):
    """XML 格式消息解析器，用于解析 RIS/PACS 等系统的 XML 消息"""

    def __init__(self):
        super().__init__()
        self.supported_formats = ["XML", "RIS", "PACS"]

    def parse_message(self, raw_message: str) -> ParsedMessage:
        """解析 XML 消息

        Args:
            raw_message: 原始 XML 消息字符串

        Returns:
            ParsedMessage: 解析后的消息对象
        """
        headers = {}
        message_type = None
        timestamp = None
        language = None
        segments = {}
        fields = {}

        try:
            # 尝试解析 XML
            root = ET.fromstring(raw_message)

            # 提取命名空间信息
            namespace = self._extract_namespace(root)

            # 提取消息类型（通常在根元素的某个子元素中）
            message_type = self._extract_message_type(root, namespace)

            # 提取时间戳
            timestamp = self._extract_timestamp(root, namespace)

            # 提取语言信息
            language = self._extract_language(root, namespace)

            # 将 XML 转换为节列表
            segments = self._element_to_segments(root, namespace)

            # 提取关键字段
            fields = self._extract_fields(root, namespace)

            headers = {
                "namespace": namespace,
                "root_tag": root.tag,
                "message_type": message_type
            }

        except ET.ParseError as e:
            # XML 解析错误，记录但不崩溃
            headers = {"parse_error": str(e)}
            segments = {"_parse_error": [raw_message[:500]]}

        return ParsedMessage(
            raw_content=raw_message,
            format_type="XML",
            message_type=message_type,
            timestamp=timestamp,
            language=language,
            headers=headers,
            segments=segments,
            fields=fields,
            metadata={
                "namespace": self._get_namespace(root) if 'root' in dir() else None,
                "segment_count": len(segments)
            }
        )

    def _extract_namespace(self, element: ET.Element) -> Optional[str]:
        """提取命名空间

        Args:
            element: XML 根元素

        Returns:
            str: 命名空间 URI
        """
        tag = element.tag
        if tag.startswith('{'):
            return tag[1:tag.index('}')]
        return None

    def _get_namespace(self, element: ET.Element) -> Optional[str]:
        """获取元素命名空间"""
        return self._extract_namespace(element)

    def _extract_message_type(self, root: ET.Element, namespace: Optional[str]) -> Optional[str]:
        """提取消息类型

        Args:
            root: XML 根元素
            namespace: 命名空间

        Returns:
            str: 消息类型
        """
        # 常见的消息类型路径
        paths = [
            './/MessageType',
            './/messageType',
            './/msgType',
            './/Type',
            './/type',
            './/WorkType',
            './/StudyType',
        ]

        for path in paths:
            elem = self._find_element(root, path, namespace)
            if elem is not None and elem.text:
                return elem.text.strip()

        # 尝试从根标签推断
        root_tag = root.tag
        if '}' in root_tag:
            root_tag = root_tag.split('}')[1]
        return root_tag

    def _extract_timestamp(self, root: ET.Element, namespace: Optional[str]) -> Optional[datetime]:
        """提取时间戳

        Args:
            root: XML 根元素
            namespace: 命名空间

        Returns:
            datetime: 时间戳
        """
        # 先尝试同时获取日期和时间（组合优先）
        date_elem = self._find_element(root, './/StudyDate', namespace)
        time_elem = self._find_element(root, './/StudyTime', namespace)

        if date_elem is not None and date_elem.text:
            date_str = date_elem.text.strip()
            time_str = time_elem.text.strip() if time_elem is not None and time_elem.text else "000000"
            combined = date_str + time_str
            ts = self._parse_xml_timestamp(combined)
            if ts:
                return ts
            # 如果组合失败，尝试只解析日期
            ts = self._parse_xml_timestamp(date_str)
            if ts:
                return ts

        # 常见的时间戳字段路径（单独时间戳）
        paths = [
            './/PerformedDateTime',
            './/CreationDateTime',
            './/DateTime',
            './/datetime',
            './/timestamp',
            './/AccessionNumber',
            './/Date',
            './/Time',
        ]

        for path in paths:
            elem = self._find_element(root, path, namespace)
            if elem is not None and elem.text:
                ts = self._parse_xml_timestamp(elem.text.strip())
                if ts:
                    return ts

        return None

    def _parse_xml_timestamp(self, ts_str: str) -> Optional[datetime]:
        """解析 XML 时间戳格式

        支持格式：
        - YYYYMMDD
        - YYYYMMDDHHmm
        - YYYYMMDDHHmmss
        - YYYY-MM-DD
        - YYYY-MM-DDTHH:MM:SS
        - YYYY-MM-DDTHH:MM:SS.SSS

        Args:
            ts_str: 时间戳字符串

        Returns:
            datetime: 解析后的时间戳
        """
        if not ts_str:
            return None

        # 清理
        ts_str = ts_str.replace('T', '').replace(':', '').replace('-', '')

        # 移除毫秒和时区
        ts_str = ts_str.split('.')[0]
        ts_str = ts_str.split('+')[0]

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
            # 尝试其他常见格式
            try:
                # 可能是 YYYY-MM-DD
                if '-' in ts_str[:10]:
                    for f in ["%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"]:
                        try:
                            return datetime.strptime(ts_str[:19], f)
                        except ValueError:
                            continue
            except:
                pass
            return None

        try:
            return datetime.strptime(ts_str, fmt)
        except ValueError:
            return None

    def _extract_language(self, root: ET.Element, namespace: Optional[str]) -> Optional[str]:
        """提取语言信息

        Args:
            root: XML 根元素
            namespace: 命名空间

        Returns:
            str: 语言代码
        """
        # 常见的语言字段路径
        paths = [
            './/LanguageCode',
            './/Language',
            './/language',
            './/lang',
            './/xml:lang',
        ]

        for path in paths:
            elem = self._find_element(root, path, namespace)
            if elem is not None and elem.text:
                lang = elem.text.strip()
                if lang:
                    return lang

        return None

    def _find_element(self, root: ET.Element, path: str, namespace: Optional[str]) -> Optional[ET.Element]:
        """查找元素，支持命名空间

        Args:
            root: XML 根元素
            path: XPath 路径
            namespace: 命名空间

        Returns:
            Element: 找到的元素
        """
        if namespace:
            # 处理命名空间
            ns_map = {'ns': namespace}
            try:
                return root.find(path, ns_map)
            except:
                pass

        # 直接查找
        try:
            return root.find(path)
        except:
            return None

    def _element_to_segments(self, root: ET.Element, namespace: Optional[str]) -> Dict[str, List[str]]:
        """将 XML 元素转换为节字典

        Args:
            root: XML 根元素
            namespace: 命名空间

        Returns:
            Dict: 节名字典
        """
        segments = {}

        def serialize_element(elem: ET.Element, path: str = "") -> str:
            """递归序列化元素为类似 HL7 的段格式"""
            tag = elem.tag.split('}')[-1] if '}' in elem.tag else elem.tag
            current_path = f"{path}/{tag}" if path else tag

            result = [current_path]

            for child in elem:
                child_tag = child.tag.split('}')[-1] if '}' in child.tag else child.tag
                if child.text and child.text.strip():
                    result.append(f"{child_tag}:{child.text.strip()}")
                result.extend(serialize_element(child, current_path))

            return result

        # 收集顶层元素作为段
        for elem in root:
            tag = elem.tag.split('}')[-1] if '}' in elem.tag else elem.tag
            if tag not in segments:
                segments[tag] = []

            # 序列化该元素
            lines = serialize_element(elem)
            segments[tag].append('\n'.join(lines))

        # 添加根元素信息
        root_tag = root.tag.split('}')[-1] if '}' in root.tag else root.tag
        if root_tag not in segments:
            segments[root_tag] = []
        segments[root_tag].insert(0, f"ROOT:{root_tag}")

        return segments

    def _extract_fields(self, root: ET.Element, namespace: Optional[str]) -> Dict[str, Any]:
        """提取所有字段

        Args:
            root: XML 根元素
            namespace: 命名空间

        Returns:
            Dict: 字段字典
        """
        fields = {}

        def extract_recursive(elem: ET.Element, prefix: str = ""):
            tag = elem.tag.split('}')[-1] if '}' in elem.tag else elem.tag
            key = f"{prefix}/{tag}" if prefix else tag

            if elem.text and elem.text.strip():
                fields[key] = elem.text.strip()

            for child in elem:
                extract_recursive(child, key)

        extract_recursive(root)
        return fields

    def detect_namespace_switch(self, raw_message: str) -> Dict[str, Any]:
        """检测 XML 命名空间切换

        检测同一消息中是否出现多个命名空间

        Args:
            raw_message: 原始 XML 消息

        Returns:
            Dict: 检测结果
        """
        result = {
            "has_namespace_switch": False,
            "namespaces": [],
            "confidence": 0.0
        }

        try:
            root = ET.fromstring(raw_message)
            namespaces = set()

            # 递归收集所有命名空间
            def collect_namespaces(elem: ET.Element):
                if elem.tag.startswith('{'):
                    ns = elem.tag[1:elem.tag.index('}')]
                    namespaces.add(ns)
                for child in elem:
                    collect_namespaces(child)

            collect_namespaces(root)
            result["namespaces"] = list(namespaces)
            result["has_namespace_switch"] = len(namespaces) > 1

            if len(namespaces) > 1:
                result["confidence"] = min(0.9, len(namespaces) * 0.3)

        except ET.ParseError:
            pass

        return result

    def extract_element(self, raw_message: str, xpath: str) -> Optional[str]:
        """使用 XPath 提取元素值

        Args:
            raw_message: 原始 XML 消息
            xpath: XPath 表达式

        Returns:
            str: 元素值，未找到返回 None
        """
        try:
            root = ET.fromstring(raw_message)
            namespace = self._extract_namespace(root)

            if namespace:
                ns_map = {'ns': namespace}
                elem = root.find(xpath, ns_map)
            else:
                elem = root.find(xpath)

            if elem is not None and elem.text:
                return elem.text.strip()
        except ET.ParseError:
            pass

        return None

    def extract_all_elements(self, raw_message: str, xpath: str) -> List[str]:
        """使用 XPath 提取所有匹配元素

        Args:
            raw_message: 原始 XML 消息
            xpath: XPath 表达式

        Returns:
            List[str]: 元素值列表
        """
        values = []
        try:
            root = ET.fromstring(raw_message)
            namespace = self._extract_namespace(root)

            if namespace:
                ns_map = {'ns': namespace}
                elems = root.findall(xpath, ns_map)
            else:
                elems = root.findall(xpath)

            for elem in elems:
                if elem.text and elem.text.strip():
                    values.append(elem.text.strip())
        except ET.ParseError:
            pass

        return values