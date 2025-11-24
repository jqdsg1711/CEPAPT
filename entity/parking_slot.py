class ParkingSlot:
    """停车位类，表示单个停车位的空闲时间段"""

    def __init__(self, lot_id, slot_id, free_times):
        """
        初始化停车位
        :param lot_id: 停车场 ID
        :param slot_id: 停车位 ID
        :param free_times: 初始空闲时间段列表 [(start, end), ...]
        """
        self.lot_id = lot_id  # 所属停车场 ID
        self.slot_id = slot_id  # 停车位 ID
        self.free_times = free_times  # 初始空闲时间段 [(start, end)]

    def merge_time_ranges(self):
        """
        合并连续或重叠的时间段，更新 self.free_times
        """
        if not self.free_times:
            return
        # 按起始时间排序
        self.free_times.sort()
        merged = [self.free_times[0]]  # 初始化合并后的时间段列表
        for current in self.free_times[1:]:
            prev_start, prev_end = merged[-1]
            curr_start, curr_end = current
            if curr_start <= prev_end:  # 检查是否连续或重叠
                merged[-1] = (prev_start, max(prev_end, curr_end))  # 合并时间段
            else:
                merged.append(current)  # 不重叠，直接加入
        self.free_times = merged

    def is_available(self, start_time, end_time):
        """
        检查停车位在指定时间段是否空闲
        :param start_time: 起始时间
        :param end_time: 结束时间
        :return: 如果完全空闲则返回 True，否则返回 False
        """
        for available_start, available_end in self.free_times:
            if available_start <= start_time and end_time <= available_end:
                return True  # 如果时间段完全包含在某个空闲时间段中
        return False

    def reserve(self, start_time, end_time):
        """更新停车位的空闲时间段"""
        new_free_times = []
        for available_start, available_end in self.free_times:
            if end_time <= available_start or start_time >= available_end:
                # 完全不重叠，保留当前时间段
                new_free_times.append((available_start, available_end))
            else:
                # 部分重叠或完全占用，调整剩余时间段
                if available_start < start_time:
                    new_free_times.append((available_start, start_time))
                if end_time < available_end:
                    new_free_times.append((end_time, available_end))
        self.free_times = new_free_times  # 更新内存中的 free_times

    def release(self, start_time, end_time):
        """
        将停车位在指定时间段恢复为空闲
        :param start_time: 起始时间
        :param end_time: 结束时间
        """
        self.free_times.append((start_time, end_time))  # 恢复该时间段为空闲
        self.merge_time_ranges()  # 合并时间段

    def __repr__(self):
        """
        返回停车位的信息字符串
        """
        return f"ParkingSlot(lot_id={self.lot_id}, slot_id={self.slot_id}, free_times={self.free_times})"
