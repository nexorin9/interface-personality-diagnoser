"""HIS接口日志生成器 - 生成模拟HL7 v2.x格式的HIS接口日志"""

import random
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List


class HISMessageGenerator:
    """HIS消息生成器，生成HL7 v2.x格式的模拟接口日志"""

    def __init__(self, system_id: str = "HIS01", facility: str = "STANDARD_HOSPITAL"):
        self.system_id = system_id
        self.facility = facility
        self.message_types = ["ADT^A01", "ADT^A02", "ADT^A03", "ORM^O01", "ORR^O02", "ORU^R01"]
        self.language_codes = ["zh-CN", "en-US", "zh-TW"]
        self.departments = ["内科", "外科", "儿科", "妇产科", "急诊科", "ICU", "心内科", "神经科"]

    def _generate_msh_segment(self, message_type: str, language_code: str = "zh-CN", encoding_chars: str = r"^~\&") -> str:
        """生成MSH消息头段"""
        now = datetime.now()
        msh_fields = [
            "MSH",
            encoding_chars,
            self.facility,
            self.system_id,
            self.facility,
            self.system_id,
            now.strftime("%Y%m%d%H%M%S"),
            "",
            message_type,
            f"{now.strftime('%Y%m%d%H%M%S')}{random.randint(1000, 9999)}",
            "P",
            "2.5",
            language_code,
        ]
        return "|".join(msh_fields)

    def _generate_pid_segment(self, patient_id: str, name: str, gender: str = "M") -> str:
        """生成PID患者标识段"""
        now = datetime.now()
        pid_fields = [
            "PID",
            "1",
            patient_id,
            "",
            patient_id,
            name,
            "",
            "",
            gender,
            now.strftime("%Y%m%d"),
            "",
            "",
            "",
            "",
            "",
            "",
            ""
        ]
        return "|".join(pid_fields)

    def _generate_pv1_segment(self, patient_class: str = "I", department: str = "内科") -> str:
        """生成PV1患者访问段"""
        pv1_fields = [
            "PV1",
            "1",
            patient_class,
            "",
            "",
            department,
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            ""
        ]
        return "|".join(pv1_fields)

    def _generate_obr_segment(self, order_id: str, test_code: str) -> str:
        """生成OBR检查申请段"""
        now = datetime.now()
        obr_fields = [
            "OBR",
            "1",
            order_id,
            "",
            test_code,
            "",
            "",
            now.strftime("%Y%m%d%H%M%S"),
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            ""
        ]
        return "|".join(obr_fields)

    def _generate_obx_segment(self, test_code: str, value: str, units: str = "", ref_range: str = "") -> str:
        """生成OBX观察结果段"""
        now = datetime.now()
        obx_fields = [
            "OBX",
            "1",
            "NM",
            test_code,
            "",
            value,
            units,
            ref_range,
            "",
            "",
            "F",
            now.strftime("%Y%m%d%H%M%S")
        ]
        return "|".join(obx_fields)

    def generate_admission_log(self,
                               patient_id: Optional[str] = None,
                               patient_name: Optional[str] = None,
                               language_code: Optional[str] = None,
                               timestamp: Optional[datetime] = None) -> str:
        """生成患者入院日志（ADT^A01）"""
        if patient_id is None:
            patient_id = f"P{random.randint(100000, 999999)}"
        if patient_name is None:
            chinese_names = ["张三", "李四", "王五", "赵六", "钱七", "孙八", "周九", "吴十"]
            english_names = ["Zhang San", "Li Si", "Wang Wu", "Zhao Liu", "Qian Qi"]
            if language_code == "en-US":
                patient_name = random.choice(english_names)
            else:
                patient_name = random.choice(chinese_names)

        if language_code is None:
            language_code = random.choice(self.language_codes)
        if timestamp is None:
            timestamp = datetime.now()

        message_type = "ADT^A01"
        segments = [
            self._generate_msh_segment(message_type, language_code),
            self._generate_pid_segment(patient_id, patient_name, random.choice(["M", "F"])),
            self._generate_pv1_segment(patient_class="I", department=random.choice(self.departments))
        ]
        return "\r".join(segments)

    def generate_order_log(self,
                           patient_id: Optional[str] = None,
                           order_items: Optional[List[str]] = None,
                           language_code: Optional[str] = None,
                           timestamp: Optional[datetime] = None) -> str:
        """生成医嘱日志（ORM^O01）"""
        if patient_id is None:
            patient_id = f"P{random.randint(100000, 999999)}"
        if order_items is None:
            order_items = ["CBC", "BMP", "LFT", "UA", "GLU", "CHOL"]
        if language_code is None:
            language_code = random.choice(self.language_codes)
        if timestamp is None:
            timestamp = datetime.now()

        message_type = "ORM^O01"
        patient_name = random.choice(["张三", "李四", "王五"]) if language_code != "en-US" else random.choice(["Zhang San", "Li Si"])

        segments = [
            self._generate_msh_segment(message_type, language_code),
            self._generate_pid_segment(patient_id, patient_name),
        ]

        for i, item in enumerate(order_items[:5]):
            order_id = f"OR{random.randint(10000, 99999)}"
            segments.append(self._generate_obr_segment(order_id, item))

        return "\r".join(segments)

    def generate_result_log(self,
                           patient_id: Optional[str] = None,
                           patient_name: Optional[str] = None,
                           results: Optional[Dict[str, tuple]] = None,
                           language_code: Optional[str] = None,
                           timestamp: Optional[datetime] = None) -> str:
        """生成检查结果日志（ORU^R01）"""
        if patient_id is None:
            patient_id = f"P{random.randint(100000, 999999)}"
        if patient_name is None:
            chinese_names = ["张三", "李四", "王五", "赵六"]
            english_names = ["Zhang San", "Li Si", "Wang Wu"]
            if language_code == "en-US":
                patient_name = random.choice(english_names)
            else:
                patient_name = random.choice(chinese_names)

        if results is None:
            results = {
                "WBC": ("6.5", "10^9/L", "4.0-10.0"),
                "RBC": ("4.8", "10^12/L", "4.0-5.5"),
                "HGB": ("140", "g/L", "120-160"),
                "PLT": ("220", "10^9/L", "100-300"),
            }

        if language_code is None:
            language_code = random.choice(self.language_codes)
        if timestamp is None:
            timestamp = datetime.now()

        message_type = "ORU^R01"
        segments = [
            self._generate_msh_segment(message_type, language_code),
            self._generate_pid_segment(patient_id, patient_name),
        ]

        order_id = f"OR{random.randint(10000, 99999)}"
        segments.append(self._generate_obr_segment(order_id, "CBC"))

        for i, (code, (value, units, ref_range)) in enumerate(results.items()):
            segments.append(self._generate_obx_segment(code, value, units, ref_range))

        return "\r".join(segments)

    def inject_language_switch(self, base_message: str, switch_position: int = 20) -> str:
        """在消息中注入语言切换场景

        Args:
            base_message: 原始HL7消息
            switch_position: 切换位置（字符索引）
        """
        lines = base_message.split("\r")
        if not lines:
            return base_message

        msh_line = lines[0]
        parts = msh_line.split("|")
        if len(parts) > 12:
            current_lang = parts[12] if parts[12] else "zh-CN"
            new_lang = "en-US" if current_lang == "zh-CN" else "zh-CN"
            parts[12] = new_lang
            lines[0] = "|".join(parts)
        else:
            while len(parts) < 13:
                parts.append("")
            parts[12] = "en-US" if parts[12] == "zh-CN" else "zh-CN"
            lines[0] = "|".join(parts)

        return "\r".join(lines)

    def inject_timestamp_drift(self,
                             base_message: str,
                             drift_seconds: int = 0,
                             drift_direction: str = "forward") -> str:
        """在消息中注入时间戳漂移场景

        Args:
            base_message: 原始HL7消息
            drift_seconds: 漂移秒数
            drift_direction: 漂移方向 ("forward" 或 "backward")
        """
        lines = base_message.split("\r")
        if not lines:
            return base_message

        msh_line = lines[0]
        parts = msh_line.split("|")

        if len(parts) > 6 and parts[6]:
            try:
                current_ts = datetime.strptime(parts[6], "%Y%m%d%H%M%S")
            except ValueError:
                return base_message

            if drift_direction == "backward":
                new_ts = current_ts - timedelta(seconds=abs(drift_seconds))
            else:
                new_ts = current_ts + timedelta(seconds=abs(drift_seconds))

            parts[6] = new_ts.strftime("%Y%m%d%H%M%S")
            lines[0] = "|".join(parts)

        return "\r".join(lines)

    def generate_batch(self, count: int, time_range_hours: int = 24,
                       language_switch_ratio: float = 0.3,
                       timestamp_drift_ratio: float = 0.2) -> List[Dict[str, Any]]:
        """批量生成HIS接口日志

        Args:
            count: 生成数量
            time_range_hours: 时间范围（小时）
            language_switch_ratio: 语言切换比例
            timestamp_drift_ratio: 时间戳漂移比例

        Returns:
            包含消息和元数据的字典列表
        """
        results = []
        base_time = datetime.now()

        for i in range(count):
            msg_type = random.choice(self.message_types)

            if "ADT" in msg_type:
                msg = self.generate_admission_log()
            elif "ORM" in msg_type:
                msg = self.generate_order_log()
            else:
                msg = self.generate_result_log()

            if random.random() < language_switch_ratio:
                msg = self.inject_language_switch(msg)

            if random.random() < timestamp_drift_ratio:
                drift = random.randint(30, 300)
                direction = random.choice(["forward", "backward"])
                msg = self.inject_timestamp_drift(msg, drift, direction)

            time_offset = random.uniform(0, time_range_hours * 3600)
            msg_time = base_time - timedelta(seconds=time_offset)

            results.append({
                "message": msg,
                "message_type": msg_type,
                "timestamp": msg_time,
                "system_id": self.system_id,
                "format": "HL7 v2.x"
            })

        return results


if __name__ == "__main__":
    generator = HISMessageGenerator()

    print("=== 入院日志示例 ===")
    admission = generator.generate_admission_log(language_code="zh-CN")
    print(admission)
    print()

    print("=== 注入语言切换后 ===")
    switched = generator.inject_language_switch(admission)
    print(switched)
    print()

    print("=== 批量生成测试 ===")
    batch = generator.generate_batch(3)
    for item in batch:
        print(f"时间: {item['timestamp']}, 类型: {item['message_type']}, 语言切换: {'是' if len(item['message'].split(chr(13))) > 0 else '否'}")