"""多维数组与稀疏矩阵：下标变地址，十字链表挂两条链（3B1B 风格）。

由 make.py 驱动，时间轴约定见 cs101/cinematic/cine.py。地址、跨度、霍纳中间值、三角下标、十字链表每一步的
前驱/后继都来自 sparsedata（教材 ch12/sparse_matrix/modern.hpp 逐函数插桩；test_sparse.py 对撞二维数组）。
"""
from __future__ import annotations

import sys
from pathlib import Path

from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sparsedata as S  # noqa: E402
from cine import *  # noqa: E402,F403

F = S.film()
OFF = "#1c2230"


def cell(s, w=0.62, h=0.5, color=C_GREY, fill=OFF, size=22, tcolor=WHITE):
    r = Rectangle(width=w, height=h, stroke_color=color, stroke_width=1.6).set_fill(fill, 1)
    return VGroup(r, Text(s, font=MONO, font_size=size, color=tcolor).move_to(r))


def recolor(c, color, fill=None):
    return c[0].animate.set_stroke(color).set_fill(fill or OFF, 1)


# ---------------------------------------------------------------- 十字链表画法
RX = -5.7                      # 行头 x
CY = 2.45                      # 列头 y


def node_pos(r, c):
    return np.array([-3.9 + 1.6 * c, 1.3 - 1.12 * r, 0])


class Cross:
    """十字链表：行头、列头、结点、四类指针（行头箭头 R、列头箭头 C、结点右指针 r、下指针 d），按快照建/改。"""

    def __init__(self, rows, cols):
        self.rows, self.cols = rows, cols
        self.rh = VGroup(*[cell(f"行{r}", 0.8, 0.46, C_BLUE, size=20).move_to([RX, node_pos(r, 0)[1], 0])
                           for r in range(rows)])
        self.ch = VGroup(*[cell(f"列{c}", 0.8, 0.46, C_PURPLE, size=20).move_to([node_pos(0, c)[0], CY, 0])
                           for c in range(cols)])
        self.nodes, self.arrows = {}, {}

    def make_node(self, r, c, v):
        box = RoundedRectangle(width=1.0, height=0.56, corner_radius=0.08, stroke_color=C_TEAL,
                               stroke_width=2).set_fill(OFF, 1).move_to(node_pos(r, c))
        val = Text(str(v), font=MONO, font_size=28).move_to(box.get_center() + RIGHT * 0.2)
        rc = Text(f"{r},{c}", font=MONO, font_size=15, color=C_GREY).move_to(box.get_center() + LEFT * 0.25)
        return VGroup(box, rc, val)

    def arrow(self, kind, key, snap):
        """kind ∈ R/C/r/d；返回指向后继的箭头，没有后继返回 None。"""
        cells = {(r, c) for r, c, _ in snap}
        if kind in ("R", "r"):
            r = key if kind == "R" else key[0]
            c0 = -1 if kind == "R" else key[1]
            nxt = min((c for (rr, c) in cells if rr == r and c > c0), default=None)
            if nxt is None:
                return None
            a = self.rh[r].get_right() if kind == "R" else node_pos(*key) + RIGHT * 0.5
            b = node_pos(r, nxt) + LEFT * 0.5
            return Arrow(a, b, buff=0.04, color=C_BLUE, stroke_width=3, max_tip_length_to_length_ratio=0.12,
                         tip_length=0.16)
        c = key if kind == "C" else key[1]
        r0 = -1 if kind == "C" else key[0]
        nxt = min((r for (r, cc) in cells if cc == c and r > r0), default=None)
        if nxt is None:
            return None
        a = self.ch[c].get_bottom() if kind == "C" else node_pos(*key) + DOWN * 0.28
        b = node_pos(nxt, c) + UP * 0.28
        return Arrow(a, b, buff=0.04, color=C_PURPLE, stroke_width=3, max_tip_length_to_length_ratio=0.2,
                     tip_length=0.16)

    def build(self, snap):
        for r, c, v in snap:
            self.nodes[(r, c)] = self.make_node(r, c, v)
        keys = [("R", r) for r in range(self.rows)] + [("C", c) for c in range(self.cols)]
        keys += [(k, (r, c)) for r, c, _ in snap for k in ("r", "d")]
        for k in keys:
            a = self.arrow(k[0], k[1], snap)
            if a is not None:
                self.arrows[k] = a
        return VGroup(self.rh, self.ch, *self.arrows.values(), *self.nodes.values())


