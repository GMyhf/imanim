"""B+ 树片的数据：教材 dsa-modernization `code/ch11/bplus_tree/modern.hpp`（按原书 11.4.2 定义⑤，T-095）逐函数翻成
Python 并插桩。画面与旁白里的每个数字都从这里来；test_bplus.py 拿 C++ demo 的输出、原书图 11.9→11.10/11.11 的
树形与读写盘数、随机插删对撞 sorted 集合来核对。

约定（与 modern.hpp 相同）：order = m 是一个结点最多几个孩子；叶存 ⌈m/2⌉..m 个关键码；有 k 个孩子的内部结点
有 k 个关键码，第 i 个是第 i 棵子树最大码的复写；结点放进第 m+1 项时分裂，左半 ⌈(m+1)/2⌉ 项——只复写、不上移。
读写页的口径：一次插入或删除里同一页读过只算一次、改过只在最后写回一次，释放的页不写回。

插桩：每个结点带一个名字（原书图上的 a～l；分裂出的右半叫「原名 + ′」，新根叫 t），关键步骤后记一张快照
（见 snapshot()），场景按快照逐帧形变。
"""
from __future__ import annotations

import bisect


class Node:
    def __init__(self, leaf: bool, name: str = ""):
        self.leaf = leaf
        self.keys: list[int] = []          # 叶：关键码；内部：各子树最大码
        self.values: list[str] = []        # 仅叶
        self.children: list[Node] = []     # 仅内部结点，与 keys 一一对应
        self.next: Node | None = None      # 仅叶：横链
        self.name = name


