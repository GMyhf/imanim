"""二分答案片的数据层：讲义两道例题原样插桩，记录每轮 lo/hi/mid/判定 与判定函数的贪心过程。

约定与课件一致（W12 P23–P26、讲义第 5 节）：两题都套标准库 bisect_left 的循环，区间左闭右开 [lo, hi)，
mid 下取整，ans 记录可行的 mid。河中跳房子求最大（上界 L + 1），月度开销求最小（上界 sum + 1）。
"""
from __future__ import annotations

RIVER = (25, 2, [2, 11, 14, 17, 21])                 # 河宽 L、最多移走 m、石头位置
RIVER_ALL = (25, 5, [1, 2, 3, 4, 5])                 # 石头可以全部移走，答案就是 L
COSTS, M_GROUPS = [100, 400, 300, 100, 500, 101, 400], 5


def river_check_log(gap, L=RIVER[0], m=RIVER[1], rocks=RIVER[2]):
    """讲义 check(gap) 插桩：返回 (不可行?, [(石头, 'keep'|'rm', 与上一块保留石头的距离)])。"""
    stones = sorted(rocks) + [L]
    num, now, log = 0, 0, []
    for s in stones:
        if s - now < gap:
            num += 1
            log.append((s, "rm", s - now))
        else:
            log.append((s, "keep", s - now))
            now = s
    return num > m, log


def river_rounds(L=RIVER[0], m=RIVER[1], rocks=RIVER[2], top=None):
    """讲义 river_hopscotch 插桩：返回 (答案, [(lo, hi, mid, 可行?)])。top 缺省 L + 1；给 L 即上界写小的错误写法。"""
    lo, hi, ans, rounds = 0, L + 1 if top is None else top, -1, []
    while lo < hi:
        mid = (lo + hi) // 2
        bad = river_check_log(mid, L, m, rocks)[0]
        rounds.append((lo, hi, mid, not bad))
        if bad:
            hi = mid
        else:
            ans = mid
            lo = mid + 1
    return ans, rounds


def monthly_groups(limit, costs=COSTS):
    """讲义 check(limit) 插桩：返回分段列表。"""
    groups, cur = [[]], 0
    for c in costs:
        if cur + c > limit:
            groups.append([c])
            cur = c
        else:
            groups[-1].append(c)
            cur += c
    return groups


def monthly_rounds(costs=COSTS, m=M_GROUPS):
    """讲义 monthly_expense 插桩：返回 (答案, [(lo, hi, mid, 可行?)])。"""
    lo, hi, ans, rounds = max(costs), sum(costs) + 1, -1, []
    while lo < hi:
        mid = (lo + hi) // 2
        bad = len(monthly_groups(mid, costs)) > m
        rounds.append((lo, hi, mid, not bad))
        if bad:
            lo = mid + 1
        else:
            ans = mid
            hi = mid
    return ans, rounds
