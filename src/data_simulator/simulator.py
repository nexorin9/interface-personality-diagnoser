"""数据模拟模块入口 - 汇总三个生成器，支持批量生成混合接口日志"""

from .his_generator import HISMessageGenerator
from .lis_generator import LISMessageGenerator
from .ris_generator import RISMessageGenerator
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional


class InterfaceSimulator:
    """统一接口模拟器，汇总HIS/LIS/RIS生成器"""

    def __init__(self, facility: str = "STANDARD_HOSPITAL"):
        self.facility = facility
        self.his_generator = HISMessageGenerator(system_id="HIS01", facility=facility)
        self.lis_generator = LISMessageGenerator(system_id="LIS01", facility=facility)
        self.ris_generator = RISMessageGenerator(system_id="RIS01", facility=facility)

    def generate_batch(self,
                       count: int,
                       time_range_hours: int = 24,
                       his_ratio: float = 0.4,
                       lis_ratio: float = 0.35,
                       ris_ratio: float = 0.25,
                       language_switch_ratio: float = 0.3,
                       timestamp_drift_ratio: float = 0.2,
                       format_inconsistency_ratio: float = 0.3,
                       structure_switch_ratio: float = 0.3) -> List[Dict[str, Any]]:
        """批量生成混合接口日志

        Args:
            count: 总生成数量
            time_range_hours: 时间范围（小时）
            his_ratio: HIS日志占比
            lis_ratio: LIS日志占比
            ris_ratio: RIS日志占比
            language_switch_ratio: 语言切换比例（HIS）
            timestamp_drift_ratio: 时间戳漂移比例（HIS）
            format_inconsistency_ratio: 格式不一致比例（LIS）
            structure_switch_ratio: 数据结构切换比例（RIS）

        Returns:
            包含消息和元数据的字典列表
        """
        results = []
        base_time = datetime.now()

        his_count = int(count * his_ratio)
        lis_count = int(count * lis_ratio)
        ris_count = int(count * ris_ratio)

        # Generate HIS logs
        for i in range(his_count):
            from random import random as rand
            import random
            msg_type = random.choice(self.his_generator.message_types)

            if "ADT" in msg_type:
                msg = self.his_generator.generate_admission_log()
            elif "ORM" in msg_type:
                msg = self.his_generator.generate_order_log()
            else:
                msg = self.his_generator.generate_result_log()

            if rand() < language_switch_ratio:
                msg = self.his_generator.inject_language_switch(msg)

            if rand() < timestamp_drift_ratio:
                drift = random.randint(30, 300)
                direction = random.choice(["forward", "backward"])
                msg = self.his_generator.inject_timestamp_drift(msg, drift, direction)

            time_offset = random.uniform(0, time_range_hours * 3600)
            msg_time = base_time - timedelta(seconds=time_offset)

            results.append({
                "message": msg,
                "message_type": msg_type,
                "timestamp": msg_time,
                "system_id": self.his_generator.system_id,
                "format": "HL7 v2.x"
            })

        # Generate LIS logs
        for i in range(lis_count):
            from random import random as rand
            import random
            msg_type = random.choice(["LAB_ORDER", "LAB_RESULT"])

            if msg_type == "LAB_ORDER":
                msg = self.lis_generator.generate_test_order()
            else:
                msg = self.lis_generator.generate_test_result()

            if rand() < format_inconsistency_ratio:
                inconsistency_type = random.choice(["field_name", "nested_structure", "value_format"])
                msg = self.lis_generator.inject_format_inconsistency(msg, inconsistency_type)

            time_offset = random.uniform(0, time_range_hours * 3600)
            msg_time = base_time - timedelta(seconds=time_offset)

            results.append({
                "message": msg,
                "message_type": msg_type,
                "timestamp": msg_time,
                "system_id": self.lis_generator.system_id,
                "format": "JSON"
            })

        # Generate RIS logs
        for i in range(ris_count):
            from random import random as rand
            import random
            msg_type = random.choice(["RAD_ORDER", "RAD_REPORT"])

            if msg_type == "RAD_ORDER":
                msg = self.ris_generator.generate_exam_appointment()
            else:
                msg = self.ris_generator.generate_radiology_report()

            if rand() < structure_switch_ratio:
                switch_type = random.choice(["namespace", "tag_case", "attribute_element"])
                msg = self.ris_generator.inject_data_structure_switch(msg, switch_type)

            time_offset = random.uniform(0, time_range_hours * 3600)
            msg_time = base_time - timedelta(seconds=time_offset)

            results.append({
                "message": msg,
                "message_type": msg_type,
                "timestamp": msg_time,
                "system_id": self.ris_generator.system_id,
                "format": "XML"
            })

        # Sort by timestamp
        results.sort(key=lambda x: x["timestamp"])
        return results

    def generate_night_shift(self,
                             count: int = 100,
                             night_start: int = 22,
                             night_end: int = 6) -> List[Dict[str, Any]]:
        """专门生成夜间高峰期日志（模拟夜间高峰期的人格分裂现象）

        Args:
            count: 生成数量
            night_start: 夜间开始时间（小时）
            night_end: 夜间结束时间（小时）

        Returns:
            包含消息和元数据的字典列表
        """
        from random import random as rand
        import random
        results = []
        base_time = datetime.now()

        for i in range(count):
            # Calculate a random time within night shift
            night_duration = (24 - night_start) + night_end
            seconds_offset = random.uniform(0, night_duration * 3600)

            # Map to night hours (22:00 to 06:00)
            hour_offset = seconds_offset / 3600
            if hour_offset < (24 - night_start):
                msg_hour = night_start + hour_offset
            else:
                msg_hour = hour_offset - (24 - night_start)

            msg_time = base_time - timedelta(seconds=seconds_offset)

            # Generate from random system
            system_choice = random.choice(["HIS", "LIS", "RIS"])

            if system_choice == "HIS":
                msg_type = random.choice(self.his_generator.message_types)
                if "ADT" in msg_type:
                    msg = self.his_generator.generate_admission_log()
                elif "ORM" in msg_type:
                    msg = self.his_generator.generate_order_log()
                else:
                    msg = self.his_generator.generate_result_log()

                # Higher language switch rate at night
                if rand() < 0.5:
                    msg = self.his_generator.inject_language_switch(msg)
                # Higher timestamp drift at night
                if rand() < 0.4:
                    drift = random.randint(60, 600)
                    direction = random.choice(["forward", "backward"])
                    msg = self.his_generator.inject_timestamp_drift(msg, drift, direction)

                results.append({
                    "message": msg,
                    "message_type": msg_type,
                    "timestamp": msg_time,
                    "system_id": self.his_generator.system_id,
                    "format": "HL7 v2.x"
                })

            elif system_choice == "LIS":
                msg_type = random.choice(["LAB_ORDER", "LAB_RESULT"])
                if msg_type == "LAB_ORDER":
                    msg = self.lis_generator.generate_test_order()
                else:
                    msg = self.lis_generator.generate_test_result()

                # Higher format inconsistency at night
                if rand() < 0.5:
                    inconsistency_type = random.choice(["field_name", "nested_structure", "value_format"])
                    msg = self.lis_generator.inject_format_inconsistency(msg, inconsistency_type)

                results.append({
                    "message": msg,
                    "message_type": msg_type,
                    "timestamp": msg_time,
                    "system_id": self.lis_generator.system_id,
                    "format": "JSON"
                })

            else:  # RIS
                msg_type = random.choice(["RAD_ORDER", "RAD_REPORT"])
                if msg_type == "RAD_ORDER":
                    msg = self.ris_generator.generate_exam_appointment()
                else:
                    msg = self.ris_generator.generate_radiology_report()

                # Higher structure switch at night
                if rand() < 0.5:
                    switch_type = random.choice(["namespace", "tag_case", "attribute_element"])
                    msg = self.ris_generator.inject_data_structure_switch(msg, switch_type)

                results.append({
                    "message": msg,
                    "message_type": msg_type,
                    "timestamp": msg_time,
                    "system_id": self.ris_generator.system_id,
                    "format": "XML"
                })

        results.sort(key=lambda x: x["timestamp"])
        return results

    def get_stats(self, logs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """获取日志统计信息

        Args:
            logs: 日志列表

        Returns:
            统计信息字典
        """
        from collections import Counter

        formats = Counter(log["format"] for log in logs)
        systems = Counter(log["system_id"] for log in logs)
        msg_types = Counter(log["message_type"] for log in logs)

        return {
            "total_count": len(logs),
            "by_format": dict(formats),
            "by_system": dict(systems),
            "by_message_type": dict(msg_types),
            "time_range": {
                "start": min(log["timestamp"] for log in logs) if logs else None,
                "end": max(log["timestamp"] for log in logs) if logs else None
            }
        }


if __name__ == "__main__":
    simulator = InterfaceSimulator()

    print("=== 批量生成测试 ===")
    batch = simulator.generate_batch(20, time_range_hours=24)
    stats = simulator.get_stats(batch)
    print(f"总数量: {stats['total_count']}")
    print(f"按格式: {stats['by_format']}")
    print(f"按系统: {stats['by_system']}")
    print()

    print("=== 夜间高峰期测试 ===")
    night_batch = simulator.generate_night_shift(30)
    night_stats = simulator.get_stats(night_batch)
    print(f"总数量: {night_stats['total_count']}")
    print(f"按格式: {night_stats['by_format']}")
    print(f"按系统: {night_stats['by_system']}")