class BPlusTree:
    def __init__(self, order: int, leaf_order: int | None = None):
        self.order = order
        self.leaf_order = order if leaf_order is None else leaf_order
        self.root = Node(True, "a")
        self.first_leaf = self.root
        self.size = 0
        self.reads = 0
        self.writes = 0
        self.op_reads: list[Node] = []
        self.op_dirty: list[Node] = []
        self.log: list[tuple] = []         # (事件, 说明, 快照)
        self.trace = False

    # ------------------------------------------------------------ 按页布局装树（原书的图）
    @classmethod
    def assemble(cls, order, leaves, fanouts, names=None):
        """leaves：各叶的关键码；fanouts[l]：自底向上第 l 层各内部结点的孩子数；names：自底向上逐层的结点名。"""
        tree = cls(order)
        level = []
        for i, keys in enumerate(leaves):
            leaf = Node(True, names[0][i] if names else "")
            leaf.keys = list(keys)
            leaf.values = [f"记录{k}" for k in keys]
            if level:
                level[-1].next = leaf
            tree.size += len(keys)
            level.append(leaf)
        tree.first_leaf = level[0]
        for li, counts in enumerate(fanouts):
            parents, nxt = [], 0
            for j, count in enumerate(counts):
                p = Node(False, names[li + 1][j] if names else "")
                for c in level[nxt:nxt + count]:
                    p.keys.append(c.keys[-1])           # 最大码复写
                    p.children.append(c)
                nxt += count
                parents.append(p)
            assert nxt == len(level)
            level = parents
        assert len(level) == 1
        tree.root = level[0]
        assert tree.validate()
        return tree

    # ------------------------------------------------------------ 插桩
    def snapshot(self) -> dict:
        """{root, nodes: 名→关键码, kids: 名→孩子名, leaves: 叶链次序, height}。"""
        nodes, kids = {}, {}

        def go(n):
            nodes[n.name] = list(n.keys)
            if not n.leaf:
                kids[n.name] = [c.name for c in n.children]
                for c in n.children:
                    go(c)
        go(self.root)
        chain, leaf = [], self.first_leaf
        while leaf is not None:
            chain.append(leaf.name)
            leaf = leaf.next
        return {"root": self.root.name, "nodes": nodes, "kids": kids, "leaves": chain, "height": self.height()}

    def note(self, kind, **info):
        if self.trace:
            self.log.append((kind, info, self.snapshot()))

    def fresh(self, base: str) -> str:
        used = set(self.snapshot()["nodes"])
        name = base + "′"
        while name in used:
            name += "′"
        return name

    # ------------------------------------------------------------ 公开操作
    def insert(self, key: int, value: str = "") -> bool:
        self.begin_op()
        split = {"happened": False, "right": None}
        added = self.insert_into(self.root, key, value or f"记录{key}", split)
        if split["happened"]:
            # 根裂了，树长高一层：新根的两个关键码就是两半各自的最大码。
            new_root = Node(False, "t")
            new_root.keys.append(self.root.keys[-1])
            new_root.keys.append(split["right"].keys[-1])
            new_root.children.append(self.root)
            new_root.children.append(split["right"])
            self.root = new_root
            self.mark_dirty(self.root)
            self.note("new_root", node="t")
        if added:
            self.size += 1
        self.end_op()
        return added

    def find(self, key: int):
        node, path = self.root, []
        while not node.leaf:
            self.reads += 1
            path.append(node.name)
            node = node.children[self.child_slot(node, key)]
        self.reads += 1
        path.append(node.name)
        at = bisect.bisect_left(node.keys, key)
        if at == len(node.keys) or node.keys[at] != key:
            return None, path
        return node.values[at], path

    def range(self, low: int, high: int):
        """范围扫描：找到下限所在的叶，然后沿叶链横着走，不再回到内部结点。返回 (结果, 读过的页)。"""
        out, pages = [], []
        if low > high:
            return out, pages
        node = self.root
        while not node.leaf:
            self.reads += 1
            pages.append(node.name)
            node = node.children[self.child_slot(node, low)]
        while node is not None:
            self.reads += 1
            pages.append(node.name)
            for i, k in enumerate(node.keys):
                if k > high:
                    return out, pages
                if k >= low:
                    out.append((k, node.values[i]))
            node = node.next
        return out, pages

    def erase(self, key: int) -> bool:
        self.begin_op()
        removed = self.erase_from(self.root, key)
        if removed:
            self.size -= 1
            # 根只剩一个孩子：删去根、让孩子当新根，树矮一层。
            if not self.root.leaf and len(self.root.children) == 1:
                self.forget(self.root)
                self.root = self.root.children[0]
                self.note("collapse")
        self.end_op()
        return removed

    def height(self) -> int:
        levels, node = 1, self.root
        while not node.leaf:
            levels += 1
            node = node.children[0]
        return levels

    def leaf_count(self) -> int:
        cnt, leaf = 0, self.first_leaf
        while leaf is not None:
            cnt += 1
            leaf = leaf.next
        return cnt

    def to_string(self) -> str:
        """与 C++ to_string() 同格式：[40,70,90] / [20,30,40] [50,60,70] ..."""
        out, level = [], [self.root]
        while level:
            out.append(" ".join("[" + ",".join(map(str, n.keys)) + "]" for n in level))
            level = [c for n in level for c in n.children]
        return " / ".join(out)

    def reset_counters(self):
        self.reads = self.writes = 0

    # ------------------------------------------------------------ 私有：与 modern.hpp 逐函数对应
    @staticmethod
    def entries(node) -> int:
        return len(node.keys)

    def max_entries(self, node) -> int:
        return self.leaf_order if node.leaf else self.order

    def min_entries(self, node) -> int:
        return (self.max_entries(node) + 1) // 2

    @staticmethod
    def child_slot(node, key) -> int:
        """第一个不小于 key 的路标；比全部路标都大时走最右的孩子。"""
        slot = bisect.bisect_left(node.keys, key)
        return slot if slot < len(node.keys) else len(node.keys) - 1

    def insert_into(self, node, key, value, split) -> bool:
        self.mark_read(node)
        self.note("read", node=node.name)
        if node.leaf:
            at = bisect.bisect_left(node.keys, key)
            self.mark_dirty(node)
            if at < len(node.keys) and node.keys[at] == key:
                node.values[at] = value
                return False
            node.keys.insert(at, key)
            node.values.insert(at, value)
            self.note("leaf_insert", node=node.name, key=key)
            if self.entries(node) > self.max_entries(node):
                self.split_node(node, split)
            return True
        slot = self.child_slot(node, key)
        if key > node.keys[slot]:
            # 比这棵子树原来的最大码还大（只会发生在最右孩子）：路标跟着改成新的最大码。
            node.keys[slot] = key
            self.mark_dirty(node)
        child_split = {"happened": False, "right": None}
        added = self.insert_into(node.children[slot], key, value, child_split)
        if child_split["happened"]:
            self.adopt_split(node, slot, child_split)
            if self.entries(node) > self.max_entries(node):
                self.split_node(node, split)
        return added

    def split_node(self, node, split):
        """结点放进第 m+1 项：左半留 ⌈(m+1)/2⌉ 项，其余搬进新结点。叶和内部结点一视同仁。"""
        keep = (self.entries(node) + 1) // 2
        right = Node(node.leaf, self.fresh(node.name))
        right.keys = node.keys[keep:]
        node.keys = node.keys[:keep]
        if node.leaf:
            right.values = node.values[keep:]
            node.values = node.values[:keep]
            right.next = node.next
            node.next = right
        else:
            right.children = node.children[keep:]
            node.children = node.children[:keep]
        self.mark_dirty(node)
        self.mark_dirty(right)
        split["happened"] = True
        split["right"] = right
        self.note("split", node=node.name, right=right.name, leaf=node.leaf)

    def adopt_split(self, parent, slot, child_split):
        """父结点收下分裂出的右半：原路标（右半的上界）留给右半，左半换成自己的新最大码。"""
        right_bound = parent.keys[slot]
        parent.keys[slot] = parent.children[slot].keys[-1]
        parent.keys.insert(slot + 1, right_bound)
        parent.children.insert(slot + 1, child_split["right"])
        self.mark_dirty(parent)
        self.note("adopt", node=parent.name, copied=parent.keys[slot])

    def erase_from(self, node, key) -> bool:
        self.mark_read(node)
        self.note("read", node=node.name)
        if node.leaf:
            at = bisect.bisect_left(node.keys, key)
            if at == len(node.keys) or node.keys[at] != key:
                return False
            del node.keys[at]
            del node.values[at]
            self.mark_dirty(node)
            self.note("leaf_erase", node=node.name, key=key)
            return True
        slot = self.child_slot(node, key)
        if key > node.keys[slot]:
            return False
        if not self.erase_from(node.children[slot], key):
            return False
        # 没有下溢时上层路标不动：它只是上界，不必对应一个真实存在的关键码。
        child = node.children[slot]
        if self.entries(child) < self.min_entries(child):
            self.note("underflow", node=child.name)
            self.rebalance(node, slot)
        return True

    def rebalance(self, parent, slot):
        """下溢处理：先看左兄弟、再看右兄弟能否借一项；都借不到就合并（有左兄弟就与左兄弟合并）。"""
        child = parent.children[slot]
        if slot > 0:
            left = parent.children[slot - 1]
            self.mark_read(left)
            self.note("look", node=left.name, rich=self.entries(left) > self.min_entries(left))
            if self.entries(left) > self.min_entries(left):
                self.borrow_from_left(parent, slot, left, child)
                return
        if slot + 1 < len(parent.children):
            right = parent.children[slot + 1]
            self.mark_read(right)
            self.note("look", node=right.name, rich=self.entries(right) > self.min_entries(right))
            if self.entries(right) > self.min_entries(right):
                self.borrow_from_right(parent, slot, child, right)
                return
        self.merge(parent, slot - 1 if slot > 0 else slot)

    def borrow_from_left(self, parent, slot, left, child):
        child.keys.insert(0, left.keys.pop())
        if child.leaf:
            child.values.insert(0, left.values.pop())
        else:
            child.children.insert(0, left.children.pop())
        parent.keys[slot - 1] = left.keys[-1]
        self.mark_dirty(child)
        self.mark_dirty(left)
        self.mark_dirty(parent)
        self.note("borrow", node=child.name, frm=left.name, side="left", new_sep=left.keys[-1])

    def borrow_from_right(self, parent, slot, child, right):
        child.keys.append(right.keys.pop(0))
        if child.leaf:
            child.values.append(right.values.pop(0))
        else:
            child.children.append(right.children.pop(0))
        parent.keys[slot] = child.keys[-1]
        self.mark_dirty(child)
        self.mark_dirty(right)
        self.mark_dirty(parent)
        self.note("borrow", node=child.name, frm=right.name, side="right", new_sep=child.keys[-1])

    def merge(self, parent, slot):
        """把 children[slot+1] 并进 children[slot]：合并后沿用右边那个的路标；右边那一页释放，不用写回。"""
        left = parent.children[slot]
        right = parent.children.pop(slot + 1)
        left.keys.extend(right.keys)
        if left.leaf:
            left.values.extend(right.values)
            left.next = right.next             # 叶链要接上，否则范围扫描会断
        else:
            left.children.extend(right.children)
        del parent.keys[slot]
        self.forget(right)
        self.mark_dirty(left)
        self.mark_dirty(parent)
        self.note("merge", node=left.name, gone=right.name)

    def begin_op(self):
        self.op_reads, self.op_dirty = [], []

    def end_op(self):
        self.reads += len(self.op_reads)
        self.writes += len(self.op_dirty)

    def mark_read(self, node):
        if not any(n is node for n in self.op_reads):
            self.op_reads.append(node)

    def mark_dirty(self, node):
        if not any(n is node for n in self.op_dirty):
            self.op_dirty.append(node)

    def forget(self, node):
        self.op_dirty = [n for n in self.op_dirty if n is not node]

    # ------------------------------------------------------------ 结构检查（与 C++ validate 同口径）
    def validate(self) -> bool:
        depth = [0]

        def check(node, d, is_root, low, high):
            n = self.entries(node)
            if n > self.max_entries(node) or (not is_root and n < self.min_entries(node)):
                return False
            if node.keys != sorted(set(node.keys)):
                return False
            if any((low is not None and k <= low) or (high is not None and k > high) for k in node.keys):
                return False
            if node.leaf:
                if len(node.values) != n or (not is_root and n == 0):
                    return False
                if depth[0] == 0:
                    depth[0] = d
                return depth[0] == d
            if len(node.children) != n or (is_root and n < 2):
                return False
            for i in range(n):
                if not check(node.children[i], d + 1, False, low if i == 0 else node.keys[i - 1], node.keys[i]):
                    return False
            return True
        if not check(self.root, 1, True, None, None):
            return False
        prev, cnt, leaf = None, 0, self.first_leaf
        while leaf is not None:
            for k in leaf.keys:
                if prev is not None and prev >= k:
                    return False
                prev = k
                cnt += 1
            leaf = leaf.next
        return cnt == self.size


