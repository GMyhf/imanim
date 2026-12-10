"""最佳二叉搜索树：按权填一张区间表（3B1B 风格）。

由 make.py 驱动，时间轴约定见 cs101/cinematic/cine.py。代价表每一格的总权与候选根、重建出的树都取自 optbstdata
（教材 modern.py 算法12.2 原样插桩；test_optbst.py 用穷举所有形状独立求最小代价逐格对撞、对拍 C++ 演示输出）。
树的画法沿用 trav_scene.TreeView（横坐标 = 中序名次）；扩充二叉树把外部结点也当成树里的结点排进中序。
"""
from __future__ import annotations

import sys
from pathlib import Path

from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).resolve().parent))
import optbstdata as D  # noqa: E402
from cine import *  # noqa: E402,F403
from trav_scene import TreeView  # noqa: E402

F = D.film()


def M(s, size=24, color=WHITE):
    return Text(s, font=MONO, font_size=size, color=color)


def extend(shape, root):
    """把空孩子换成外部结点 ("q", j)，j 按中序从 0 数起。"""
    out, cnt = {}, [0]

    def go(k):
        if k is None:
            q = ("q", cnt[0])
            cnt[0] += 1
            out[q] = (None, None)
            return q
        l = go(shape[k][0])
        r = go(shape[k][1])
        out[k] = (l, r)
        return k
    out[None] = go(root)
    return out


class ExtView(TreeView):
    """关键码画圆，外部结点画小方块（方块里写失败权）。"""

    def __init__(self, shape, root, qtext=None, **kw):
        self.qtext = qtext
        super().__init__(shape, root, **kw)

    def make_node(self, k):
        if isinstance(k, tuple):
            sq = Square(self.r * 1.5, stroke_color=C_GREY, stroke_width=2.5).set_fill("#111318", 1)
            if self.qtext is None:
                return VGroup(sq)
            return VGroup(sq, T(self.qtext(k[1]), int(self.size * 0.8), C_GREY))
        c = Circle(self.r, stroke_color=WHITE, stroke_width=3).set_fill(BG, 1)
        return VGroup(c, T(self.text(k), self.size))

    def _edge(self, k):
        e = super()._edge(k)
        if not len(e.points):
            c = self.nodes[k].get_center() if k in self.nodes else ORIGIN
            return Line(c, c + RIGHT * 1e-3, stroke_width=0, stroke_opacity=0)
        return e


ABC = "ABC"


def abc_shape(order):
    root, kids = None, {}
    for k in order:
        kids[k] = [None, None]
        if root is None:
            root = k
            continue
        x = root
        while True:
            s = 0 if k < x else 1
            if kids[x][s] is None:
                kids[x][s] = k
                break
            x = kids[x][s]
    return {None: root, **{k: tuple(v) for k, v in kids.items()}}


