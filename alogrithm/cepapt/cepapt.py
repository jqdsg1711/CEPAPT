import csv
import time

# Assuming utils are available externally or defined elsewhere.
# For integration, we keep the imports as is.
from utils.file_utils import save_parking_slots_to_csv
from utils.utils import read_users, read_parking_slots, read_parking_lots

# Define EPSILON since config is not provided
EPSILON = 1e-6  # Assuming a small epsilon value, adjust if needed

# From critical_price.py
def find_critical_price(user, sorted_users):
    """
    使用二分法计算用户的临界价格，使得用户的报价减去 EPSILON 时无法排名第一。
    :param user: 当前拍卖成功的用户
    :param sorted_users: 排序后的用户列表
    :return: 临界价格
    """
    # 初始化二分查找的上下界
    lower_bound = 0  # 最低价格
    upper_bound = user.bid  # 当前用户的出价

    # 定义排序规则（按单位时间支付能力排序）
    def sort_users(users):
        return sorted(users, key=lambda u: u.bid / u.total_time, reverse=True)

    # 定义一个函数，用于判断当前用户是否是排序第一
    def is_first_in_sorted_users(test_bid):
        original_bid = user.bid  # 保存原始 bid 值
        user.bid = test_bid  # 修改为测试 bid 值
        sorted_users_temp = sort_users(sorted_users)  # 按新的 bid 值重新排序
        user.bid = original_bid  # 恢复用户的原始 bid 值
        return sorted_users_temp[0] == user

    # 使用二分法寻找临界值
    while upper_bound - lower_bound >= EPSILON:
        mid = (lower_bound + upper_bound) / 2  # 取上下界的中间值
        if is_first_in_sorted_users(mid):
            upper_bound = mid  # 用户仍然是第一名，抬高下界
        else:
            lower_bound = mid  # 用户不是第一名，降低上界

    # 最终的临界值为 lower_bound
    return round(upper_bound,2)

# From sort_users.py
def sort_users(users):
    """对用户按单位时间支付能力排序（非升序）"""
    return sorted(users, key=lambda u: u.bid / u.total_time, reverse=True)

# From match_destinations.py
def match_destinations(user, parking_lots, parking_slots):
    """
    匹配用户的目的地到停车场和停车位，确保所有目的地匹配成功才分配停车位。
    :param user: 用户对象
    :param parking_lots: 停车场字典，键是 lot_id，值是 ParkingLot 对象
    :param parking_slots: 停车位列表
    :return: 如果成功匹配，返回 [(停车场ID, 停车位ID, 起始时间, 结束时间), ...]；如果失败，返回 None
    """
    temporary_matches = []  # 暂时记录匹配的停车场和停车位
    for destination, (start_time, end_time) in zip(user.destinations, user.destination_times):
        found = False  # 标记当前目的地是否匹配成功
        for lot in parking_lots.values():  # 遍历 ParkingLot 对象
            # 计算停车场到目的地的直线距离
            distance = ((lot.x - destination[0]) ** 2 + (lot.y - destination[1]) ** 2) ** 0.5
            if distance <= user.walk_threshold:
                # 在停车场内寻找符合时间段的空闲停车位
                slot = lot.find_available_slot(start_time, end_time)
                if slot:
                    # 暂时记录匹配结果，但不真正占用停车位
                    temporary_matches.append((lot.lot_id, slot.slot_id, start_time, end_time))
                    found = True
                    break
        if not found:
            # 如果当前目的地匹配失败，则释放之前暂时记录的停车位
            for lot_id, slot_id, start_time, end_time in temporary_matches:
                lot = parking_lots[lot_id]
                slot = next((s for s in lot.slots if s.slot_id == slot_id), None)
                if slot:
                    slot.release(start_time, end_time)  # 释放停车位（还原状态）
            return None  # 返回匹配失败
    # 如果所有目的地都匹配成功，则真正占用停车位
    for lot_id, slot_id, start_time, end_time in temporary_matches:
        lot = parking_lots[lot_id]
        slot = next((s for s in lot.slots if s.slot_id == slot_id), None)
        if slot:
            slot.reserve(start_time, end_time)  # 确认占用停车位
    # 返回成功匹配的停车场和停车位
    return [(lot_id, slot_id, start_time, end_time) for lot_id, slot_id, start_time, end_time in temporary_matches]

