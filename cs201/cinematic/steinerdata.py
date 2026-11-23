"""最小斯坦纳树片的数据：春季讲义 5.3 节「练习P6192【模板】最小斯坦纳树」solve() 原样插桩。

讲义 solve() 从标准输入读；这里改成 steiner_trace(n, edges, terminals)，读入部分换成参数，状压 DP 与 Dijkstra
的语句一字不改，只在旁边加记录：每个 mask 合并后、Dijkstra 后的整行快照，以及每个 dp[mask][i] 最后一次被
改小时的来源（("merge", sub) 或 ("edge", 前驱点, 边权)），用来回溯出那棵树。
画面与旁白里的每个数字都从这里来；test_steiner.py 用「枚举边子集」暴力法、随机小图对撞。
"""
from __future__ import annotations

import heapq

INF = float('inf')

# 讲义样例：7 点 7 边，关键点 2 4 7 5，答案 11
N = 7
EDGES = [(1, 2, 3), (2, 3, 2), (4, 3, 9), (2, 6, 2), (4, 5, 3), (6, 5, 2), (7, 6, 4)]
TERMINALS = [2, 4, 7, 5]
SAMPLE = "7 7 4\n1 2 3\n2 3 2\n4 3 9\n2 6 2\n4 5 3\n6 5 2\n7 6 4\n2 4 7 5\n"


def steiner_trace(n, edges, terminals):
    """讲义 solve() 原样（读入换成参数），返回 dict：ans、dp、merged/after 行快照、src 来源。"""
    k = len(terminals)
    adj = [[] for _ in range(n + 1)]
    for u, v, w in edges:
        adj[u].append((v, w))
        adj[v].append((u, w))

    dp = [[INF] * (n + 1) for _ in range(1 << k)]
    src = [[None] * (n + 1) for _ in range(1 << k)]             # 插桩：最后一次改小的来源
    merged, after = {}, {}                                       # 插桩：每个 mask 合并后 / Dijkstra 后的行

    for i in range(k):
        dp[1 << i][terminals[i]] = 0
        src[1 << i][terminals[i]] = ("init",)

    for mask in range(1, 1 << k):
        sub = (mask - 1) & mask
        while sub > 0:
            for i in range(1, n + 1):
                old = dp[mask][i]
                dp[mask][i] = min(dp[mask][i], dp[sub][i] + dp[mask ^ sub][i])
                if dp[mask][i] < old:
                    src[mask][i] = ("merge", sub)
            sub = (sub - 1) & mask
        merged[mask] = list(dp[mask])

        pq = []
        for i in range(1, n + 1):
            if dp[mask][i] != INF:
                heapq.heappush(pq, (dp[mask][i], i))

        while pq:
            d, u = heapq.heappop(pq)
            if d > dp[mask][u]:
                continue
            for v, w in adj[u]:
                if dp[mask][v] > dp[mask][u] + w:
                    dp[mask][v] = dp[mask][u] + w
                    src[mask][v] = ("edge", u, w)
                    heapq.heappush(pq, (dp[mask][v], v))
        after[mask] = list(dp[mask])

    ans = min(dp[(1 << k) - 1][1:])
    return {"ans": ans, "dp": dp, "src": src, "merged": merged, "after": after, "k": k}


def steiner(n, edges, terminals):
    return steiner_trace(n, edges, terminals)["ans"]


def tree_edges(tr, mask, i):
    """沿 src 回溯 dp[mask][i] 对应的那棵树，返回边集 {(min, max, w)}（重复边去重）。"""
    out = set()

    def go(m, x):
        s = tr["src"][m][x]
        if s[0] == "init":
            return
        if s[0] == "edge":
            _, u, w = s
            out.add((min(u, x), max(u, x), w))
            go(m, u)
        else:
            go(s[1], x)
            go(m ^ s[1], x)
    go(mask, i)
    return out


def mask_of(names, terminals=TERMINALS):
    return sum(1 << terminals.index(t) for t in names)


def dijkstra(n, edges, s):
    adj = [[] for _ in range(n + 1)]
    for u, v, w in edges:
        adj[u].append((v, w))
        adj[v].append((u, w))
    d = [INF] * (n + 1)
    d[s] = 0
    pq = [(0, s)]
    while pq:
        x, u = heapq.heappop(pq)
        if x > d[u]:
            continue
        for v, w in adj[u]:
            if x + w < d[v]:
                d[v] = x + w
                heapq.heappush(pq, (d[v], v))
    return d