class OptBSTLesson(Lesson):
    def construct(self):
        for b in ("title", "extend", "unequal", "optsub", "code", "table", "rebuild", "recap"):
            getattr(self, f"{b}_beat")()
        self.finish()

    def cue_start(self, key, default=None):
        return next((c["start"] for c in self.cue_times() if key in c["text"]), default)

    def wait_cue(self, key):
        t = self.cue_start(key)
        if t is not None:
            self.wait_until(t)

    # ---------------------------------------------------------------- 片头：次序不同，形状不同
    def title_beat(self):
        self.beat("title")
        import itertools
        groups = {}
        for o in itertools.permutations(ABC):
            s = abc_shape(o)
            key = tuple(sorted((str(k), v) for k, v in s.items() if k is not None)) + (s[None],)
            groups.setdefault(key, (s, []))[1].append("".join(o))
        xs = [-5.2, -2.6, 0.0, 2.6, 5.2]
        trees, labels = VGroup(), VGroup()
        order = sorted(groups.values(), key=lambda g: g[1][0])
        self.wait_cue("拿 A、B、C")
        for x, (s, os_) in zip(xs, order):
            t = TreeView(s, s[None], dx=0.55, dy=0.75, top=2.2, cx=x, r=0.25, size=22)
            lab = T(" / ".join(os_), 24, C_YELLOW if len(os_) > 1 else WHITE).move_to([x, -0.4, 0])
            trees.add(t)
            labels.add(lab)
            self.play(FadeIn(t), FadeIn(lab), run_time=0.6)
        self.wait_cue("B 先插")
        box = SurroundingRectangle(VGroup(trees[2], labels[2]), color=C_YELLOW, buff=0.15)
        cnt = T("6 种次序 → 5 种形状", 28, C_YELLOW).move_to([0, -1.3, 0])
        self.play(Create(box), FadeIn(cnt), run_time=0.7)
        self.wait_cue("一般地")
        f1 = MathTex(r"n!", color=WHITE).scale(1.0)
        arrow = MathTex(r"\longrightarrow", color=C_GREY)
        f2 = MathTex(r"\frac{1}{n+1}\binom{2n}{n}", color=C_TEAL).scale(1.0)
        row = VGroup(f1, arrow, f2).arrange(RIGHT, buff=0.4).move_to([0, -2.3, 0])
        ct = T("卡特兰数", 24, C_TEAL).next_to(f2, RIGHT, buff=0.3)
        self.play(FadeOut(cnt), Write(row), FadeIn(ct), run_time=1.0)
        self.wait_cue("哪一棵查得最快")
        q = T("哪一棵查得最快？", 30, C_YELLOW).move_to([0, 3.2, 0])
        self.play(FadeIn(q), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.6))
        for t in trees:
            t.freeze()
        self.play(FadeOut(VGroup(trees, labels, box, row, ct, q)), run_time=0.6)

    # ---------------------------------------------------------------- 扩充二叉树与带权平均比较次数
    def extend_beat(self):
        self.beat("extend")
        ext = extend(D.ABC_SKEW, 1)
        tree = ExtView(ext, ext[None], dx=0.62, dy=0.95, top=2.6, cx=-3.6, r=0.3, size=26, text=lambda k: ABC[k - 1],
                       show=[k for k in ext if k is not None and not isinstance(k, tuple)])
        self.play(FadeIn(tree), run_time=0.8)
        self.wait_cue("补成一个外部结点")
        qs = [k for k in ext if isinstance(k, tuple)]
        self.play(*[GrowFromCenter(tree.add_node(k, tree.pos0[k])) for k in qs], run_time=0.9)
        self.wait_cue("每个方块代表")
        q1 = ("q", 1)
        ring = SurroundingRectangle(tree.nodes[q1], color=C_YELLOW, buff=0.08)
        note = T("落在 A 与 B 之间", 22, C_YELLOW).next_to(tree.nodes[q1], LEFT, buff=0.25)
        self.play(Create(ring), FadeIn(note), run_time=0.6)
        self.wait_cue("约定根在第零层")
        levels = VGroup(*[T(f"第 {d} 层", 20, C_GREY).move_to([-6.4, 2.6 - 0.95 * d, 0]) for d in range(4)])
        self.play(FadeIn(levels), FadeOut(ring), FadeOut(note), run_time=0.6)
        s1 = T("成功：比较 层数 + 1 次", 26, C_BLUE).move_to([3.4, 2.4, 0])
        self.play(FadeIn(s1), Indicate(tree.nodes[2], color=C_BLUE), run_time=0.7)
        self.wait_cue("查失败")
        s2 = T("失败：比较 方块层数 次", 26, C_GREY).move_to([3.4, 1.7, 0])
        self.play(FadeIn(s2), *[Indicate(tree.nodes[k], color=C_YELLOW) for k in qs], run_time=0.7)
        self.wait_cue("给每个关键码一个权")
        f = MathTex(r"\frac{1}{W}\Big(\sum_{i=1}^{n} p_i\,(\ell_i+1)+\sum_{j=0}^{n} q_j\,\ell'_j\Big)",
                    color=WHITE).scale(0.9).move_to([3.4, 0.3, 0])
        self.play(Write(f), run_time=1.2)
        self.wait_cue("让它最小的树")
        best = T("最小者：最佳二叉搜索树", 28, C_GREEN).move_to([3.4, -1.2, 0])
        self.play(FadeIn(best), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.6))
        tree.freeze()
        self.play(FadeOut(VGroup(tree, levels, s1, s2, f, best)), run_time=0.6)

    # ---------------------------------------------------------------- 不等权：最佳未必最平衡
    def unequal_beat(self):
        self.beat("unequal")
        eq = T("等权：尽量平衡就最好", 26, C_GREY).move_to([0, 3.2, 0])
        self.play(FadeIn(eq), run_time=0.6)
        self.wait_cue("权不相等时")
        self.play(FadeOut(eq), run_time=0.4)
        views, pw = [], VGroup()
        for cx, s, r in ((-3.4, D.ABC_BAL, 2), (3.4, D.ABC_SKEW, 1)):
            ext = extend(s, r)
            v = ExtView(ext, ext[None], qtext=lambda j: str(D.ABC_Q[j]), dx=0.68, dy=0.85, top=2.3, cx=cx, r=0.3,
                        size=26, text=lambda k: ABC[k - 1])
            for k in s:
                if k is not None:
                    pw.add(T(str(D.ABC_P[k - 1]), 20, C_YELLOW).next_to(v.nodes[k], UR, buff=0.02))
            views.append(v)
        wt = T("p：A 5　B 1　C 2　　q：4　3　1　1　　W = 17", 24, C_YELLOW).move_to([0, 3.35, 0])
        self.play(FadeIn(views[0]), FadeIn(wt), FadeIn(pw[:3]), run_time=0.8)
        self.wait_cue("以 B 为根")
        L = VGroup(T("成功 1 + 10 + 4 = 15", 24), T("失败 9 × 2 = 18", 24),
                   T("合计 33 / 17", 26, C_RED)).arrange(DOWN, buff=0.2).move_to([-3.4, -1.65, 0])
        self.play(FadeIn(L[0]), run_time=0.6)
        self.wait_cue("四个方块都在第二层")
        self.play(FadeIn(L[1]), run_time=0.5)
        self.play(FadeIn(L[2]), run_time=0.5)
        self.wait_cue("以 A 为根")
        self.play(FadeIn(views[1]), FadeIn(pw[3:]), run_time=0.8)
        R = VGroup(T("成功 5 + 2 + 6 = 13", 24), T("失败 4 + 6 + 6 = 16", 24),
                   T("合计 29 / 17", 26, C_GREEN)).arrange(DOWN, buff=0.2).move_to([3.4, -1.65, 0])
        self.play(FadeIn(R[0]), run_time=0.6)
        self.wait_cue("失败部分四加六加六")
        self.play(FadeIn(R[1]), run_time=0.5)
        self.play(FadeIn(R[2]), run_time=0.5)
        self.wait_cue("A 被查得最多")
        self.play(Indicate(views[1].nodes[1], color=C_YELLOW, scale_factor=1.3), run_time=0.8)
        self.wait_cue("所以不能简单地")
        msg = T("每个区间都要把每个根试一遍", 26, C_YELLOW).move_to([0, -2.75, 0])
        self.play(FadeIn(msg), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.6))
        for v in views:
            v.freeze()
        self.play(FadeOut(VGroup(*views, pw, wt, L, R, msg)), run_time=0.6)

    # ---------------------------------------------------------------- 最优子结构与递推式
    def optsub_beat(self):
        self.beat("optsub")
        root = Circle(0.35, stroke_color=WHITE, stroke_width=3).set_fill(BG, 1).move_to([-3.6, 2.2, 0])
        rk = T("k", 28).move_to(root)
        lt = Polygon([-5.2, 0.0, 0], [-4.3, 1.4, 0], [-3.4, 0.0, 0], stroke_color=C_BLUE, stroke_width=3)
        rt = Polygon([-3.8, 0.0, 0], [-2.9, 1.4, 0], [-2.0, 0.0, 0], stroke_color=C_TEAL, stroke_width=3)
        e1 = Line(root.get_center(), [-4.3, 1.4, 0], buff=0.35, stroke_color=C_GREY)
        e2 = Line(root.get_center(), [-2.9, 1.4, 0], buff=0.35, stroke_color=C_GREY)
        ll = T("最佳", 22, C_BLUE).move_to([-4.3, 0.45, 0])
        rl = T("最佳", 22, C_TEAL).move_to([-2.9, 0.45, 0])
        self.play(FadeIn(root), FadeIn(rk), Create(e1), Create(e2), Create(lt), Create(rt), run_time=1.0)
        self.play(FadeIn(ll), FadeIn(rl), run_time=0.6)
        why = T("否则换掉子树，整棵树更好：矛盾", 22, C_GREY).move_to([-3.6, -0.6, 0])
        self.wait_cue("否则把子树")
        self.play(FadeIn(why), run_time=0.6)
        self.wait_cue("记 C i j")
        d1 = MathTex(r"C(i,j)", color=C_YELLOW)
        d1t = T("：第 i+1 到第 j 个关键码的最佳代价", 22)
        d2 = MathTex(r"W(i,j)", color=C_YELLOW)
        d2t = T("：这一段的总权（p 与 q）", 22)
        defs = VGroup(VGroup(d1, d1t).arrange(RIGHT, buff=0.1), VGroup(d2, d2t).arrange(RIGHT, buff=0.1))
        defs.arrange(DOWN, aligned_edge=LEFT, buff=0.3).move_to([2.6, 2.2, 0])
        self.play(FadeIn(defs), run_time=0.8)
        self.wait_cue("选第 k 个当根")
        tl = MathTex(r"C(i,k-1)", color=C_BLUE).scale(0.8).move_to([-4.3, -1.5, 0])
        tr = MathTex(r"C(k,j)", color=C_TEAL).scale(0.8).move_to([-2.6, -1.5, 0])
        self.play(FadeIn(tl), FadeIn(tr), run_time=0.6)
        self.wait_cue("两棵子树挂到根下面")
        plus = T("挂到根下：每次查找多比一次 → + W(i, j)", 24, C_RED).move_to([2.6, 0.6, 0])
        self.play(FadeIn(plus), run_time=0.7)
        self.wait_cue("所以 C i j 等于")
        rec = MathTex(r"C(i,j)=W(i,j)+\min_{i<k\le j}\big\{\,C(i,k-1)+C(k,j)\,\big\}", color=WHITE)
        rec.scale(0.95)
        if rec.width > 7.4:
            rec.scale_to_fit_width(7.4)
        rec.move_to([3.1, -0.9, 0])
        self.play(Write(rec), run_time=1.4)
        self.wait(max(0.1, self.left() - 0.6))
        self.play(FadeOut(VGroup(root, rk, lt, rt, e1, e2, ll, rl, why, defs, tl, tr, plus, rec)), run_time=0.6)

    # ---------------------------------------------------------------- 代码：三层循环
    def code_beat(self):
        self.beat("code")
        lines = [ln for ln in D.BOOK_CODE.splitlines() if ln.strip()]
        code = VGroup(*[M(ln.strip(), 22, WHITE) for ln in lines])
        code.arrange(DOWN, aligned_edge=LEFT, buff=0.07)
        cw = M("x" * 20, 22).width / 20                 # Text 会吞掉行首空格：按缩进手工右移（4 格缩成 2 格）
        for m, ln in zip(code, lines):
            m.shift(RIGHT * cw * (len(ln) - len(ln.lstrip())) / 2)
        if code.height > 6.1:
            code.scale_to_fit_height(6.1)
        if code.width > 13.4:
            code.scale_to_fit_width(13.4)
        code.move_to([0, 0.15, 0]).align_to([-6.8, 0, 0], LEFT)
        self.code_lines = lines
        self.play(FadeIn(code), run_time=1.0)

        def find(*keys):
            return [i for i, ln in enumerate(lines) if any(k in ln for k in keys)]

        hl = VMobject()

        def mark(idx, color=C_YELLOW):
            return VGroup(*[SurroundingRectangle(code[i], color=color, buff=0.04, stroke_width=3) for i in idx])
        steps = [("先检查个数", ("if len(unsuccessful)", "raise ValueError")),
                 ("空区间代价是零", ("weight[i][i]", "for i in range(n+1)")),
                 ("主循环三层", ("for length", "for first", "for r in")),
                 ("总权也是递推的", ("weight[first][last] =",)),
                 ("最里层就是", ("candidate =", "if candidate", "cost[first][last], root")),
                 ]
        first = True
        for cue, keys in steps:
            self.wait_cue(cue)
            m = mark(find(*keys))
            if first:
                self.play(Create(m), run_time=0.6)
                first = False
            else:
                self.play(Transform(hl, m), run_time=0.6)
                continue
            hl = m
        self.wait_cue("三层循环")
        on3 = MathTex(r"O(n^3)", color=C_RED).scale(1.1).move_to([5.2, -2.3, 0])
        self.play(Write(on3), run_time=0.7)
        self.wait(max(0.1, self.left() - 0.6))
        self.play(FadeOut(VGroup(code, hl, on3)), run_time=0.6)

    # ---------------------------------------------------------------- 逐层填表
    def table_beat(self):
        self.beat("table")
        n = len(D.P)
        tr = {(e["i"], e["j"]): e for e in F["trace"]}
        cw, ch, x0, y0 = 1.25, 0.95, -5.6, 1.9

        def cpos(i, j):
            return np.array([x0 + j * cw, y0 - i * ch, 0])
        heads = VGroup(*[T(f"j={j}", 20, C_GREY).move_to(cpos(0, j) + UP * 0.75) for j in range(1, n + 1)],
                       *[T(f"i={i}", 20, C_GREY).move_to(cpos(i, 0) + RIGHT * 0.45) for i in range(n)])
        cells = {}
        for i in range(n):
            for j in range(i + 1, n + 1):
                cells[(i, j)] = Rectangle(width=cw - 0.08, height=ch - 0.08, stroke_color=C_GREY,
                                          stroke_width=2).move_to(cpos(i, j))
        pq = VGroup(T("p = 1, 5, 4, 3", 26, C_BLUE), T("q = 5, 4, 3, 2, 1", 26, C_GREY)).arrange(DOWN, buff=0.2,
                                                                                               aligned_edge=LEFT)
        pq.move_to([3.6, 3.0, 0])
        self.play(FadeIn(heads), *[Create(c) for c in cells.values()], FadeIn(pq), run_time=1.0)
        vals = {}

        def fill(i, j, color=WHITE):
            e = tr[(i, j)]
            g = VGroup(T(str(e["cost"]), 28, color), T(f"根 {e['root']}", 16, C_GREY)).arrange(DOWN, buff=0.04)
            g.move_to(cpos(i, j))
            vals[(i, j)] = g
            return FadeIn(g, scale=0.6)
        self.wait_cue("长度为一的四格")
        self.play(*[fill(i, i + 1) for i in range(n)], run_time=0.8)
        self.wait_cue("比如零到二")
        e = tr[(0, 2)]
        rows = [T(f"区间 0..2：W = {e['w']}", 24, C_YELLOW)]
        for r, a, b, c in e["cands"]:
            rows.append(T(f"根 {r}：{a} + {b}", 24))
        rows.append(T(f"取 {min(a + b for _, a, b, _ in e['cands'])} + {e['w']} = {e['cost']}，根 {e['root']}", 24,
                      C_GREEN))
        panel = VGroup(*rows).arrange(DOWN, aligned_edge=LEFT, buff=0.2).move_to([3.4, 0.9, 0])
        ring = SurroundingRectangle(cells[(0, 2)], color=C_YELLOW, buff=0.03)
        src = VGroup(SurroundingRectangle(vals[(0, 1)], color=C_BLUE, buff=0.05),
                     SurroundingRectangle(vals[(1, 2)], color=C_BLUE, buff=0.05))
        self.play(Create(ring), FadeIn(rows[0]), run_time=0.6)
        self.play(Create(src), FadeIn(rows[1]), FadeIn(rows[2]), run_time=0.8)
        self.play(FadeIn(rows[3]), fill(0, 2, C_YELLOW), run_time=0.7)
        self.wait_cue("依次往上")
        self.play(FadeOut(src), FadeOut(panel), FadeOut(ring), fill(1, 3), fill(2, 4), run_time=0.8)
        self.play(fill(0, 3), fill(1, 4), run_time=0.8)
        self.wait_cue("最后一格")
        e = tr[(0, n)]
        ring = SurroundingRectangle(cells[(0, n)], color=C_YELLOW, buff=0.03)
        rows = [T(f"区间 0..4：W = {e['w']}", 24, C_YELLOW)]
        for r, a, b, c in e["cands"]:
            rows.append(T(f"根 {r}：{a} + {b} + {e['w']} = {c}", 24, C_GREEN if r == e["root"] else WHITE))
        panel = VGroup(*rows).arrange(DOWN, aligned_edge=LEFT, buff=0.2).move_to([3.4, 0.6, 0])
        self.play(Create(ring), FadeIn(rows[0]), run_time=0.6)
        for k, (r, a, b, c) in enumerate(e["cands"]):
            l = SurroundingRectangle(vals[(0, r - 1)], color=C_BLUE, buff=0.05) if r - 1 > 0 else VMobject()
            rr = SurroundingRectangle(vals[(r, n)], color=C_TEAL, buff=0.05) if r < n else VMobject()
            if k == 0:
                self.wait_cue("一号得")
            elif k == 1:
                self.wait_cue("二号是")
            self.play(FadeIn(rows[k + 1]), Create(l), Create(rr), run_time=0.6)
            self.play(FadeOut(l), FadeOut(rr), run_time=0.3)
        self.wait_cue("最小五十七")
        best = SurroundingRectangle(rows[1 + [c[0] for c in e["cands"]].index(e["root"])], color=C_GREEN, buff=0.08)
        self.play(Create(best), fill(0, n, C_GREEN), run_time=0.8)
        self.wait(max(0.1, self.left() - 0.6))
        self.play(FadeOut(VGroup(panel, best, ring, pq)), run_time=0.6)
        self.table = VGroup(heads, *cells.values())
        self.vals, self.cpos = vals, cpos

    # ---------------------------------------------------------------- 按根表重建
    def rebuild_beat(self):
        self.beat("rebuild")
        shape = F["shape"]
        ext = extend(shape, shape[None])
        tree = ExtView(ext, ext[None], dx=0.62, dy=0.95, top=2.6, cx=3.4, r=0.3, size=26, text=lambda k: f"{k}",
                       show=())
        self.add(tree)
        seq = [((0, 4), "整棵树根是二号"), ((0, 1), "左边零到一"), ((2, 4), "右边二到四"), ((3, 4), "三号的右边")]
        rings = VGroup()
        for (i, j), cue in seq:
            self.wait_cue(cue)
            r = F["root"][i][j]
            ring = SurroundingRectangle(self.vals[(i, j)], color=C_YELLOW, buff=0.05)
            m = len(rings) // 2
            iv = T(f"({i}, {j}] → 根 {r}", 22, C_YELLOW).move_to([-4.8 + 2.6 * (m % 2), -1.9 - 0.5 * (m // 2), 0])
            rings.add(ring, iv)
            self.play(Create(ring), FadeIn(iv), GrowFromCenter(tree.add_node(r, tree.pos0[r])), run_time=0.8)
        qs = [k for k in ext if isinstance(k, tuple)]
        self.play(*[GrowFromCenter(tree.add_node(k, tree.pos0[k])) for k in qs], run_time=0.7)
        self.wait_cue("十四种形状")
        bf = T("穷举 14 种形状：最小代价 57", 26, C_GREEN).move_to([3.4, -2.0, 0])
        demo = T("演示程序：最优 BST 总成本 57，根为键 2", 22, C_GREY).move_to([3.4, -2.6, 0])
        self.play(FadeIn(bf), run_time=0.6)
        self.play(FadeIn(demo), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.6))
        tree.freeze()
        self.play(FadeOut(VGroup(tree, rings, bf, demo, self.table, *self.vals.values())), run_time=0.6)

    # ---------------------------------------------------------------- 收束
    def recap_beat(self):
        self.beat("recap")
        items = VGroup(T("权决定形状：查得多的键往上放", 28, C_YELLOW),
                       T("最佳树未必最平衡", 28),
                       T("最佳树的子树也是最佳树 → 区间 DP", 28, C_TEAL),
                       T("按长度递增填表，每格枚举所有根：O(n³)", 28),
                       T("根表 → 重建整棵树", 28, C_GREEN)).arrange(DOWN, buff=0.42).move_to([0, 0.6, 0])
        cues = ("权决定形状", "最佳树未必", "最佳树的子树", "按区间长度", "再从根表")
        for it, c in zip(items, cues):
            self.wait_cue(c)
            self.play(FadeIn(it, shift=UP * 0.15), run_time=0.6)
        self.wait(max(0.1, self.left()))
        self.play(FadeOut(items), run_time=0.7)
