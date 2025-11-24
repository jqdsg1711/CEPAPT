from utils.file_utils import read_csv, write_csv
from entity.user import User
from entity.parking_lot import ParkingLot, ParkingSlot


def read_users(file_path):
    """从CSV文件中读取用户数据并返回 User 对象列表"""
    users = []
    try:
        _, rows = read_csv(file_path)
        for row in rows:
            user = User(
                id=row[0],
                arrival_time=int(row[1]),
                destinations=eval(row[2]),  # 将字符串形式的坐标转换为列表
                destination_times=eval(row[3]),  # 将字符串形式的时间段转换为列表
                total_time=int(row[4]),  # 将字符串形式的 total_time 转换为整数
                bid=int(row[5]),
                walk_threshold=float(row[6])
            )
            users.append(user)
    except FileNotFoundError:
        print(f"Error: User data file not found at {file_path}.")
    except Exception as e:
        print(f"Error reading user data: {e}")
    return users


def read_parking_lots(file_path):
    """从CSV文件中读取停车场数据并返回停车场字典"""
    parking_lots = {}
    try:
        _, rows = read_csv(file_path)
        for row in rows:
            lot_id = row[0]
            x = float(row[1])
            y = float(row[2])
            capacity = int(row[3])
            parking_lots[lot_id] = ParkingLot(lot_id, x, y, capacity)
    except FileNotFoundError:
        print(f"Error: Parking lot data file not found at {file_path}.")
    except Exception as e:
        print(f"Error reading parking lot data: {e}")
    return parking_lots


def read_parking_slots(file_path, parking_lots):
    """从 CSV 文件中读取停车位数据并为每个停车场添加停车位"""
    try:
        _, rows = read_csv(file_path)
        for row in rows:
            lot_id = row[0]
            slot_id = row[1]
            free_times = eval(row[2])  # 转换为列表形式
            slot = ParkingSlot(lot_id, slot_id, free_times)
            if lot_id in parking_lots:
                parking_lots[lot_id].add_slot(slot)
    except FileNotFoundError:
        print(f"Error: Parking slot data file not found at {file_path}.")
    except Exception as e:
        print(f"Error reading parking slot data: {e}")


def save_results(results, file_path):
    """将分配结果保存到CSV文件"""
    try:
        header = ["user_id", "matched_slots", "price", "allocated_time"]
        rows = [
            [result['user_id'], result['matched_slots'], result['price'], result['allocated_time']]
            for result in results
        ]
        write_csv(file_path, header, rows)
        print(f"Results successfully saved to {file_path}.")
    except Exception as e:
        print(f"Error saving results: {e}")
