import csv
import time
import pulp
import math

# Utils from utils.utils (assuming read_users, read_parking_lots, read_parking_slots)
def read_users(file_path):
    users = []
    with open(file_path, mode="r") as file:
        reader = csv.DictReader(file)
        for row in reader:
            # Parse user data (adapt based on your User class or dict structure)
            user = {
                "id": row["id"],
                "arrival_time": float(row["arrival_time"]),
                "destinations": eval(row["destinations"]),  # List of tuples
                "destination_times": eval(row["destination_times"]),  # List of tuples
                "total_time": float(row["total_time"]),
                "bid": float(row["bid"]),
                "walk_threshold": float(row["walk_threshold"])
            }
            users.append(user)  # Assuming users are dicts; adjust if class
    return users

def read_parking_lots(file_path):
    parking_lots = {}
    with open(file_path, mode="r") as file:
        reader = csv.DictReader(file)
        for row in reader:
            parking_lots[row["lot_id"]] = {
                "lot_id": row["lot_id"],
                "x": float(row["x"]),
                "y": float(row["y"]),
                "capacity": int(row["capacity"]),
                "slots": []  # To be populated later
            }
    return parking_lots

def read_parking_slots(file_path, parking_lots):
    with open(file_path, mode="r") as file:
        reader = csv.DictReader(file)
        for row in reader:
            lot_id = row["lot_id"]
            if lot_id in parking_lots:
                parking_lots[lot_id]["slots"].append({
                    "slot_id": row["slot_id"],
                    "free_times": eval(row["free_times"])  # List of tuples
                })
    return parking_lots  # Return updated parking_lots with slots

# LP Solver from lp_solver.py
def solve_lp(users, parking_lots, parking_slots):
    problem = pulp.LpProblem("Parking_Allocation", pulp.LpMaximize)

    # Decision variables
    x = pulp.LpVariable.dicts(
        "x",
        [(i["id"], j, p["lot_id"], m["slot_id"]) for i in users
         for j in range(len(i["destinations"]))
         for p in parking_lots.values()
         for m in p["slots"]],
        cat="Binary"
    )
    z = pulp.LpVariable.dicts("z", [i["id"] for i in users], cat="Binary")

    # Objective
    problem += pulp.lpSum([i["bid"] * z[i["id"]] for i in users]), "Total_Revenue"

    # Constraints (adapted for dict users/parking)
    # User completion constraints
    for i in users:
        problem += z[i["id"]] <= pulp.lpSum([
            x[i["id"], j, p["lot_id"], m["slot_id"]]
            for j in range(len(i["destinations"]))
            for p in parking_lots.values()
            for m in p["slots"]
        ]) / len(i["destinations"])

        for j in range(len(i["destinations"])):
            problem += z[i["id"]] <= pulp.lpSum([
                x[i["id"], j, p["lot_id"], m["slot_id"]]
                for p in parking_lots.values()
                for m in p["slots"]
            ])

    # Slot usage constraints
    for p in parking_lots.values():
        for m in p["slots"]:
            for t in range(12):  # Assuming 24-hour range
                problem += pulp.lpSum([
                    x[i["id"], j, p["lot_id"], m["slot_id"]]
                    for i in users
                    for j in range(len(i["destinations"]))
                    if t >= i["destination_times"][j][0] and t < i["destination_times"][j][1]
                ]) <= 1

    # User time uniqueness
    for i in users:
        for j, (start_time, end_time) in enumerate(i["destination_times"]):
            for t in range(start_time, end_time):
                problem += pulp.lpSum([
                    x[i["id"], j, p["lot_id"], m["slot_id"]]
                    for p in parking_lots.values()
                    for m in p["slots"]
                ]) <= 1

    # Time segment availability
    for i in users:
        for j, (start_time, end_time) in enumerate(i["destination_times"]):
            for p in parking_lots.values():
                for m in p["slots"]:
                    if not any(start_time >= f_start and end_time <= f_end for f_start, f_end in m["free_times"]):
                        problem += x[i["id"], j, p["lot_id"], m["slot_id"]] == 0

    # Walking distance
    for i in users:
        for j, destination in enumerate(i["destinations"]):
            for p in parking_lots.values():
                distance = math.sqrt((p["x"] - destination[0]) ** 2 + (p["y"] - destination[1]) ** 2)
                if distance > i["walk_threshold"]:
                    for m in p["slots"]:
                        problem += x[i["id"], j, p["lot_id"], m["slot_id"]] == 0

    # Solve
    problem.solve()

    allocation = {i["id"]: pulp.value(z[i["id"]]) for i in users}
    total_revenue = pulp.value(problem.objective)

    detailed_allocation = {}
    for i in users:
        detailed_allocation[i["id"]] = []
        if allocation[i["id"]]:
            for j in range(len(i["destinations"])):
                for p in parking_lots.values():
                    for m in p["slots"]:
                        if pulp.value(x[i["id"], j, p["lot_id"], m["slot_id"]]) > 0.5:
                            detailed_allocation[i["id"]].append({
                                "lot_id": p["lot_id"],
                                "slot_id": m["slot_id"],
                                "time_range": i["destination_times"][j]
                            })

    return total_revenue, allocation, detailed_allocation

