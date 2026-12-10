"""B 树片的数据：按教材 dsa-modernization 11.4.1 节的文字算法补写的 m 阶 B 树（教材与课件都没有 B 树代码，
`code/ch11` 只实现了 B+ 树），插入「检索→插入叶→上溢取中位数分裂→向上传递」，删除「交换→删除→借→合并」，
借的时候把被删结点、兄弟、父分界码排成一列取中位数。每一步结构变化记一张快照，场景逐帧回放。

test_btree.py 对撞原书图 11.5→11.6→11.7（3 阶插入 14、55、19）和图 11.8（5 阶删除 120、150）的树形、检索访外次数、
插入访外 3h+1，并用随机插删对撞 sorted 集合与结构不变量。

结点名沿用原书图上的字母；分裂出的右半叫「原名 + ′」，新根叫 t。
"""
from __future__ import annotations

import bisect


class Node:
    def __init__(self, name: str, keys=(), kids=()):
        self.name = name
        self.keys = list(keys)
        self.kids: list[Node] = list(kids)

    @property
    def leaf(self) -> bool:
        return not self.kids


class BTree:
    def __init__(self, m: int):
        self.m = m
        self.root = Node("a")
        self.log: list[tuple] = []
        self.trace = False
        self.reads = self.writes = 0

    @property
    def min_keys(self) -> int:          # 非根结点至少 ⌈m/2⌉−1 个关键码
        return (self.m + 1) // 2 - 1

    # ------------------------------------------------------------ 装树、快照
    @classmethod
    def build(cls, m, spec, root="a"):
        """spec：名 → (关键码, 孩子名列表)。"""
        t = cls(m)
        made = {}

        def mk(name):
            keys, kids = spec[name]
            made[name] = Node(name, keys, [mk(k) for k in kids])
            return made[name]
        t.root = mk(root)
        assert t.validate(), "不是合法的 B 树"
        return t

    def snapshot(self) -> dict:
        nodes, kids = {}, {}

        def go(n):
            nodes[n.name] = list(n.keys)
            if n.kids:
                kids[n.name] = [c.name for c in n.kids]
                for c in n.kids:
                    go(c)
        go(self.root)
        return {"root": self.root.name, "nodes": nodes, "kids": kids, "height": self.height()}

    def note(self, kind, **info):
        if self.trace:
            self.log.append((kind, info, self.snapshot()))

    def names(self):
        return set(self.snapshot()["nodes"])

    def fresh(self, base):
        used, name = self.names(), base + "′"
        while name in used:
            name += "′"
        return name

    def height(self) -> int:
        h, n = 1, self.root
        while n.kids:
            h, n = h + 1, n.kids[0]
        return h

    def to_string(self) -> str:
        out, level = [], [self.root]
        while level:
            out.append(" ".join("[" + ",".join(map(str, n.keys)) + "]" for n in level))
            level = [c for n in level for c in n.kids]
        return " / ".join(out)

    def keys(self) -> list:
        def go(n):
            if n.leaf:
                return list(n.keys)
            out = []
            for i, c in enumerate(n.kids):
                out += go(c)
                if i < len(n.keys):
                    out.append(n.keys[i])
            return out
        return go(self.root)

    # ------------------------------------------------------------ 检索：返回走过的结点；命中再读一次数据盘
    def search(self, key):
        n, path = self.root, []
        while n is not None:
            path.append(n.name)
            i = bisect.bisect_left(n.keys, key)
            if i < len(n.keys) and n.keys[i] == key:
                return True, path, len(path) + 1          # 索引盘 len(path) 次 + 数据盘 1 次
            n = n.kids[i] if n.kids else None
        return False, path, len(path)

    # ------------------------------------------------------------ 插入
    def insert(self, key) -> bool:
        path, n = [], self.root
        while True:                                       # 第一步：检索
            path.append(n)
            i = bisect.bisect_left(n.keys, key)
            if i < len(n.keys) and n.keys[i] == key:
                return False                              # 已在树里：拒绝插入
            if n.leaf:
                break
            n = n.kids[i]
        self.reads += len(path)
        for p in path:
            self.note("read", node=p.name)
        dirty = {n.name}
        bisect.insort(n.keys, key)                        # 第二步：插入叶
        self.note("leaf_insert", node=n.name, key=key)
        lvl = len(path) - 1
        while len(n.keys) == self.m:                      # 第三、四步：上溢就分裂，向上传递
            mid = (self.m - 1 + 1) // 2                   # 左半 ⌈(m−1)/2⌉ 个，右半 ⌊(m−1)/2⌋ 个
            sep = n.keys[mid]
            right = Node(self.fresh(n.name), n.keys[mid + 1:], n.kids[mid + 1:] if n.kids else ())
            n.keys, n.kids = n.keys[:mid], n.kids[:mid + 1] if n.kids else []
            dirty |= {n.name, right.name}
            if lvl == 0:                                  # 根分裂：新根，树长高一层
                self.root = Node("t", [sep], [n, right])
                dirty.add("t")
                self.note("split", node=n.name, right=right.name, sep=sep, root=True)
                break
            parent = path[lvl - 1]
            i = parent.kids.index(n)
            parent.keys.insert(i, sep)
            parent.kids.insert(i + 1, right)
            dirty.add(parent.name)
            self.note("split", node=n.name, right=right.name, sep=sep, up=parent.name, root=False)
            n, lvl = parent, lvl - 1
        self.writes += len(dirty)
        return True

    # ------------------------------------------------------------ 删除：交换、删除、借、合并
    def delete(self, key) -> bool:
        path, n = [], self.root
        while n is not None:
            path.append(n)
            i = bisect.bisect_left(n.keys, key)
            if i < len(n.keys) and n.keys[i] == key:
                break
            n = n.kids[i] if n.kids else None
        if n is None:
            return False
        if not n.leaf:                                    # 第一步：不在叶层，先与后继交换
            s = n.kids[i + 1]
            path.append(s)
            while s.kids:
                s = s.kids[0]
                path.append(s)
            n.keys[i], s.keys[0] = s.keys[0], n.keys[i]
            self.note("swap", node=n.name, leaf=s.name, key=key, succ=n.keys[i])
            n, i = s, 0
        del n.keys[i]                                     # 第二步：在叶层删除
        self.note("leaf_erase", node=n.name, key=key)
        lvl = len(path) - 1
        while n is not self.root and len(n.keys) < self.min_keys:
            self.note("underflow", node=n.name)
            parent = path[lvl - 1]
            j = parent.kids.index(n)
            for sj in (j - 1, j + 1):                     # 第三步：先左后右，看兄弟能不能借
                if 0 <= sj < len(parent.kids):
                    sib = parent.kids[sj]
                    rich = len(sib.keys) > self.min_keys
                    self.note("look", node=sib.name, rich=rich)
                    if rich:
                        self.borrow(parent, min(j, sj))
                        return True
            self.merge(parent, j - 1 if j > 0 else j)     # 第四步：借不到就合并
            n, lvl = parent, lvl - 1
        if not self.root.keys and self.root.kids:         # 根被并空：树降低一层
            self.root = self.root.kids[0]
            self.note("collapse", root=self.root.name)
        return True

    def borrow(self, parent, i):
        """parent.kids[i]、分界码 parent.keys[i]、parent.kids[i+1] 排成一列，取中位数作新分界码。"""
        a, b = parent.kids[i], parent.kids[i + 1]
        pool = a.keys + [parent.keys[i]] + b.keys
        kids = a.kids + b.kids
        k = len(pool) // 2                                # 左边留 ⌈(n−1)/2⌉ 个
        a.keys, parent.keys[i], b.keys = pool[:k], pool[k], pool[k + 1:]
        if kids:
            a.kids, b.kids = kids[:k + 1], kids[k + 1:]
        self.note("borrow", left=a.name, right=b.name, sep=parent.keys[i], parent=parent.name)

    def merge(self, parent, i):
        a, b = parent.kids[i], parent.kids[i + 1]
        sep = parent.keys.pop(i)
        parent.kids.pop(i + 1)
        a.keys = a.keys + [sep] + b.keys
        a.kids = a.kids + b.kids
        self.note("merge", node=a.name, gone=b.name, sep=sep, parent=parent.name)

    # ------------------------------------------------------------ 结构不变量（定义的五条）
    def validate(self) -> bool:
        depths = set()

        def go(n, d, lo, hi, is_root):
            r = len(n.keys)
            if r > self.m - 1 or n.keys != sorted(set(n.keys)):
                return False
            if not is_root and r < self.min_keys:
                return False
            if is_root and r == 0 and n.kids:
                return False
            if any((lo is not None and k <= lo) or (hi is not None and k >= hi) for k in n.keys):
                return False
            if n.leaf:
                depths.add(d)
                return True
            if len(n.kids) != r + 1:                      # k 个孩子恰好 k−1 个关键码
                return False
            bounds = [lo] + n.keys + [hi]
            return all(go(c, d + 1, bounds[j], bounds[j + 1], False) for j, c in enumerate(n.kids))
        return go(self.root, 1, None, None, True) and len(depths) == 1


