"""最小斯坦纳树：只连关键点（3B1B 风格）。

由 cs201/cinematic/make.py 驱动，时间轴约定见 cs101/cinematic/cine.py。样例图、各 mask 合并后 / Dijkstra 后的
dp 行、回溯出的四条边、全图 MST 16 与「两两最短路再求 MST」13，都来自 steinerdata（讲义 P6192 solve() 原样插桩；
test_steiner.py 对撞讲义样例、枚举边子集暴力法与随机小图）。
"""
from __future__ import annotations

import sys
from pathlib import Path

from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).resolve().parent))
import steinerdata as D  # noqa: E402
from cine import *  # noqa: E402,F403

POS = {1: (-6.0, 1.3), 2: (-4.2, 1.3), 6: (-1.8, 1.3), 7: (0.2, 2.4), 5: (-1.0, -0.6), 4: (-2.6, -1.9),
       3: (-4.2, -1.9)}
R = 0.36
WOFF = {(1, 2): UP, (2, 3): LEFT, (3, 4): DOWN, (4, 5): DR, (5, 6): RIGHT, (2, 6): UP, (6, 7): UL}
BOFF = {1: UP * 0.66, 2: UP * 0.66, 6: UP * 0.66, 7: RIGHT * 0.78, 5: RIGHT * 0.78, 4: DOWN * 0.66,
        3: DOWN * 0.66}
PX = 4.3                                    # 右侧面板中心
C_TERM = C_RED
INF = D.INF


def p(i):
    return np.array([*POS[i], 0])


def key(u, v):
    return (min(u, v), max(u, v))


def make_node(i):
    col = C_TERM if i in D.TERMINALS else WHITE
    c = Circle(R, stroke_color=col, stroke_width=3.5 if i in D.TERMINALS else 2.5).set_fill(BG, 1)
    return VGroup(c, MathTex(str(i), color=col).scale(0.8))


def badge(i, val, col=C_YELLOW):
    s = r"\infty" if val == INF else str(int(val))
    t = MathTex(s, color=col).scale(0.6)
    box = RoundedRectangle(corner_radius=0.08, width=max(0.46, t.width + 0.2), height=0.4, stroke_color=col,
                           stroke_width=1.5).set_fill(BG, 1)
    return VGroup(box, t).move_to(p(i) + BOFF[i])


def mask_cells(mask, lit=C_YELLOW):
    """mask 的四位：从高到低对应关键点 5 7 4 2（TERMINALS 的第 3…0 位）。"""
    k = len(D.TERMINALS)
    cells = VGroup()
    for b in range(k - 1, -1, -1):
        on = mask >> b & 1
        sq = Square(0.56, stroke_color=lit if on else C_GREY, stroke_width=2.5).set_fill(lit if on else BG,
                                                                                         0.25 if on else 1)
        lab = MathTex(str(D.TERMINALS[b]), color=C_TERM).scale(0.6).next_to(sq, UP, buff=0.12)
        cells.add(VGroup(sq, MathTex(str(on), color=WHITE).scale(0.7).move_to(sq), lab))
    return cells.arrange(RIGHT, buff=0.12, aligned_edge=DOWN)


