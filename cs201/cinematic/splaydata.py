"""AVL 删除、最瘦 AVL 与伸展树片的数据：教材 dsa-modernization `code/ch12/balanced_trees/modern.hpp` 的 AvlTree、
SplayTree 逐函数翻成 Python 并插桩。C++ 里按值传递再接回的 `unique_ptr<Node>&`（如 `node->left = erase(...)`、
`rotate_right(t)` 改写引用）在这里写成 (owner, attr) 链接：旋转当场写回父结点，所以递归中途拍的快照就是整棵树
的真实样子。每次旋转、删除、顶替后记一张快照（shape：键 → (左, 右)，None 键指根），场景逐帧回放。

test_splay.py 用 C++ test.cpp 里的断言值、随机插删对撞 sorted 集合、AVL 平衡与高度上界、旁白数字来核对。
"""
from __future__ import annotations

import math


class Node:
    __slots__ = ("key", "height", "left", "right")

    def __init__(self, key):
        self.key, self.height, self.left, self.right = key, 1, None, None


def get(link):
    return getattr(*link)


def put(link, node):
    setattr(*link, node)


def shape_of(root) -> dict:
    s = {None: root.key if root else None}

    def go(n):
        if n is None:
            return
        s[n.key] = (n.left.key if n.left else None, n.right.key if n.right else None)
        go(n.left)
        go(n.right)
    go(root)
    return s


def depth_of(root, key) -> int:
    d, n = 1, root
    while n is not None and n.key != key:
        n, d = (n.left if key < n.key else n.right), d + 1
    return d


def tree_height(n) -> int:
    return 0 if n is None else 1 + max(tree_height(n.left), tree_height(n.right))


def inorder(n) -> list:
    return [] if n is None else inorder(n.left) + [n.key] + inorder(n.right)


# ================================================================ AVL
class AvlTree:
    def __init__(self):
        self.root = None
        self.size = 0
        self.log: list[tuple] = []
        self.trace = False

    def note(self, kind, **info):
        if self.trace:
            self.log.append((kind, info, shape_of(self.root)))

    @staticmethod
    def height_of(n):
        return n.height if n else 0

    @classmethod
    def refresh(cls, n):
        n.height = 1 + max(cls.height_of(n.left), cls.height_of(n.right))

    @classmethod
    def balance_factor(cls, n):
        """平衡因子：右子树高 − 左子树高。"""
        return cls.height_of(n.right) - cls.height_of(n.left) if n else 0

    def rotate_left(self, link):
        x = get(link)
        y = x.right
        x.right = y.left
        self.refresh(x)
        y.left = x
        self.refresh(y)
        put(link, y)
        self.note("rotate", dir="left", at=x.key, up=y.key)

    def rotate_right(self, link):
        y = get(link)
        x = y.left
        y.left = x.right
        self.refresh(y)
        x.right = y
        self.refresh(x)
        put(link, x)
        self.note("rotate", dir="right", at=y.key, up=x.key)

    # ------------------------------------------------------------ 插入（建树用；与 C++ insert 同）
    def insert(self, key):
        self._insert((self, "root"), key)

    def _insert(self, link, key):
        node = get(link)
        if node is None:
            self.size += 1
            put(link, Node(key))
            return
        if key < node.key:
            self._insert((node, "left"), key)
        elif key > node.key:
            self._insert((node, "right"), key)
        else:
            return
        self.refresh(node)
        b = self.balance_factor(node)
        if b > 1:
            if key < node.right.key:
                self.rotate_right((node, "right"))
            self.rotate_left(link)
        elif b < -1:
            if key > node.left.key:
                self.rotate_left((node, "left"))
            self.rotate_right(link)

    # ------------------------------------------------------------ 删除：回溯时按子树的平衡因子判方向
    def erase(self, key):
        self._erase((self, "root"), key)

    def _erase(self, link, key):
        node = get(link)
        if node is None:
            return
        if key < node.key:
            self._erase((node, "left"), key)
        elif key > node.key:
            self._erase((node, "right"), key)
        else:
            if node.left is None:
                self.size -= 1
                put(link, node.right)
                self.note("remove", key=key)
                return
            if node.right is None:
                self.size -= 1
                put(link, node.left)
                self.note("remove", key=key)
                return
            succ = node.right                     # 两个孩子都在：右子树最小键顶上来
            while succ.left:
                succ = succ.left
            self.note("replace", key=node.key, by=succ.key)
            node.key = succ.key
            self._erase((node, "right"), node.key)
        self.refresh(node)
        b = self.balance_factor(node)
        if self.trace:
            self.log.append(("check", {"key": node.key, "bf": b}, shape_of(self.root)))
        if b > 1:
            if self.balance_factor(node.right) < 0:
                self.rotate_right((node, "right"))
            self.rotate_left(link)
        elif b < -1:
            if self.balance_factor(node.left) > 0:
                self.rotate_left((node, "left"))
            self.rotate_right(link)

    def height(self):
        return tree_height(self.root)

    def balanced(self) -> bool:
        def go(n):
            if n is None:
                return True, 0
            a, ha = go(n.left)
            b, hb = go(n.right)
            return a and b and abs(ha - hb) <= 1 and n.height == 1 + max(ha, hb), 1 + max(ha, hb)
        return go(self.root)[0]