# From allocator.py
def allocate_parking(users, parking_lots, parking_slots):
    """
    分配停车位的核心逻辑，清理无法匹配的用户后重新排序再匹配。
    :param users: 用户列表
    :param parking_lots: 停车场列表
    :param parking_slots: 停车位列表
    :return: 分配结果列表
    """
    results = []  # 存储分配结果
    failed_users = []  # 拍卖失败的用户

    for t in range(0, 12):  # 时间单位循环，从0到11
        # 当前时间到达的用户
        arriving_users = [u for u in users if u.arrival_time == t]

        # 合并当前到达用户和上次失败用户
        current_users = arriving_users + failed_users

        # 清理无法匹配的用户
        valid_users = []
        for user in current_users:
            if is_user_matchable(user, parking_lots, parking_slots):
                valid_users.append(user)
            else:
                print(f"User {user.id} cannot be matched to any parking slots and is removed.")
                failed_users.append(user)

        # 对有效用户进行排序（单位时间报价排序）
        sorted_users = sort_users(valid_users)

        # 初始化当前成功匹配的用户和剩余用户
        matched_users = []
        remaining_users = sorted_users.copy()

        # 分配停车资源
        for user in sorted_users:
            matched_slots = match_destinations(user, parking_lots, parking_slots)
            if matched_slots:
                # 如果匹配成功，计算临界价格
                price = find_critical_price(user, remaining_users)

                # 更新停车位的空闲时间
                for lot_id, slot_id, start_time, end_time in matched_slots:
                    lot = parking_lots[lot_id]
                    slot = next((s for s in lot.slots if s.slot_id == slot_id), None)
                    if slot:
                        slot.reserve(start_time, end_time)  # 更新停车位空闲时间

                # 记录成功分配结果
                results.append({
                    "user_id": user.id,
                    "matched_slots": matched_slots,
                    "price": price,
                    "allocated_time": t
                })

                # 从剩余用户列表中移除成功分配的用户
                matched_users.append(user)
                remaining_users.remove(user)
            else:
                # 如果匹配失败，将用户标记为失败
                remaining_users.remove(user)
                failed_users.append(user)
                print(f"User {user.id} failed to win the auction at time {t}.")

        # 重置失败用户列表
        failed_users = [user for user in failed_users if user not in matched_users]

    return results

# Helper Function from allocator.py
def is_user_matchable(user, parking_lots, parking_slots):
    """
    判断用户是否能够匹配到任何停车位。
    :param user: 当前用户
    :param parking_lots: 停车场列表
    :param parking_slots: 停车位列表
    :return: True 如果用户可以匹配到停车位，否则 False
    """
    for p in parking_lots.values():
        for slot in p.slots:
            for free_time in slot.free_times:
                for dest_time in user.destination_times:
                    if free_time[0] <= dest_time[0] and free_time[1] >= dest_time[1]:
                        return True  # 存在一个匹配的停车位和时间段
    return False

# From opat_res.py
def read_csv(file_path):
    """读取 CSV 文件，返回标题和数据行"""
    with open(file_path, mode='r', newline='', encoding='utf-8') as file:
        reader = csv.reader(file)
        header = next(reader)  # 读取标题行
        rows = [row for row in reader]  # 读取所有数据行
    return header, rows

def calculate_statistics(users_file, allocation_file, parking_slots_file, algorithm_name):
    """计算拍卖结果统计数据"""
    # 读取用户数据
    _, user_rows = read_csv(users_file)
    user_data = {row[0]: float(row[5]) for row in user_rows}  # 用字典存储用户ID和对应的出价（如：{"user_1": 250, ...}）
    total_users = len(user_rows)  # 总用户数

    # 读取分配结果
    _, allocation_rows = read_csv(allocation_file)
    successful_users = len(allocation_rows)  # 成功分配的用户数

    # 计算成功分配用户的总出价和总最终支付金额
    total_user_bid = sum(user_data[row[0]] for row in allocation_rows if row[0] in user_data)  # 只统计成功用户的总出价
    total_final_price = sum(float(row[2]) for row in allocation_rows)  # 总最终支付金额

    # 读取停车位数据
    _, parking_rows = read_csv(parking_slots_file)
    total_slots = len(parking_rows)  # 停车位总数
    total_time = 12  # 总时间段
    used_time = 0  # 累计停车位的实际使用时间

    for row in parking_rows:
        free_times = eval(row[2])  # 假设空闲时间段存储为字符串形式的列表
        for start, end in free_times:
            used_time += end - start

    # 车辆利用率
    utilization_rate = (1 - used_time / (total_slots * total_time)) * 100  # 利用率百分比

    # 成功拍卖用户的百分比
    success_rate = (successful_users / total_users) * 100

    # 返回统计数据
    stats = {
        "algorithm": algorithm_name,
        "total_prices": total_final_price,
        "total_bid": total_user_bid,
        "utilization_rate": utilization_rate,
        "success_rate": success_rate,
        "successful_users": successful_users,
        "price_difference": total_user_bid - total_final_price,
        "runtime": 0.0  # Will be set later
    }
    return stats

