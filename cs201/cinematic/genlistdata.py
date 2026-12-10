"""广义表与存储回收：教材 code/ch12/gen_list/modern.hpp 与 code/ch12/storage_recovery/modern.hpp 逐函数翻成 Python。

C++ 里句柄 GenList 的拷贝/析构负责加减计数；Python 没有析构时机，这里把句柄做成显式的 copy()/drop()，
在 demo 里按 C++ 临时对象的生灭顺序手工调用（见 demo_lines）。release() 插桩记下每次减计数与删除，
MarkSweepHeap.mark() 插桩记下显式栈的每一步，供 genlist_scene.py 逐帧画出来。
"""
from __future__ import annotations

ATOM, LIST = "Atom", "List"


# ---------------------------------------------------------------- genlist-node
class GenNode:
    _seq = 0

    def __init__(self, tag, value="\0", head=None, tail=None, refs=0):
        self.tag, self.value, self.head, self.tail, self.refs = tag, value, head, tail, refs
        GenNode._seq += 1
        self.id = GenNode._seq          # 插桩：给画面用的编号
        self.alive = True


class Tracer:
    """插桩：release 的每一步。"""
    log: list | None = None
    deleted: list | None = None

    @classmethod
    def start(cls):
        cls.log, cls.deleted = [], []

    @classmethod
    def stop(cls):
        out = (cls.log, cls.deleted)
        cls.log = cls.deleted = None
        return out


def retain(node):
    if node is not None:
        node.refs += 1


def release(node):
    # 计数归零才真正删除；共享的子表因此只会被删一次。
    while node is not None:
        node.refs -= 1
        if Tracer.log is not None:
            Tracer.log.append(("dec", node.id, node.refs))
        if node.refs != 0:
            break
        head, tail = node.head, node.tail
        if node.alive is False:
            raise RuntimeError("double free")
        node.alive = False                    # delete node
        if Tracer.deleted is not None:
            Tracer.deleted.append(node.id)
            Tracer.log.append(("del", node.id))
        # 表尾用循环走，长表不会把栈压穿；表头递归，深度由嵌套层数决定。
        release(head)
        node = tail


# ---------------------------------------------------------------- genlist-handle
class GenList:
    def __init__(self, node=None):         # explicit GenList(GenNode*)：构造即 retain
        self.node = node
        retain(node)

    def copy(self):                         # 拷贝构造
        return GenList(self.node)

    def drop(self):                         # 析构
        release(self.node)
        self.node = None

    @staticmethod
    def atom(value):
        return GenList(GenNode(ATOM, value, None, None, 0))

    @staticmethod
    def cons(head, tail):
        if tail.node is not None and tail.node.tag != LIST:
            raise ValueError("tail must be a list")
        node = GenNode(LIST, "\0", head.node, tail.node, 0)
        retain(node.head)
        retain(node.tail)
        return GenList(node)

    def is_empty(self):
        return self.node is None

    def is_atom(self):
        return self.node is not None and self.node.tag == ATOM

    def value(self):
        if not self.is_atom():
            raise ValueError("not an atom")
        return self.node.value

    def head(self):
        if self.node is None or self.node.tag != LIST:
            return None
        return GenList(self.node.head)

    def tail(self):
        if self.node is None or self.node.tag != LIST:
            return None
        return GenList(self.node.tail)

    def length(self):
        count, cur = 0, self.node
        while cur is not None and cur.tag == LIST:
            count += 1
            cur = cur.tail
        return count

    def depth(self):
        return depth_of(self.node)

    def atom_count(self):
        return atoms_of(self.node)

    def use_count(self):
        return 0 if self.node is None else self.node.refs

    def to_string(self):
        out = []
        write(self.node, out)
        return "".join(out)

    @staticmethod
    def parse(text):
        pos = [0]
        result = parse_element(text, pos)
        skip_spaces(text, pos)
        if pos[0] != len(text):
            raise ValueError("trailing characters")
        return result


def depth_of(node):
    if node is None:
        return 1                            # 空表深度 1
    if node.tag == ATOM:
        return 0
    deepest, cur = 0, node
    while cur is not None:
        deepest = max(deepest, depth_of(cur.head))
        cur = cur.tail
    return deepest + 1


def atoms_of(node):
    if node is None:
        return 0
    if node.tag == ATOM:
        return 1
    total, cur = 0, node
    while cur is not None:
        total += atoms_of(cur.head)
        cur = cur.tail
    return total