def avl_bound(n) -> float:
    """C++ 测试里断言的上界 1.4405·log2(n+2) − 0.3277。"""
    return 1.4405 * math.log2(n + 2) - 0.3277


# ------------------------------------------------------------ 最瘦的 AVL 树（Fibonacci 树）
def thin_counts(hmax) -> list:
    """N(h)：高为 h 的 AVL 树最少几个结点（叶高 1）。N(1)=1，N(2)=2，N(h)=N(h−1)+N(h−2)+1。"""
    n = [0, 1, 2]
    while len(n) <= hmax:
        n.append(n[-1] + n[-2] + 1)
    return n[1:hmax + 1]


def thin_tree(h) -> AvlTree:
    """左高右矮的最瘦 AVL 树，关键码按中序编号 1..N(h)。"""
    counter = [0]

    def build(h):
        if h <= 0:
            return None
        left = build(h - 1)
        counter[0] += 1
        node = Node(counter[0])
        node.left = left
        node.right = build(h - 2)
        AvlTree.refresh(node)
        return node
    t = AvlTree()
    t.root = build(h)
    t.size = counter[0]
    return t


def worst_delete(h):
    """在高为 h 的最瘦 AVL 树里挑一次删除：做旋转修复的祖先层数最多（并列取旋转次数多、键大的）。"""
    best = None
    for k in range(1, thin_counts(h)[-1] + 1):
        t = thin_tree(h)
        t.trace = True
        t.erase(k)
        score = (len(_levels(t.log)), sum(e[0] == "rotate" for e in t.log), k)
        best = max(best or score, score)
    return best[2]


def _levels(log):
    """一次删除里在几个不同的祖先处做了旋转修复（双旋转算一处）。"""
    sites, prev_check = [], None
    for kind, info, _ in log:
        if kind == "check":
            prev_check = info["key"]
        elif kind == "rotate" and prev_check is not None:
            if not sites or sites[-1] != prev_check:
                sites.append(prev_check)
    return sites


# ================================================================ 伸展树
class SplayTree:
    def __init__(self):
        self.root = None
        self.size = 0
        self.log: list[tuple] = []
        self.trace = False

    def note(self, kind, **info):
        if self.trace:
            self.log.append((kind, info, shape_of(self.root)))

    def rotate_left(self, link):
        t = get(link)
        r = t.right
        t.right = r.left
        r.left = t
        put(link, r)
        self.note("rotate", dir="left", at=t.key, up=r.key)

    def rotate_right(self, link):
        t = get(link)
        l_ = t.left
        t.left = l_.right
        l_.right = t
        put(link, l_)
        self.note("rotate", dir="right", at=t.key, up=l_.key)

    def splay(self, link, key):
        """把 key（或最接近它的键）旋到 link 所指子树的根；与 C++ splay 逐句对应。"""
        t = get(link)
        if t is None or t.key == key:
            return
        if key < t.key:
            if t.left is None:
                return
            if key < t.left.key:                          # 左-左，一字形
                self.note("zigzig", at=t.key)
                self.splay((t.left, "left"), key)
                self.rotate_right(link)
            elif key > t.left.key:                        # 左-右，之字形
                self.note("zigzag", at=t.key)
                self.splay((t.left, "right"), key)
                if t.left.right:
                    self.rotate_left((t, "left"))
            t = get(link)
            if t.left:
                self.rotate_right(link)
        else:
            if t.right is None:
                return
            if key > t.right.key:                         # 右-右，一字形
                self.note("zigzig", at=t.key)
                self.splay((t.right, "right"), key)
                self.rotate_left(link)
            elif key < t.right.key:                       # 右-左，之字形
                self.note("zigzag", at=t.key)
                self.splay((t.right, "left"), key)
                if t.right.left:
                    self.rotate_right((t, "right"))
            t = get(link)
            if t.right:
                self.rotate_left(link)

    def contains(self, key) -> bool:
        self.splay((self, "root"), key)
        return self.root is not None and self.root.key == key

    def insert(self, key):
        link = (self, "root")
        if self.root is None:
            self.root = Node(key)
            self.size += 1
            self.note("insert", key=key)
            return
        self.splay(link, key)
        node = self.root
        if node.key == key:
            return
        fresh = Node(key)
        if key < node.key:
            fresh.right = node
            fresh.left = node.left
            node.left = None
        else:
            fresh.left = node
            fresh.right = node.right
            node.right = None
        self.root = fresh
        self.size += 1
        self.note("insert", key=key)

    def root_key(self):
        return self.root.key if self.root else 0