def write_summary_to_file(stats, summary_file):
    """
    将统计结果写入汇总文件。如果存在相同算法名则覆盖，否则追加。
    :param stats: 统计结果
    :param summary_file: 文件路径
    """
    rows = []
    file_exists = False

    # 如果文件存在，读取现有数据
    try:
        with open(summary_file, mode="r", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            rows = list(reader)
            file_exists = True
    except FileNotFoundError:
        pass

    # 更新或追加行
    updated = False
    for row in rows:
        if row["Algorithm"] == stats["algorithm"]:
            row.update({
                "Successful Users": stats["successful_users"],
                "Success Rate (%)": f"{stats['success_rate']:.2f}",
                "Total User Bid": f"{stats['total_bid']:.2f}",
                "Total Final Price": f"{stats['total_prices']:.2f}",
                "Price Difference": f"{stats['price_difference']:.2f}",
                "Slot Utilization (%)": f"{stats['utilization_rate']:.2f}",
                "RunTime": f"{stats['runtime']:.2f}"
            })
            updated = True
            break

    if not updated:
        rows.append({
            "Algorithm": stats["algorithm"],
            "Successful Users": stats["successful_users"],
            "Success Rate (%)": f"{stats['success_rate']:.2f}",
            "Total User Bid": f"{stats['total_bid']:.2f}",
            "Total Final Price": f"{stats['total_prices']:.2f}",
            "Price Difference": f"{stats['price_difference']:.2f}",
            "Slot Utilization (%)": f"{stats['utilization_rate']:.2f}",
            "RunTime": f"{stats['runtime']:.2f}"
        })

    # 写回文件
    with open(summary_file, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=[
            "Algorithm", "Successful Users", "Success Rate (%)",
            "Total User Bid", "Total Final Price", "Price Difference", "Slot Utilization (%)", "RunTime"
        ])
        writer.writeheader()
        writer.writerows(rows)
    print(f"统计结果已更新到文件：{summary_file}")

# Custom function to run experiments
def run_experiment(scale, exp_type):
    if exp_type == 'one':
        users_file = f"../../data/one/user/users_{scale}.csv"
        parking_lots_file = "../../data/one/parking_lots.csv"
        parking_slots_file = "../../data/one/parking_slots.csv"
        allocation_file = f"../../data/algorithm/OPAT/allocation_results_{scale}.csv"
        saved_parking = f"../../data/algorithm/OPAT/parking_slots_{scale}.csv"
        summary_file = f"../../data/one/summary/summary_{scale}.csv"
        algorithm_name = "CEPAPT"  # Adjust to "CEPAPT" if needed based on context
    elif exp_type == 'two':
        users_file = f"../../data/two/park_{scale}/users.csv"
        parking_lots_file = f"../../data/two/park_{scale}/parking_lots.csv"
        parking_slots_file = f"../../data/two/park_{scale}/parking_slots.csv"
        allocation_file = f"../../data/algorithm/OPAT/allocation_results_park_{scale}.csv"
        saved_parking = f"../../data/algorithm/OPAT/parking_slots_park_{scale}.csv"
        summary_file = f"../../data/two/summary/park_{scale}.csv"
        algorithm_name = "CEPAPT"  # Adjust if needed
    else:
        raise ValueError("Invalid experiment type")

    # Read data
    users = read_users(users_file)
    parking_lots = read_parking_lots(parking_lots_file)
    parking_slots = read_parking_slots(parking_slots_file, parking_lots)

    # Run allocation and measure time
    start_time = time.time()
    results = allocate_parking(users, parking_lots, parking_slots)
    end_time = time.time()
    runtime_ms = (end_time - start_time) * 1000

    # Save parking slots
    save_parking_slots_to_csv(saved_parking, [slot for lot in parking_lots.values() for slot in lot.slots])

    # Save allocation results
    with open(allocation_file, mode="w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["user_id", "matched_slots", "price", "allocated_time"])
        for result in results:
            writer.writerow([result['user_id'], result['matched_slots'], result['price'], result['allocated_time']])

    # Calculate stats
    stats = calculate_statistics(users_file, allocation_file, saved_parking, algorithm_name)
    stats["runtime"] = runtime_ms

    # Write to summary
    write_summary_to_file(stats, summary_file)

    # Output results
    print("Parking allocation results for {} scale {}:".format(exp_type, scale))
    for result in results:
        print(
            f"User {result['user_id']} allocated slots {result['matched_slots']} at price {result['price']} at time {result['allocated_time']}.")
    print(f"Runtime: {runtime_ms} ms")

if __name__ == "__main__":
    # Experiment 1 scales
    exp1_scales = [100, 200, 300, 400, 500, 1000, 2000]
    for scale in exp1_scales:
        run_experiment(scale, 'one')

    # Experiment 2 scales (assuming 1 to 5 as example; adjust based on available data)
    # exp2_scales = [1, 2, 3, 4, 5]  # Example; code had scale=3, so assuming some range
    # for scale in exp2_scales:
    #     run_experiment(scale, 'two')