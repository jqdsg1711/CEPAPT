import csv
import random

from config.config import COORDINATE_MAX, COORDINATE_MIN


def generate_uniform_coordinates(num_parking_lots):
    """
    生成均匀分布的停车场坐标，范围从配置文件中读取。
    :param num_parking_lots: 停车场数量
    :return: 均匀分布的停车场坐标列表
    """
    # 将范围划分成网格
    grid_size = int(num_parking_lots ** 0.5)  # 假设停车场数量接近平方数
    step = (COORDINATE_MAX - COORDINATE_MIN) / (grid_size - 1) if grid_size > 1 else 0

    # 生成网格坐标
    coordinates = []
    for i in range(grid_size):
        for j in range(grid_size):
            if len(coordinates) >= num_parking_lots:
                break
            x = round(COORDINATE_MIN + i * step, 1)
            y = round(COORDINATE_MIN + j * step, 1)
            coordinates.append((x, y))

    # 如果实际停车场数不是平方数，随机选取剩余点
    while len(coordinates) < num_parking_lots:
        x = round(random.uniform(COORDINATE_MIN, COORDINATE_MAX), 1)
        y = round(random.uniform(COORDINATE_MIN, COORDINATE_MAX), 1)
        if (x, y) not in coordinates:  # 避免重复
            coordinates.append((x, y))

    return coordinates


# Generate ParkingLot and ParkingSlot data
def generate_parking_data(parking_file_path, parking_slot_file_path, num_parking_lots, slots_per_lot):
    """生成停车场和停车位数据，并写入到 CSV 文件中"""
    parking_lots = []
    parking_slots = []

    # 使用均匀分布生成停车场坐标
    parking_coordinates = generate_uniform_coordinates(num_parking_lots)

    for i, (x, y) in enumerate(parking_coordinates):
        # Parking lot ID
        lot_id = f"lot_{i + 1}"

        # Generate parking slots for each parking lot
        slots = []
        for j in range(slots_per_lot):
            slot_id = f"{lot_id}_slot_{j + 1}"
            # 每个停车位的空闲时间初始化为 [0, 12]
            free_times = [(0, 12)]  # 固定空闲时间段为 [0, 12]
            slots.append({
                "slot_id": slot_id,
                "free_times": free_times
            })

        # Add parking lot data
        parking_lots.append({
            "lot_id": lot_id,
            "x": x,
            "y": y,
            "capacity": slots_per_lot
        })

        # Add parking slot data
        for slot in slots:
            parking_slots.append({
                "lot_id": lot_id,
                "slot_id": slot["slot_id"],
                "free_times": slot["free_times"]
            })

    # Write parking lot data to CSV
    with open(parking_file_path, mode="w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["lot_id", "x", "y", "capacity"])
        writer.writeheader()
        writer.writerows(parking_lots)

    # Write parking slot data to CSV
    with open(parking_slot_file_path, mode="w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["lot_id", "slot_id", "free_times"])
        writer.writeheader()
        writer.writerows(parking_slots)

    print(f"Generated {num_parking_lots} parking lots with {slots_per_lot} slots each.")
    print(f"Parking lot data saved to {parking_file_path}")
    print(f"Parking slot data saved to {parking_slot_file_path}")


# Main function to generate data
if __name__ == "__main__":

    # Generate parking lot data
    generate_parking_data("../data/two/park_11/parking_lots.csv", "../data/two/park_11/parking_slots.csv", num_parking_lots=11, slots_per_lot=10)