# ---------------------------------------------------------------- 原书图 11.5（3 阶）与图 11.8（5 阶）
FIG115 = {"a": ([18, 33], ["b", "c", "d"]),
          "b": ([12], ["e", "f"]), "c": ([23, 30], ["g", "h", "i"]), "d": ([48], ["j", "k"]),
          "e": ([10], []), "f": ([15], []), "g": ([20, 21], []), "h": ([24], []), "i": ([31], []),
          "j": ([45, 47], []), "k": ([50, 52], [])}
FIG118 = {"a": ([103], ["b", "c"]),
          "b": ([25, 50], ["d", "e", "f"]), "c": ([120, 150], ["g", "h", "i"]),
          "d": ([11, 15], []), "e": ([35, 43], []), "f": ([81, 95, 100], []),
          "g": ([108, 110, 115, 118], []), "h": ([134, 146], []), "i": ([156, 177], [])}


def insert_cost(h):            # 向下读 h 次；非根分裂各写 2 个，至多 h−1 个；根分裂写 3 个
    return h + 2 * (h - 1) + 3


def delete_cost(h, both=True):  # 读路径 h；读兄弟（两边 2(h−1) / 一边 h−1）；写合并结果 h−1；写根 1
    return h + (2 if both else 1) * (h - 1) + (h - 1) + 1