def build(spec, root):
    """spec：键 → (左, 右)。按给定形状直接装树（伸展树演示用）。"""
    nodes = {k: Node(k) for k in spec}
    for k, (l_, r) in spec.items():
        nodes[k].left = nodes.get(l_)
        nodes[k].right = nodes.get(r)
    t = SplayTree()
    t.root = nodes[root]
    t.size = len(nodes)
    return t


def move_to_root(spec, root, key):
    """对照：逐层单旋转把 key 提到根（不分一字形、之字形）。返回结果树。"""
    t = build(spec, root)
    t.trace = True

    def go(link):
        n = get(link)
        if n.key == key:
            return
        if key < n.key:
            go((n, "left"))
            t.rotate_right(link)
        else:
            go((n, "right"))
            t.rotate_left(link)
    go((t, "root"))
    return t


# ---------------------------------------------------------------- 片中用到的几棵树
CHAIN7 = {k: (None, k + 1 if k < 7 else None) for k in range(1, 8)}       # 1 到 7 的右链

# a = 40 在第 7 层；自下而上先一字形（40、45、50），再之字形（35、60），再之字形（30、70）
DEEP = {70: (30, 80), 30: (20, 60), 60: (35, 65), 35: (32, 50), 50: (45, 55), 45: (40, 48), 40: (38, 42),
        20: (None, None), 80: (None, None), 65: (None, None), 32: (None, None), 55: (None, None),
        48: (None, None), 38: (None, None), 42: (None, None)}
DEEP_ROOT, DEEP_KEY = 70, 40

SEQ_N = 8


def film() -> dict:
    out = {}
    # 最瘦 AVL
    out["thin_counts"] = thin_counts(7)                               # 1 2 4 7 12 20 33
    out["thin_shapes"] = {h: shape_of(thin_tree(h).root) for h in range(1, 6)}
    h = 5
    k = worst_delete(h)
    t = thin_tree(h)
    out["del_tree"] = shape_of(t.root)
    out["del_h"] = h
    t.trace = True
    h0 = t.height()
    t.erase(k)
    out["del_key"] = k
    out["del_log"] = list(t.log)
    out["del_levels"] = _levels(t.log)
    out["del_rotations"] = sum(e[0] == "rotate" for e in t.log)
    out["del_heights"] = (h0, t.height())
    out["del_after"] = shape_of(t.root)
    # 伸展：1..7 右链访问 7
    c = build(CHAIN7, 1)
    c.trace = True
    c.contains(7)
    out["chain_log"] = list(c.log)
    out["chain_after"] = shape_of(c.root)
    out["chain_height"] = tree_height(c.root)
    m = move_to_root(CHAIN7, 1, 7)
    out["mtr_log"] = list(m.log)
    out["mtr_after"] = shape_of(m.root)
    out["mtr_height"] = tree_height(m.root)
    # 第 7 层的 40
    d = build(DEEP, DEEP_ROOT)
    out["deep_depth"] = depth_of(d.root, DEEP_KEY)
    out["deep_height"] = tree_height(d.root)
    d.trace = True
    d.contains(DEEP_KEY)
    out["deep_log"] = list(d.log)
    out["deep_after"] = shape_of(d.root)
    out["deep_height_after"] = tree_height(d.root)
    # 均摊：顺序插入 1..8 得到一条链，再访问 1
    s = SplayTree()
    s.trace = True
    ins = []
    for k in range(1, SEQ_N + 1):
        s.log.clear()
        s.insert(k)
        ins.append(shape_of(s.root))
    out["seq_inserts"] = ins
    out["seq_height"] = tree_height(s.root)
    out["seq_depth1"] = depth_of(s.root, 1)
    s.log.clear()
    s.contains(1)
    out["seq_log"] = list(s.log)
    out["seq_after"] = shape_of(s.root)
    out["seq_height_after"] = tree_height(s.root)
    return out


if __name__ == "__main__":
    F = film()
    print("最瘦", F["thin_counts"])
    print("删", F["del_key"], "层", F["del_levels"], "转", F["del_rotations"], F["del_heights"])
    for e in F["del_log"]:
        print("  ", e[0], e[1])
    print("链访问 7 后高", F["chain_height"], "逐层单旋高", F["mtr_height"], F["chain_after"][None])
    print([(e[0], e[1]) for e in F["chain_log"]])
    print("deep", F["deep_depth"], F["deep_height"], "->", F["deep_height_after"], F["deep_after"][None])
    print([(e[0], e[1]) for e in F["deep_log"]])
    print("seq", F["seq_height"], F["seq_depth1"], "->", F["seq_height_after"])
