"""动态存储分配：教材 code/ch12/optimal_bst/modern.hpp 的 ReusableNodePool（句柄池）与
code/ch12/memory_allocator/modern.hpp 的 BoundaryAllocator（三种适应策略、分裂、先右后左合并）逐函数翻成 Python。

插桩：select() 记下扫描过的块下标；coalesce() 记下合右/合左；blocks() 给出整张块表快照，供 alloc_scene.py 画内存条。
"""
from __future__ import annotations

FIRST, BEST, WORST = "First", "Best", "Worst"


# ---------------------------------------------------------------- reusable-node-pool
class ReusableNodePool:
    def __init__(self, capacity):
        self.slots = [None] * capacity          # None = 空槽（std::optional 无值）
        self.free = []
        for index in range(capacity):
            self.free.append(capacity - index - 1)   # 从大到小入栈：栈顶是 0

    def acquire(self, value):
        if not self.free:
            return None
        index = self.free.pop()
        self.slots[index] = (value,)
        return index

    def release(self, index):
        if index >= len(self.slots) or self.slots[index] is None:
            return False
        self.slots[index] = None
        self.free.append(index)
        return True

    def get(self, index):
        if index >= len(self.slots) or self.slots[index] is None:
            return None
        return self.slots[index][0]

    def available(self):
        return len(self.free)

    def stack_top_first(self):
        return list(reversed(self.free))


# ---------------------------------------------------------------- boundary-allocator
class BoundaryAllocator:
    def __init__(self, nbytes):
        if nbytes == 0:
            raise ValueError("capacity must be positive")
        self.capacity = nbytes
        self.blocks = [[0, nbytes, True]]       # [offset, size, free]，按偏移升序
        self.scanned = 0
        self.scan_log = []
        self.merge_log = []

    def allocate(self, nbytes, fit):
        if nbytes == 0:
            raise ValueError("size must be positive")
        chosen = self.select(nbytes, fit)
        if chosen is None:
            return None
        block = self.blocks[chosen]
        if block[1] > nbytes:
            # 分裂：剩下的那截仍然空闲，作为下一项插进块表。
            rest = [block[0] + nbytes, block[1] - nbytes, True]
            block[1] = nbytes
            self.blocks.insert(chosen + 1, rest)
        self.blocks[chosen][2] = False
        return self.blocks[chosen][0]

    def release(self, offset):
        index = self.index_of(offset)
        if index is None or self.blocks[index][2]:
            return False
        self.blocks[index][2] = True
        self.coalesce(index)
        return True

    def free_bytes(self):
        return sum(b[1] for b in self.blocks if b[2])

    def free_block_count(self):
        return sum(1 for b in self.blocks if b[2])

    def largest_free_block(self):
        return max([b[1] for b in self.blocks if b[2]], default=0)

    def free_blocks(self):
        return [(b[0], b[1]) for b in self.blocks if b[2]]

    def block_count(self):
        return len(self.blocks)

    def last_scan_steps(self):
        return self.scanned

    def snapshot(self):
        return [tuple(b) for b in self.blocks]

    def select(self, nbytes, fit):
        self.scanned = 0
        self.scan_log = []
        chosen = None
        for i, (_, size, free) in enumerate(self.blocks):
            self.scanned += 1
            self.scan_log.append(i)
            if not free or size < nbytes:
                continue
            if fit == FIRST:
                return i                            # 第一块够大的就走
            if chosen is None:
                chosen = i
            elif fit == BEST and size < self.blocks[chosen][1]:
                chosen = i
            elif fit == WORST and size > self.blocks[chosen][1]:
                chosen = i
        return chosen

    def index_of(self, offset):
        for i, b in enumerate(self.blocks):
            if b[0] == offset:
                return i
        return None

    def coalesce(self, index):
        # 先合右再合左：先处理右边，左边的下标才不会失效。
        self.merge_log = []
        if index + 1 < len(self.blocks) and self.blocks[index + 1][2]:
            self.blocks[index][1] += self.blocks[index + 1][1]
            del self.blocks[index + 1]
            self.merge_log.append("right")
        if index > 0 and self.blocks[index - 1][2]:
            self.blocks[index - 1][1] += self.blocks[index][1]
            del self.blocks[index]
            self.merge_log.append("left")


def coalesce_left_first(blocks, index):
    """变异：先合左再合右（课件 P32 说的隐蔽下标错误）。返回合并后的块表。"""
    blocks = [list(b) for b in blocks]
    if index > 0 and blocks[index - 1][2]:
        blocks[index - 1][1] += blocks[index][1]
        del blocks[index]
    if index + 1 < len(blocks) and blocks[index + 1][2]:
        blocks[index][1] += blocks[index + 1][1]
        del blocks[index + 1]
    return [tuple(b) for b in blocks]


