"""无向图判环片的数据层：秋季讲义 4.4 节 UnionFind（路径减半）/ has_cycle_union_find 与 has_cycle_undirected 原样插桩。

例图 6 个点、7 条边（EDGES 的次序就是并查集逐条加边的次序，也是建邻接表的次序）：
    0–1  1–2  3–4  5–3  2–4  0–4  4–5
两个独立的环：0–1–2–4–0（并查集在第 6 条边 0–4 上发现）与 4–3–5–4（DFS 在 5 看到 4 时发现）。
画面和旁白里的每个数字都从这里来；test_ucycle.py 用讲义原文 exec、穷举/随机图上的独立 oracle 对撞。
"""
from __future__ import annotations

N = 6
EDGES = [(0, 1), (1, 2), (3, 4), (5, 3), (2, 4), (0, 4), (4, 5)]

# 讲义 4.4 节原文（test 原样 exec，对上讲义的 print 输出 True / True / False）
UF_CODE = '''class UnionFind:
    def __init__(self, n):
        self.parent = list(range(n))

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]  # 路径减半
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False                # 早已连通：再加这条边就成环
        self.parent[ra] = rb
        return True

def has_cycle_union_find(n, edges):
    uf = UnionFind(n)
    for u, v in edges:
        if not uf.union(u, v):
            return True
    return False
'''

DFS_CODE = '''def has_cycle_undirected(graph):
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
'''

# 画面上的代码窗口（去掉空行，免得打乱 code_lines 下标）
UF_SHOWN = '''def find(self, x):
    while self.parent[x] != x:
        self.parent[x] = self.parent[self.parent[x]]
        x = self.parent[x]
    return x
def union(self, a, b):
    ra, rb = self.find(a), self.find(b)
    if ra == rb:
        return False    # 早已连通 → 成环
    self.parent[ra] = rb
    return True
def has_cycle_union_find(n, edges):
    uf = UnionFind(n)
    for u, v in edges:
        if not uf.union(u, v):
            return True
    return False'''

DFS_SHOWN = '''def dfs(u, parent):
    visited.add(u)
    for v in graph[u]:
        if v not in visited:
            if dfs(v, u):   # u 是 v 的父结点
                return True
        elif v != parent:   # 见过、不是来路
            return True
    return False
for u in graph:             # 每一块都要查
    if u not in visited and dfs(u, -1):
        return True
return False'''

FOREST = {0: [1], 1: [0, 2], 2: [1], 3: []}          # 讲义第二个 print → False


def graph_of(edges=EDGES, n=N):
    """无向边存两次：按边的次序给两端各追加一次。"""
    g = {v: [] for v in range(n)}
    for u, v in edges:
        g[u].append(v)
        g[v].append(u)
    return g


def uf_trace(n=N, edges=EDGES):
    """讲义 UnionFind 原样插桩。逐条边记一条事件：

    {"k": 边序号, "e": (u, v), "path_a"/"path_b": find 途经的点, "halve": [(x, 旧父, 新父)],
     "ra", "rb", "cycle": 是否成环, "parent": 处理完这条边后的 parent 数组}
    返回 (has_cycle, events)；成环即停，与讲义一致。
    """
    parent = list(range(n))
    events = []

    def find(x, path, halve):
        path.append(x)
        while parent[x] != x:
            old = parent[x]
            parent[x] = parent[parent[x]]  # 路径减半
            if parent[x] != old:
                halve.append((x, old, parent[x]))
            x = parent[x]
            path.append(x)
        return x

    for k, (u, v) in enumerate(edges):
        pa, pb, halve = [], [], []
        ra = find(u, pa, halve)
        rb = find(v, pb, halve)
        ev = {"k": k, "e": (u, v), "path_a": pa, "path_b": pb, "halve": halve, "ra": ra, "rb": rb,
              "cycle": ra == rb}
        if ra != rb:
            parent[ra] = rb
        ev["parent"] = list(parent)
        events.append(ev)
        if ra == rb:
            return True, events
    return False, events


