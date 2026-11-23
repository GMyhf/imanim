"""有向图判环片的数据层：讲义 has_cycle_topo_sort（Kahn 计数版，春季讲义 三、2.2 节）与 has_cycle_directed
（三色染色，秋季讲义 4.4 节）原样插桩；sy382 两个样例；「见过 ≠ 成环」「parent 规则漏判」两个小例子。

画面和旁白里的每个数字都从这里来；test_dcycle.py 用传递闭包暴力判环、随机图、讲义 console 输出与 sy382 题解对撞。
邻接表按输入次序存（sy382 读边的写法），DFS 外层按编号起点。
"""
from __future__ import annotations

from collections import deque, defaultdict


def graph_of(n, edges):
    g = {v: [] for v in range(n)}
    for u, v in edges:
        g[u].append(v)
    return g


# sy382 两个样例（讲义原题）：样例 1 存在 0→3→2→1→0 的环；样例 2 把 3→2 换成 2→3，无环
SAMPLE1 = (4, [(1, 0), (0, 3), (3, 2), (2, 1)])
SAMPLE2 = (4, [(1, 0), (0, 3), (2, 3), (2, 1)])
G1, G2 = graph_of(*SAMPLE1), graph_of(*SAMPLE2)

# 讲义 4.4「为什么要分开讲」：0→1→2 加 0→2 见过但无环；0⇄1 是长度 2 的环
SEEN = {0: [1, 2], 1: [2], 2: []}
RING3 = {0: [1], 1: [2], 2: [0]}
TWO = {0: [1], 1: [0]}

# 环外挂上下游：0→1→2 进环，2→3→4→2 成环，4→5 是环的下游
TAIL_N = 6
TAIL_EDGES = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 2), (4, 5)]
TAIL = graph_of(TAIL_N, TAIL_EDGES)


def has_cycle_topo_trace(graph):
    """春季讲义 has_cycle_topo_sort 原样，插桩记事件。

    事件：("init", 入度表, 初始队列) / ("pop", u, 计数) / ("dec", u, v, 新入度) / ("push", v)。
    返回 (是否有环, visited_count, 事件, 结束时的入度表)。
    """
    indegree = defaultdict(int)
    for u in graph:
        for v in graph[u]:
            indegree[v] += 1

    queue = deque([node for node in graph if indegree[node] == 0])
    ev = [("init", {v: indegree[v] for v in graph}, list(queue))]
    visited_count = 0

    while queue:
        node = queue.popleft()
        visited_count += 1
        ev.append(("pop", node, visited_count))
        for neighbor in graph[node]:
            indegree[neighbor] -= 1
            ev.append(("dec", node, neighbor, indegree[neighbor]))
            if indegree[neighbor] == 0:
                queue.append(neighbor)
                ev.append(("push", neighbor))

    return visited_count != len(graph), visited_count, ev, {v: indegree[v] for v in graph}


def kahn_left(graph):
    """Kahn 结束时没被摘掉的点（及其剩余入度）。"""
    _, _, ev, indeg = has_cycle_topo_trace(graph)
    out = {e[1] for e in ev if e[0] == "pop"}
    return {v: indeg[v] for v in graph if v not in out}


def has_cycle_directed_trace(graph):
    """秋季讲义 has_cycle_directed 原样，插桩记事件。

    事件：("enter", u) 染灰 / ("look", u, v, v 的颜色 0白1灰2黑) / ("finish", u) 染黑。
    返回 (是否有环, 事件)。
    """
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {v: WHITE for v in graph}
    ev = []

    def dfs(u):
        color[u] = GRAY                 # 进入：u 在递归栈上
        ev.append(("enter", u))
        for v in graph[u]:
            ev.append(("look", u, v, color[v]))
            if color[v] == GRAY:        # 回边：v 是 u 的祖先
                return True
            if color[v] == WHITE and dfs(v):
                return True
        color[u] = BLACK                # 离开：u 的后代全部查完
        ev.append(("finish", u))
        return False

    return any(color[u] == WHITE and dfs(u) for u in graph), ev


def has_cycle_parent_rule(graph):
    """秋季讲义无向图 has_cycle_undirected 原样，误用到有向图上（片中说明 0⇄1 会漏判）。"""
    visited = set()

    def dfs(u, parent):
        visited.add(u)
        for v in graph[u]:
            if v not in visited:
                if dfs(v, u):           # 告诉 v：我是你的 parent
                    return True
            elif v != parent:           # 见过、又不是来时那条边
                return True
        return False

    for u in graph:                     # 森林：每棵树都要查
        if u not in visited and dfs(u, -1):
            return True
    return False


def on_cycle(graph):
    """独立判定：u 在某个环上 ⇔ 从 u 的某个后继能走回 u。"""
    def reach(a, b):
        seen, st = {a}, [a]
        while st:
            x = st.pop()
            if x == b:
                return True
            for y in graph[x]:
                if y not in seen:
                    seen.add(y)
                    st.append(y)
        return False
    return {u for u in graph if any(reach(v, u) for v in graph[u])}


# 画面代码 1：春季讲义 has_cycle_topo_sort（删去空行，Code 的行下标才对得上）
KAHN_CODE = """def has_cycle_topo_sort(graph):
    indegree = defaultdict(int)
    for u in graph:
        for v in graph[u]:
            indegree[v] += 1
    queue = deque([node for node in graph if indegree[node] == 0])
    visited_count = 0
    while queue:
        node = queue.popleft()
        visited_count += 1
        for neighbor in graph[node]:
            indegree[neighbor] -= 1
            if indegree[neighbor] == 0:
                queue.append(neighbor)
    return visited_count != len(graph)
"""

# 画面代码 2：秋季讲义 has_cycle_directed 原文
COLOR_CODE = """def has_cycle_directed(graph):
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {v: WHITE for v in graph}
    def dfs(u):
        color[u] = GRAY                 # 进入：u 在递归栈上
        for v in graph[u]:
            if color[v] == GRAY:        # 回边：v 是 u 的祖先
                return True
            if color[v] == WHITE and dfs(v):
                return True
        color[u] = BLACK                # 离开：u 的后代全部查完
        return False
    return any(color[u] == WHITE and dfs(u) for u in graph)
"""

# 讲义 sy382 题解原文（test 里喂样例跑）
SY382_CODE = """import sys
sys.setrecursionlimit(10000)

n, m = map(int, input().split())
graph = [[] for _ in range(n)]
for _ in range(m):
    u, v = map(int, input().split())
    graph[u].append(v)

color = [0] * n                 # 0 白，1 灰，2 黑

def dfs(u):
    color[u] = 1
    for v in graph[u]:
        if color[v] == 1:       # 回边
            return True
        if color[v] == 0 and dfs(v):
            return True
    color[u] = 2
    return False

print("Yes" if any(color[u] == 0 and dfs(u) for u in range(n)) else "No")
"""

if __name__ == "__main__":
    for name, g in (("样例1", G1), ("样例2", G2), ("挂尾", TAIL)):
        print(name, has_cycle_topo_trace(g)[:2], kahn_left(g), has_cycle_directed_trace(g))
