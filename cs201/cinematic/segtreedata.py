"""线段树片的数据：课件 ch12_advanced.js 第 12.5 节两页代码（迭代线段树 SegmentTree 原样；递归线段树的
_apply / _push / add 原样，课件只写了「query 结构相同」，query 按同一结构补写）。插桩只追加记录，不改原有语句。

test_segtree.py 用暴力数组对撞随机操作，并核对课件演示输出（22、4、62、86）与旁白里的数字。
"""
from __future__ import annotations

from itertools import accumulate

DATA = [5, 1, 4, 2, 7, 3, 6, 8]


# ================================================================ 前缀和
def prefix(data):
    return [0, *accumulate(data)]


# ================================================================ 迭代线段树（课件原样 + 插桩）
class SegmentTree:
    def __init__(self, data, func=lambda x, y: x + y, default=0):
        self.n, self.func, self.default = len(data), func, default
        self.tree = [default] * self.n + list(data)   # 叶子在 [n, 2n)
        self.log = []                                  # 插桩
        for i in range(self.n - 1, 0, -1):            # 自底向上建
            self.tree[i] = func(self.tree[2 * i], self.tree[2 * i + 1])
            self.log.append(("build", i, self.tree[i]))

    def update(self, p, value):         # a[p] = value
        self.log = []
        p += self.n
        self.tree[p] = value
        self.log.append(("set", p, value))
        while p > 1:
            self.tree[p >> 1] = self.func(self.tree[p], self.tree[p ^ 1])
            self.log.append(("up", p >> 1, self.tree[p >> 1], p ^ 1))
            p >>= 1                     # p ^ 1 是兄弟结点

    def query(self, l, r):              # [l, r)
        self.log = []
        res, l, r = self.default, l + self.n, r + self.n
        while l < r:
            self.log.append(("level", l, r))
            if l & 1:                   # l 是右孩子：父结点超出区间，单独计入
                res = self.func(res, self.tree[l]); self.log.append(("take", l, res)); l += 1  # noqa: E702
            if r & 1:                   # r 是右孩子：r-1 是左孩子，计入
                r -= 1; res = self.func(res, self.tree[r]); self.log.append(("take", r, res))  # noqa: E702
            l >>= 1; r >>= 1  # noqa: E702
        self.log.append(("stop", l, r))
        return res


# ================================================================ 递归线段树 + Lazy（课件原样 + 插桩）
class LazySegTree:
    def __init__(self, data):
        self.n = len(data)
        self.sum = [0] * (4 * self.n)
        self.tag = [0] * (4 * self.n)
        self.log = []
        self._build(data, 1, 0, self.n - 1)

    def _build(self, data, k, lo, hi):
        if lo == hi:
            self.sum[k] = data[lo]
            return
        mid = (lo + hi) // 2
        self._build(data, 2 * k, lo, mid)
        self._build(data, 2 * k + 1, mid + 1, hi)
        self.sum[k] = self.sum[2 * k] + self.sum[2 * k + 1]

    def _apply(self, k, lo, hi, v):     # 整段加 v：只改本结点
        self.sum[k] += v * (hi - lo + 1)
        self.tag[k] += v                # 「子树里每个数都还欠加 tag」

    def _push(self, k, lo, hi):         # 要往下走时才把账交给孩子
        if self.tag[k]:
            self.log.append(("push", k, self.tag[k]))
            mid = (lo + hi) // 2
            self._apply(2 * k, lo, mid, self.tag[k])
            self._apply(2 * k + 1, mid + 1, hi, self.tag[k])
            self.tag[k] = 0

    def add(self, l, r, v, k=1, lo=0, hi=None):    # 闭区间 [l, r]
        hi = self.n - 1 if hi is None else hi
        if r < lo or hi < l:
            return                      # 不相交
        if l <= lo and hi <= r:
            self._apply(k, lo, hi, v); self.log.append(("tag", k, lo, hi)); return      # 完全覆盖：记账即走  # noqa: E702
        self.log.append(("down", k, lo, hi))
        self._push(k, lo, hi)
        mid = (lo + hi) // 2
        self.add(l, r, v, 2 * k, lo, mid)
        self.add(l, r, v, 2 * k + 1, mid + 1, hi)
        self.sum[k] = self.sum[2 * k] + self.sum[2 * k + 1]
        self.log.append(("pull", k, self.sum[k]))

    # 课件：「query 结构相同：完全覆盖直接返回 sum[k]，否则先 _push 再分两半」
    def query(self, l, r, k=1, lo=0, hi=None):     # 闭区间 [l, r]
        hi = self.n - 1 if hi is None else hi
        if r < lo or hi < l:
            return 0
        if l <= lo and hi <= r:
            self.log.append(("hit", k, lo, hi, self.sum[k]))
            return self.sum[k]
        self.log.append(("down", k, lo, hi))
        self._push(k, lo, hi)
        mid = (lo + hi) // 2
        return self.query(l, r, 2 * k, lo, mid) + self.query(l, r, 2 * k + 1, mid + 1, hi)

    def ranges(self):
        """结点编号 → 管辖区间 [lo, hi]。"""
        out = {}

        def go(k, lo, hi):
            out[k] = (lo, hi)
            if lo < hi:
                mid = (lo + hi) // 2
                go(2 * k, lo, mid)
                go(2 * k + 1, mid + 1, hi)
        go(1, 0, self.n - 1)
        return out


