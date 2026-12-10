"""Patricia 片的数据：教材 dsa-modernization `code/ch12/trie/modern.py`（与 modern.hpp 同一算法）的 Patricia 部分
逐函数插桩——bit_of、_first_differing_bit、insert（降到叶 → 求首个不同位 → 从根重走、插到位号递增处）、contains。

讲义图 12.19/12.20 的七个数（2、5、9、17、41、45、63，6 位编码）用同一套插入算法，只把「取第几位」换成按 6 位整数
取（按讲义图补写，教材代码只处理字符串）；二叉 Trie（按区间 [0, 64) 对半分，直到每个元素独占一个叶）也在这里建。
test_patricia.py 对撞 C++ demo 输出、暴力 Trie 结点数、随机插入后的查找，以及旁白稿里的数。

快照格式（给 TreeView 用）：shape = {None: 根, 结点id: (左, 右)}；内部结点 id 写作 "b<位号>.<序号>"（label() 取位号），叶 id 就是关键码。
"""
from __future__ import annotations


# ---------------------------------------------------------------- 教材 modern.py（原样，只加插桩）
def bit_of(key: str, index: int) -> bool:
    """键的第 index 位（从最高位数起）。超出键长一律当 0。"""
    byte = index // 8
    if byte >= len(key):
        return False
    return bool((ord(key[byte]) >> (7 - index % 8)) & 1)


def _first_differing_bit(left: str, right: str, bit=bit_of, width=None):
    longest = max(len(left), len(right)) if width is None else 0
    bits = (longest + 1) * 8 if width is None else width
    for index in range(bits):
        if bit(left, index) != bit(right, index):
            return index
    return None


class _PatriciaNode:
    serial = 0

    def __init__(self, bit, key):
        _PatriciaNode.serial += 1
        self.nid = f"b{bit}.{_PatriciaNode.serial}"   # 插桩：给画面用的稳定 id（同一位号可出现在不同子树）
        self.bit = bit
        self.key = key
        self.left = None
        self.right = None

    def is_internal(self) -> bool:
        return self.bit is not None


class PatriciaTree:
    """bit / width 两个参数只为讲义图的 6 位整数而加；缺省就是教材的字符串版本。"""

    def __init__(self, bit=bit_of, width=None) -> None:
        self._root = None
        self._size = 0
        self._internal = 0
        self.bit, self.width = bit, width
        self.log: list = []

    def _descend(self, key):
        node, path = self._root, []
        while node is not None and node.is_internal():
            path.append(node.bit)
            node = node.right if self.bit(key, node.bit) else node.left
        return node, path

    def insert(self, key) -> bool:
        if self._root is None:
            self._root = _PatriciaNode(None, key)
            self._size = 1
            self.log.append({"key": key, "first": True, "shape": self.shape()})
            return True
        leaf, path = self._descend(key)
        if leaf is not None and leaf.key == key:
            return False
        differing = _first_differing_bit(leaf.key, key, self.bit, self.width)
        if differing is None:
            return False
        parent = None
        node = self._root
        walk = []
        while node.is_internal() and node.bit < differing:
            walk.append(node.bit)
            parent = node
            node = node.right if self.bit(key, node.bit) else node.left
        fresh = _PatriciaNode(None, key)
        branch = _PatriciaNode(differing, None)
        if self.bit(key, differing):
            branch.left, branch.right = node, fresh
        else:
            branch.left, branch.right = fresh, node
        if parent is None:
            self._root = branch
        elif self.bit(key, parent.bit):
            parent.right = branch
        else:
            parent.left = branch
        self._size += 1
        self._internal += 1
        self.log.append({"key": key, "descend": path, "leaf": leaf.key, "diff": differing, "walk": walk,
                         "at_root": parent is None, "new_right": bool(self.bit(key, differing)),
                         "shape": self.shape()})
        return True

    def contains(self, key) -> bool:
        leaf, _ = self._descend(key)
        return leaf is not None and leaf.key == key

    def lookup(self, key):
        """插桩版 contains：返回 (是否命中, 沿途看的位号, 落到的叶)。"""
        leaf, path = self._descend(key)
        return (leaf is not None and leaf.key == key), path, (None if leaf is None else leaf.key)

    def size(self) -> int:
        return self._size

    def internal_count(self) -> int:
        return self._internal

    def probe_depth(self, key) -> int:
        return len(self._descend(key)[1])

    def shape(self) -> dict:
        out = {}

        def nid(n):
            return n.nid if n.is_internal() else n.key

        def go(n):
            if n.is_internal():
                out[nid(n)] = (nid(n.left), nid(n.right))
                go(n.left)
                go(n.right)
            else:
                out[nid(n)] = (None, None)
        if self._root is not None:
            go(self._root)
        out[None] = None if self._root is None else nid(self._root)
        return out