class SparseLesson(Lesson):
    def construct(self):
        for b in ("title", "addr3", "colmajor", "tri", "cross", "update", "insert", "erase", "cost", "recap"):
            getattr(self, f"{b}_beat")()
        self.finish()

    def cue_start(self, key, default=None):
        return next((c["start"] for c in self.cue_times() if key in c["text"]), default)

    def wait_cue(self, key):
        t = self.cue_start(key)
        if t is not None:
            self.wait_until(t)

    def clear(self, keep=(), rt=0.5):
        rest = [m for m in self.mobjects if m not in self.subs and m not in keep
                and m is not getattr(self.camera, "frame", None)]
        if rest:
            self.play(*[FadeOut(m) for m in rest], run_time=rt, audit=False)
            self.remove(*rest)

    def heading(self, s, color=WHITE):
        h = T(s, 34, color).move_to([0, 3.45, 0])
        self.play(FadeIn(h, shift=DOWN * 0.2), run_time=0.6)
        return h

    # ---------------------------------------------------------------- 片头：二维排成一条线
    def title_beat(self):
        self.beat("title")
        name = T("多维数组与稀疏矩阵", 50, C_YELLOW).move_to([0, 3.2, 0])
        self.play(Write(name), run_time=1.0)
        grid = VGroup(*[cell(f"a{i}{j}", 0.8, 0.6, C_TEAL, size=24) for i in range(2) for j in range(3)])
        grid.arrange_in_grid(rows=2, cols=3, buff=0.06).move_to([-4.2, 1.0, 0])
        gl = T("2 行 3 列", 24, C_GREY).next_to(grid, DOWN, buff=0.2)
        self.play(FadeIn(grid), FadeIn(gl), run_time=0.8)
        mem = VGroup(*[cell("", 0.8, 0.6) for _ in range(6)]).arrange(RIGHT, buff=0.06)
        self.wait_cue("行优先")
        rowl = mem.copy().move_to([2.4, 1.35, 0])
        rl = T("行优先", 26, C_TEAL).next_to(rowl, LEFT, buff=0.3)
        idx = VGroup(*[Text(str(k), font=MONO, font_size=18, color=C_GREY).next_to(rowl[k], UP, buff=0.1)
                       for k in range(6)])
        self.play(FadeIn(rowl), FadeIn(rl), FadeIn(idx), run_time=0.6)
        for k, (i, j) in enumerate(F["two_by_three"]["row"]):
            self.play(TransformFromCopy(grid[i * 3 + j][1], Text(f"a{i}{j}", font=MONO, font_size=24,
                                                                  color=C_TEAL).move_to(rowl[k])), run_time=0.3)
        rn = T("先变化最右边的下标：C / C++", 24, C_TEAL).next_to(rowl, DOWN, buff=0.2)
        self.play(FadeIn(rn), run_time=0.5)
        self.wait_cue("列优先")
        coll = mem.copy().move_to([2.4, -0.9, 0])
        cl = T("列优先", 26, C_PURPLE).next_to(coll, LEFT, buff=0.3)
        self.play(FadeIn(coll), FadeIn(cl), run_time=0.5)
        for k, (i, j) in enumerate(F["two_by_three"]["col"]):
            self.play(TransformFromCopy(grid[i * 3 + j][1], Text(f"a{i}{j}", font=MONO, font_size=24,
                                                                  color=C_PURPLE).move_to(coll[k])), run_time=0.3)
        cn = T("先变化最左边的下标：FORTRAN", 24, C_PURPLE).next_to(coll, DOWN, buff=0.2)
        self.play(FadeIn(cn), run_time=0.5)

    # ---------------------------------------------------------------- 三维地址
    def addr3_beat(self):
        self.beat("addr3")
        self.clear()
        a = F["addr3"]
        self.heading("int A[2][3][4]：A[1][2][3] 在哪？")
        layers = VGroup()
        for k in range(2):
            g = VGroup(*[Square(0.42, stroke_color=C_GREY if k == 0 else C_TEAL, stroke_width=1.3)
                         .set_fill(OFF, 1) for _ in range(12)]).arrange_in_grid(rows=3, cols=4, buff=0.03)
            g.move_to([-4.9 + 0.9 * k, 1.1 - 0.7 * k, 0])
            layers.add(g)
        tgt = layers[1][2 * 4 + 3]
        ll = VGroup(T("第 0 层", 20, C_GREY).next_to(layers[0], UP, buff=0.1),
                    T("第 1 层", 20, C_TEAL).next_to(layers[1], DOWN, buff=0.12))
        self.play(FadeIn(layers[0]), FadeIn(layers[1]), FadeIn(ll), run_time=0.8)
        self.play(tgt.animate.set_fill(C_YELLOW, 0.9), run_time=0.5)
        self.wait_cue("按行优先")
        xs = [-1.5, 0.3, 1.9, 3.5, 5.3]
        hdr = VGroup(*[T(s, 24, C_GREY).move_to([x, 2.3, 0]) for s, x in zip(("维", "大小", "下标", "跨度", "贡献"), xs)])
        self.play(FadeIn(hdr), run_time=0.4)
        rows = []
        for d in range(3):
            y = 1.6 - 0.62 * d
            r = VGroup(*[Text(str(v), font=MONO, font_size=28).move_to([x, y, 0]) for v, x in
                         zip((d, a["dims"][d], a["idx"][d]), xs[:3])])
            st = Text(str(a["strides"][d]), font=MONO, font_size=28, color=C_TEAL).move_to([xs[3], y, 0])
            ct = Text(str(a["terms"][d]), font=MONO, font_size=28, color=C_YELLOW).move_to([xs[4], y, 0])
            rows.append((r, st, ct))
            self.play(FadeIn(r), run_time=0.3)
        for key, d in (("最右一维", 2), ("中间一维", 1), ("最左一维", 0)):
            self.wait_cue(key)
            self.play(FadeIn(rows[d][1], scale=1.3), run_time=0.4)
        self.wait_cue("下标一贡献")
        for d in range(3):
            self.play(FadeIn(rows[d][2], shift=LEFT * 0.2), run_time=0.35)
        line = Line([4.6, -0.15, 0], [6.0, -0.15, 0], color=C_GREY)
        tot = VGroup(T("合计", 24, C_GREY), Text(str(a["elems"]), font=MONO, font_size=32, color=C_YELLOW))
        tot.arrange(RIGHT, buff=0.2).move_to([5.0, -0.55, 0])
        self.play(Create(line), FadeIn(tot), run_time=0.5)
        by = T(f"× 4 字节 = {a['bytes']}", 28, C_YELLOW).move_to([4.6, -1.2, 0])
        self.play(FadeIn(by), run_time=0.5)
        self.wait_cue("霍纳法")
        h = a["horner"]
        hn = VGroup(Text(str(h[0]), font=MONO, font_size=32), T("×3 + 2 →", 24, C_GREY),
                    Text(str(h[1]), font=MONO, font_size=32), T("×4 + 3 →", 24, C_GREY),
                    Text(str(h[2]), font=MONO, font_size=32, color=C_YELLOW)).arrange(RIGHT, buff=0.25)
        hn.move_to([0, -2.4, 0])
        hl = T("霍纳法", 24, C_TEAL).next_to(hn, LEFT, buff=0.4)
        self.play(FadeIn(hl), FadeIn(hn[0]), run_time=0.4)
        for k in (1, 3):
            self.play(FadeIn(hn[k]), FadeIn(hn[k + 1], shift=LEFT * 0.2), run_time=0.6)

    # ---------------------------------------------------------------- 列优先：挑能区分规则的输入
    def colmajor_beat(self):
        self.beat("colmajor")
        self.clear()
        a = F["addr3"]
        self.heading("同一个位置，列优先算出多少？")
        xs = [-3.2, 0.0, 3.2]
        hdr = VGroup(*[T(s, 26, C_GREY).move_to([x, 2.3, 0]) for s, x in zip(("", "行优先", "列优先"), xs)])
        sr = VGroup(T("跨度", 26).move_to([xs[0], 1.6, 0]),
                    Text("12, 4, 1", font=MONO, font_size=28, color=C_TEAL).move_to([xs[1], 1.6, 0]),
                    Text(", ".join(map(str, a["col_strides"])), font=MONO, font_size=28,
                         color=C_PURPLE).move_to([xs[2], 1.6, 0]))
        self.play(FadeIn(hdr), FadeIn(sr), run_time=0.8)
        self.wait_cue("一加二乘二")
        r1 = VGroup(Text("(1,2,3)", font=MONO, font_size=28).move_to([xs[0], 0.8, 0]),
                    Text("12+8+3 = 23", font=MONO, font_size=26, color=C_TEAL).move_to([xs[1], 0.8, 0]),
                    Text(f"1+4+18 = {a['col']}", font=MONO, font_size=26, color=C_PURPLE).move_to([xs[2], 0.8, 0]))
        self.play(FadeIn(r1[0]), FadeIn(r1[1]), run_time=0.5)
        self.play(FadeIn(r1[2]), run_time=0.6)
        self.wait_cue("碰巧")
        same = T("碰巧相同：这个测试什么也没检出来", 26, C_RED).move_to([0, 0.1, 0])
        self.play(FadeIn(same), Indicate(r1[1:], color=C_RED), run_time=0.8)
        self.wait_cue("换成下标")
        r2 = VGroup(Text("(1,0,0)", font=MONO, font_size=28).move_to([xs[0], -0.7, 0]),
                    Text(str(a["probe_row"]), font=MONO, font_size=32, color=C_TEAL).move_to([xs[1], -0.7, 0]),
                    Text(str(a["probe_col"]), font=MONO, font_size=32, color=C_PURPLE).move_to([xs[2], -0.7, 0]))
        self.play(FadeIn(r2), run_time=0.8)
        neq = T("≠", 36, C_GREEN).move_to([(xs[1] + xs[2]) / 2, -0.7, 0])
        self.play(FadeIn(neq, scale=1.4), run_time=0.4)
        self.wait_cue("测试要选")
        msg = T("测试要选能区分规则的输入", 32, C_GREEN).move_to([0, -1.8, 0])
        self.play(FadeIn(msg, shift=UP * 0.2), run_time=0.7)

    # ---------------------------------------------------------------- 下三角 / 对称
    def tri_beat(self):
        self.beat("tri")
        self.clear()
        t = F["tri"]
        self.heading("下三角只存一半：k = (i² + i)/2 + j")
        rowc = [C_BLUE, C_TEAL, C_YELLOW, C_PURPLE]
        grid = VGroup()
        for i in range(4):
            for j in range(4):
                if j <= i:
                    c = cell(str(t["grid"][i][j]), 0.72, 0.6, rowc[i], size=24)
                else:
                    c = cell("0", 0.72, 0.6, "#3a4150", BG, 22, "#555c6b")
                grid.add(c)
        grid.arrange_in_grid(rows=4, cols=4, buff=0.05).move_to([-4.0, 0.7, 0])
        ri = VGroup(*[Text(str(i), font=MONO, font_size=20, color=C_GREY).next_to(grid[i * 4], LEFT, buff=0.15)
                      for i in range(4)])
        ci = VGroup(*[Text(str(j), font=MONO, font_size=20, color=C_GREY).next_to(grid[j], UP, buff=0.12)
                      for j in range(4)])
        self.play(FadeIn(grid), FadeIn(ri), FadeIn(ci), run_time=1.0)
        self.wait_cue("第 i 行第 j 列前面")
        f1 = T("前面 i 整行：1 + 2 + … + i = (i² + i)/2", 26).move_to([2.6, 2.4, 0])
        f2 = T("再加本行前面的 j 个", 26).move_to([2.6, 1.85, 0])
        self.play(FadeIn(f1), run_time=0.6)
        self.play(FadeIn(f2), run_time=0.5)
        self.wait_cue("四阶的例子")
        arr = VGroup(*[cell(str(k), 0.55, 0.5, rowc[next(i for i in range(4) if k <= t["grid"][i][-1])], size=22)
                       for k in range(t["size"])]).arrange(RIGHT, buff=0.04).move_to([2.6, 0.7, 0])
        self.play(LaggedStart(*[FadeIn(c) for c in arr], lag_ratio=0.1), run_time=1.4)
        sz = T("n = 4：共 (16 + 4)/2 = 10 个", 24, C_GREY).next_to(arr, DOWN, buff=0.2)
        self.play(FadeIn(sz), run_time=0.4)
        self.wait_cue("第三行第一列：")
        q = grid[3 * 4 + 1]
        hl = SurroundingRectangle(q, color=C_RED, buff=0.04)
        calc = T(f"(9 + 3)/2 + 1 = {t['before_row3']} + 1 = {t['q']}", 28, C_RED).move_to([2.6, -1.0, 0])
        self.play(Create(hl), run_time=0.4)
        self.play(FadeIn(calc), run_time=0.6)
        self.play(Indicate(arr[t["q"]], color=C_RED, scale_factor=1.3), run_time=0.8)
        self.wait_cue("对称矩阵")
        p = grid[1 * 4 + 3]
        hp = SurroundingRectangle(p, color=C_YELLOW, buff=0.04)
        bend = CurvedArrow(p.get_bottom(), q.get_right(), color=C_YELLOW, angle=-TAU / 6, tip_length=0.16)
        sym = T("对称：a₁₃ = a₃₁，先对调再套公式 → 仍是 7", 26, C_YELLOW).move_to([2.2, -1.85, 0])
        self.play(Create(hp), run_time=0.4)
        self.play(Create(bend), FadeIn(sym), run_time=0.9)

    # ---------------------------------------------------------------- 稀疏矩阵与十字链表
    def cross_beat(self):
        self.beat("cross")
        self.clear()
        st0 = F["cross"]["states"][0]["snap"]
        self.heading("稀疏矩阵：只存非零元")
        dense = VGroup()
        val = {(r, c): v for r, c, v in st0}
        for r in range(4):
            for c in range(5):
                v = val.get((r, c), 0)
                dense.add(cell(str(v), 0.6, 0.5, C_TEAL if v else "#3a4150", size=24,
                               tcolor=WHITE if v else "#555c6b"))
        dense.arrange_in_grid(rows=4, cols=5, buff=0.05).move_to([-3.6, 0.8, 0])
        self.play(FadeIn(dense), run_time=0.8)
        fac = T("稀疏因子 t / (m·n) < 5%", 28, C_YELLOW).move_to([-3.6, -1.1, 0])
        self.play(FadeIn(fac), run_time=0.6)
        self.wait_cue("三元组")
        tri = VGroup(T("行  列  值", 24, C_GREY), *[Text(f"{r}   {c}   {v}", font=MONO, font_size=26)
                                                 for r, c, v in st0]).arrange(DOWN, buff=0.18)
        tri.move_to([3.2, 0.8, 0])
        tl = T("三元组表", 26, C_TEAL).next_to(tri, UP, buff=0.25)
        self.play(FadeIn(tl), LaggedStart(*[FadeIn(x) for x in tri], lag_ratio=0.15), run_time=1.0)
        self.wait_cue("十字链表")
        self.clear()
        self.heading("十字链表：每个非零元同时挂在一条行链和一条列链上")
        X = Cross(4, 5)
        g = X.build(st0)
        self.play(FadeIn(X.rh), FadeIn(X.ch), run_time=0.6)
        self.play(*[FadeIn(n) for n in X.nodes.values()], run_time=0.6)
        self.wait_cue("向右")
        self.play(*[GrowArrow(a) for k, a in X.arrows.items() if k[0] in "Rr"], run_time=0.9)
        self.play(*[GrowArrow(a) for k, a in X.arrows.items() if k[0] in "Cd"], run_time=0.9)
        self.X = X
        self.t_lab = VGroup(T("非零元 t =", 26), Integer(4, font_size=34, color=C_YELLOW)).arrange(RIGHT, buff=0.2)
        self.t_lab.move_to([5.4, 1.3, 0])
        self.play(FadeIn(self.t_lab), run_time=0.4)
        _ = g

    def op_label(self, s, color=C_YELLOW):
        lab = T(s, 26, color).move_to([5.4, 2.0, 0])
        return lab

    def set_t(self, v):
        self.play(ChangeDecimalToValue(self.t_lab[1], v), run_time=0.4)

    def side(self, lines, y=0.4, color=WHITE):
        g = VGroup(*[T(s, 22, color) for s in lines]).arrange(DOWN, buff=0.16, aligned_edge=LEFT)
        g.move_to([5.4, y, 0], aligned_edge=UP)
        return g

    def keep(self):
        X = self.X
        return [X.rh, X.ch, *X.arrows.values(), *X.nodes.values(), self.t_lab]

    # ---------------------------------------------------------------- 覆盖：就地改值
    def update_beat(self):
        self.beat("update")
        X = self.X
        h = [m for m in self.mobjects if isinstance(m, Text) and m.get_y() > 3.2]
        op = self.op_label("set(0, 1, 9)")
        self.play(FadeIn(op), run_time=0.5)
        self.wait_cue("沿行链往右走")
        n = X.nodes[(0, 1)]
        self.play(Indicate(X.arrows[("R", 0)], color=C_YELLOW), run_time=0.6)
        self.play(n[0].animate.set_stroke(C_YELLOW), run_time=0.4)
        self.wait_cue("就地改值")
        self.play(Transform(n[2], Text("9", font=MONO, font_size=28, color=C_YELLOW).move_to(n[2])), run_time=0.6)
        note = self.side(["已存在、新值非零：", "就地改值，两条链不动"], 0.8, C_TEAL)
        self.play(FadeIn(note), run_time=0.5)
        self.wait_cue("设置函数分四种情况")
        self.play(FadeOut(note), n[0].animate.set_stroke(C_TEAL), n[2].animate.set_color(WHITE), run_time=0.4)
        cases = self.side(["存在 · 非零 → 改值", "存在 · 零 → 摘两条链", "不存在 · 零 → 不做",
                           "不存在 · 非零 → 插入"], 0.8)
        cases[3].set_color(C_YELLOW)
        self.play(LaggedStart(*[FadeIn(c) for c in cases], lag_ratio=0.3), run_time=1.4)
        self.wait_cue("只有不存在")
        self.play(Indicate(cases[3], color=C_YELLOW), run_time=0.8)
        self.op, self.note = op, cases
        _ = h

    # ---------------------------------------------------------------- 插入：行链、列链各定位一次
    def insert_beat(self):
        self.beat("insert")
        X = self.X
        ev = F["cross"]["states"][2]["ev"]
        snap = F["cross"]["states"][2]["snap"]
        op = self.op_label("set(0, 3, 4)")
        self.play(FadeOut(self.note), Transform(self.op, op), run_time=0.5)
        self.wait_cue("先沿第零行")
        prev, nxt = X.nodes[ev["row_prev"]], X.nodes[ev["right"]]
        self.play(prev[0].animate.set_stroke(C_YELLOW), run_time=0.4)
        self.play(nxt[0].animate.set_stroke(C_RED), run_time=0.4)
        lab1 = self.side(["行内前驱：9", "行内后继：2"], 0.8, C_BLUE)
        self.play(FadeIn(lab1), run_time=0.4)
        self.wait_cue("再沿第三列")
        dn = X.nodes[ev["down"]]
        self.play(Indicate(X.arrows[("C", 3)], color=C_YELLOW), run_time=0.5)
        self.play(dn[0].animate.set_stroke(C_RED), run_time=0.4)
        lab2 = self.side(["列内前驱：无（列头）", "列内后继：7"], -0.2, C_PURPLE)
        self.play(FadeIn(lab2), run_time=0.4)
        self.wait_cue("新结点")
        fresh = X.make_node(0, 3, 4)
        fresh[0].set_stroke(C_GREEN)
        self.play(FadeIn(fresh, scale=0.6), run_time=0.5)
        ar = X.arrow("r", (0, 3), snap)
        ad = X.arrow("d", (0, 3), snap)
        self.play(GrowArrow(ar), GrowArrow(ad), run_time=0.7)
        old_r, old_c = X.arrows[("r", (0, 1))], X.arrows[("C", 3)]
        self.wait_cue("九的向右指针")
        self.play(Transform(old_r, X.arrow("r", (0, 1), snap)), run_time=0.6)
        self.play(Transform(old_c, X.arrow("C", 3, snap)), run_time=0.6)
        X.nodes[(0, 3)] = fresh
        X.arrows[("r", (0, 3))], X.arrows[("d", (0, 3))] = ar, ad
        self.wait_cue("定位只在")
        band_r = SurroundingRectangle(VGroup(X.rh[0], X.nodes[(0, 4)]), color=C_BLUE, buff=0.08)
        band_c = SurroundingRectangle(VGroup(X.ch[3], X.nodes[(3, 3)]), color=C_PURPLE, buff=0.08)
        self.play(Create(band_r), Create(band_c), run_time=0.8)
        self.wait_cue("非零元变成")
        self.set_t(5)
        self.play(FadeOut(band_r), FadeOut(band_c),
                  *[n[0].animate.set_stroke(C_TEAL) for n in (prev, nxt, dn, fresh)], run_time=0.5)
        self.note = VGroup(lab1, lab2)

    # ---------------------------------------------------------------- 删除：两条链各摘一次
    def erase_beat(self):
        self.beat("erase")
        X = self.X
        op = self.op_label("set(2, 1, 0)", C_RED)
        self.play(FadeOut(self.note), Transform(self.op, op), run_time=0.5)
        tgt = X.nodes[(2, 1)]
        self.play(tgt[0].animate.set_stroke(C_RED), run_time=0.4)
        self.wait_cue("唯一的结点")
        ra = X.arrows.pop(("R", 2))
        nul = T("∧", 26, C_BLUE).next_to(X.rh[2], RIGHT, buff=0.15)
        self.play(FadeOut(ra), FadeIn(nul), run_time=0.6)
        s1 = self.side(["行头 → 空"], 0.8, C_BLUE)
        self.play(FadeIn(s1), run_time=0.4)
        self.wait_cue("在第一列链里")
        prev = X.nodes[(0, 1)]
        self.play(Indicate(X.arrows[("C", 1)], color=C_YELLOW), run_time=0.5)
        self.play(prev[0].animate.set_stroke(C_YELLOW), run_time=0.4)
        s2 = self.side(["只存后继：", "从列头现找前驱 9"], 0.3, C_PURPLE)
        self.play(FadeIn(s2), run_time=0.4)
        self.wait_cue("越过五")
        da = X.arrows.pop(("d", (0, 1)))
        self.play(FadeOut(da), run_time=0.5)
        self.wait_cue("两条链各摘一次")
        X.nodes.pop((2, 1))
        self.play(FadeOut(tgt, scale=0.6), prev[0].animate.set_stroke(C_TEAL), run_time=0.6)
        self.set_t(4)
        self.wait_cue("整体析构")
        s3 = self.side(["析构：只沿行链释放", "每结点恰在一条行链上"], -0.7, C_TEAL)
        rows = VGroup(*[a for k, a in X.arrows.items() if k[0] in "Rr"])
        self.play(FadeIn(s3), Indicate(rows, color=C_TEAL), run_time=1.0)

    # ---------------------------------------------------------------- 三种存法的代价
    def cost_beat(self):
        self.beat("cost")
        self.clear()
        self.heading("三种存法的代价")
        xs = [-4.9, -2.3, 0.4, 3.9]
        hdr = VGroup(*[T(s, 26, C_GREY).move_to([x, 2.5, 0]) for s, x in zip(("", "二维数组", "三元组", "十字链表"), xs)])
        data = [("存储量", "m·n", "O(t)", "O(t)，每元多 2 指针", WHITE),
                ("取 aᵢⱼ", "O(1)", "O(log t)", "O(该行非零元)", C_RED),
                ("按列扫", "O(m)", "O(t)", "O(该列非零元)", C_GREEN),
                ("插入", "O(1)", "O(t) 挪动", "行内 + 列内定位", C_GREEN)]
        rows = []
        for k, (a, b, c, d, col) in enumerate(data):
            y = 1.75 - 0.75 * k
            rows.append(VGroup(T(a, 26).move_to([xs[0], y, 0]), T(b, 26).move_to([xs[1], y, 0]),
                               T(c, 26).move_to([xs[2], y, 0]), T(d, 26, col).move_to([xs[3], y, 0])))
        self.play(FadeIn(hdr), FadeIn(rows[0]), run_time=0.8)
        self.wait_cue("取一个元素")
        self.play(FadeIn(rows[1]), run_time=0.6)
        self.wait_cue("按列扫和插入")
        self.play(FadeIn(rows[2]), FadeIn(rows[3]), run_time=0.8)
        self.wait_cue("实测")
        box = Square(1.6, stroke_color=C_GREY, stroke_width=1.5).move_to([-4.4, -1.85, 0])
        diag = Line(box.get_corner(UL), box.get_corner(DR), color=C_TEAL, stroke_width=3)
        c7 = box.get_left()[0] + 1.6 * 7.5 / 200 * 6
        colband = Line([c7, box.get_top()[1], 0], [c7, box.get_bottom()[1], 0], color=C_YELLOW, stroke_width=4)
        dots = VGroup(*[Dot([c7, box.get_top()[1] - 1.6 * (r + 0.5) / 200 * 6, 0], radius=0.06, color=C_RED)
                        for r in (5, 9)])
        self.play(Create(box), Create(diag), run_time=0.6)
        self.play(FadeIn(dots), run_time=0.4)
        info = VGroup(T(f"200 × 200 对角 + 第 7 列补 2 个 = {F['scan']['t']} 个非零元", 26),
                      T(f"扫第 7 列只走了 {F['scan']['steps']} 个结点", 28, C_YELLOW)).arrange(DOWN, buff=0.2,
                                                                                          aligned_edge=LEFT)
        info.move_to([1.2, -1.85, 0])
        self.play(FadeIn(info[0]), run_time=0.6)
        self.wait_cue("扫第七列")
        self.play(Create(colband), FadeIn(info[1]), run_time=0.8)

    # ---------------------------------------------------------------- 总结
    def recap_beat(self):
        self.beat("recap")
        self.clear()
        self.heading("下标变地址")
        pts = VGroup(T("多维数组：行优先 / 列优先，地址 = Σ 下标 × 跨度", 28),
                     T("三角、对称矩阵：只存一半，k = (i² + i)/2 + j", 28, C_TEAL),
                     T("稀疏矩阵：三元组省空间；十字链表按行、按列只走自己那条链", 28, C_PURPLE),
                     T("选结构：看你的负载上哪几行最重要", 30, C_YELLOW))
        pts.arrange(DOWN, buff=0.45, aligned_edge=LEFT).move_to([0, 0.6, 0])
        for k, key in enumerate((None, "三角和对称", "稀疏矩阵", "选结构")):
            if key:
                self.wait_cue(key)
            self.play(FadeIn(pts[k], shift=RIGHT * 0.2), run_time=0.6)