# ---------------------------------------------------------------- 片中的演示
UPD = (2, 9)            # 单点修改：a[2] 由 4 改成 9
Q = (2, 7)              # 半开区间查询
ADD = (1, 5, 10)        # 闭区间加
Q2, Q3, Q4 = (2, 6), (0, 7), (3, 4)   # Q4 跨过打了标记的结点，演示下传


def film() -> dict:
    out = {"data": DATA}
    p = prefix(DATA)
    out["prefix"] = p
    out["prefix_q"] = p[Q[1]] - p[Q[0]]
    out["prefix_touched"] = len(DATA) - UPD[0]           # 改 a[2] 要重算的前缀和个数 p[3..8]
    st = SegmentTree(DATA)
    out["build_log"] = list(st.log)
    out["tree0"] = list(st.tree)
    out["q"] = st.query(*Q)
    out["q_log"] = list(st.log)
    st.update(*UPD)
    out["u_log"] = list(st.log)
    out["tree1"] = list(st.tree)
    out["q_after"] = st.query(*Q)
    out["max_demo"] = SegmentTree([5, 1, 4, 2], max, float("-inf")).query(1, 4)
    lz = LazySegTree(DATA)
    out["ranges"] = lz.ranges()
    out["lz_sum0"] = {k: lz.sum[k] for k in out["ranges"]}
    lz.log = []
    lz.add(*ADD)
    out["add_log"] = list(lz.log)
    out["lz_sum1"] = {k: lz.sum[k] for k in out["ranges"]}
    out["lz_tag1"] = {k: lz.tag[k] for k in out["ranges"] if lz.tag[k]}
    lz.log = []
    out["q2"] = lz.query(*Q2)
    out["q2_log"] = list(lz.log)
    out["lz_tag2"] = {k: lz.tag[k] for k in out["ranges"] if lz.tag[k]}
    out["lz_sum2"] = {k: lz.sum[k] for k in out["ranges"]}
    lz.log = []
    out["q3"] = lz.query(*Q3)
    out["q3_log"] = list(lz.log)
    lz.log = []
    out["q4"] = lz.query(*Q4)
    out["q4_log"] = list(lz.log)
    out["lz_tag4"] = {k: lz.tag[k] for k in out["ranges"] if lz.tag[k]}
    out["lz_sum4"] = {k: lz.sum[k] for k in out["ranges"]}
    out["after_add"] = [v + (ADD[2] if ADD[0] <= i <= ADD[1] else 0) for i, v in enumerate(DATA)]
    return out


if __name__ == "__main__":
    F = film()
    print("前缀和", F["prefix"], F["prefix_q"])
    print("树", F["tree0"], "查询", F["q"], F["q_log"])
    print("改", F["u_log"], F["q_after"], F["max_demo"])
    print("add", F["add_log"], F["lz_tag1"])
    print("q2", F["q2"], F["q2_log"], F["lz_tag2"])
    print("q3", F["q3"], F["q3_log"])
    print("q4", F["q4"], F["q4_log"], F["lz_tag4"])
