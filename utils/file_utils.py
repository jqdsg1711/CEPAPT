# file_utils.py
import csv


def read_csv(file_path):
    """通用的 CSV 读取函数，返回标题和数据行"""
    with open(file_path, mode='r', newline='') as file:
        reader = csv.reader(file)
        header = next(reader)  # 读取标题行
        rows = [row for row in reader]  # 读取所有数据行
    return header, rows


def write_csv(file_path, header, rows):
    """通用的 CSV 写入函数"""
    with open(file_path, mode='w', newline='') as file:
        writer = csv.writer(file)
        if header:
            writer.writerow(header)  # 写入标题行
        writer.writerows(rows)  # 写入数据行

def save_parking_slots_to_csv(file_path, parking_slots):
    """将更新后的停车位信息写回到 CSV 文件"""
    with open(file_path, mode="w", newline="") as file:
        writer = csv.writer(file)
        # 写入表头
        writer.writerow(["lot_id", "slot_id", "free_times"])
        # 写入数据
        for slot in parking_slots:
            writer.writerow([slot.lot_id, slot.slot_id, slot.free_times])