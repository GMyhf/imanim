"""红黑树片的数据：教材 dsa-modernization 11.5 节（原书 11.6）只讲规则、不写实现，这里按原书的两条插入规则补写：
- 情况 2（父红、叔父红）：父与叔父着黑、祖父着红，把祖父当新的 X 继续向上；到根就把根改回黑。
- 情况 1（父红、叔父黑）：取「双红两个结点 + 祖父」三个键的中位数当新子根、着黑，另两个当孩子、着红
  （原书图 11.18 的 LL、LR、RL、RR 四种其实是这一个动作，即三结点重构）。

每一步记一张快照（shape：键 → (左, 右)，None 键指根；color：键 → "R"/"B"），场景逐帧回放。
test_rbtree.py 对撞原书图 11.20、随机插入对撞 sorted 集合、三条颜色约束与树高上界 2·log2(n+1)。
"""
from __future__ import annotations

import math


class RBTree:
    def __init__(self):
        self.root = None
        self.left, self.right, self.parent, self.color = {}, {}, {}, {}
        self.log: list[tuple] = []
        self.trace = False
        self.restructures = self.recolors = 0

    # ------------------------------------------------------------ 快照
    def shape(self) -> dict:
        s = {None: self.root}
        for k in self.color:
            s[k] = (self.left[k], self.right[k])
        return s

    def note(self, kind, **info):
        if self.trace:
            self.log.append((kind, info, self.shape(), dict(self.color)))

    def height(self, k="root") -> int:
        """只数内部结点的高度（空树 0）。"""
        if k == "root":
            k = self.root
        return 0 if k is None else 1 + max(self.height(self.left[k]), self.height(self.right[k]))

    def inorder(self, k="root") -> list:
        if k == "root":
            k = self.root
        return [] if k is None else self.inorder(self.left[k]) + [k] + self.inorder(self.right[k])

    # ------------------------------------------------------------ 装树（原书图上的树）
    @classmethod
    def build(cls, spec, root):
        """spec：键 → (颜色, 左, 右)。"""
        t = cls()
        t.root = root
        t.parent[root] = None
        for k, (c, l, r) in spec.items():
            t.color[k], t.left[k], t.right[k] = c, l, r
            for ch in (l, r):
                if ch is not None:
                    t.parent[ch] = k
        assert t.valid(), "不是合法的红黑树"
        return t

    # ------------------------------------------------------------ 插入
    def insert(self, key) -> bool:
        p, cur = None, self.root
        while cur is not None:                      # 先按二叉搜索树找位置
            if key == cur:
                return False
            p, cur = cur, (self.left[cur] if key < cur else self.right[cur])
        self.left[key] = self.right[key] = None
        self.parent[key] = p
        self.color[key] = "R"                       # 新结点着红：不改任何路径的黑结点数
        if p is None:
            self.root = key
        elif key < p:
            self.left[p] = key
        else:
            self.right[p] = key
        self.note("insert", key=key)
        self.fix(key)
        return True

    def fix(self, x):
        while True:
            p = self.parent[x]
            if p is None:                           # x 是根：改回黑（树的黑高加 1）
                if self.color[x] == "R":
                    self.color[x] = "B"
                    self.note("root_black", key=x)
                return
            if self.color[p] == "B":                # 父黑：没有冲突
                self.note("ok", key=x, parent=p)
                return
            g = self.parent[p]                      # 父红则父不是根，祖父一定存在且为黑
            u = self.right[g] if self.left[g] == p else self.left[g]
            if u is not None and self.color[u] == "R":
                self.color[p] = self.color[u] = "B"     # 情况 2：父、叔父着黑，祖父着红，问题上移两层
                self.color[g] = "R"
                self.recolors += 1
                self.note("recolor", x=x, parent=p, uncle=u, grand=g)
                x = g
                continue
            self.restructure(x, p, g)               # 情况 1：叔父黑，取中位数重构
            return

    def restructure(self, x, p, g):
        a, b, c = sorted((x, p, g))
        # 四棵子树 T0..T3：三个结点的孩子里不属于这三个结点的，按中序排开
        trio = {x, p, g}
        order = []

        def ino(k):
            if k is None or k not in trio:
                order.append(("sub", k))
                return
            ino(self.left[k])
            order.append(("node", k))
            ino(self.right[k])
        ino(g)
        t = [k for kind, k in order if kind == "sub"]
        top = self.parent[g]
        shape_kind = ("L" if self.left[g] == p else "R") + ("L" if self.left[p] == x else "R")
        # 重新挂接：b 当子根，a、c 当孩子
        self.left[a], self.right[a] = t[0], t[1]
        self.left[c], self.right[c] = t[2], t[3]
        self.left[b], self.right[b] = a, c
        for k, ch in ((a, t[0]), (a, t[1]), (c, t[2]), (c, t[3])):
            if ch is not None:
                self.parent[ch] = k
        self.parent[a] = self.parent[c] = b
        self.parent[b] = top
        if top is None:
            self.root = b
        elif self.left[top] == g:
            self.left[top] = b
        else:
            self.right[top] = b
        self.color[b], self.color[a], self.color[c] = "B", "R", "R"
        self.restructures += 1
        self.note("restructure", form=shape_kind, trio=(a, b, c), x=x, parent=p, grand=g)

    # ------------------------------------------------------------ 三条颜色约束
    def black_height(self, k):
        """到后代空叶每条路径上的黑结点数（不同则返回 None）。"""
        if k is None:
            return 1
        lh, rh = self.black_height(self.left[k]), self.black_height(self.right[k])
        if lh is None or rh is None or lh != rh:
            return None
        return lh + (self.color[k] == "B")

    def valid(self) -> bool:
        if self.root is not None and self.color[self.root] != "B":
            return False
        for k, c in self.color.items():
            if c == "R" and any(ch is not None and self.color[ch] == "R" for ch in (self.left[k], self.right[k])):
                return False
        ino = self.inorder()
        return ino == sorted(ino) and self.black_height(self.root) is not None


