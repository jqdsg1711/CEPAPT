import csv
import random
from math import sqrt

from config.config import COORDINATE_MAX, COORDINATE_MIN


# Helper function: Generate uniformly distributed coordinates
def generate_uniform_coordinates(num_points, grid_size):
    coords = []
    step = (COORDINATE_MAX - COORDINATE_MIN) / grid_size

    for i in range(grid_size):
        for j in range(grid_size):
            if len(coords) >= num_points:
                break
            x = round(COORDINATE_MIN + step * i + random.uniform(0, step), 1)
            y = round(COORDINATE_MIN + step * j + random.uniform(0, step), 1)
            coords.append((x, y))

    return coords[:num_points]


# Helper function: Generate random non-overlapping time intervals
def generate_non_overlapping_intervals(num_intervals, start=0, end=12):
    intervals = []
    available_time = list(range(start, end))

    while len(intervals) < num_intervals:
        if len(available_time) < 2:
            break

        start_time = random.choice(available_time[:-1])
        end_time = random.choice([t for t in available_time if t > start_time])
        if not any(start_time < e and end_time > s for s, e in intervals):
            intervals.append((start_time, end_time))

        available_time = [t for t in available_time if t >= end_time]

    return sorted(intervals)


# Ensure destinations are within walking distance of parking lots
def filter_destinations_within_threshold(destinations, parking_lots, walk_threshold):
    valid_destinations = []
    for dest in destinations:
        if any(
            sqrt((dest[0] - lot["x"]) ** 2 + (dest[1] - lot["y"]) ** 2) <= walk_threshold
            for lot in parking_lots
        ):
            valid_destinations.append(dest)
    return valid_destinations


# Read parking lots from CSV file
def read_parking_lots(file_path):
    parking_lots = []
    with open(file_path, mode="r") as file:
        reader = csv.DictReader(file)
        for row in reader:
            parking_lots.append({"id": row["lot_id"], "x": float(row["x"]), "y": float(row["y"])})
    return parking_lots


# Generate user data
def generate_users_with_uniform_coordinates_and_threshold(file_path, num_users, parking_lots, max_destinations_per_user=3):
    users = []
    total_destinations = num_users * max_destinations_per_user * 2
    grid_size = int(total_destinations ** 0.5) + 1
    uniform_coords = generate_uniform_coordinates(num_points=total_destinations, grid_size=grid_size)

    while len(users) < num_users:
        # 如果坐标不足，生成更多坐标
        if len(uniform_coords) < max_destinations_per_user:
            additional_coords = generate_uniform_coordinates(num_points=total_destinations, grid_size=grid_size)
            uniform_coords.extend(additional_coords)
            print("Added more coordinates to satisfy user generation.")

        user_id = f"user_{len(users) + 1}"
        prob = random.random()
        num_destinations = 2 if prob < 0.8 else (1 if prob < 0.9 else 3)

        destinations = [uniform_coords.pop(0) for _ in range(num_destinations)]
        walk_threshold = random.choice([0.05, 0.1, 0.3, 0.5])

        # Ensure destinations are valid
        valid_destinations = filter_destinations_within_threshold(destinations, parking_lots, walk_threshold)
        if len(valid_destinations) != num_destinations:
            continue

        destination_times = generate_non_overlapping_intervals(num_destinations, start=0, end=12)
        if len(destination_times) != num_destinations:
            continue

        total_time = sum(end - start for start, end in destination_times)
        earliest_demand_time = min(start for start, end in destination_times)

        # Assign arrival_time earlier than earliest_demand_time
        arrival_time = random.randint(0, min(earliest_demand_time - 1, 12)) if earliest_demand_time > 0 else 0

        # Calculate diff for urgency
        diff = earliest_demand_time - arrival_time if earliest_demand_time > arrival_time else 0.1  # Avoid division by zero

        # Urgency factor: higher if arrival is close to earliest demand (more urgent)
        urgency_factor = 1 + 1 / (diff + 0.1)

        # Peak factor: assuming peak hours 7-9, multiplier if any overlap
        peak_factor = 1.2 if any(start < 9 and end > 7 for start, end in destination_times) else 1.0

        # Income/time value variation: normal distribution around 1
        income_factor = random.gauss(1, 0.2)

        # Alternatives factor: higher walk_threshold means more alternatives, lower willingness to pay
        alt_factor = 1.25 - walk_threshold

        # Base price per hour
        base_price = 20

        # Bid calculation: base * total_time * factors
        bid = base_price * total_time * urgency_factor * peak_factor * income_factor

        # Round to integer and ensure positive
        bid = max(1, int(round(bid)))

        users.append({
            "id": user_id,
            "arrival_time": arrival_time,
            "destinations": valid_destinations,
            "destination_times": destination_times,
            "total_time": total_time,
            "bid": bid,
            "walk_threshold": walk_threshold,
        })

    # No sorting needed; bids now incorporate realistic factors

    with open(file_path, mode="w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["id", "arrival_time", "destinations", "destination_times", "total_time", "bid", "walk_threshold"])
        for user in users:
            writer.writerow([
                user["id"],
                user["arrival_time"],
                str(user["destinations"]),
                str(user["destination_times"]),
                user["total_time"],
                user["bid"],
                user["walk_threshold"]
            ])

    print(f"Generated {len(users)} users and saved to {file_path}.")


# Main function to generate data
if __name__ == "__main__":
    user_numbers = [100, 200, 300, 400,500,1000,2000]
    parking_lots = read_parking_lots("../data/one/parking_lots.csv")  # Read parking lots from CSV file
    for user_number in user_numbers:
        generate_users_with_uniform_coordinates_and_threshold(f"../data/one/user/users_{user_number}.csv", num_users=user_number,
                                                          parking_lots=parking_lots)

    # 实验二
    # parking_lots = read_parking_lots("../data/two/park_9/parking_lots.csv")  # Read parking lots from CSV file
    # generate_users_with_uniform_coordinates_and_threshold("../data/two/park_9/users.csv", num_users=300, parking_lots=parking_lots)