# VCG Solver from vcg_solver.py
def solve_vcg_allocation(users, parking_lots, parking_slots):
    total_revenue_with_all_users, allocation_with_all_users, detailed_allocation = solve_lp(users, parking_lots, parking_slots)

    results = []

    for user in users:
        remaining_users = [u for u in users if u["id"] != user["id"]]
        total_revenue_without_user, _, _ = solve_lp(remaining_users, parking_lots, parking_slots)

        if allocation_with_all_users[user["id"]] == 1:
            payment = total_revenue_without_user - (total_revenue_with_all_users - user["bid"])
        else:
            payment = 0

        results.append({
            "user_id": user["id"],
            "allocated": allocation_with_all_users[user["id"]],
            "price": max(payment, 0),
            "bid": user["bid"],
            "detailed_allocation": detailed_allocation[user["id"]]
        })

    return results

def summarize_allocation_results(results):
    summary = []
    for result in results:
        if result["allocated"] == 1:
            summary.append({
                "user_id": result["user_id"],
                "price": result["price"],
                "bid": result["bid"],
                "allocation_details": result["detailed_allocation"]
            })
    return summary

# Summary functions from cplex_res.py
def read_parking_capacity(file_path):
    total_time_slots = 0
    with open(file_path, mode="r") as file:
        reader = csv.DictReader(file)
        for row in reader:
            free_times = eval(row["free_times"])
            for start, end in free_times:
                total_time_slots += (end - start)
    return total_time_slots