# ---------------------------------------------------------------- 片中用到的全部数字
def holes_of_different_sizes():
    """memory_allocator/test.cpp：0:#100 100:free500 600:#50 650:free200 850:#50 900:free300 1200:#50 1250:free600 1850:#50"""
    a = BoundaryAllocator(1900)
    a.allocate(100, FIRST)
    h1 = a.allocate(500, FIRST)
    a.allocate(50, FIRST)
    h2 = a.allocate(200, FIRST)
    a.allocate(50, FIRST)
    h3 = a.allocate(300, FIRST)
    a.allocate(50, FIRST)
    h4 = a.allocate(600, FIRST)
    a.allocate(50, FIRST)
    for h in (h1, h2, h3, h4):
        a.release(h)
    return a


def pool_story():
    """课件 P24：容量 3 的句柄池，申请 A、B，归还 0，再申请 C。"""
    pool = ReusableNodePool(3)
    steps = [("初始", None, pool.stack_top_first(), [pool.get(i) for i in range(3)])]
    for op, arg in (("acquire", "A"), ("acquire", "B"), ("release", 0), ("acquire", "C")):
        res = pool.acquire(arg) if op == "acquire" else pool.release(arg)
        steps.append(((op, arg), res, pool.stack_top_first(), [pool.get(i) for i in range(3)]))
    again = pool.release(1), pool.release(1)          # 第二次归还同一槽：失败
    return {"steps": steps, "double_release": again, "out_of_range": ReusableNodePool(3).release(3)}


def pool_demo_lines():
    """optimal_bst/demo.cpp 的前两行。"""
    pool = ReusableNodePool(2)
    first = pool.acquire(11)
    second = pool.acquire(22)
    lines = [f"申请到槽 {first} 和 {second}，剩余 {pool.available()}"]
    pool.release(first)
    reused = pool.acquire(44)
    lines.append(f"归还后再申请得到槽 {reused}，值为 {pool.get(reused)}")
    return "\n".join(lines)


def fit_story():
    out = {}
    base = holes_of_different_sizes()
    out["layout"] = base.snapshot()
    for fit in (FIRST, BEST, WORST):
        a = holes_of_different_sizes()
        off = a.allocate(212, fit)
        idx = a.index_of(off)
        rest = a.blocks[idx + 1]
        out[fit] = {"offset": off, "hole": base.blocks[base.index_of(off)][1], "rest": rest[1],
                    "rest_offset": rest[0], "scanned": a.last_scan_steps(), "after": a.snapshot()}
    return out


def split_story():
    a = BoundaryAllocator(100)
    p = a.allocate(30, FIRST)
    s1 = a.snapshot()
    q = a.allocate(70, FIRST)
    return {"p": p, "after_p": s1, "q": q, "after_q": a.snapshot(), "fail": a.allocate(1, FIRST)}


def coalesce_story():
    """memory_allocator/test.cpp 的「两侧合并」：90 字节分三块各 30，先放左右，再放中间。"""
    a = BoundaryAllocator(90)
    left = a.allocate(30, FIRST)
    middle = a.allocate(30, FIRST)
    right = a.allocate(30, FIRST)
    snaps = [a.snapshot()]
    a.release(left)
    snaps.append(a.snapshot())
    a.release(right)
    snaps.append(a.snapshot())
    holes = {"free": a.free_bytes(), "largest": a.largest_free_block(), "fit45": a.allocate(45, FIRST)}
    before_mid = a.snapshot()
    a.release(middle)
    snaps.append(a.snapshot())
    return {"snaps": snaps, "holes": holes, "merge": list(a.merge_log), "after": a.free_blocks(),
            "fit90": a.allocate(90, FIRST),
            "left_first": coalesce_left_first([(o, s, f or o == middle) for o, s, f in before_mid], 1)}


def four_cases():
    """释放块 M 的四种位置关系：左忙右忙 / 左闲 / 右闲 / 两边闲。块表 [L, M, R] 各 30。"""
    out = {}
    for name, lf, rf in (("both_busy", False, False), ("left_free", True, False),
                         ("right_free", False, True), ("both_free", True, True)):
        a = BoundaryAllocator(90)
        l_, m, r = a.allocate(30, FIRST), a.allocate(30, FIRST), a.allocate(30, FIRST)
        if lf:
            a.release(l_)
        if rf:
            a.release(r)
        a.release(m)
        out[name] = {"free": a.free_blocks(), "merge": list(a.merge_log)}
    return out


def film():
    return {"pool": pool_story(), "pool_demo": pool_demo_lines(), "fit": fit_story(), "split": split_story(),
            "coalesce": coalesce_story(), "cases": four_cases()}


if __name__ == "__main__":
    import pprint
    print(pool_demo_lines())
    pprint.pprint(film(), width=120)