def dfs_trace(graph=None):
    """讲义 has_cycle_undirected 原样插桩。

    事件：("start", u) 外层循环起一次 / ("enter", u, parent) / ("look", u, v, kind) / ("leave", u)
    kind：tree 未访问 → 递归；parent 是父结点 → 放过；cycle 见过又不是父结点 → 有环。
    返回 (has_cycle, events, par)：par[v] 是 DFS 树上 v 的父结点。
    """
    graph = graph_of() if graph is None else graph
    visited = set()
    events, par = [], {}

    def dfs(u, parent):
        visited.add(u)
        par[u] = parent
        events.append(("enter", u, parent))
        for v in graph[u]:
            if v not in visited:
                events.append(("look", u, v, "tree"))
                if dfs(v, u):
                    return True
            elif v != parent:
                events.append(("look", u, v, "cycle"))
                return True
            else:
                events.append(("look", u, v, "parent"))
        events.append(("leave", u))
        return False

    for u in graph:
        if u not in visited:
            events.append(("start", u))
            if dfs(u, -1):
                return True, events, par
    return False, events, par


def cycle_from_dfs(events=None, par=None):
    """DFS 判出环那一刻：u 看到已访问的 v，顺着父指针从 u 往回走到 v，就是环上的点。"""
    if events is None:
        _, events, par = dfs_trace()
    u, v = next((e[1], e[2]) for e in events if e[0] == "look" and e[3] == "cycle")
    path = [u]
    while path[-1] != v:
        path.append(par[path[-1]])
    return path                      # 例图：[5, 3, 4]


def has_cycle_edge_id(n, edges):
    """另一种写法（独立 oracle）：记「来时的边编号」而不是父顶点。

    注意：讲义 4.4 节说 parent 写法「重边会漏判」，实测不会——邻接表里重边存了两份，子结点那侧两次都当
    父结点放过，回溯到父结点时它又看到第二份，已访问且不是自己的父结点 → 判出。真正会漏的是存图时就把
    重边合并掉（邻接矩阵、集合），见 matrix_graph。
    """
    g = [[] for _ in range(n)]
    for i, (u, v) in enumerate(edges):
        g[u].append((v, i))
        if u != v:
            g[v].append((u, i))
    seen = [False] * n

    def dfs(u, from_edge):
        seen[u] = True
        for v, i in g[u]:
            if i == from_edge:
                continue
            if seen[v] or dfs(v, i):
                return True
        return False
    return any(not seen[u] and dfs(u, -1) for u in range(n))


def matrix_graph(edges, n):
    """用邻接矩阵存图（重边合并成一条），再转成讲义 has_cycle_undirected 要的邻接表。"""
    m = [[False] * n for _ in range(n)]
    for u, v in edges:
        m[u][v] = m[v][u] = True
    return {u: [v for v in range(n) if m[u][v]] for u in range(n)}


def components(n, edges):
    """连通块数（独立实现：BFS）。"""
    g = [[] for _ in range(n)]
    for u, v in edges:
        g[u].append(v)
        g[v].append(u)
    seen, c = [False] * n, 0
    for s in range(n):
        if seen[s]:
            continue
        c += 1
        seen[s], q = True, [s]
        while q:
            x = q.pop()
            for y in g[x]:
                if not seen[y]:
                    seen[y] = True
                    q.append(y)
    return c


def extra_edges(n=N, edges=EDGES):
    """E − (V − C)：比森林多出的边数 = 独立环的个数（圈秩）。例图 7 − (6 − 1) = 2。"""
    return len(edges) - (n - components(n, edges))


UF_HAS, UF_EV = uf_trace()
DFS_HAS, DFS_EV, DFS_PAR = dfs_trace()
DFS_CYCLE = cycle_from_dfs(DFS_EV, DFS_PAR)
CYCLE_EDGE_K = len(UF_EV) - 1          # 第几条边（0 起）成环：5，即第 6 条 0–4

if __name__ == "__main__":
    for ev in UF_EV:
        print(ev)
    print(DFS_EV)
    print("dfs cycle", DFS_CYCLE, "extra", extra_edges())