def get_total_users_count(users_file):
    with open(users_file, mode="r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        total_users_count = len(list(reader))
    return total_users_count

def summarize_successful_allocation(algorithm_name, allocation_file, parking_slots_file, total_users_count, runtime):
    total_users = 0
    total_bids = 0.0
    total_prices = 0.0
    used_time_slots = 0

    with open(allocation_file, mode="r") as file:
        reader = csv.DictReader(file)
        for row in reader:
            total_users += 1
            bid = float(row["bid"])
            price = float(row["price"])
            total_bids += bid
            total_prices += price

            allocation_details = eval(row["allocation_details"])
            for detail in allocation_details:
                time_range = detail["time_range"]
                used_time_slots += time_range[1] - time_range[0]

    total_time_capacity = read_parking_capacity(parking_slots_file)

    utilization_rate = (used_time_slots / total_time_capacity) * 100 if total_time_capacity > 0 else 0

    success_rate = (total_users / total_users_count) * 100 if total_users_count > 0 else 0

    return {
        "algorithm": algorithm_name,
        "successful_users": total_users,
        "total_bids": total_bids,
        "total_prices": total_prices,
        "price_difference": total_bids - total_prices,
        "utilization_rate": utilization_rate,
        "success_rate": success_rate,
        "runtime": runtime,
    }

def update_or_append_summary(file_path, stats):
    rows = []
    try:
        with open(file_path, mode="r", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            rows = list(reader)
    except FileNotFoundError:
        pass

    updated = False
    for row in rows:
        if row["Algorithm"] == stats["algorithm"]:
            row.update({
                "Successful Users": stats["successful_users"],
                "Success Rate (%)": f"{stats['success_rate']:.2f}",
                "Total User Bid": f"{stats['total_bids']:.2f}",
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
            "Total User Bid": f"{stats['total_bids']:.2f}",
            "Total Final Price": f"{stats['total_prices']:.2f}",
            "Price Difference": f"{stats['price_difference']:.2f}",
            "Slot Utilization (%)": f"{stats['utilization_rate']:.2f}",
            "RunTime": f"{stats['runtime']:.2f}"
        })

    with open(file_path, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=[
            "Algorithm", "Successful Users", "Success Rate (%)",
            "Total User Bid", "Total Final Price", "Price Difference", "Slot Utilization (%)", "RunTime"
        ])
        writer.writeheader()
        writer.writerows(rows)

# Main OPAPT function
def run_opapt(users_file, parking_lots_file, parking_slots_file, allocation_summary_file, summary_file, algorithm_name="OPAPT"):
    parking_lots = read_parking_lots(parking_lots_file)
    parking_slots = read_parking_slots(parking_slots_file, parking_lots)
    users = read_users(users_file)

    total_users_count = len(users)

    start_time = time.time()

    results = solve_vcg_allocation(users, parking_lots, parking_slots)

    runtime_ms = (time.time() - start_time) * 1000

    successful_allocations = summarize_allocation_results(results)

    with open(allocation_summary_file, mode="w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["user_id", "price", "bid", "allocation_details"])
        for allocation in successful_allocations:
            writer.writerow([allocation["user_id"], allocation["price"], allocation["bid"], allocation["allocation_details"]])

    stats = summarize_successful_allocation(algorithm_name, allocation_summary_file, parking_slots_file, total_users_count, runtime_ms)

    update_or_append_summary(summary_file, stats)

    print(f"OPAPT executed for {users_file}. Runtime: {runtime_ms:.2f} ms")
def run_experiments():
    # 实验2的不同配置
    park_numbers = [3, 5, 7, 9, 11]
    # 对每种配置运行实验
    for park_number in park_numbers:
        exp2 = {
            "users_file": f"../../data/two/park_{park_number}/users.csv",
            "parking_lots_file": f"../../data/two/park_{park_number}/parking_lots.csv",
            "parking_slots_file": f"../../data/two/park_{park_number}/parking_slots.csv",
            "allocation_summary_file": f"../../data/algorithm/cplex/allocation_summary_exp2_park_{park_number}.csv",
            "summary_file": f"../../data/two/summary/park_{park_number}.csv",
            "algorithm_name": f"OPAPT"
        }

        # 运行每个实验
        run_opapt(**exp2)
        print(f"实验 park_{park_number} 完成")
def run_experiments1():
    uer_numbers = [100,200,300,400,500]
    for user_number in uer_numbers:
        exp1 = {
            "users_file": f"../../data/one/user/users_{user_number}.csv",
            "parking_lots_file": "../../data/one/parking_lots.csv",
            "parking_slots_file": "../../data/one/parking_slots.csv",
            "allocation_summary_file": f"../../data/algorithm/cplex/allocation_summary_exp1.csv",
            "summary_file": f"../../data/one/summary/summary_{user_number}.csv",
            "algorithm_name": f"OPAPT"
        }
        # 运行每个实验
        run_opapt(**exp1)
        print(f"实验 park_{user_number} 完成")
# Experiment configurationsZ
if __name__ == "__main__":
    # # Experiment 1 configuration
    # exp1 = {
    #     "users_file": "../../data/one/user/users_100.csv",
    #     "parking_lots_file": "../../data/one/parking_lots.csv",
    #     "parking_slots_file": "../../data/one/parking_slots.csv",
    #     "allocation_summary_file": "../../data/algorithm/cplex/allocation_summary_exp1.csv",
    #     "summary_file": "../../data/one/summary/summary_exp1.csv",
    #     "algorithm_name": "OPAPT_Exp1"
    # }
    #
    # # Experiment 2 configuration
    # exp2 = {
    #     "users_file": "../../data/two/park_11/users.csv",
    #     "parking_lots_file": "../../data/two/park_11/parking_lots.csv",
    #     "parking_slots_file": "../../data/two/park_11/parking_slots.csv",
    #     "allocation_summary_file": "../../data/algorithm/cplex/allocation_summary_exp2.csv",
    #     "summary_file": "../../data/two/summary/park_11.csv",
    #     "algorithm_name": "OPAPT"
    # }

    # Run experiments
    # run_opapt(**exp1)
    # run_opapt(**exp2)
    run_experiments1()