"""DFS 拓扑排序片的数据层：秋季讲义 4.5 节 dfs_topo_sort 原样插桩，外加书上 DFSGraph 的发现 / 结束时间。

图是春季讲义三、1 节图 1「煎松饼」的九个步骤（含加热糖浆）：选九步版而不是 1.2 节的八步版，是因为多了
「混合 → 热糖浆 → 开吃」这条支路，同一棵深度优先树里就会撞上一个已经变黑的点（开吃），「黑点跳过」能在
第一棵树里演示，不必等外层循环。顶点编号 0–8 即 graph 字典的插入次序（外层 for 的次序），邻接点按列表次序。
时间戳口径同 sccdata / 书上 DFSGraph：进入一个顶点 time+1 记发现时间，离开时 time+1 记结束时间，从 1 起。
画面和旁白里的每个数字都从这里来；test_dfstopo.py 对撞讲义 console 输出、穷举全排列、随机图与旁白数字。
"""
from __future__ import annotations

import sys

N = 9
NAMES = ["牛奶", "鸡蛋", "油", "热锅", "混合", "倒面糊", "热糖浆", "翻面", "开吃"]
EDGES = [(0, 4), (1, 4), (2, 4), (3, 5), (4, 5), (4, 6), (5, 7), (6, 8), (7, 8)]
CYCLE_EDGE = (7, 4)           # 翻面之后又回去混合：4→5→7→4 成环


def graph_dict(edges=EDGES, n=N):
    """邻接表：按边表次序追加（加的那条成环边排在原有出边之后）。"""
    g = {v: [] for v in range(n)}
    for u, v in edges:
        g[u].append(v)
    return g


# 讲义 4.5 节原文（去掉 def dfs 前的空行：Code 里的空行会打乱 code_lines 下标）。test 原样 exec。
LECTURE_CODE = """def dfs_topo_sort(graph):
    # 0 = 未访问(白)，1 = 正在访问(灰)，2 = 访问完毕(黑)
    state = {v: 0 for v in graph}
    finish_order = []                   # 先结束的在前
    def dfs(u):
        state[u] = 1
        for v in graph[u]:
            if state[v] == 1:           # 撞上灰点：回边 → 有环
                return False
            if state[v] == 0 and not dfs(v):
                return False
        state[u] = 2
        finish_order.append(u)          # 结束时刻记下 u
        return True
    for u in graph:                     # 非连通：每个白点都要起一次
        if state[u] == 0 and not dfs(u):
            return None                 # 有环，没有拓扑序
    return finish_order[::-1]           # 结束时间递减 = 逆序
"""


def lecture_fn():
    ns: dict = {}
    exec(LECTURE_CODE, ns)  # noqa: S102 讲义代码原样执行
    return ns["dfs_topo_sort"]


def dfs_trace(graph=None):
    """讲义 dfs_topo_sort 原样，插桩记事件与时间戳。

    事件：("enter", u, t) / ("skip", u, v) 后继已黑 / ("gray", u, v, 栈) 撞上灰点 / ("finish", u, t)。
    返回 dict：topo（拓扑序或 None）、finish（结束顺序）、d、f、events、cycle（撞灰时栈上 v..u 一段）。
    """
    graph = graph_dict() if graph is None else graph
    state = {v: 0 for v in graph}
    finish_order = []
    d, f, ev, stack = {}, {}, [], []
    time = 0
    cycle = None

    def dfs(u):
        nonlocal time, cycle
        state[u] = 1
        time += 1
        d[u] = time
        stack.append(u)
        ev.append(("enter", u, time))
        for v in graph[u]:
            if state[v] == 1:
                cycle = stack[stack.index(v):]
                ev.append(("gray", u, v, list(stack)))
                return False
            if state[v] == 2:
                ev.append(("skip", u, v))
            if state[v] == 0 and not dfs(v):
                return False
        state[u] = 2
        time += 1
        f[u] = time
        stack.pop()
        finish_order.append(u)
        ev.append(("finish", u, time))
        return True

    for u in graph:
        if state[u] == 0 and not dfs(u):
            return {"topo": None, "finish": finish_order, "d": d, "f": f, "events": ev, "cycle": cycle}
    return {"topo": finish_order[::-1], "finish": finish_order, "d": d, "f": f, "events": ev, "cycle": None}


def kahn(edges=EDGES, n=N):
    """对照用：讲义 Kahn（队列 + 入度表），入度归零按编号次序入队。返回 (输出序列, 卡住的点)。"""
    g = graph_dict(edges, n)
    indeg = [0] * n
    for _, v in edges:
        indeg[v] += 1
    queue = [v for v in range(n) if indeg[v] == 0]
    out, head = [], 0
    while head < len(queue):
        u = queue[head]
        head += 1
        out.append(u)
        for v in g[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                queue.append(v)
    return out, [v for v in range(n) if v not in out]


def iterative_topo(graph):
    """显式栈改写（递归太深时用），与讲义递归版结果逐个相同；有环返回 None。"""
    state = {v: 0 for v in graph}
    finish_order = []
    for s in graph:
        if state[s]:
            continue
        state[s] = 1
        st = [(s, iter(graph[s]))]
        while st:
            u, it = st[-1]
            for v in it:
                if state[v] == 1:
                    return None
                if state[v] == 0:
                    state[v] = 1
                    st.append((v, iter(graph[v])))
                    break
            else:
                st.pop()
                state[u] = 2
                finish_order.append(u)
    return finish_order[::-1]


DEFAULT_LIMIT = sys.getrecursionlimit()    # CPython 默认 1000

TR = dfs_trace()
D_TIME, F_TIME, FINISH, TOPO = TR["d"], TR["f"], TR["finish"], TR["topo"]
KAHN, _ = kahn()
CYC_TR = dfs_trace(graph_dict(EDGES + [CYCLE_EDGE]))
KAHN_CYC, STUCK = kahn(EDGES + [CYCLE_EDGE])

if __name__ == "__main__":
    print("d =", D_TIME)
    print("f =", F_TIME)
    print("finish =", [NAMES[v] for v in FINISH])
    print("topo   =", [NAMES[v] for v in TOPO])
    print("kahn   =", [NAMES[v] for v in KAHN])
    print("cycle  =", [NAMES[v] for v in CYC_TR["cycle"]], "stuck =", [NAMES[v] for v in STUCK])
