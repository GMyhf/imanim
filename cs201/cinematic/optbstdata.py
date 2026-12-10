"""最佳二叉搜索树片的数据：教材 dsa-modernization `code/ch12/optimal_bst/modern.py`（算法12.2，与 modern.hpp 同一写法）
原样插桩——optimal_bst 的三层循环里每一格的总权、每个候选根的代价都记下来，画面按记录逐格填表。

讲义例子：p = 1,5,4,3，q = 5,4,3,2,1（演示程序输出「最优 BST 总成本 57，根为键 2」）；不等权小例 A、B、C 权 5、1、2，
外部权 4、3、1、1（课件 P51）。test_optbst.py 用穷举所有 BST 形状独立求最小代价，对撞 C++ 演示输出与旁白稿里的数。

代价约定（教材）：C = Σ p_i·(层数+1) + Σ q_j·(外部结点层数)，根在第 0 层；平均比较次数 = C / W。
"""
from __future__ import annotations


# ---------------------------------------------------------------- 教材 modern.py（原样，只加插桩 trace）
def optimal_bst(successful, unsuccessful, trace=None):
    if len(unsuccessful) != len(successful) + 1:
        raise ValueError("weight count")
    n = len(successful)
    cost = [[0]*(n+1) for _ in range(n+1)]
    root = [[0]*(n+1) for _ in range(n+1)]
    weight = [[0]*(n+1) for _ in range(n+1)]
    for i in range(n+1):
        weight[i][i] = unsuccessful[i]
    for length in range(1, n+1):
        for first in range(n-length+1):
            last = first + length
            weight[first][last] = weight[first][last-1] + successful[last-1] + unsuccessful[last]
            cost[first][last] = 10**30
            cands = []
            for r in range(first+1, last+1):
                candidate = cost[first][r-1] + cost[r][last] + weight[first][last]
                cands.append((r, cost[first][r-1], cost[r][last], candidate))
                if candidate < cost[first][last]:
                    cost[first][last], root[first][last] = candidate, r
            if trace is not None:
                trace.append({"i": first, "j": last, "len": length, "w": weight[first][last], "cands": cands,
                              "cost": cost[first][last], "root": root[first][last]})
    return cost, root


# ---------------------------------------------------------------- 由根表重建树；按形状算代价
def rebuild(root, i, j):
    """区间 (i, j] 的最佳树：shape = {键号: (左, 右)}，键号 1..n；返回 (shape, 根)。"""
    shape = {}

    def go(i, j):
        if i >= j:
            return None
        r = root[i][j]
        shape[r] = (go(i, r - 1), go(r, j))
        return r
    top = go(i, j)
    shape[None] = top
    return shape, top


def shape_cost(shape, p, q):
    """按定义算：Σ p·(层+1) + Σ q·外部层。外部结点按中序依次是 q0..qn。"""
    total, ext = 0, []

    def go(k, d):
        nonlocal total
        if k is None:
            ext.append(d)
            return
        go(shape[k][0], d + 1)
        total += p[k - 1] * (d + 1)
        go(shape[k][1], d + 1)
    go(shape[None], 0)
    return total + sum(qq * d for qq, d in zip(q, ext))


# 教材原文（画面上逐行显示的就是这一段；test_optbst 核对它与教材 modern.py 一字不差、且与上面插桩版去掉插桩后相同）
BOOK_CODE = """def optimal_bst(successful, unsuccessful):
    if len(unsuccessful) != len(successful) + 1:
        raise ValueError("weight count")
    n = len(successful)
    cost = [[0]*(n+1) for _ in range(n+1)]
    root = [[0]*(n+1) for _ in range(n+1)]
    weight = [[0]*(n+1) for _ in range(n+1)]
    for i in range(n+1):
        weight[i][i] = unsuccessful[i]
    for length in range(1, n+1):
        for first in range(n-length+1):
            last = first + length
            weight[first][last] = weight[first][last-1] + successful[last-1] + unsuccessful[last]
            cost[first][last] = 10**30
            for r in range(first+1, last+1):
                candidate = cost[first][r-1] + cost[r][last] + weight[first][last]
                if candidate < cost[first][last]:
                    cost[first][last], root[first][last] = candidate, r
    return cost, root
"""


P = [1, 5, 4, 3]
Q = [5, 4, 3, 2, 1]
ABC_P = [5, 1, 2]
ABC_Q = [4, 3, 1, 1]
# 课件 P51 的两棵树：左边 B 为根（最平衡），右边 A 为根、B 为 A 的右孩子、C 为 B 的右孩子
ABC_BAL = {None: 2, 2: (1, 3), 1: (None, None), 3: (None, None)}
ABC_SKEW = {None: 1, 1: (None, 2), 2: (None, 3), 3: (None, None)}


def all_shapes(lo, hi):
    """键号 lo..hi 上所有 BST 形状（Catalan 数个）。"""
    if lo > hi:
        return [({}, None)]
    out = []
    for r in range(lo, hi + 1):
        for ls, lr in all_shapes(lo, r - 1):
            for rs, rr in all_shapes(r + 1, hi):
                s = {**ls, **rs, r: (lr, rr)}
                out.append((s, r))
    return out


def film() -> dict:
    out = {}
    tr = []
    cost, root = optimal_bst(P, Q, tr)
    out["trace"], out["cost"], out["root"] = tr, cost, root
    out["W"] = sum(P) + sum(Q)
    shape, top = rebuild(root, 0, len(P))
    out["shape"], out["top"] = shape, top
    out["abc_bal"] = shape_cost(ABC_BAL, ABC_P, ABC_Q)
    out["abc_skew"] = shape_cost(ABC_SKEW, ABC_P, ABC_Q)
    out["abc_W"] = sum(ABC_P) + sum(ABC_Q)
    c3, r3 = optimal_bst(ABC_P, ABC_Q)
    out["abc_opt"], out["abc_root"] = c3[0][3], r3[0][3]
    out["abc_all"] = sorted(shape_cost({**s, None: r}, ABC_P, ABC_Q) for s, r in all_shapes(1, 3))
    return out


if __name__ == "__main__":
    F = film()
    for e in F["trace"]:
        print(e)
    print("W", F["W"], "树", F["shape"], "根", F["top"])
    print("ABC", F["abc_bal"], F["abc_skew"], F["abc_W"], "最优", F["abc_opt"], F["abc_root"], F["abc_all"])