# ---------------------------------------------------------------- 原书图 11.9
FIG_LEAVES = [[5, 10, 20], [25, 30], [35, 40], [45, 48, 50], [55, 60], [65, 70], [75, 80], [85, 90]]
FIG_FANOUTS = [[3, 3, 2], [3]]
FIG_NAMES = [list("efghijkl"), list("bcd"), ["a"]]


def fig_11_9(trace=False) -> BPlusTree:
    t = BPlusTree.assemble(3, FIG_LEAVES, FIG_FANOUTS, FIG_NAMES)
    t.trace = trace
    return t


# ---------------------------------------------------------------- 容量账（11.4.3 性能分析）
def max_keys(block=4096, key=4, ptr=8) -> int:
    """m 个键加 m+1 个指针装进一块：最多几个键。"""
    return (block - ptr) // (key + ptr)


def film() -> dict:
    out = {}
    t = fig_11_9(trace=True)
    out["fig"] = t.snapshot()
    out["fig_str"] = t.to_string()

    t.reset_counters()
    v, path = t.find(48)
    out["find48"] = {"value": v, "path": path, "reads": t.reads}

    t.reset_counters()
    rows, pages = t.range(33, 62)
    out["range"] = {"keys": [k for k, _ in rows], "pages": pages, "reads": t.reads}

    t.log.clear()
    t.reset_counters()
    t.insert(15)
    out["ins15"] = {"log": list(t.log), "reads": t.reads, "writes": t.writes, "str": t.to_string(),
                    "height": t.height(), "snap": t.snapshot()}

    u = fig_11_9(trace=True)
    u.reset_counters()
    u.erase(75)
    out["del75"] = {"log": list(u.log), "reads": u.reads, "writes": u.writes, "str": u.to_string(),
                    "snap": u.snapshot()}

    mk = max_keys()
    avg = int((mk + 1) * 0.75)                         # 充满度约四分之三：341 × 0.75 取整，平均 255 个孩子
    out["cap"] = {"max_keys": mk, "max_kids": mk + 1, "avg": avg, "leaves3": avg ** 2, "records3": avg ** 3}
    return out


if __name__ == "__main__":
    F = film()
    print(F["fig_str"])
    print(F["find48"], F["range"])
    print(F["ins15"]["str"], F["ins15"]["reads"], F["ins15"]["writes"])
    for e in F["ins15"]["log"]:
        print("  ", e[0], e[1])
    print(F["del75"]["str"], F["del75"]["reads"], F["del75"]["writes"])
    for e in F["del75"]["log"]:
        print("  ", e[0], e[1])
    print(F["cap"])
