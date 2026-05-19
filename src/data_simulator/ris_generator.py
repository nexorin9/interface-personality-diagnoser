"""RIS/PACS接口日志生成器 - 生成模拟XML格式的RIS/PACS接口日志"""

import random
import json
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
import xml.etree.ElementTree as ET
from xml.dom import minidom


class RISMessageGenerator:
    """RIS/PACS消息生成器，生成XML格式的模拟放射学信息系统接口日志"""

    def __init__(self, system_id: str = "RIS01", facility: str = "STANDARD_HOSPITAL"):
        self.system_id = system_id
        self.facility = facility
        self.exam_codes = {
            "CT": {"name": "计算机断层扫描", "name_en": "CT Scan", "body_parts": ["头部", "胸部", "腹部", "盆腔"]},
            "MR": {"name": "磁共振成像", "name_en": "MRI", "body_parts": ["头部", "颈椎", "腰椎", "膝关节"]},
            "XR": {"name": "X光片", "name_en": "X-Ray", "body_parts": ["胸部", "腹部", "四肢", "脊柱"]},
            "US": {"name": "超声检查", "name_en": "Ultrasound", "body_parts": ["腹部", "妇科", "产科", "心脏"]},
            "MG": {"name": "乳腺钼靶", "name_en": "Mammography", "body_parts": ["双侧乳腺", "左侧乳腺", "右侧乳腺"]},
            "DF": {"name": "数字透视", "name_en": "Digital Fluoroscopy", "body_parts": ["上消化道", "下消化道"]},
        }
        self.report_status = ["Preliminary", "Final", "Amended", "Cancelled"]
        self.radiologists = ["张医生", "李医生", "王医生", "赵医生", "刘医生"]
        self.radiologists_en = ["Dr. Zhang", "Dr. Li", "Dr. Wang", "Dr. Zhao", "Dr. Liu"]
        self.departments = ["放射科", "内科", "外科", "儿科", "急诊科", "ICU", "妇产科"]
        self.language_codes = ["zh-CN", "en-US", "zh-TW"]

    def _generate_accession_number(self) -> str:
        """生成检查 accession number"""
        now = datetime.now()
        return f"RA{now.strftime('%Y%m%d')}{random.randint(1000, 9999)}"

    def _generate_report_id(self) -> str:
        """生成报告ID"""
        return f"RP{random.randint(100000, 999999)}"

    def _create_xml_element(self, tag: str, text: str = "", attribs: Optional[Dict[str, str]] = None) -> ET.Element:
        """创建XML元素"""
        elem = ET.Element(tag, attribs or {})
        if text:
            elem.text = text
        return elem

    def _prettify_xml(self, elem: ET.Element) -> str:
        """格式化XML为可读字符串"""
        rough_string = ET.tostring(elem, encoding='unicode')
        reparsed = minidom.parseString(rough_string)
        return reparsed.toprettyxml(indent="  ")

    def generate_exam_appointment(self,
                                  patient_id: Optional[str] = None,
                                  exam_code: Optional[str] = None,
                                  body_part: Optional[str] = None,
                                  language_code: Optional[str] = None,
                                  timestamp: Optional[datetime] = None) -> str:
        """生成检查预约日志

        Args:
            patient_id: 患者ID
            exam_code: 检查项目代码
            body_part: 检查部位
            language_code: 语言代码
            timestamp: 时间戳

        Returns:
            XML格式的检查预约消息
        """
        if patient_id is None:
            patient_id = f"P{random.randint(100000, 999999)}"
        if exam_code is None:
            exam_code = random.choice(list(self.exam_codes.keys()))
        if language_code is None:
            language_code = random.choice(self.language_codes)
        if timestamp is None:
            timestamp = datetime.now()

        exam_info = self.exam_codes[exam_code]
        if body_part is None:
            body_part = random.choice(exam_info["body_parts"])

        chinese_names = ["张三", "李四", "王五", "赵六", "钱七", "孙八", "周九", "吴十"]
        english_names = ["Zhang San", "Li Si", "Wang Wu", "Zhao Liu", "Qian Qi"]

        patient_name = random.choice(english_names) if language_code == "en-US" else random.choice(chinese_names)

        root = ET.Element("RadiologyOrder")
        root.set("xmlns", "http://www.ris.org/schemas/order")
        root.set("version", "1.0")

        # Header
        header = ET.SubElement(root, "Header")
        ET.SubElement(header, "MessageType").text = "RAD_ORDER"
        ET.SubElement(header, "MessageID").text = f"RORD{timestamp.strftime('%Y%m%d%H%M%S')}{random.randint(1000, 9999)}"
        ET.SubElement(header, "Timestamp").text = timestamp.strftime("%Y-%m-%d %H:%M:%S")
        ET.SubElement(header, "SendingSystem").text = self.system_id
        ET.SubElement(header, "ReceivingSystem").text = "PACS01"
        ET.SubElement(header, "Facility").text = self.facility
        ET.SubElement(header, "LanguageCode").text = language_code

        # Patient
        patient = ET.SubElement(root, "Patient")
        ET.SubElement(patient, "PatientID").text = patient_id
        ET.SubElement(patient, "PatientName").text = patient_name
        ET.SubElement(patient, "Gender").text = random.choice(["M", "F"])
        ET.SubElement(patient, "BirthDate").text = f"{random.randint(1950, 2010)}-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}"
        ET.SubElement(patient, "Department").text = random.choice(self.departments) if language_code != "en-US" else "General"

        # Order
        order = ET.SubElement(root, "Order")
        ET.SubElement(order, "AccessionNumber").text = self._generate_accession_number()
        ET.SubElement(order, "OrderType").text = exam_info["name"] if language_code != "en-US" else exam_info["name_en"]
        ET.SubElement(order, "ExamCode").text = exam_code
        ET.SubElement(order, "BodyPart").text = body_part
        ET.SubElement(order, "ScheduledTime").text = (timestamp + timedelta(hours=random.randint(1, 48))).strftime("%Y-%m-%d %H:%M:%S")
        ET.SubElement(order, "Priority").text = random.choice(["N", "U", "R"])
        ET.SubElement(order, "ClinicalIndication").text = "常规检查" if language_code == "zh-CN" else "Routine Examination"
        ET.SubElement(order, "OrderingPhysician").text = random.choice(self.radiologists) if language_code != "en-US" else random.choice(self.radiologists_en)

        return self._prettify_xml(root)

    def generate_radiology_report(self,
                                   patient_id: Optional[str] = None,
                                   patient_name: Optional[str] = None,
                                   exam_code: Optional[str] = None,
                                   report_status: Optional[str] = None,
                                   language_code: Optional[str] = None,
                                   timestamp: Optional[datetime] = None) -> str:
        """生成影像报告日志

        Args:
            patient_id: 患者ID
            patient_name: 患者姓名
            exam_code: 检查项目代码
            report_status: 报告状态
            language_code: 语言代码
            timestamp: 时间戳

        Returns:
            XML格式的影像报告消息
        """
        if patient_id is None:
            patient_id = f"P{random.randint(100000, 999999)}"
        if exam_code is None:
            exam_code = random.choice(list(self.exam_codes.keys()))
        if report_status is None:
            report_status = random.choice(self.report_status)
        if language_code is None:
            language_code = random.choice(self.language_codes)
        if timestamp is None:
            timestamp = datetime.now()

        exam_info = self.exam_codes[exam_code]

        chinese_names = ["张三", "李四", "王五", "赵六", "钱七"]
        english_names = ["Zhang San", "Li Si", "Wang Wu", "Zhao Liu", "Qian Qi"]

        if patient_name is None:
            patient_name = random.choice(english_names) if language_code == "en-US" else random.choice(chinese_names)

        accession_number = self._generate_accession_number()

        root = ET.Element("RadiologyReport")
        root.set("xmlns", "http://www.ris.org/schemas/report")
        root.set("version", "1.0")

        # Header
        header = ET.SubElement(root, "Header")
        ET.SubElement(header, "MessageType").text = "RAD_REPORT"
        ET.SubElement(header, "MessageID").text = f"RRPT{timestamp.strftime('%Y%m%d%H%M%S')}{random.randint(1000, 9999)}"
        ET.SubElement(header, "Timestamp").text = timestamp.strftime("%Y-%m-%d %H:%M:%S")
        ET.SubElement(header, "SendingSystem").text = self.system_id
        ET.SubElement(header, "ReceivingSystem").text = "HIS01"
        ET.SubElement(header, "Facility").text = self.facility
        ET.SubElement(header, "LanguageCode").text = language_code

        # Patient
        patient = ET.SubElement(root, "Patient")
        ET.SubElement(patient, "PatientID").text = patient_id
        ET.SubElement(patient, "PatientName").text = patient_name
        ET.SubElement(patient, "Gender").text = random.choice(["M", "F"])
        ET.SubElement(patient, "BirthDate").text = f"{random.randint(1950, 2010)}-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}"

        # Study
        study = ET.SubElement(root, "Study")
        ET.SubElement(study, "AccessionNumber").text = accession_number
        ET.SubElement(study, "ExamCode").text = exam_code
        ET.SubElement(study, "ExamName").text = exam_info["name"] if language_code != "en-US" else exam_info["name_en"]
        ET.SubElement(study, "BodyPart").text = random.choice(exam_info["body_parts"])
        ET.SubElement(study, "StudyDateTime").text = (timestamp - timedelta(hours=random.randint(1, 24))).strftime("%Y-%m-%d %H:%M:%S")

        # Report
        report = ET.SubElement(study, "Report")
        ET.SubElement(report, "ReportID").text = self._generate_report_id()
        ET.SubElement(report, "Status").text = report_status
        ET.SubElement(report, "ReportDateTime").text = timestamp.strftime("%Y-%m-%d %H:%M:%S")

        # Findings - vary based on language
        if language_code == "en-US":
            findings_texts = [
                "No acute cardiopulmonary abnormality. The lungs are clear. The heart is normal in size.",
                "Stable appearance compared to prior study. No significant interval change.",
                "Unremarkable study. No acute findings.",
            ]
        else:
            findings_texts = [
                "未见急性心肺异常。双肺清晰。心脏大小正常。",
                "与前片比较表现稳定。无明显间质改变。",
                "检查未见异常。未发现急性病变。",
            ]

        ET.SubElement(report, "Findings").text = random.choice(findings_texts)

        # Impression
        if language_code == "en-US":
            impression_texts = [
                "No acute abnormality.",
                "Normal study.",
                "Stable findings.",
            ]
        else:
            impression_texts = [
                "未见急性异常。",
                "检查正常。",
                "表现稳定。",
            ]

        ET.SubElement(report, "Impression").text = random.choice(impression_texts)

        # Radiologist
        ET.SubElement(report, "Radiologist").text = random.choice(self.radiologists_en) if language_code == "en-US" else random.choice(self.radiologists)
        ET.SubElement(report, "ReportType").text = "诊断报告" if language_code == "zh-CN" else "Diagnostic Report"

        # Image references
        for i in range(random.randint(1, 5)):
            ET.SubElement(study, "ImageReference").text = f"IMAGE_{accession_number}_{i+1:03d}.dcm"

        return self._prettify_xml(root)

    def inject_data_structure_switch(self, base_message: str, switch_type: str = "namespace") -> str:
        """在消息中注入数据结构切换场景

        Args:
            base_message: 原始XML消息
            switch_type: 切换类型
                - "namespace": 命名空间切换
                - "tag_case": 标签大小写切换
                - "attribute_element": 属性/元素切换

        Returns:
            注入数据结构切换后的消息
        """
        try:
            # Parse and re-serialize with modifications
            if switch_type == "namespace":
                # Some messages use different namespace prefixes
                if "xmlns" in base_message:
                    # Remove namespace for some messages (causes parse differences)
                    if random.random() > 0.5:
                        base_message = base_message.replace(' xmlns="http://www.ris.org/schemas/order"', "")
                        base_message = base_message.replace(' xmlns="http://www.ris.org/schemas/report"', "")
            elif switch_type == "tag_case":
                # Some systems use different tag naming conventions
                if "<Patient>" in base_message and random.random() > 0.5:
                    base_message = base_message.replace("<Patient>", "<patient>")
                    base_message = base_message.replace("</Patient>", "</patient>")
            elif switch_type == "attribute_element":
                # Some systems encode data as attributes vs elements
                if "<Order" in base_message and random.random() > 0.5:
                    # Convert simple elements to attributes pattern (simplified simulation)
                    pass
        except Exception:
            pass

        return base_message

    def generate_batch(self, count: int, time_range_hours: int = 24,
                       structure_switch_ratio: float = 0.3) -> List[Dict[str, Any]]:
        """批量生成RIS/PACS接口日志

        Args:
            count: 生成数量
            time_range_hours: 时间范围（小时）
            structure_switch_ratio: 数据结构切换比例

        Returns:
            包含消息和元数据的字典列表
        """
        results = []
        base_time = datetime.now()

        for i in range(count):
            msg_type = random.choice(["RAD_ORDER", "RAD_REPORT"])

            if msg_type == "RAD_ORDER":
                msg = self.generate_exam_appointment()
            else:
                msg = self.generate_radiology_report()

            # 随机注入数据结构切换
            if random.random() < structure_switch_ratio:
                switch_type = random.choice(["namespace", "tag_case", "attribute_element"])
                msg = self.inject_data_structure_switch(msg, switch_type)

            time_offset = random.uniform(0, time_range_hours * 3600)
            msg_time = base_time - timedelta(seconds=time_offset)

            results.append({
                "message": msg,
                "message_type": msg_type,
                "timestamp": msg_time,
                "system_id": self.system_id,
                "format": "XML"
            })

        return results


if __name__ == "__main__":
    generator = RISMessageGenerator()

    print("=== 检查预约日志示例 ===")
    appointment = generator.generate_exam_appointment(language_code="zh-CN")
    print(appointment)
    print()

    print("=== 影像报告日志示例 ===")
    report = generator.generate_radiology_report(language_code="zh-CN")
    print(report)
    print()

    print("=== 注入数据结构切换后 ===")
    switched = generator.inject_data_structure_switch(report, "namespace")
    print(switched)
    print()

    print("=== 批量生成测试 ===")
    batch = generator.generate_batch(3)
    for item in batch:
        print(f"时间: {item['timestamp']}, 类型: {item['message_type']}, 格式: {item['format']}")