def film() -> dict:
    out = {}
    t = BTree.build(3, FIG115)
    out["fig115"] = t.snapshot()
    out["search"] = {k: t.search(k) for k in (31, 12)}
    t.trace = True
    out["ins"] = []
    for k in (14, 55, 19):
        t.log.clear()
        t.reads = t.writes = 0
        h = t.height()
        t.insert(k)
        out["ins"].append({"key": k, "log": list(t.log), "reads": t.reads, "writes": t.writes, "h_before": h,
                           "str": t.to_string(), "snap": t.snapshot()})
    u = BTree.build(5, FIG118)
    out["fig118"] = u.snapshot()
    u.trace = True
    out["del"] = []
    for k in (120, 150):
        u.log.clear()
        u.delete(k)
        out["del"].append({"key": k, "log": list(u.log), "str": u.to_string(), "snap": u.snapshot()})
    out["cost"] = {"ins3": insert_cost(3), "del4": delete_cost(4), "del5": delete_cost(5),
                   "del_one": delete_cost(4, both=False)}
    return out


if __name__ == "__main__":
    F = film()
    print(F["search"])
    for r in F["ins"]:
        print(r["key"], r["str"], "读", r["reads"], "写", r["writes"])
        for e in r["log"]:
            print("   ", e[0], e[1])
    for r in F["del"]:
        print(r["key"], r["str"])
        for e in r["log"]:
            print("   ", e[0], e[1])
    print(F["cost"])