def write(node, out):
    if node is None:
        out.append("()")
        return
    if node.tag == ATOM:
        out.append(node.value)
        return
    out.append("(")
    cur = node
    while cur is not None:
        if cur is not node:
            out.append(",")
        write(cur.head, out)
        cur = cur.tail
    out.append(")")


def skip_spaces(text, pos):
    while pos[0] < len(text) and text[pos[0]] == " ":
        pos[0] += 1


def parse_element(text, pos):
    skip_spaces(text, pos)
    if pos[0] >= len(text):
        raise ValueError("unexpected end")
    if text[pos[0]] != "(":
        value = text[pos[0]]
        if value in "),":
            raise ValueError("expected an atom")
        pos[0] += 1
        return GenList.atom(value)
    pos[0] += 1
    return parse_tail(text, pos)


def parse_tail(text, pos):
    skip_spaces(text, pos)
    if pos[0] >= len(text):
        raise ValueError("missing )")
    if text[pos[0]] == ")":
        pos[0] += 1
        return GenList()
    first = parse_element(text, pos)
    skip_spaces(text, pos)
    if pos[0] < len(text) and text[pos[0]] == ",":
        pos[0] += 1
        skip_spaces(text, pos)
        if pos[0] < len(text) and text[pos[0]] == ")":
            raise ValueError("trailing comma")
    elif pos[0] >= len(text) or text[pos[0]] != ")":
        raise ValueError("expected , or )")
    rest = parse_tail(text, pos)
    out = GenList.cons(first, rest)
    first.drop()                            # 临时对象析构
    rest.drop()
    return out


# ---------------------------------------------------------------- mark-sweep
class MarkSweepHeap:
    class Node:
        def __init__(self, value, nxt):
            self.value, self.marked, self.edges, self.next = value, False, [], nxt

    def __init__(self):
        self.all = None
        self.live = 0
        self.trace = []                     # 插桩：标记阶段每一步 (动作, 栈, 已标记)

    def allocate(self, value):
        node = MarkSweepHeap.Node(value, self.all)
        self.all = node
        self.live += 1
        return node

    @staticmethod
    def link(a, b):
        a.edges.append(b)

    def collect(self, roots):
        self.mark(roots)
        return self.sweep()

    def _snap(self, what, pending, marked):
        self.trace.append((what, [n.value for n in pending], list(marked)))

    def mark(self, roots):
        pending, marked = [], []
        for root in roots:
            if root is not None and not root.marked:
                root.marked = True          # 先标记再入栈
                marked.append(root.value)
                pending.append(root)
        self._snap("放入根", pending, marked)
        while pending:
            node = pending.pop()
            found = []
            for nxt in node.edges:
                if nxt is not None and not nxt.marked:
                    nxt.marked = True
                    marked.append(nxt.value)
                    pending.append(nxt)
                    found.append(nxt.value)
            self._snap(("弹出", node.value, found), pending, marked)

    def sweep(self):
        reclaimed, self.swept = 0, []
        prev, node = None, self.all
        while node is not None:
            if node.marked:
                node.marked = False         # 为下一轮复位
                prev, node = node, node.next
            else:
                self.swept.append(node.value)
                if prev is None:
                    self.all = node.next
                else:
                    prev.next = node.next
                node = node.next
                reclaimed += 1
                self.live -= 1
        return reclaimed


# ---------------------------------------------------------------- 片中用到的全部数字
def cells(lst):
    """沿表尾列出顶层的表结点。"""
    out, cur = [], lst.node
    while cur is not None:
        out.append(cur)
        cur = cur.tail
    return out


def demo_lines():
    """教材 gen_list/demo.cpp 逐句翻译（临时句柄按 C++ 的析构时机 drop）。"""
    lst = GenList.parse("(a,(b,c),d)")
    h, t = lst.head(), lst.tail()
    lines = [f"表      : {lst.to_string()}", f"表头    : {h.to_string()}", f"表尾    : {t.to_string()}",
             f"长度 {lst.length()}，深度 {lst.depth()}，原子 {lst.atom_count()} 个"]
    h.drop(), t.drop()
    shared = GenList.parse("(b,c)")
    empty = GenList()
    inner = GenList.cons(shared, empty)
    host = GenList.cons(shared, inner)
    inner.drop()
    lines.append(f"共享后  : {host.to_string()}，被引用 {shared.use_count()} 次")
    return "\n".join(lines)