def label(k) -> str:
    """画面上的结点文字：内部结点只显示位号。"""
    if isinstance(k, str) and k.startswith("b") and "." in k and k[1:k.index(".")].isdigit():
        return k[1:k.index(".")]
    return str(k)


# ---------------------------------------------------------------- 讲义图 12.19/12.20：6 位整数
NUMS = [2, 5, 9, 17, 41, 45, 63]
WIDTH = 6


def bit_int(v: int, index: int) -> bool:
    """6 位整数的第 index 位，最高位是第 0 位。"""
    return bool((v >> (WIDTH - 1 - index)) & 1)


def code(v: int) -> str:
    return format(v, f"0{WIDTH}b")


def binary_trie(nums, lo=0, hi=64):
    """按区间 [lo, hi) 对半分，直到区间里只剩一个元素。返回 shape（内部结点 id 写作 "lo-hi"）和单孩子结点。"""
    shape, single = {}, []

    def build(vals, lo, hi):
        if len(vals) == 1:
            shape[vals[0]] = (None, None)
            return vals[0]
        mid = (lo + hi) // 2
        left = [v for v in vals if v < mid]
        right = [v for v in vals if v >= mid]
        nid = f"{lo}-{hi}"
        l = build(left, lo, mid) if left else None
        r = build(right, mid, hi) if right else None
        if l is None or r is None:
            single.append(nid)
        shape[nid] = (l, r)
        return nid
    root = build(sorted(nums), lo, hi)
    shape[None] = root
    return shape, single


def compress(shape):
    """把二叉 Trie 的单孩子结点压掉（孩子顶上去）；返回新 shape 与每个内部结点的位号（= 它在原 Trie 里的深度）。"""
    depth = {}

    def dep(n, d):
        if n is None:
            return
        depth[n] = d
        if shape[n] != (None, None):
            dep(shape[n][0], d + 1)
            dep(shape[n][1], d + 1)
    dep(shape[None], 0)

    def up(n):
        while n is not None and shape[n] != (None, None) and None in shape[n]:
            n = shape[n][0] if shape[n][0] is not None else shape[n][1]
        return n
    out = {}
    for k, v in shape.items():
        if k is None or v == (None, None):
            if k is not None:
                out[k] = v
            continue
        if None in v:
            continue
        out[k] = (up(v[0]), up(v[1]))
    out[None] = up(shape[None])
    return out, {k: depth[k] for k, v in out.items() if k is not None and v != (None, None)}


def path_bits(shape, target):
    """从根到 target 的 0/1 串。"""
    def go(n, acc):
        if n is None:
            return None
        if n == target:
            return acc
        l, r = shape[n]
        return go(l, acc + "0") or go(r, acc + "1")
    return go(shape[None], "")


# ---------------------------------------------------------------- 字母 Trie 的结点数（暴力，用来对照）
def trie_nodes(words) -> int:
    return len({w[:i] for w in words for i in range(1, len(w) + 1)})


def char_bits(ch: str) -> str:
    return format(ord(ch), "08b")


WORDS = ["can", "car", "cat", "do"]


def film() -> dict:
    out = {}
    shape, single = binary_trie(NUMS)
    out["bt_shape"], out["bt_single"] = shape, single
    out["bt_paths"] = {v: path_bits(shape, v) for v in NUMS}
    out["bt_comp"], out["bt_bit"] = compress(shape)

    nt = PatriciaTree(bit_int, WIDTH)
    for v in NUMS:
        nt.insert(v)
    out["num_pat"] = nt.shape()
    out["num_internal"] = nt.internal_count()

    t = PatriciaTree()
    for w in WORDS:
        t.insert(w)
    out["log"] = t.log
    out["shape"] = t.shape()
    out["internal"] = t.internal_count()
    out["trie_nodes"] = trie_nodes(WORDS)
    out["chars"] = sum(map(len, WORDS))
    out["ac"] = _first_differing_bit("a", "c")
    out["a_ab"] = _first_differing_bit("a", "ab")
    out["ca"] = t.lookup("ca")
    out["car"] = t.lookup("car")
    return out


if __name__ == "__main__":
    F = film()
    print("二叉 Trie", F["bt_shape"], "单孩子", F["bt_single"])
    print("路径", F["bt_paths"])
    print("数 Patricia", F["num_pat"], F["num_internal"])
    for e in F["log"]:
        print({k: v for k, v in e.items() if k != "shape"})
    print(F["shape"], F["internal"], F["trie_nodes"], F["chars"], "a/c", F["ac"], "ca", F["ca"], "car", F["car"])