# ---------------------------------------------------------------- 原书图 11.20（插入 4 之前）
FIG1120 = {11: ("B", 2, 14), 2: ("R", 1, 7), 14: ("B", None, 15), 1: ("B", None, None),
           7: ("B", 5, 8), 5: ("R", None, None), 8: ("R", None, None), 15: ("R", None, None)}


def bst_height(keys) -> int:
    """不做任何调整的二叉搜索树按次序插入后的高度。"""
    left, right, root = {}, {}, None

    def h(k):
        return 0 if k is None else 1 + max(h(left[k]), h(right[k]))
    for k in keys:
        left[k] = right[k] = None
        if root is None:
            root = k
            continue
        cur = root
        while True:
            side = left if k < cur else right
            if side[cur] is None:
                side[cur] = k
                break
            cur = side[cur]
    return h(root)


def bound(n) -> float:
    return 2 * math.log2(n + 1)


SEQ_N = 15


def film() -> dict:
    out = {}
    t = RBTree.build(FIG1120, 11)
    out["fig_shape"], out["fig_color"] = t.shape(), dict(t.color)
    t.trace = True
    t.insert(4)
    out["ins4"] = list(t.log)
    out["after_shape"], out["after_color"] = t.shape(), dict(t.color)

    s = RBTree()
    s.trace = True
    steps = []
    for k in range(1, SEQ_N + 1):
        s.log.clear()
        s.insert(k)
        steps.append({"key": k, "log": list(s.log), "shape": s.shape(), "color": dict(s.color)})
    out["seq"] = steps
    out["seq_height"] = s.height()
    out["seq_restructures"], out["seq_recolors"] = s.restructures, s.recolors
    out["seq_bst_height"] = bst_height(range(1, SEQ_N + 1))
    out["seq_bound"] = bound(SEQ_N)
    out["seq_black_height"] = s.black_height(s.root) - 1      # 不数空叶
    return out


if __name__ == "__main__":
    F = film()
    for e in F["ins4"]:
        print(e[0], e[1])
    print(F["after_shape"], F["after_color"])
    print("顺序插入 1..%d：高 %d（BST %d，上界 %.2f），重构 %d 次、换色 %d 次，黑高 %d" % (
        SEQ_N, F["seq_height"], F["seq_bst_height"], F["seq_bound"], F["seq_restructures"], F["seq_recolors"],
        F["seq_black_height"]))
    for st in F["seq"]:
        print(st["key"], [(e[0], e[1].get("form", "")) for e in st["log"]])