class SteinerLesson(Lesson):
    def construct(self):
        for b in ("title", "problem", "state", "merge", "extend", "run", "code", "cost", "tsp", "recap"):
            getattr(self, f"{b}_beat")()
        self.finish()

    def at(self, k, default=None):
        for c in self.cue_times():
            if k in c["text"]:
                x = c["text"].index(k)
                return c["start"] + (c["end"] - c["start"]) * x / max(1, len(c["text"]))
        return self.now if default is None else default

    def wait_key(self, k, extra=0.0):
        self.wait_until(self.at(k) + extra)

    def hold(self, keep=0.6):
        self.wait(max(0.1, self.left() - keep))

    # ---------------------------------------------------------------- 图
    def build_graph(self):
        self.nodes = {i: make_node(i).move_to(p(i)) for i in POS}
        self.edges, self.wlab = {}, {}
        for u, v, w in D.EDGES:
            a, b = p(u), p(v)
            d = (b - a) / np.linalg.norm(b - a)
            self.edges[key(u, v)] = Line(a + d * R, b - d * R, stroke_width=3, color=C_GREY)
            self.wlab[key(u, v)] = MathTex(str(w), color=C_GREY).scale(0.6).move_to((a + b) / 2 + WOFF[key(u, v)] * 0.3)
        return VGroup(*self.edges.values(), *self.wlab.values(), *self.nodes.values())

    def color_edges(self, keys, col, width=5):
        return [m for e in keys for m in (self.edges[e].animate.set_color(col).set_stroke(width=width),
                                          self.wlab[e].animate.set_color(col))]

    # ---------------------------------------------------------------- 片头：三角形与斯坦纳点
    def title_beat(self):
        self.beat("title")
        A, B, C = np.array([-5.4, -1.9, 0]), np.array([-1.0, -1.9, 0]), np.array([-3.2, 1.91, 0])
        O = (A + B + C) / 3
        cities = VGroup(*[Dot(x, radius=0.14, color=C_TERM) for x in (A, B, C)])
        self.play(LaggedStart(*[FadeIn(c, scale=0.4) for c in cities], lag_ratio=0.2), run_time=1.0)
        side = DashedLine(A, B, color=C_GREY, stroke_width=2)
        one = MathTex("1", color=C_GREY).scale(0.7).next_to(side, DOWN, buff=0.15)
        self.play(Create(side), FadeIn(one), run_time=0.7)
        self.wait_key("只在城市之间修路")
        mst = VGroup(Line(A, C, color=C_YELLOW, stroke_width=5), Line(C, B, color=C_YELLOW, stroke_width=5))
        self.play(Create(mst), run_time=1.0)
        r1 = VGroup(T("只连城市", 26, C_YELLOW), MathTex("2", color=C_YELLOW).scale(1.0)).arrange(RIGHT, buff=0.3)
        r1.move_to([2.6, 0.2, 0])
        self.play(FadeIn(r1, shift=LEFT * 0.2), run_time=0.6)
        self.wait_key("在正中间加一个路口")
        star = Star(5, outer_radius=0.2, color=C_TEAL).set_fill(C_TEAL, 1).move_to(O)
        legs = VGroup(*[Line(O, x, color=C_TEAL, stroke_width=5) for x in (A, B, C)])
        self.play(mst.animate.set_opacity(0.25), FadeIn(star, scale=0.4), run_time=0.6)
        self.play(*[Create(l_) for l_ in legs], run_time=1.0)
        r2 = VGroup(T("加一个点", 26, C_TEAL), MathTex(r"\sqrt{3}\approx 1.73", color=C_TEAL)).arrange(RIGHT, buff=0.3)
        r2.next_to(r1, DOWN, buff=0.4, aligned_edge=LEFT)
        self.wait_key("总长只有")
        self.play(FadeIn(r2, shift=LEFT * 0.2), run_time=0.6)
        self.wait_key("斯坦纳点")
        sp = T("斯坦纳点", 22, C_TEAL).next_to(star, UP, buff=0.42).shift(RIGHT * 0.85)
        self.play(FadeIn(sp), Indicate(star, color=C_TEAL), run_time=0.8)
        self.wait_key("这一集")
        title = T("最小斯坦纳树", 62).move_to([2.6, 2.4, 0])
        sub = T("只连关键点", 32, C_YELLOW).next_to(title, DOWN, buff=0.25)
        self.play(Write(title), FadeIn(sub, shift=UP * 0.2), run_time=1.2)
        self.hold()
        self.play(FadeOut(VGroup(cities, side, one, mst, star, legs, r1, r2, sp, title, sub)), run_time=0.6)

    # ---------------------------------------------------------------- 样例：16、11、13
    def problem_beat(self):
        self.beat("problem")
        g = self.build_graph()
        self.play(LaggedStart(*[FadeIn(self.nodes[i], scale=0.6) for i in sorted(POS)], lag_ratio=0.1), run_time=1.2)
        self.play(*[Create(e) for e in self.edges.values()], *[FadeIn(w) for w in self.wlab.values()], run_time=1.0)
        cnt = VGroup(T("7 个点", 24), T("7 条带权边", 24)).arrange(DOWN, buff=0.15).move_to([PX, 2.7, 0])
        self.play(FadeIn(cnt), run_time=0.5)
        self.wait_key("红色的二")
        term = VGroup(T("关键点", 24, C_TERM),
                      MathTex(",".join(map(str, D.TERMINALS)), color=C_TERM).scale(0.8)).arrange(RIGHT, buff=0.25)
        term.move_to([PX, 1.6, 0])
        self.play(FadeIn(term), *[Indicate(self.nodes[t], color=C_TERM, scale_factor=1.25) for t in D.TERMINALS],
                  run_time=1.0)
        # 全图 MST = 16：Kruskal 在全图上去掉的那条边是 3–4
        self.wait_key("把七个点全部")
        mst_keys = [key(u, v) for u, v, _ in D.EDGES if key(u, v) != (3, 4)]
        assert sum(w for u, v, w in D.EDGES if key(u, v) in mst_keys) == D.FULL_MST
        self.play(*self.color_edges(mst_keys, C_GREEN), run_time=0.8)
        r16 = VGroup(T("全部 7 点的最小生成树", 22, C_GREEN), MathTex(str(D.FULL_MST), color=C_GREEN)).arrange(RIGHT, buff=0.25)
        r16.next_to([1.5, 0.6, 0], RIGHT, buff=0)
        self.play(FadeIn(r16), run_time=0.5)
        self.wait_key("只连关键点")
        tree = [key(u, v) for u, v, _ in D.TREE]
        self.play(*self.color_edges(mst_keys, C_GREY, 3), run_time=0.4)
        self.play(*self.color_edges(tree, C_YELLOW), self.nodes[1].animate.set_opacity(0.35),
                  self.nodes[3].animate.set_opacity(0.35), run_time=0.8)
        r11 = VGroup(T("只连关键点", 22, C_YELLOW), MathTex(str(D.ANS), color=C_YELLOW)).arrange(RIGHT, buff=0.25)
        r11.next_to(r16, DOWN, buff=0.35, aligned_edge=LEFT)
        self.play(FadeIn(r11), run_time=0.5)
        self.wait_key("另一种想法")
        self.play(*self.color_edges(tree, C_GREY, 3), self.nodes[1].animate.set_opacity(1),
                  self.nodes[3].animate.set_opacity(1), run_time=0.4)
        pairs = VGroup()
        for (a, b, w), path in zip(D.CHOSEN, D.PATHS):
            pairs.add(MathTex(rf"{a}\text{{–}}{b}:\ {w}", color=C_BLUE).scale(0.65))
        pairs.arrange(RIGHT, buff=0.35)
        r13 = VGroup(T("两两最短路再求生成树", 22, C_BLUE),
                     VGroup(pairs, MathTex(rf"= {D.CLOSURE_MST}", color=C_BLUE).scale(0.75)).arrange(RIGHT, buff=0.25))
        r13.arrange(DOWN, buff=0.18, aligned_edge=LEFT).next_to(r11, DOWN, buff=0.4, aligned_edge=LEFT)
        allp = sorted({e for pa in D.PATHS for e in pa})
        self.wait_key("再求最小生成树")
        self.play(FadeIn(r13), *self.color_edges(allp, C_BLUE), run_time=0.8)
        self.wait_key("有一段重合")
        self.play(*self.color_edges(D.SHARED, C_RED, 7), run_time=0.6)
        twice = T("算了两遍", 20, C_RED).next_to(self.wlab[D.SHARED[0]], UP, buff=0.12)
        self.play(FadeIn(twice), Flash(self.edges[D.SHARED[0]].get_center(), color=C_RED), run_time=0.7)
        self.wait_key("NP")
        np_ = VGroup(T("NP 难", 26, C_PURPLE), T("关键点 ≤ 10：状态压缩", 22, C_PURPLE)).arrange(DOWN, buff=0.15)
        np_.move_to([PX, -2.35, 0])
        self.play(FadeIn(np_, shift=UP * 0.2), run_time=0.6)
        self.hold()
        self.play(FadeOut(VGroup(cnt, term, r16, r11, r13, twice, np_)),
                  *self.color_edges(allp, C_GREY, 3), run_time=0.6)

    # ---------------------------------------------------------------- 状态
    def state_beat(self):
        self.beat("state")
        cells = mask_cells(0).move_to([PX, 2.3, 0])
        mlab = Text("mask", font=MONO, font_size=24, color=C_GREY).next_to(cells, LEFT, buff=0.3).shift(DOWN * 0.15)
        self.play(FadeIn(cells), FadeIn(mlab), run_time=0.7)
        self.wait_key("mask 记下")
        ex = D.mask_of([2, 5])
        new = mask_cells(ex).move_to(cells)
        self.play(Transform(cells, new),
                  *[self.nodes[t][0].animate.set_fill(C_YELLOW, 0.3) for t in (2, 5)], run_time=0.8)
        bin_ = MathTex(rf"= {ex:04b}_2 = {ex}", color=C_YELLOW).scale(0.7).next_to(cells, DOWN, buff=0.25)
        self.play(FadeIn(bin_), run_time=0.5)
        self.wait_key("是这样一棵树")
        dp = Text("dp[mask][i]", font=MONO, font_size=30, color=C_YELLOW).move_to([PX, 0.35, 0])
        expl = VGroup(T("连上 mask 里的关键点", 22), T("并且经过点 i 的树", 22), T("最小边权和", 22, C_YELLOW))
        expl.arrange(DOWN, buff=0.12).next_to(dp, DOWN, buff=0.25)
        self.play(FadeIn(dp, shift=UP * 0.2), run_time=0.6)
        self.play(FadeIn(expl), run_time=0.7)
        self.wait_key("i 叫树根")
        root = T("i：树根", 22, C_TEAL).next_to(expl, DOWN, buff=0.2)
        self.play(FadeIn(root), run_time=0.5)
        self.wait_key("开始时")
        m2 = D.mask_of([2])
        self.play(Transform(cells, mask_cells(m2).move_to(cells)),
                  Transform(bin_, MathTex(rf"= {m2:04b}_2 = {m2}", color=C_YELLOW).scale(0.7).move_to(bin_)),
                  self.nodes[5][0].animate.set_fill(BG, 1), run_time=0.7)
        self.wait_key("代价为零")
        init = Text(f"dp[{m2}][2] = {int(D.TR['dp'][m2][2])}", font=MONO, font_size=24, color=C_GREEN)
        init.next_to(root, DOWN, buff=0.25)
        b0 = badge(2, D.TR["merged"][m2][2], C_GREEN)
        self.play(FadeIn(init), FadeIn(b0, scale=1.4), run_time=0.7)
        self.hold()
        self.play(FadeOut(VGroup(cells, mlab, bin_, dp, expl, root, init, b0)),
                  self.nodes[2][0].animate.set_fill(BG, 1), run_time=0.6)

    # ---------------------------------------------------------------- 合并：两棵树在 i 汇合
    def merge_beat(self):
        self.beat("merge")
        g = VGroup(*self.edges.values(), *self.wlab.values(), *self.nodes.values())
        self.play(g.animate.set_opacity(0.0), run_time=0.6)
        self.remove(g)
        i = np.array([0, -0.7, 0])
        root = VGroup(Circle(0.36, stroke_color=C_TEAL, stroke_width=3.5).set_fill(BG, 1),
                      MathTex("i", color=C_TEAL).scale(0.85)).move_to(i)

        def subtree(dirx, col, n):
            hub = i + np.array([1.6 * dirx, 0.6, 0])
            pts = [hub + np.array([dirx * (0.9 + 0.5 * k), 1.0 - 0.9 * k, 0]) for k in range(n)]
            lines = VGroup(Line(i + normalize(hub - i) * 0.36, hub, color=col, stroke_width=4),
                           *[Line(hub, q, color=col, stroke_width=4) for q in pts])
            dots = VGroup(Dot(hub, radius=0.08, color=col), *[Dot(q, radius=0.13, color=C_TERM) for q in pts])
            return VGroup(lines, dots)
        left, right = subtree(-1, C_BLUE, 2), subtree(1, C_PURPLE, 2)
        VGroup(left, right).scale(1.35, about_point=i)
        ll = Text("sub", font=MONO, font_size=28, color=C_BLUE).move_to([-4.2, -1.5, 0])
        rl = Text("mask ^ sub", font=MONO, font_size=28, color=C_PURPLE).move_to([4.2, -1.5, 0])
        self.play(FadeIn(root, scale=0.6), run_time=0.5)
        self.wait_key("一棵树连着")
        self.play(Create(left), FadeIn(ll), run_time=1.0)
        self.wait_key("另一棵")
        self.play(Create(right), FadeIn(rl), run_time=1.0)
        self.wait_key("一拼")
        self.play(Flash(root, color=C_YELLOW, flash_radius=0.6), root[0].animate.set_stroke(C_YELLOW, 5), run_time=0.8)
        whole = T("mask 的关键点全连上", 24, C_YELLOW).move_to([0, -2.1, 0])
        self.play(FadeIn(whole), run_time=0.5)
        self.wait_key("枚举")
        f = MathTex(r"dp[\text{mask}][i]", r"\leftarrow", r"dp[\text{sub}][i]", "+",
                    r"dp[\text{mask}\oplus\text{sub}][i]").scale(0.9).move_to([0, 2.7, 0])
        f[2].set_color(C_BLUE)
        f[4].set_color(C_PURPLE)
        self.play(Write(f), run_time=1.4)
        self.hold()
        self.play(FadeOut(VGroup(root, left, right, ll, rl, whole, f)), run_time=0.6)

    # ---------------------------------------------------------------- 换根：沿边走一步
    def extend_beat(self):
        self.beat("extend")
        u, v = np.array([-1.6, -0.6, 0]), np.array([1.8, -0.6, 0])
        nu = VGroup(Circle(0.36, stroke_color=C_BLUE, stroke_width=3.5).set_fill(BG, 1),
                    MathTex("u", color=C_BLUE).scale(0.85)).move_to(u)
        nv = VGroup(Circle(0.36, stroke_color=WHITE, stroke_width=3).set_fill(BG, 1),
                    MathTex("v", color=WHITE).scale(0.85)).move_to(v)
        hub = u + np.array([-1.5, 0.4, 0])
        tree = VGroup(Line(u + normalize(hub - u) * 0.36, hub, color=C_BLUE, stroke_width=4),
                      Line(hub, hub + np.array([-1.0, 1.0, 0]), color=C_BLUE, stroke_width=4),
                      Line(hub, hub + np.array([-1.1, -0.9, 0]), color=C_BLUE, stroke_width=4),
                      Dot(hub + np.array([-1.0, 1.0, 0]), radius=0.13, color=C_TERM),
                      Dot(hub + np.array([-1.1, -0.9, 0]), radius=0.13, color=C_TERM))
        self.play(FadeIn(tree), FadeIn(nu), FadeIn(nv), run_time=0.8)
        self.wait_key("沿一条边")
        e = Line(u + RIGHT * 0.36, v + LEFT * 0.36, color=C_YELLOW, stroke_width=5)
        w = MathTex("w", color=C_YELLOW).scale(0.8).next_to(e, UP, buff=0.12)
        self.play(Create(e), FadeIn(w), run_time=0.8)
        self.play(nv[0].animate.set_stroke(C_BLUE, 4), nv[1].animate.set_color(C_BLUE), run_time=0.5)
        self.wait_key("代价加上")
        f = MathTex(r"dp[\text{mask}][v]", r"\leftarrow", r"dp[\text{mask}][u]", "+", "w").scale(0.9)
        f.move_to([0, 2.7, 0])
        f[4].set_color(C_YELLOW)
        self.play(Write(f), run_time=1.2)
        self.wait_key("这就是最短路")
        dj = VGroup(T("固定 mask：", 26), T("多源最短路（迪杰斯特拉）", 26, C_GREEN)).arrange(RIGHT, buff=0.2)
        dj.move_to([0, 1.6, 0])
        self.play(FadeIn(dj, shift=UP * 0.2), run_time=0.7)
        self.wait_key("起点距离")
        src = T("起点距离 = 当前 dp 值", 22, C_GREY).move_to([0, -2.1, 0])
        self.play(FadeIn(src), run_time=0.5)
        self.hold()
        self.play(FadeOut(VGroup(tree, nu, nv, e, w, f, dj, src)), run_time=0.6)

    # ---------------------------------------------------------------- 在样例上跑
    def show_row(self, row, col=C_YELLOW, only=None):
        bs = {i: badge(i, row[i], col) for i in POS if only is None or i in only}
        return bs

    def swap_badges(self, new, rt=0.7):
        anims = []
        for i, b in new.items():
            if i in self.bad:
                anims.append(Transform(self.bad[i], b))
            else:
                self.bad[i] = b
                anims.append(FadeIn(b, scale=1.3))
        self.play(*anims, run_time=rt)

    def tint(self, i, col):
        """只改标签描边和数字的颜色；整体 set_color 会把不透明底也染了、盖住数字。"""
        return [self.bad[i][0].animate.set_stroke(col), self.bad[i][1].animate.set_color(col)]

    def run_beat(self):
        self.beat("run")
        g = VGroup(*self.edges.values(), *self.wlab.values(), *self.nodes.values())
        self.add(g)
        self.play(g.animate.set_opacity(1), run_time=0.6)
        self.bad = {}
        cells = mask_cells(D.M2).move_to([PX, 2.5, 0])
        stage = T("Dijkstra 后", 22, C_GREY).next_to(cells, DOWN, buff=0.25)
        self.play(FadeIn(cells), FadeIn(stage), run_time=0.5)
        self.swap_badges(self.show_row(D.TR["after"][D.M2]))
        self.wait_key("到六是二")
        self.play(Indicate(self.bad[6], color=C_GREEN, scale_factor=1.4), *self.color_edges([(2, 6)], C_GREEN), run_time=0.7)
        self.wait_key("到五是四")
        self.play(Indicate(self.bad[5], color=C_GREEN, scale_factor=1.4), *self.color_edges([(5, 6)], C_GREEN), run_time=0.7)
        # 二和五：合并后
        self.wait_key("关键点二和五")
        m = D.M25
        self.play(Transform(cells, mask_cells(m).move_to(cells)),
                  Transform(stage, T("合并后", 22, C_GREY).move_to(stage)), run_time=0.6)
        row = D.TR["merged"][m]
        best = min(row[1:])
        path = [i for i in POS if row[i] == best]
        self.swap_badges(self.show_row(row))
        self.wait_key("这条路上合并")
        self.play(*[a for i in path for a in self.tint(i, C_GREEN)],
                  *[self.nodes[i][0].animate.set_fill(C_GREEN, 0.25) for i in path], run_time=0.8)
        # 加上七：在 6 合并两次
        self.wait_key("再加上七")
        m75, m257 = D.mask_of([7, 5]), D.M257
        self.play(*self.color_edges([(2, 6), (5, 6)], C_GREY, 3),
                  *[self.nodes[i][0].animate.set_fill(BG, 1) for i in path],
                  *[FadeOut(b) for b in self.bad.values()],
                  Transform(cells, mask_cells(m257).move_to(cells)), FadeOut(stage), run_time=0.6)
        self.bad = {}
        a7, a5, a2 = D.TR["after"][D.mask_of([7])][6], D.TR["after"][D.mask_of([5])][6], D.TR["after"][D.M2][6]
        v75, v257 = D.TR["merged"][m75][6], D.TR["merged"][m257][6]
        assert D.TR["src"][m75][6] == ("merge", D.mask_of([7])) or D.TR["src"][m75][6][0] == "merge"
        assert v75 == a7 + a5 and v257 == v75 + a2
        self.wait_key("先把七和五")
        self.play(*self.color_edges([(6, 7), (5, 6)], C_PURPLE), self.nodes[6][0].animate.set_stroke(C_TEAL, 5),
                  run_time=0.6)
        l1 = MathTex(rf"{int(a7)} + {int(a5)} = {int(v75)}", color=C_PURPLE).scale(0.8).move_to([PX, 1.2, 0])
        n1 = T("七、五在 6 汇合", 20, C_PURPLE).next_to(l1, DOWN, buff=0.12)
        self.play(FadeIn(l1), FadeIn(n1), run_time=0.6)
        self.wait_key("再拼上二")
        self.play(*self.color_edges([(2, 6)], C_BLUE), run_time=0.5)
        l2 = MathTex(rf"{int(v75)} + {int(a2)} = {int(v257)}", color=C_BLUE).scale(0.8).next_to(n1, DOWN, buff=0.3)
        n2 = T("再拼上 2", 20, C_BLUE).next_to(l2, DOWN, buff=0.12)
        self.play(FadeIn(l2), FadeIn(n2), run_time=0.6)
        b6 = badge(6, v257, C_TEAL)
        self.bad[6] = b6
        self.play(FadeIn(b6, scale=1.4), run_time=0.5)
        # 全集
        self.wait_key("四个关键点全连上")
        full = D.FULL
        self.play(FadeOut(VGroup(l1, n1, l2, n2)), *self.color_edges([(6, 7), (5, 6), (2, 6)], C_GREY, 3),
                  self.nodes[6][0].animate.set_stroke(WHITE, 2.5), Transform(cells, mask_cells(full).move_to(cells)),
                  run_time=0.6)
        row = D.TR["after"][full]
        self.swap_badges(self.show_row(row))
        mins = [i for i in POS if row[i] == D.ANS]
        self.play(*[a for i in mins for a in self.tint(i, C_GREEN)], run_time=0.5)
        ans = VGroup(T("最小值", 24, C_GREEN), MathTex(str(D.ANS), color=C_GREEN).scale(1.1)).arrange(RIGHT, buff=0.25)
        ans.move_to([PX, 1.0, 0])
        self.play(FadeIn(ans), run_time=0.5)
        self.wait_key("往回找")
        order = [(2, 6), (5, 6), (6, 7), (4, 5)]
        assert sorted(order) == sorted(key(u, v) for u, v, _ in D.TREE)
        wts = {key(u, v): w for u, v, w in D.EDGES}
        for e in order:
            self.play(*self.color_edges([e], C_YELLOW, 6), run_time=0.45)
        self.wait_key("二加二")
        s = MathTex("+".join(str(wts[e]) for e in order) + f"= {D.ANS}", color=C_YELLOW).scale(0.9)
        s.next_to(ans, DOWN, buff=0.45)
        self.play(Write(s), self.nodes[1].animate.set_opacity(0.35), self.nodes[3].animate.set_opacity(0.35),
                  run_time=0.9)
        self.hold()
        self.play(FadeOut(VGroup(*self.bad.values(), cells, ans, s, *self.edges.values(), *self.wlab.values(),
                                 *self.nodes.values())), run_time=0.6)

    # ---------------------------------------------------------------- 代码
    def code_beat(self):
        self.beat("code")
        code = Code(code_string=D.CODE_SHOWN, language="python", formatter_style="monokai", background="window",
                    add_line_numbers=False, paragraph_config={"font": MONO, "font_size": 18})
        code.scale_to_fit_width(12.6)
        if code.height > 6.3:
            code.scale_to_fit_height(6.3)
        code.move_to([0, 0.25, 0])
        self.play(FadeIn(code, shift=UP * 0.2), run_time=0.8)
        ln = code.code_lines
        hls = VGroup()

        def mark(lines, k, col):
            self.wait_key(k)
            hl = SurroundingRectangle(VGroup(*[ln[x] for x in lines]), color=col, buff=0.04, stroke_width=2)
            self.play(Create(hl), run_time=0.5)
            hls.add(hl)
        mark([0], "从小到大", C_GREY)
        mark([1, 2, 3, 4], "枚举子集合并", C_BLUE)
        mark([5], "跳到下一个子集", C_PURPLE)
        mark([6, 7, 8, 9], "放进堆里", C_GREEN)
        mark(list(range(10, 18)), "跑迪杰斯特拉", C_YELLOW)
        mark([18], "答案是", C_RED)
        self.hold()
        self.play(FadeOut(VGroup(code, hls)), run_time=0.6)

    # ---------------------------------------------------------------- 代价：三选一
    def cost_beat(self):
        self.beat("cost")
        cols = VGroup()
        opts = [("sub", C_BLUE), ("补集", C_PURPLE), ("不在 mask", C_GREY)]
        for t in D.TERMINALS:
            head = VGroup(Circle(0.3, stroke_color=C_TERM, stroke_width=3).set_fill(BG, 1),
                          MathTex(str(t), color=C_TERM).scale(0.7))
            tags = VGroup(*[VGroup(RoundedRectangle(corner_radius=0.08, width=1.7, height=0.42, stroke_color=c,
                                                    stroke_width=2).set_fill(BG, 1), T(s, 18, c))
                            for s, c in opts])
            for tg in tags:
                tg[1].move_to(tg[0])
            tags.arrange(DOWN, buff=0.12)
            cols.add(VGroup(head, tags).arrange(DOWN, buff=0.25))
        cols.arrange(RIGHT, buff=0.45).move_to([-2.2, 0.6, 0])
        self.play(LaggedStart(*[FadeIn(c, shift=UP * 0.2) for c in cols], lag_ratio=0.15), run_time=1.2)
        self.wait_key("三选一")
        picks = [[0, 1, 2, 0], [1, 1, 0, 2], [2, 0, 1, 1]]
        hl = VGroup()
        for pk in picks:
            new = VGroup(*[SurroundingRectangle(cols[x][1][pk[x]], color=C_YELLOW, buff=0.05, stroke_width=3)
                           for x in range(4)])
            if len(hl):
                self.play(Transform(hl, new), run_time=0.45)
            else:
                hl = new
                self.play(Create(hl), run_time=0.45)
        three = MathTex(r"3\times3\times3\times3 = 3^4", color=C_YELLOW).scale(0.8).next_to(cols, DOWN, buff=0.4)
        self.play(FadeIn(three), run_time=0.5)
        self.wait_key("设有")
        f1 = MathTex(r"n\cdot 3^k", color=C_BLUE).scale(1.1)
        l1 = T("子集合并", 22, C_BLUE)
        f2 = MathTex(r"2^k\cdot m\log n", color=C_GREEN).scale(1.1)
        l2 = T("每个 mask 一次迪杰斯特拉", 22, C_GREEN)
        box = VGroup(VGroup(f1, l1).arrange(DOWN, buff=0.15), MathTex("+").scale(1.1),
                     VGroup(f2, l2).arrange(DOWN, buff=0.15)).arrange(DOWN, buff=0.3).move_to([4.6, 0.6, 0])
        self.play(FadeIn(box[0]), run_time=0.6)
        self.wait_key("另外还有")
        self.play(FadeIn(box[1]), FadeIn(box[2]), run_time=0.6)
        self.hold()
        self.play(FadeOut(VGroup(cols, hl, three, box)), run_time=0.6)

    # ---------------------------------------------------------------- 与旅行商对比
    def tsp_beat(self):
        self.beat("tsp")
        lt = T("旅行商：一条线", 28, C_BLUE).move_to([-3.4, 2.4, 0])
        rt = T("斯坦纳树：一棵树", 28, C_YELLOW).move_to([3.4, 2.4, 0])
        both = VGroup(T("都用二进制数", 22, C_GREY), T("记下搞定了哪些点", 22, C_GREY)).arrange(DOWN, buff=0.1)
        both.move_to([0, 3.3, 0]).shift(DOWN * 0.0)
        self.play(FadeIn(both), run_time=0.6)
        self.wait_key("旅行商走")
        pts = [np.array([-5.8 + 1.2 * k, -0.4 + (0.7 if k % 2 else -0.4), 0]) for k in range(5)]
        dots = VGroup(*[Dot(q, radius=0.13, color=C_TERM) for q in pts])
        self.play(FadeIn(lt), FadeIn(dots), run_time=0.6)
        path = VGroup(*[Arrow(pts[k], pts[k + 1], buff=0.16, color=C_BLUE, stroke_width=4, tip_length=0.18)
                        for k in range(4)])
        self.play(LaggedStart(*[GrowArrow(a) for a in path], lag_ratio=0.5), run_time=1.4)
        self.wait_key("斯坦纳树修")
        c = np.array([3.4, -0.6, 0])
        hubs = [c + np.array([-1.3, 0.9, 0]), c + np.array([1.3, 0.9, 0])]
        leaves = [hubs[0] + np.array([-0.8, 0.9, 0]), hubs[0] + np.array([0.4, 1.0, 0]),
                  hubs[1] + np.array([-0.4, 1.0, 0]), hubs[1] + np.array([0.8, 0.9, 0])]
        lb = VGroup(Line(c, hubs[0], color=C_BLUE, stroke_width=4), Line(hubs[0], leaves[0], color=C_BLUE, stroke_width=4),
                    Line(hubs[0], leaves[1], color=C_BLUE, stroke_width=4))
        rb = VGroup(Line(c, hubs[1], color=C_PURPLE, stroke_width=4),
                    Line(hubs[1], leaves[2], color=C_PURPLE, stroke_width=4),
                    Line(hubs[1], leaves[3], color=C_PURPLE, stroke_width=4))
        ld = VGroup(*[Dot(q, radius=0.13, color=C_TERM) for q in leaves])
        root = Dot(c, radius=0.16, color=C_TEAL)
        self.play(FadeIn(rt), FadeIn(ld), FadeIn(root), run_time=0.6)
        self.play(Create(lb), Create(rb), run_time=1.0)
        self.wait_key("在同一个点")
        mg = T("同一点合并", 22, C_TEAL).next_to(root, DOWN, buff=0.25)
        self.play(Flash(root, color=C_TEAL, flash_radius=0.5), FadeIn(mg), run_time=0.8)
        step = T("每步多一个城市", 22, C_BLUE).move_to([-3.4, -1.7, 0])
        self.play(FadeIn(step), run_time=0.5)
        self.hold()
        self.play(FadeOut(VGroup(lt, rt, both, dots, path, lb, rb, ld, root, mg, step)), run_time=0.6)

    # ---------------------------------------------------------------- 回顾
    def recap_beat(self):
        self.beat("recap")
        cards = VGroup()
        for head, lines, col in (("状态", ["dp[mask][i]", "连上哪些关键点、根在哪"], C_YELLOW),
                                 ("转移", ["同一点合并子集", "沿边最短路换根"], C_GREEN)):
            box = RoundedRectangle(corner_radius=0.2, width=5.2, height=2.3, stroke_color=col, stroke_width=3)
            box.set_fill(col, 0.06)
            body = VGroup(T(head, 30, col),
                          *[(Text(s, font=MONO, font_size=24) if s.startswith("dp") else T(s, 24)) for s in lines])
            body.arrange(DOWN, buff=0.22).move_to(box)
            cards.add(VGroup(box, body))
        cards.arrange(RIGHT, buff=0.6).move_to([0, 1.5, 0])
        self.play(FadeIn(cards[0], shift=UP * 0.2), run_time=0.7)
        self.wait_key("同点合并")
        self.play(FadeIn(cards[1], shift=UP * 0.2), run_time=0.7)
        self.wait_key("平面上")
        A, B, C = np.array([-2.9, -2.4, 0]), np.array([-1.1, -2.4, 0]), np.array([-2.0, -0.84, 0])
        O = (A + B + C) / 3
        tri = VGroup(*[Dot(x, radius=0.09, color=C_TERM) for x in (A, B, C)],
                     *[Line(O, x, color=C_TEAL, stroke_width=3) for x in (A, B, C)])
        ratio = MathTex(r"\frac{\text{SMT}}{\text{MST}} \ge \frac{\sqrt3}{2}\approx 0.866", color=C_TEAL).scale(0.8)
        ratio.move_to([1.6, -1.45, 0])
        pct = T("最多短约 13%", 22, C_TEAL).next_to(ratio, DOWN, buff=0.2)
        self.play(FadeIn(tri), Write(ratio), run_time=1.0)
        self.play(FadeIn(pct), run_time=0.5)
        self.hold(0.2)
        src = T("数据结构与算法（B）2026spring · 图讲义 5.3 节 最小斯坦纳树 · 洛谷 P6192", 20, C_GREY)
        src.to_edge(DOWN, buff=0.2)
        self.clear_subs()
        self.play(FadeIn(src), run_time=0.6)
        self.wait(1.5)
