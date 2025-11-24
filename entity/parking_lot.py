from entity.parking_slot import ParkingSlot
from utils.file_utils import read_csv

class ParkingLot:
    """停车场类，包含多个停车位"""

    def __init__(self, lot_id, x, y, capacity):
        self.lot_id = lot_id  # 停车场 ID
        self.x = x  # 停车场的 x 坐标
        self.y = y  # 停车场的 y 坐标
        self.capacity = capacity  # 停车场的容量
        self.slots = []  # 用于存储该停车场的所有停车位

    def add_slot(self, slot):
        """添加一个停车位到停车场"""
        self.slots.append(slot)

    def find_available_slot(self, start_time, end_time):
        """寻找满足指定时间段的空闲停车位"""
        for slot in self.slots:
            if slot.is_available(start_time, end_time):
                return slot  # 返回第一个满足条件的停车位
        return None  # 没有找到空闲停车位

    def load_slots_from_csv(self, csv_path):
        """从 CSV 文件中加载停车位信息并添加到停车场"""
        header, rows = read_csv(csv_path)
        for row in rows:
            if row[0] == self.lot_id:  # 检查是否属于当前停车场
                slot_id = row[1]
                free_times = eval(row[2])  # 将字符串形式的时间段转换为列表
                slot = ParkingSlot(self.lot_id, slot_id, free_times)
                self.add_slot(slot)