def share_story():
    """共享 (b,c) 两次，然后依次析构 shared、host：记下计数变化与删除顺序。"""
    shared = GenList.parse("(b,c)")
    s1 = shared.node
    s2, b, c = s1.tail, s1.head, s1.tail.head
    inner = GenList.cons(shared, GenList())
    after_inner = s1.refs
    host = GenList.cons(shared, inner)
    after_host = s1.refs
    inner.drop()
    h1 = host.node
    h2 = h1.tail
    ids = {"H1": h1.id, "H2": h2.id, "S1": s1.id, "S2": s2.id, "b": b.id, "c": c.id}
    refs0 = {k: n.refs for k, n in zip(ids, (h1, h2, s1, s2, b, c))}
    Tracer.start()
    shared.drop()
    log1, del1 = Tracer.stop()
    Tracer.start()
    host.drop()
    log2, del2 = Tracer.stop()
    name = {v: k for k, v in ids.items()}
    return {"refs_after_inner": after_inner, "refs_after_host": after_host, "refs": refs0,
            "drop_shared": [(e[0], name[e[1]]) + tuple(e[2:]) for e in log1], "del_shared": [name[i] for i in del1],
            "drop_host": [(e[0], name[e[1]]) + tuple(e[2:]) for e in log2], "del_host": [name[i] for i in del2],
            "text": "((b,c),(b,c))"}


def naive_tree_delete_visits(lst):
    """按树递归删：每条指针都跟进去删一次——共享结点会被访问（删除）几次。"""
    hits = {}

    def go(node):
        if node is None:
            return
        hits[node.id] = hits.get(node.id, 0) + 1
        if node.tag == LIST:
            go(node.head)
            go(node.tail)
    go(lst.node)
    return hits


def cycle_refs():
    """C ↔ D 互指，外面没人指着：两边计数都是 1，永远掉不到 0。"""
    c = GenNode(LIST, refs=0)
    d = GenNode(LIST, refs=0)
    c.head, d.head = d, c
    retain(d), retain(c)
    return c.refs, d.refs


def mark_sweep_example():
    """课件 P34 / 教材图 12.14：根 R→A→B，另有 C⇄D。"""
    heap = MarkSweepHeap()
    a = heap.allocate("A")
    b = heap.allocate("B")
    c = heap.allocate("C")
    d = heap.allocate("D")
    heap.link(a, b)
    heap.link(c, d)
    heap.link(d, c)
    # R 是根（栈上的指针变量），不在堆里：根集里放的就是它指着的 A。
    reclaimed = heap.collect([a])
    keep = ["A", "B"]
    return {"trace": heap.trace, "reclaimed": reclaimed, "swept": sorted(heap.swept), "keep": keep,
            "live": heap.live}


def popular_example():
    """storage_recovery/test.cpp：一个对象被三处引用，三处都够不着根，一起回收。"""
    heap = MarkSweepHeap()
    root = heap.allocate(0)
    popular = heap.allocate(99)
    for i in range(3):
        fan = heap.allocate(i + 1)
        heap.link(fan, popular)
    refs = sum(1 for n in _iter(heap) for e in n.edges if e is popular)
    return {"refs": refs, "reclaimed": heap.collect([root]), "live": heap.live}


def _iter(heap):
    n = heap.all
    while n is not None:
        yield n
        n = n.next


def film():
    lst = GenList.parse("(a,(b,c),d)")
    top = cells(lst)
    sub = cells(GenList(top[1].head))
    naive = GenList.parse("(b,c)")
    inner = GenList.cons(naive, GenList())
    host = GenList.cons(naive, inner)
    hits = naive_tree_delete_visits(host)
    return {
        "L": lst.to_string(), "head": lst.head().to_string(), "tail": lst.tail().to_string(),
        "sub_head": GenList(top[1].head).head().to_string(), "sub_tail": GenList(top[1].head).tail().to_string(),
        "length": lst.length(), "depth": lst.depth(), "atoms": lst.atom_count(),
        "top_cells": len(top), "sub_cells": len(sub),
        "share": share_story(),
        "naive_hits_shared": hits[naive.node.id],
        "cycle": cycle_refs(),
        "ms": mark_sweep_example(),
        "popular": popular_example(),
        "demo": demo_lines(),
    }


if __name__ == "__main__":
    import pprint
    print(demo_lines())
    pprint.pprint(film())
