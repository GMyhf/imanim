"""多维数组、特殊矩阵与稀疏矩阵片的数据：教材 dsa-modernization `code/ch12/sparse_matrix/modern.hpp`
（SparseMatrix：十字链表，row_heads_/col_heads_，set/get/按列扫/unlink，steps_ 计数）逐函数翻成 Python 并插桩；
地址公式按课件 P8–P11 写。test_sparse.py 拿二维数组对撞随机写、现场编译教材 test.cpp，并核对旁白数字。
"""
from __future__ import annotations

from math import prod


# ---------------------------------------------------------------- 多维数组地址
def row_major(idx, dims):
    """行优先：每一维下标乘它后面所有维大小的乘积，再求和（元素个数，不含 d）。"""
    for i, n in zip(idx, dims):
        if not 0 <= i < n:
            raise IndexError("下标越界")
    return sum(i * prod(dims[k + 1:]) for k, i in enumerate(idx))


def col_major(idx, dims):
    return row_major(idx[::-1], dims[::-1])


def strides(dims):
    return [prod(dims[k + 1:]) for k in range(len(dims))]


def horner(idx, dims):
    """从左往右一边读下标一边累乘：((i0)·n1 + i1)·n2 + i2 …，返回每步中间值。"""
    acc, trail = idx[0], [idx[0]]
    for i, n in zip(idx[1:], dims[1:]):
        acc = acc * n + i
        trail.append(acc)
    return trail


def lower_index(i, j):
    """下三角（含对角线）按行压缩：前 i 整行共 (i²+i)/2 个，再加本行前面的 j 个。"""
    if i < j:
        raise ValueError("不在下三角")
    return (i * i + i) // 2 + j


def sym_index(i, j):
    """对称矩阵只存下三角：i < j 先对调再套同一个公式。"""
    return lower_index(i, j) if i >= j else lower_index(j, i)


# ---------------------------------------------------------------- 十字链表
class Node:
    __slots__ = ("row", "col", "value", "right", "down")

    def __init__(self, row, col, value, right, down):
        self.row, self.col, self.value, self.right, self.down = row, col, value, right, down


class SparseMatrix:
    def __init__(self, rows, cols):
        self.row_heads = [None] * rows
        self.col_heads = [None] * cols
        self.count = 0
        self.steps = 0
        self.log: list[dict] = []          # 每次 set 的分支与前驱/后继，供画面用

    def check(self, r, c):
        if not (0 <= r < len(self.row_heads) and 0 <= c < len(self.col_heads)):
            raise IndexError("SparseMatrix: index")

    def set(self, row, col, value):
        self.check(row, col)
        ev = {"rc": (row, col), "value": value, "row_walk": [], "col_walk": []}
        self.log.append(ev)
        row_prev, cur = None, self.row_heads[row]
        while cur is not None and cur.col < col:
            self.steps += 1
            ev["row_walk"].append((cur.row, cur.col))
            row_prev, cur = cur, cur.right
        exists = cur is not None and cur.col == col
        if exists and value != 0:
            cur.value = value                        # 就地改值，两条链一根都不用动
            ev["kind"] = "update"
            return
        if exists:
            ev["kind"] = "erase"
            self.unlink(row, col, row_prev, cur, ev)
            return
        if value == 0:
            ev["kind"] = "noop"
            return
        col_prev, down = None, self.col_heads[col]
        while down is not None and down.row < row:
            self.steps += 1
            ev["col_walk"].append((down.row, down.col))
            col_prev, down = down, down.down
        fresh = Node(row, col, value, cur, down)
        if row_prev is not None:
            row_prev.right = fresh
        else:
            self.row_heads[row] = fresh
        if col_prev is not None:
            col_prev.down = fresh
        else:
            self.col_heads[col] = fresh
        self.count += 1
        ev.update(kind="insert", row_prev=_rc(row_prev), col_prev=_rc(col_prev), right=_rc(cur), down=_rc(down))

    def unlink(self, row, col, row_prev, target, ev):
        if row_prev is not None:
            row_prev.right = target.right
        else:
            self.row_heads[row] = target.right
        col_prev, p = None, self.col_heads[col]
        while p is not None and p is not target:
            self.steps += 1
            ev["col_walk"].append((p.row, p.col))
            col_prev, p = p, p.down
        if col_prev is not None:
            col_prev.down = target.down
        else:
            self.col_heads[col] = target.down
        self.count -= 1
        ev.update(row_prev=_rc(row_prev), col_prev=_rc(col_prev))

    def get(self, row, col):
        self.check(row, col)
        p = self.row_heads[row]
        while p is not None and p.col <= col:
            self.steps += 1
            if p.col == col:
                return p.value
            p = p.right
        return 0

    def row_of(self, r):
        out, p = [], self.row_heads[r]
        while p is not None:
            self.steps += 1
            out.append((p.col, p.value))
            p = p.right
        return out

    def column_of(self, c):
        out, p = [], self.col_heads[c]
        while p is not None:
            self.steps += 1
            out.append((p.row, p.value))
            p = p.down
        return out

    def snapshot(self):
        """[(行, 列, 值)]，按行链收集。"""
        return [(r, c, v) for r in range(len(self.row_heads)) for c, v in self._row_quiet(r)]

    def _row_quiet(self, r):
        out, p = [], self.row_heads[r]
        while p is not None:
            out.append((p.col, p.value))
            p = p.right
        return out

    def clear(self):
        """逐行沿 right 迭代释放；每个结点恰在一条行链上，列头只置空。返回释放次数。"""
        freed = 0
        for r in range(len(self.row_heads)):
            p = self.row_heads[r]
            while p is not None:
                p, freed = p.right, freed + 1
            self.row_heads[r] = None
        self.col_heads = [None] * len(self.col_heads)
        self.count = 0
        return freed


