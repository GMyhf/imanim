"""Tarjan 强连通分量片的数据：讲义 4.6 节 tarjan 原样插桩（同一张 8 点 12 边例图，取自 sccdata），逐事件轨迹、
讲义逐步表（回溯到各点时的 dfn / low）、「只认栈中点」的三弧反例与误用已出栈点的错误写法。

画面与旁白里的每个数字都从这里来；test_tarjan.py 用讲义原文（sccdata.TARJAN_CODE 原样 exec）、传递闭包暴力法、
Kosaraju 与随机图对撞。dfn 口径同讲义：从 0 起编号。
"""
from __future__ import annotations

import sccdata as S

N, ADJ, EDGES = S.N, S.ADJ, S.EDGES
TARJAN_CODE = S.TARJAN_CODE                     # 讲义 4.6 节原文

# 片中代码窗口：讲义原文里的 dfs 函数本体（去掉外层四格缩进，test 校验它确是原文的连续片段）
CODE_SHOWN = "\n".join(line[4:] for line in TARJAN_CODE.splitlines()[5:25])

# 讲义「为什么只认在栈中的点」：0→1、0→2、2→1
TRAP_ADJ = [[1, 2], [], [1]]


def tarjan_trace(adj=ADJ, only_on_stack=True):
    """讲义 tarjan 原样，插桩记录事件。only_on_stack=False 是错误写法：已访问的点不论是否在栈中都拿 dfn 更新。

    events：
      ("enter", u, dfn)                    进入，dfn = low = t，压栈
      ("edge", u, v, kind)                 kind：tree 未访问 / onstk 在栈中 / done 已出栈
      ("low", u, old, new, how)            low[u] 更新（how："child" 用 low[v]，"dfn" 用 dfn[v]）；只记确实变小的
      ("check", u, dfn, low, is_root)      回溯到 u 判根
      ("pop", u, comp)                     弹栈到 u，comp 为弹出次序
    返回 {"events", "sccs", "dfn", "low"}。
    """
    n = len(adj)
    dfn, low = [-1] * n, [0] * n
    on_stk = [False] * n
    stk, sccs = [], []
    t = 0
    ev = []

    def upd(u, val, how):
        if val < low[u]:
            ev.append(("low", u, low[u], val, how))
        low[u] = min(low[u], val)

    def dfs(u):
        nonlocal t
        dfn[u] = low[u] = t
        t += 1
        stk.append(u)
        on_stk[u] = True
        ev.append(("enter", u, dfn[u]))
        for v in adj[u]:
            if dfn[v] == -1:
                ev.append(("edge", u, v, "tree"))
                dfs(v)
                upd(u, low[v], "child")
            elif on_stk[v] or not only_on_stack:
                ev.append(("edge", u, v, "onstk" if on_stk[v] else "done"))
                upd(u, dfn[v], "dfn")
            else:
                ev.append(("edge", u, v, "done"))
        ev.append(("check", u, dfn[u], low[u], low[u] == dfn[u]))
        if low[u] == dfn[u]:
            comp = []
            while True:
                v = stk.pop()
                on_stk[v] = False
                comp.append(v)
                if v == u:
                    break
            sccs.append(comp)
            ev.append(("pop", u, comp))

    for i in range(n):
        if dfn[i] == -1:
            dfs(i)
    return {"events": ev, "sccs": sccs, "dfn": dfn, "low": low}


def tarjan(adj=ADJ):
    return tarjan_trace(adj)["sccs"]


def table(adj=ADJ):
    """讲义逐步表：按回溯（判根）先后，[(u, dfn, low, 是否为根)]。"""
    return [e[1:] for e in tarjan_trace(adj)["events"] if e[0] == "check"]


def visit_order(adj=ADJ):
    return [e[1] for e in tarjan_trace(adj)["events"] if e[0] == "enter"]


def condensed(adj, sccs):
    c = S.comp_of(sccs, len(adj))
    return sorted({(c[u], c[v]) for u in range(len(adj)) for v in adj[u] if c[u] != c[v]})


def is_reverse_topo(adj, sccs):
    """sccs 的产出次序是否为缩点 DAG 的逆拓扑序：每条块间弧都从后产出的块指向先产出的块。"""
    return all(a > b for a, b in condensed(adj, sccs))


TR = tarjan_trace()
EV, SCCS, DFN, LOW = TR["events"], TR["sccs"], TR["dfn"], TR["low"]   # SCCS = [[4, 5], [7, 6], [3, 2, 1, 0]]
KOSARAJU = S.SCCS                                                     # [[0, 3, 2, 1], [6, 7], [5, 4]]
TRAP_RIGHT = tarjan(TRAP_ADJ)                                         # [[1], [2], [0]]
TRAP_WRONG = tarjan_trace(TRAP_ADJ, only_on_stack=False)["sccs"]      # [[1], [2, 0]]

if __name__ == "__main__":
    print("visit", visit_order(), "dfn", DFN, "low", LOW)
    for row in table():
        print(row)
    print("sccs", SCCS, "kosaraju", KOSARAJU)
    print("trap", TRAP_RIGHT, TRAP_WRONG)
    print(CODE_SHOWN)
    for e in EV:
        print(e)
