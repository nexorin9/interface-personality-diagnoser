"""LIS接口日志生成器 - 生成模拟JSON格式的LIS接口日志"""

import random
import json
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List


class LISMessageGenerator:
    """LIS消息生成器，生成JSON格式的模拟检验系统接口日志"""

    def __init__(self, system_id: str = "LIS01", facility: str = "STANDARD_HOSPITAL"):
        self.system_id = system_id
        self.facility = facility
        self.test_codes = {
            "CBC": {"name": "全血细胞计数", "name_en": "Complete Blood Count", "unit": "10^9/L", "ref_range": "4.0-10.0"},
            "BMP": {"name": "基本代谢面板", "name_en": "Basic Metabolic Panel", "unit": "mmol/L", "ref_range": "136-145"},
            "LFT": {"name": "肝功能检测", "name_en": "Liver Function Test", "unit": "U/L", "ref_range": "0-40"},
            "UA": {"name": "尿常规", "name_en": "Urinalysis", "unit": "", "ref_range": "阴性"},
            "GLU": {"name": "血糖", "name_en": "Glucose", "unit": "mg/dL", "ref_range": "70-100"},
            "CHOL": {"name": "胆固醇", "name_en": "Cholesterol", "unit": "mg/dL", "ref_range": "<200"},
            "TG": {"name": "甘油三酯", "name_en": "Triglycerides", "unit": "mg/dL", "ref_range": "<150"},
            "Cr": {"name": "肌酐", "name_en": "Creatinine", "unit": "mg/dL", "ref_range": "0.7-1.3"},
            "BUN": {"name": "尿素氮", "name_en": "Blood Urea Nitrogen", "unit": "mg/dL", "ref_range": "7-20"},
        }
        self.departments = ["检验科", "内科", "外科", "儿科", "急诊科", "ICU", "妇产科"]
        self.specimen_types = ["血液", "尿液", "粪便", "脑脊液", "胸水", "腹水"]
        self.language_codes = ["zh-CN", "en-US", "zh-TW"]

    def _generate_header(self, message_type: str, language_code: str = "zh-CN") -> Dict[str, Any]:
        """生成消息头"""
        now = datetime.now()
        return {
            "msg_type": message_type,
            "msg_id": f"LIS{now.strftime('%Y%m%d%H%M%S')}{random.randint(1000, 9999)}",
            "timestamp": now.strftime("%Y-%m-%d %H:%M:%S"),
            "send_system": self.system_id,
            "receive_system": "HIS01",
            "facility": self.facility,
            "language_code": language_code,
            "version": "1.0"
        }

    def _generate_patient_info(self, patient_id: str = None, language_code: str = "zh-CN") -> Dict[str, Any]:
        """生成患者信息"""
        if patient_id is None:
            patient_id = f"P{random.randint(100000, 999999)}"

        chinese_names = ["张三", "李四", "王五", "赵六", "钱七", "孙八", "周九", "吴十"]
        english_names = ["Zhang San", "Li Si", "Wang Wu", "Zhao Liu", "Qian Qi"]

        if language_code == "en-US":
            name = random.choice(english_names)
        else:
            name = random.choice(chinese_names)

        return {
            "patient_id": patient_id,
            "name": name,
            "gender": random.choice(["M", "F"]),
            "birth_date": f"{random.randint(1950, 2010)}-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}",
            "department": random.choice(self.departments)
        }

    def generate_test_order(self,
                            patient_id: Optional[str] = None,
                            test_codes: Optional[List[str]] = None,
                            language_code: Optional[str] = None,
                            timestamp: Optional[datetime] = None) -> str:
        """生成检验申请日志

        Args:
            patient_id: 患者ID
            test_codes: 检验项目代码列表
            language_code: 语言代码
            timestamp: 时间戳

        Returns:
            JSON格式的检验申请消息
        """
        if language_code is None:
            language_code = random.choice(self.language_codes)
        if timestamp is None:
            timestamp = datetime.now()
        if test_codes is None:
            test_codes = random.sample(list(self.test_codes.keys()), random.randint(2, 5))

        order_id = f"ORD{random.randint(100000, 999999)}"
        specimen_type = random.choice(self.specimen_types)

        message = {
            "header": self._generate_header("LAB_ORDER", language_code),
            "patient": self._generate_patient_info(patient_id, language_code),
            "order": {
                "order_id": order_id,
                "order_type": "实验室检验",
                "specimen_type": specimen_type,
                "collection_time": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                "priority": random.choice(["N", "U", "R"]),
                "tests": [
                    {
                        "code": code,
                        "name": self.test_codes[code]["name"] if language_code != "en-US" else self.test_codes[code]["name_en"],
                        "name_en": self.test_codes[code]["name_en"]
                    }
                    for code in test_codes
                ],
                "clinical_diagnosis": "常规检查" if language_code == "zh-CN" else "Routine Examination",
                "ordering_provider": random.choice(["李医生", "王医生", "张医生"]) if language_code == "zh-CN" else random.choice(["Dr. Li", "Dr. Wang"])
            }
        }

        return json.dumps(message, ensure_ascii=False, indent=2)

    def generate_test_result(self,
                            patient_id: Optional[str] = None,
                            patient_name: Optional[str] = None,
                            results: Optional[Dict[str, tuple]] = None,
                            language_code: Optional[str] = None,
                            timestamp: Optional[datetime] = None) -> str:
        """生成检验结果日志

        Args:
            patient_id: 患者ID
            patient_name: 患者姓名
            results: 检验结果字典 {code: (value, unit, ref_range)}
            language_code: 语言代码
            timestamp: 时间戳

        Returns:
            JSON格式的检验结果消息
        """
        if patient_id is None:
            patient_id = f"P{random.randint(100000, 999999)}"
        if language_code is None:
            language_code = random.choice(self.language_codes)
        if timestamp is None:
            timestamp = datetime.now()
        if results is None:
            results = {
                "WBC": ("6.5", "10^9/L", "4.0-10.0"),
                "RBC": ("4.8", "10^12/L", "4.0-5.5"),
                "HGB": ("140", "g/L", "120-160"),
                "PLT": ("220", "10^9/L", "100-300"),
            }

        chinese_names = ["张三", "李四", "王五", "赵六"]
        english_names = ["Zhang San", "Li Si", "Wang Wu", "Zhao Liu"]
        if patient_name is None:
            patient_name = random.choice(english_names) if language_code == "en-US" else random.choice(chinese_names)

        order_id = f"ORD{random.randint(100000, 999999)}"

        message = {
            "header": self._generate_header("LAB_RESULT", language_code),
            "patient": {
                "patient_id": patient_id,
                "name": patient_name,
                "gender": random.choice(["M", "F"]),
                "birth_date": f"{random.randint(1950, 2010)}-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}"
            },
            "order": {
                "order_id": order_id,
                "specimen_type": random.choice(self.specimen_types),
                "collection_time": (timestamp - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S"),
                "result_time": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                "department": random.choice(self.departments)
            },
            "results": [
                {
                    "code": code,
                    "name": self.test_codes.get(code, {}).get("name", code) if language_code != "en-US" else self.test_codes.get(code, {}).get("name_en", code),
                    "value": value,
                    "unit": unit,
                    "reference_range": ref_range,
                    "flag": self._interpret_result_flag(float(value.split("-")[0] if "-" in str(value) else value), code)
                }
                for code, (value, unit, ref_range) in results.items()
            ],
            "lab_info": {
                "technician": random.choice(["检验师A", "检验师B"]) if language_code == "zh-CN" else random.choice(["Tech A", "Tech B"]),
                "instrument": f"LIS-ANALYZER-{random.randint(1, 5)}",
                "method": "自动化分析"
            }
        }

        return json.dumps(message, ensure_ascii=False, indent=2)

    def _interpret_result_flag(self, value: float, test_code: str) -> str:
        """解释结果标志"""
        if test_code == "WBC":
            if value < 4.0:
                return "L"
            elif value > 10.0:
                return "H"
        elif test_code == "GLU":
            if value < 70:
                return "L"
            elif value > 100:
                return "H"
        return "N"

    def inject_format_inconsistency(self, base_message: str, inconsistency_type: str = "field_name") -> str:
        """在消息中注入格式不一致场景

        Args:
            base_message: 原始JSON消息
            inconsistency_type: 不一致类型
                - "field_name": 字段名切换（中英文）
                - "nested_structure": 嵌套结构切换
                - "value_format": 数值格式切换

        Returns:
            注入格式不一致后的消息
        """
        try:
            msg_dict = json.loads(base_message)
        except json.JSONDecodeError:
            return base_message

        if inconsistency_type == "field_name":
            # 模拟某些接口使用英文字段名，某些使用中文
            if "patient" in msg_dict and "name" in msg_dict["patient"]:
                # 将部分字段名改为英文格式
                msg_dict["patient"]["patientName"] = msg_dict["patient"].pop("name")
            if "order" in msg_dict and "order_id" in msg_dict["order"]:
                msg_dict["order"]["orderId"] = msg_dict["order"].pop("order_id")

        elif inconsistency_type == "nested_structure":
            # 模拟嵌套结构不一致
            if "results" in msg_dict and len(msg_dict["results"]) > 0:
                first_result = msg_dict["results"][0]
                if "value" in first_result:
                    # 有时value是字符串，有时是对象
                    if random.random() > 0.5:
                        try:
                            val = float(first_result["value"].split("-")[0].replace(" ", ""))
                            first_result["value"] = {"numeric": val, "formatted": first_result["value"]}
                        except (ValueError, IndexError):
                            pass

        elif inconsistency_type == "value_format":
            # 模拟数值格式不一致
            if "results" in msg_dict:
                for result in msg_dict["results"]:
                    if "value" in result and isinstance(result["value"], str):
                        # 有时用科学计数法，有时用小数
                        try:
                            val = float(result["value"].split("-")[0].replace(" ", ""))
                            if random.random() > 0.5:
                                result["value"] = f"{val:.2e}"
                            else:
                                result["value"] = str(val)
                        except ValueError:
                            pass

        return json.dumps(msg_dict, ensure_ascii=False, indent=2)

    def generate_batch(self, count: int, time_range_hours: int = 24,
                      format_inconsistency_ratio: float = 0.3) -> List[Dict[str, Any]]:
        """批量生成LIS接口日志

        Args:
            count: 生成数量
            time_range_hours: 时间范围（小时）
            format_inconsistency_ratio: 格式不一致比例

        Returns:
            包含消息和元数据的字典列表
        """
        results = []
        base_time = datetime.now()

        for i in range(count):
            msg_type = random.choice(["LAB_ORDER", "LAB_RESULT"])

            if msg_type == "LAB_ORDER":
                msg = self.generate_test_order()
            else:
                msg = self.generate_test_result()

            # 随机注入格式不一致
            if random.random() < format_inconsistency_ratio:
                inconsistency_type = random.choice(["field_name", "nested_structure", "value_format"])
                msg = self.inject_format_inconsistency(msg, inconsistency_type)

            time_offset = random.uniform(0, time_range_hours * 3600)
            msg_time = base_time - timedelta(seconds=time_offset)

            results.append({
                "message": msg,
                "message_type": msg_type,
                "timestamp": msg_time,
                "system_id": self.system_id,
                "format": "JSON"
            })

        return results


if __name__ == "__main__":
    generator = LISMessageGenerator()

    print("=== 检验申请日志示例 ===")
    order = generator.generate_test_order(language_code="zh-CN")
    print(order)
    print()

    print("=== 检验结果日志示例 ===")
    result = generator.generate_test_result(language_code="zh-CN")
    print(result)
    print()

    print("=== 注入格式不一致后 ===")
    inconsistent = generator.inject_format_inconsistency(result, "field_name")
    print(inconsistent)
    print()

    print("=== 批量生成测试 ===")
    batch = generator.generate_batch(3)
    for item in batch:
        print(f"时间: {item['timestamp']}, 类型: {item['message_type']}, 格式: {item['format']}")