def _rc(n):
    return None if n is None else (n.row, n.col)


# ---------------------------------------------------------------- 片中例子
P14 = [(0, 1, 8), (0, 4, 2), (2, 1, 5), (3, 3, 7)]          # 课件 P14：4 行 5 列，四个非零元
OPS = [(0, 1, 9), (0, 3, 4), (2, 1, 0)]                      # 覆盖、插入、删除


def p14_matrix():
    m = SparseMatrix(4, 5)
    for r, c, v in P14:
        m.set(r, c, v)
    return m


def film() -> dict:
    out = {}
    out["two_by_three"] = {"row": [(i, j) for i in range(2) for j in range(3)],
                           "col": [(i, j) for j in range(3) for i in range(2)]}
    dims, idx = (2, 3, 4), (1, 2, 3)
    st = strides(dims)
    out["addr3"] = {"dims": dims, "idx": idx, "strides": st, "terms": [i * s for i, s in zip(idx, st)],
                    "elems": row_major(idx, dims), "bytes": row_major(idx, dims) * 4, "horner": horner(idx, dims),
                    "col_strides": strides(dims[::-1])[::-1], "col": col_major(idx, dims),
                    "probe": (1, 0, 0), "probe_row": row_major((1, 0, 0), dims),
                    "probe_col": col_major((1, 0, 0), dims)}
    out["tri"] = {"n": 4, "grid": [[lower_index(i, j) for j in range(i + 1)] for i in range(4)],
                  "size": (4 * 4 + 4) // 2, "q": lower_index(3, 1), "before_row3": lower_index(3, 0),
                  "sym": sym_index(1, 3)}
    m = p14_matrix()
    states = [{"snap": m.snapshot(), "t": m.count}]
    for r, c, v in OPS:
        m.set(r, c, v)
        states.append({"snap": m.snapshot(), "t": m.count, "ev": m.log[-1]})
    out["cross"] = {"rows": 4, "cols": 5, "states": states,
                    "row0": m._row_quiet(0), "col1": [(p[0], p[2]) for p in m.snapshot() if p[1] == 1]}
    big = SparseMatrix(200, 200)
    for i in range(200):
        big.set(i, i, i + 1)
    big.set(5, 7, 100)
    big.set(9, 7, 200)
    big.steps = 0
    col7 = big.column_of(7)
    out["scan"] = {"t": big.count, "col7": col7, "steps": big.steps}
    out["factor"] = 0.05
    return out


if __name__ == "__main__":
    for k, v in film().items():
        print(k, v)