def mst_weight(nodes, wedges):
    """Kruskal：wedges 为 (u, v, w)，nodes 为点集。"""
    parent = {v: v for v in nodes}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    tot = 0
    for u, v, w in sorted(wedges, key=lambda e: e[2]):
        a, b = find(u), find(v)
        if a != b:
            parent[a] = b
            tot += w
    return tot


def full_mst(n=N, edges=EDGES):
    """把全部 n 个点连起来的最小生成树总权。"""
    return mst_weight(range(1, n + 1), edges)


def closure_mst(n=N, edges=EDGES, terminals=TERMINALS):
    """常见错法：关键点两两最短路当边权，在关键点之间求最小生成树（共用的路段会被重复计算）。"""
    d = {t: dijkstra(n, edges, t) for t in terminals}
    we = [(a, b, d[a][b]) for x, a in enumerate(terminals) for b in terminals[x + 1:]]
    return mst_weight(terminals, we)


def closure_choice(n=N, edges=EDGES, terminals=TERMINALS):
    """closure_mst 选中的关键点对 [(a, b, 最短路长)]，以及它们的最短路各自经过的边（画面上标出重合段）。"""
    d = {t: dijkstra(n, edges, t) for t in terminals}
    we = sorted([(a, b, d[a][b]) for x, a in enumerate(terminals) for b in terminals[x + 1:]], key=lambda e: e[2])
    parent = {t: t for t in terminals}

    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    chosen = []
    for a, b, w in we:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
            chosen.append((a, b, w))
    wmap = {}
    for u, v, w in edges:
        wmap[(u, v)] = wmap[(v, u)] = w

    def path(a, b):                     # 沿 d[a] 从 b 退回 a
        out, x = [], b
        while x != a:
            y = next(y for y in range(1, n + 1) if (y, x) in wmap and d[a][y] + wmap[(y, x)] == d[a][x])
            out.append((min(x, y), max(x, y)))
            x = y
        return out
    paths = [path(a, b) for a, b, _ in chosen]
    return chosen, paths


def submask_count(k):
    """所有 mask 的非空真子集 sub 一共枚举了多少次（讲义 while sub > 0 循环的次数）：3^k - 2^(k+1) + 1。"""
    tot = 0
    for mask in range(1, 1 << k):
        sub = (mask - 1) & mask
        while sub > 0:
            tot += 1
            sub = (sub - 1) & mask
    return tot


TR = steiner_trace(N, EDGES, TERMINALS)
FULL = (1 << len(TERMINALS)) - 1
ANS = TR["ans"]                                             # 11
ROOT = min(range(1, N + 1), key=lambda i: (TR["dp"][FULL][i], i))
TREE = sorted(tree_edges(TR, FULL, ROOT))
FULL_MST = full_mst()                                       # 16
CLOSURE_MST = closure_mst()                                 # 13
CHOSEN, PATHS = closure_choice()
SHARED = sorted({e for x, p in enumerate(PATHS) for e in p for q in PATHS[x + 1:] if e in q})
# 片中演示的几个 mask
M2 = mask_of([2])
M25 = mask_of([2, 5])
M257 = mask_of([2, 5, 7])

# 画面上的代码：讲义 solve() 的核心两段（缩进、语句原样，去掉注释与空行）
CODE_SHOWN = """for mask in range(1, 1 << k):
    sub = (mask - 1) & mask
    while sub > 0:
        for i in range(1, n + 1):
            dp[mask][i] = min(dp[mask][i], dp[sub][i] + dp[mask ^ sub][i])
        sub = (sub - 1) & mask
    pq = []
    for i in range(1, n + 1):
        if dp[mask][i] != INF:
            heapq.heappush(pq, (dp[mask][i], i))
    while pq:
        d, u = heapq.heappop(pq)
        if d > dp[mask][u]:
            continue
        for v, w in adj[u]:
            if dp[mask][v] > dp[mask][u] + w:
                dp[mask][v] = dp[mask][u] + w
                heapq.heappush(pq, (dp[mask][v], v))
ans = min(dp[(1 << k) - 1][1:])"""

if __name__ == "__main__":
    print("ans", ANS, "root", ROOT, "tree", TREE, "fullmst", FULL_MST, "closure", CLOSURE_MST)
    for m in range(1, FULL + 1):
        names = [t for x, t in enumerate(TERMINALS) if m >> x & 1]
        print(f"{m:04b}", names, "merged", TR["merged"][m][1:], "after", TR["after"][m][1:])
    print("src full", TR["src"][FULL][1:])
    print("src 257", TR["src"][M257][1:])
    print("closure", CHOSEN, PATHS, SHARED)
    print("submask k=4", submask_count(4), "3^4", 3 ** 4)
