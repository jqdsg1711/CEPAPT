
class User:
    """用户类，表示用户的停车需求和约束"""

    def __init__(self, id, arrival_time, destinations, destination_times, total_time,bid, walk_threshold):
        self.id = id  # 用户ID
        self.arrival_time = arrival_time  # 用户到达时间
        self.destinations = destinations  # 用户的目的地列表，每个目的地为二维坐标 [x, y]
        self.destination_times = destination_times  # 每个目的地的停车时间段列表 [(start, end), ...]
        self.total_time = total_time  # 总停车时间
        self.bid = bid  # 用户报价
        self.walk_threshold = walk_threshold  # 步行阈值（目的地与停车场的最大直线距离）





