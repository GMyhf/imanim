"""有向图判环：卡恩与三色标记（3B1B 风格）。

由 cs201/cinematic/make.py 驱动，时间轴约定见 cs101/cinematic/cine.py。Kahn 的入度、出队次序、剩下的点，
三色 DFS 的进入 / 看边 / 染黑事件都来自 dcycledata（讲义 has_cycle_topo_sort、has_cycle_directed 原样插桩；
test_dcycle.py 对撞讲义输出、sy382 样例与题解、传递闭包暴力法与随机图）。
"""
from __future__ import annotations

import sys
from pathlib import Path

from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dcycledata as D  # noqa: E402
from cine import *  # noqa: E402,F403

R = 0.36
C_GRAYST, C_BLACKST = "#6B7180", "#252932"     # 灰：访问中；黑：已结束（同 topo 片）
C_FALL = C_GREEN


def square(cx, cy, s=2.3):
    """sy382 两个样例的排法：0 左上、3 右上、2 右下、1 左下（样例 1 的环正好绕方框一圈）。"""
    h = s / 2
    return {0: (cx - h, cy + h), 3: (cx + h, cy + h), 2: (cx + h, cy - h), 1: (cx - h, cy - h)}


def make_node(i, xy, col=WHITE):
    c = Circle(R, stroke_color=col, stroke_width=3).set_fill(BG, 1)
    return VGroup(c, MathTex(str(i), color=col).scale(0.8)).move_to([*xy, 0])


def link(a, b, color=C_GREY, angle=0.0, width=3):
    pa, pb = a.get_center(), b.get_center()
    d = (pb - pa) / np.linalg.norm(pb - pa)
    if abs(angle) < 1e-6:
        return Arrow(pa + d * R, pb - d * R, buff=0.02, stroke_width=width, color=color, tip_length=0.2,
                     max_tip_length_to_length_ratio=0.3, max_stroke_width_to_length_ratio=12)
    rot = lambda v, t: np.array([np.cos(t) * v[0] - np.sin(t) * v[1], np.sin(t) * v[0] + np.cos(t) * v[1], 0])  # noqa: E731
    # 同 scc 片：往返一对弧各自向行进方向右侧鼓出，分开画
    return CurvedArrow(pa + R * rot(d, -0.45), pb + R * rot(-d, 0.45), angle=angle, stroke_width=width,
                       color=color, tip_length=0.2)


def flash(node, col):
    """强调结点用 Flash：Indicate 会把实心填充一起染色，盖住编号。"""
    return Flash(node, color=col, flash_radius=0.55, line_length=0.15)


class GraphView:
    def __init__(self, pos, edges, curved=()):
        self.nodes = {i: make_node(i, xy) for i, xy in pos.items()}
        self.arr = {}
        for u, v in edges:
            ang = 0.55 if (u, v) in curved else 0.0
            self.arr[(u, v)] = link(self.nodes[u], self.nodes[v], angle=ang)

    def group(self):
        return VGroup(*self.arr.values(), *self.nodes.values())


def badge(node, n, col=WHITE):
    c = Circle(0.19, stroke_color=col, stroke_width=2).set_fill(BG, 1)
    return VGroup(c, MathTex(str(n), color=col).scale(0.45)).move_to(node.get_center() + np.array([0.36, 0.36, 0]))


def paint(node, state):
    """三色：0 白、1 灰、2 黑。"""
    fill, op, stroke = {0: (BG, 1, WHITE), 1: (C_GRAYST, 1, C_YELLOW), 2: (C_BLACKST, 1, C_GREY)}[state]
    return node[0].animate.set_fill(fill, op).set_stroke(stroke, 3)


class DCycleLesson(Lesson):
    def construct(self):
        for b in ("title", "why", "kahn", "tail", "kcode", "color", "crun", "dcode", "compare", "recap"):
            getattr(self, f"{b}_beat")()
        self.finish()

    def at(self, key, after=None):
        """旁白里 key 这几个字大约在什么时刻念到；after 给定时取其后第一次出现。"""
        lo = self.t0 if after is None else after
        for c in self.cue_times():
            k = c["text"].find(key)
            while k >= 0:
                t = c["start"] + (c["end"] - c["start"]) * k / max(1, len(c["text"]))
                if t >= lo - 1e-6:
                    return t
                k = c["text"].find(key, k + 1)
        return self.now

    def wait_key(self, key, extra=0.0, after=None):
        t = self.at(key, after)
        self.wait_until(t + extra)
        return t

    def hold(self, keep=0.6):
        self.wait(max(0.1, self.left() - keep))

    # ---------------------------------------------------------------- 片头：绕一圈回到起点
    def title_beat(self):
        self.beat("title")
        pts = [np.array([2.6 * np.cos(a), 2.6 * np.sin(a) * 0.55 - 0.9, 0]) for a in np.linspace(PI / 2, PI / 2 - TAU, 6)[:-1]]
        dots = VGroup(*[Dot(p, radius=0.12, color=C_BLUE) for p in pts])
        arcs = VGroup(*[Arrow(pts[k], pts[(k + 1) % 5], buff=0.18, stroke_width=3, color=C_GREY, tip_length=0.16)
                        for k in range(5)])
        self.play(FadeIn(dots, scale=0.5), run_time=0.6)
        walker = Dot(pts[0], radius=0.16, color=C_YELLOW)
        self.play(LaggedStart(*[GrowArrow(a) for a in arcs], lag_ratio=0.3), FadeIn(walker), run_time=1.6)
        path = VMobject().set_points_as_corners([*pts, pts[0]])
        self.play(MoveAlongPath(walker, path), *[a.animate.set_color(C_RED) for a in arcs], run_time=2.2)
        title = T("有向图判环", 70).move_to([0, 2.4, 0])
        sub = T("卡恩算法 · 三色标记", 32, C_YELLOW).next_to(title, DOWN, buff=0.28)
        self.wait_key("这一集")
        self.play(Write(title), FadeIn(sub, shift=UP * 0.2), run_time=1.2)
        self.hold()
        self.play(FadeOut(VGroup(dots, arcs, walker, title, sub)), run_time=0.6)

    # ---------------------------------------------------------------- 为什么有向图要另讲
    def why_beat(self):
        self.beat("why")
        A = GraphView({0: (-5.2, -0.9), 1: (-3.7, 1.3), 2: (-2.2, -0.9)}, [(0, 1), (1, 2), (0, 2)])
        B = GraphView({0: (2.2, 0.2), 1: (4.6, 0.2)}, [(0, 1), (1, 0)], curved={(0, 1), (1, 0)})
        ha = T("见过 ≠ 成环", 30, C_YELLOW).move_to([-3.7, 2.7, 0])
        hb = T("两个点也能成环", 30, C_YELLOW).move_to([3.4, 2.7, 0])
        self.wait_key("零到一")
        self.play(FadeIn(VGroup(*A.nodes.values()), scale=0.7), run_time=0.5)
        self.play(GrowArrow(A.arr[(0, 1)]), run_time=0.4)
        self.play(GrowArrow(A.arr[(1, 2)]), run_time=0.4)
        self.wait_key("再加一条")
        self.play(GrowArrow(A.arr[(0, 2)]), FadeIn(ha), run_time=0.6)
        # 讲义三色走法：0 灰 → 1 灰 → 2 灰黑 → 1 黑，回到 0 再看 2
        self.wait_key("回到零")
        self.play(paint(A.nodes[0], 1), A.arr[(0, 1)].animate.set_color(C_YELLOW), run_time=0.3)
        self.play(paint(A.nodes[1], 1), A.arr[(1, 2)].animate.set_color(C_YELLOW), run_time=0.3)
        self.play(paint(A.nodes[2], 1), run_time=0.3)
        self.play(paint(A.nodes[2], 2), paint(A.nodes[1], 2), run_time=0.4)
        self.play(A.arr[(0, 2)].animate.set_color(C_BLUE).set_stroke(width=5), flash(A.nodes[2], C_BLUE),
                  run_time=0.6)
        seen = VGroup(T("2 已访问", 22, C_BLUE), T("但没有环", 22, C_GREEN)).arrange(DOWN, buff=0.12)
        seen.move_to([-3.7, -2.3, 0])
        self.wait_key("没有环")
        self.play(FadeIn(seen, shift=UP * 0.2), run_time=0.5)
        self.wait_key("反过来")
        self.play(FadeIn(VGroup(*B.nodes.values()), scale=0.7), Create(B.arr[(0, 1)]), Create(B.arr[(1, 0)]),
                  FadeIn(hb), run_time=0.9)
        self.play(*[a.animate.set_color(C_RED) for a in B.arr.values()], run_time=0.4)
        self.wait_key("照搬")
        rule = VGroup(T("无向图规则", 22, C_GREY), MathTex(r"v = \mathrm{parent}", color=C_GREY).scale(0.7),
                      T("就放过", 22, C_GREY)).arrange(RIGHT, buff=0.2).move_to([3.4, -1.45, 0])
        self.play(FadeIn(rule), run_time=0.5)
        self.wait_key("被放过")
        self.play(flash(B.nodes[0], C_GREY), B.arr[(1, 0)].animate.set_opacity(0.25), run_time=0.7)
        miss = T("这个环就漏掉了", 24, C_RED).move_to([3.4, -2.3, 0])
        self.wait_key("漏掉了")
        self.play(FadeIn(miss, shift=UP * 0.2), run_time=0.5)
        self.hold()
        self.play(FadeOut(VGroup(A.group(), B.group(), ha, hb, seen, rule, miss)), run_time=0.6)

    # ---------------------------------------------------------------- Kahn：推多米诺
    def dominoes(self):
        ds = VGroup(*[Rectangle(width=0.22, height=0.9, stroke_color=C_TEAL, stroke_width=2).set_fill(C_TEAL, 0.35)
                      for _ in range(7)]).arrange(RIGHT, buff=0.38).move_to([0, 2.7, 0])
        return ds

    def kahn_run(self, gv, graph, keys, order_row=None):
        """按 has_cycle_topo_trace 事件：出队 = 倒下（变绿），入度减一更新角标。keys：每次出队对齐的旁白关键字。"""
        _, _, ev, _ = D.has_cycle_topo_trace(graph)
        pops = [e for e in ev if e[0] == "pop"]
        k = -1
        for e in ev[1:]:
            if e[0] == "pop":
                k += 1
                if keys[k]:
                    self.wait_key(keys[k])
                u = e[1]
                anims = [gv.nodes[u][0].animate.set_fill(C_FALL, 0.45).set_stroke(C_FALL, 3),
                         *[gv.arr[(u, v)].animate.set_opacity(0.18) for v in graph[u]]]
                if order_row is not None:
                    anims.append(FadeIn(order_row[k], shift=DOWN * 0.15))
                self.play(*anims, run_time=0.5)
            elif e[0] == "dec":
                _, u, v, new = e
                col = C_GREEN if new == 0 else WHITE
                self.play(Transform(self.badges[v], badge(gv.nodes[v], new, col)), run_time=0.3)
        return pops

    def kahn_beat(self):
        self.beat("kahn")
        ds = self.dominoes()
        self.play(FadeIn(ds, shift=UP * 0.2), run_time=0.5)
        self.wait_key("最先倒下")
        self.play(LaggedStart(*[Rotate(d, -PI / 3, about_point=d.get_corner(DR)) for d in ds], lag_ratio=0.35),
                  run_time=1.8)
        self.wait_key("样例一", -0.3)
        self.play(FadeOut(ds), run_time=0.4)
        g1 = GraphView(square(-3.4, -0.3), D.SAMPLE1[1])
        g2 = GraphView(square(3.4, -0.3), D.SAMPLE2[1])
        l1 = T("样例 1", 26, C_GREY).move_to([-3.4, 2.4, 0])
        l2 = T("样例 2", 26, C_GREY).move_to([3.4, 2.4, 0])
        self.badges = {}
        deg1 = D.has_cycle_topo_trace(D.G1)[2][0][1]
        b1 = VGroup(*[badge(g1.nodes[i], deg1[i]) for i in range(4)])
        self.play(FadeIn(g1.group()), FadeIn(l1), run_time=0.8)
        self.wait_key("入度都是一")
        self.play(LaggedStart(*[FadeIn(b, scale=1.5) for b in b1], lag_ratio=0.15), run_time=0.9)
        self.wait_key("推不动")
        stuck = VGroup(T("没有入度 0 的点", 22, C_RED), T("有环", 28, C_RED)).arrange(DOWN, buff=0.12)
        stuck.move_to([-3.4, -2.45, 0])
        self.play(*[g1.nodes[i][0].animate.set_stroke(C_RED, 3.5) for i in range(4)], FadeIn(stuck), run_time=0.8)
        self.wait_key("反过来")
        self.play(FadeIn(g2.group()), FadeIn(l2), run_time=0.8)
        self.play(Indicate(g2.arr[(2, 3)], color=C_YELLOW, scale_factor=1.1), run_time=0.6)
        deg2 = D.has_cycle_topo_trace(D.G2)[2][0][1]
        for i in range(4):
            self.badges[i] = badge(g2.nodes[i], deg2[i], C_GREEN if deg2[i] == 0 else WHITE)
        self.wait_key("二的入度变成零")
        self.play(LaggedStart(*[FadeIn(self.badges[i], scale=1.5) for i in range(4)], lag_ratio=0.12), run_time=0.8)
        pops = [e[1] for e in D.has_cycle_topo_trace(D.G2)[2] if e[0] == "pop"]
        row = VGroup(*[MathTex(str(v), color=C_FALL).scale(0.8) for v in pops]).arrange(RIGHT, buff=0.4)
        row.move_to([3.85, -2.45, 0])
        lab = T("倒下：", 22, C_GREY).next_to(row, LEFT, buff=0.25)
        self.play(FadeIn(lab), run_time=0.3)
        self.kahn_run(g2, D.G2, ["二倒下", "一跟着倒", "接着是零", "最后是三"], row)
        self.wait_key("四块全倒")
        ok = T("全倒 → 无环", 24, C_GREEN).move_to([3.4, 2.4, 0])
        self.play(ReplacementTransform(l2, ok), run_time=0.6)
        self.hold()
        self.play(FadeOut(VGroup(g1.group(), g2.group(), b1, *self.badges.values(), l1, ok, stuck, row, lab)),
                  run_time=0.6)

    # ---------------------------------------------------------------- 剩下的点 ≠ 全在环上
    def tail_beat(self):
        self.beat("tail")
        pos = {0: (-5.6, -0.2), 1: (-3.7, -0.2), 2: (-1.7, -0.2), 3: (0.2, 1.4), 4: (0.2, -1.8), 5: (2.4, -1.8)}
        gv = GraphView(pos, D.TAIL_EDGES)
        self.wait_key("零到一")
        self.play(FadeIn(VGroup(*gv.nodes.values()), scale=0.7), run_time=0.6)
        self.play(LaggedStart(*[GrowArrow(gv.arr[e]) for e in D.TAIL_EDGES], lag_ratio=0.25), run_time=1.6)
        deg = D.has_cycle_topo_trace(D.TAIL)[2][0][1]
        self.badges = {i: badge(gv.nodes[i], deg[i], C_GREEN if deg[i] == 0 else WHITE) for i in pos}
        self.play(LaggedStart(*[FadeIn(b, scale=1.5) for b in self.badges.values()], lag_ratio=0.1), run_time=0.8)
        self.kahn_run(gv, D.TAIL, ["零和一倒下", None])
        self.wait_key("就停住了")
        self.play(Indicate(self.badges[2][1], color=C_RED, scale_factor=1.5), run_time=0.7)
        left = D.kahn_left(D.TAIL)
        cyc = D.on_cycle(D.TAIL)
        self.wait_key("剩下四个点")
        cnt = T(f"剩下 {len(left)} 个点", 26, C_YELLOW).move_to([5.0, 2.5, 0])
        self.play(FadeIn(cnt), *[flash(gv.nodes[i], C_YELLOW) for i in left], run_time=0.8)
        self.wait_key("在环上")
        ring = [e for e in D.TAIL_EDGES if e[0] in cyc and e[1] in cyc]
        on = T("环上：2 3 4", 24, C_RED).move_to([5.0, 1.5, 0])
        self.play(*[gv.arr[e].animate.set_color(C_RED).set_stroke(width=5) for e in ring],
                  *[gv.nodes[i][0].animate.set_stroke(C_RED, 3.5) for i in cyc], FadeIn(on), run_time=0.8)
        down = [v for v in left if v not in cyc]
        self.wait_key("五不在")
        dn = VGroup(T("下游：5", 24, C_PURPLE), T("在等环上的 4", 20, C_PURPLE)).arrange(DOWN, buff=0.12)
        dn.move_to([5.0, 0.3, 0])
        self.play(*[gv.nodes[i][0].animate.set_stroke(C_PURPLE, 3.5) for i in down],
                  gv.arr[(4, 5)].animate.set_color(C_PURPLE).set_stroke(width=5), FadeIn(dn), run_time=0.8)
        self.wait_key("要么在环上")
        concl = VGroup(T("剩下的点", 24), T("= 环上 + 环的下游", 24, C_YELLOW)).arrange(DOWN, buff=0.12)
        concl.move_to([5.0, -1.2, 0])
        self.play(FadeIn(concl, shift=UP * 0.2), run_time=0.7)
        self.hold()
        self.play(FadeOut(VGroup(gv.group(), *self.badges.values(), cnt, on, dn, concl)), run_time=0.6)

    # ---------------------------------------------------------------- 计数版代码
    def show_code(self, src, pos, font=18, maxw=12.5):
        code = Code(code_string=src.rstrip("\n"), language="python", formatter_style="monokai",
                    background="window", add_line_numbers=False, paragraph_config={"font": MONO, "font_size": font})
        if code.width > maxw:
            code.scale_to_fit_width(maxw)
        if code.height > 6.0:
            code.scale_to_fit_height(6.0)
        return code.move_to(pos)

    def mark_lines(self, code, plan):
        ln = code.code_lines
        hls = VGroup()
        for lines, key, col in plan:
            self.wait_key(key)
            hl = SurroundingRectangle(VGroup(*[ln[i] for i in lines]), color=col, buff=0.04, stroke_width=2)
            self.play(Create(hl), run_time=0.5)
            hls.add(hl)
        return hls

    def kcode_beat(self):
        self.beat("kcode")
        code = self.show_code(D.KAHN_CODE, [0, 0.35, 0])
        self.play(FadeIn(code, shift=UP * 0.2), run_time=0.8)
        hls = self.mark_lines(code, [([1, 2, 3, 4], "先数入度", C_BLUE), ([5], "入度为零的入队", C_GREEN),
                                ([8, 9], "计数加一", C_YELLOW), ([10, 11, 12, 13], "减入度", C_RED),
                                ([14], "最后计数", C_PURPLE)])
        self.hold()
        self.play(FadeOut(VGroup(code, hls)), run_time=0.6)

    # ---------------------------------------------------------------- 三色规则
    def color_beat(self):
        self.beat("color")
        pos = {0: (-5.8, 1.3), 1: (-3.6, 1.3), 2: (-3.6, -1.0), 3: (-1.4, -1.0)}
        gv = GraphView(pos, [(0, 1), (1, 2), (2, 0), (2, 3)])
        rows = VGroup()
        for name, desc, rule, fill, stroke, col in (
                ("白", "还没访问", "→ 递归下去", BG, WHITE, WHITE),
                ("灰", "在递归栈上", "→ 有环", C_GRAYST, C_YELLOW, C_RED),
                ("黑", "后代全部查完", "→ 跳过", C_BLACKST, C_GREY, C_GREY)):
            sw = Circle(0.22, stroke_color=stroke, stroke_width=3).set_fill(fill, 1)
            r = VGroup(sw, T(name, 26), T(desc, 22, C_GREY), T(rule, 24, col)).arrange(RIGHT, buff=0.25)
            rows.add(r)
        rows.arrange(DOWN, buff=0.55, aligned_edge=LEFT).move_to([3.3, 0.15, 0])
        for r in rows:
            r[3].set_opacity(0)
        self.play(FadeIn(VGroup(*gv.nodes.values()), scale=0.7), *[GrowArrow(a) for a in gv.arr.values()],
                  run_time=0.9)
        self.wait_key("白色")
        self.play(FadeIn(VGroup(*[r[:3] for r in rows])), run_time=0.6)
        self.wait_key("灰色")
        self.play(paint(gv.nodes[0], 1), paint(gv.nodes[1], 1), paint(gv.nodes[2], 1),
                  gv.arr[(0, 1)].animate.set_color(C_YELLOW), gv.arr[(1, 2)].animate.set_color(C_YELLOW), run_time=0.8)
        stk = T("递归栈：0 1 2", 24, C_YELLOW).move_to([-4.7, 2.4, 0])
        self.play(FadeIn(stk), run_time=0.4)
        self.wait_key("黑色")
        self.play(paint(gv.nodes[3], 2), run_time=0.6)
        self.wait_key("终点是白")
        self.play(rows[0][3].animate.set_opacity(1), run_time=0.5)
        self.wait_key("终点是灰")
        self.play(rows[1][3].animate.set_opacity(1), gv.arr[(2, 0)].animate.set_color(C_RED).set_stroke(width=5),
                  flash(gv.nodes[0], C_RED), run_time=0.8)
        self.wait_key("接成了环")
        ring = T("回边：路径接成环", 24, C_RED).move_to([-4.7, -2.2, 0])
        self.play(FadeIn(ring, shift=UP * 0.2), run_time=0.5)
        self.wait_key("终点是黑")
        self.play(rows[2][3].animate.set_opacity(1), gv.arr[(2, 3)].animate.set_color(C_GREY).set_opacity(0.4),
                  run_time=0.6)
        self.hold()
        self.play(FadeOut(VGroup(gv.group(), rows, stk, ring)), run_time=0.6)

    # ---------------------------------------------------------------- 三色跑两个样例
    def color_run(self, gv, graph, keys, status):
        """keys：事件下标 → (旁白关键字, 偏移)；没给的事件紧接上一个。"""
        _, ev = D.has_cycle_directed_trace(graph)
        last = self.t0
        for k, e in enumerate(ev):
            if k in keys:
                key, extra = keys[k]
                last = self.wait_key(key, extra, after=last)
            if e[0] == "enter":
                self.play(paint(gv.nodes[e[1]], 1), run_time=0.35)
            elif e[0] == "finish":
                self.play(paint(gv.nodes[e[1]], 2), run_time=0.35)
            else:
                _, u, v, c = e
                a = gv.arr[(u, v)]
                if c == 0:
                    self.play(a.animate.set_color(C_YELLOW).set_stroke(width=4.5), run_time=0.3)
                elif c == 2:
                    self.play(a.animate.set_color(C_BLUE).set_stroke(width=4.5), flash(gv.nodes[v], C_BLUE),
                              Transform(status, T(f"{v} 是黑 → 跳过", 22, C_BLUE).move_to(status)), run_time=0.6)
                else:
                    self.play(a.animate.set_color(C_RED).set_stroke(width=5.5),
                              flash(gv.nodes[v], C_RED),
                              Transform(status, T(f"{v} 是灰 → 有环", 24, C_RED).move_to(status)), run_time=0.7)

    def crun_beat(self):
        self.beat("crun")
        g2 = GraphView(square(-3.4, -0.1), D.SAMPLE2[1])
        g1 = GraphView(square(3.4, -0.1), D.SAMPLE1[1])
        l2 = T("样例 2", 26, C_GREY).move_to([-3.4, 2.55, 0])
        l1 = T("样例 1", 26, C_GREY).move_to([3.4, 2.55, 0])
        s2 = T("状态", 22).set_opacity(0).move_to([-3.4, -2.45, 0])
        s1 = T("状态", 22).set_opacity(0).move_to([3.4, -2.45, 0])
        self.add(s2, s1)
        self.play(FadeIn(g2.group()), FadeIn(l2), run_time=0.7)
        # 事件：enter0 look0→3 enter3 finish3 finish0 enter1 look1→0 finish1 enter2 look2→3 look2→1 finish2
        self.color_run(g2, D.G2, {0: ("从零出发", 0.2), 1: ("走到三", 0), 3: ("变黑", 0), 4: ("零也变黑", 0.2),
                                  5: ("从一出发", 0), 6: ("看到零", 0), 7: ("跳过", 0.3), 8: ("从二出发", 0),
                                  9: ("三和一", 0), 11: ("跳过", 0.3)}, s2)
        self.wait_key("始终没撞上")
        self.play(Transform(s2, T("没撞上灰点 → 无环", 24, C_GREEN).move_to(s2)), run_time=0.6)
        self.wait_key("样例一", -0.2)
        self.play(FadeIn(g1.group()), FadeIn(l1), run_time=0.6)
        # 事件：enter0 look0→3 enter3 look3→2 enter2 look2→1 enter1 look1→0(灰)
        self.color_run(g1, D.G1, {0: ("从零走到三", 0), 7: ("零还是灰", 0)},
                       s1)
        self.hold()
        self.play(FadeOut(VGroup(g1.group(), g2.group(), l1, l2, s1, s2)), run_time=0.6)

    # ---------------------------------------------------------------- 三色代码
    def dcode_beat(self):
        self.beat("dcode")
        code = self.show_code(D.COLOR_CODE, [0, 0.35, 0])
        self.play(FadeIn(code, shift=UP * 0.2), run_time=0.7)
        hls = self.mark_lines(code, [([4], "进入时染灰", C_YELLOW), ([10], "离开时染黑", C_GREY),
                                ([6, 7], "撞上灰点", C_RED), ([12], "外层", C_GREEN)])
        self.hold()
        self.play(FadeOut(VGroup(code, hls)), run_time=0.6)

    # ---------------------------------------------------------------- 两种办法对比；无向图为何不用三色
    def card(self, head, lines, col, w=5.0, h=2.5):
        box = RoundedRectangle(corner_radius=0.2, width=w, height=h, stroke_color=col, stroke_width=3)
        box.set_fill(col, 0.06)
        body = VGroup(T(head, 30, col), *[T(s, 22) for s in lines]).arrange(DOWN, buff=0.2).move_to(box)
        return VGroup(box, body)

    def compare_beat(self):
        self.beat("compare")
        cplx = MathTex(r"O(V+E)", color=C_YELLOW).scale(1.1).move_to([0, 2.8, 0])
        self.play(Write(cplx), run_time=0.7)
        ka = self.card("卡恩算法", ["队列 + 入度表，不用递归", "顺便输出拓扑序"], C_GREEN).move_to([-3.2, 1.0, 0])
        dc = self.card("三色标记", ["递归栈 + 三种颜色", "顺着栈指出环在哪"], C_BLUE).move_to([3.2, 1.0, 0])
        self.wait_key("卡恩不用递归")
        self.play(FadeIn(ka, shift=UP * 0.2), run_time=0.7)
        self.wait_key("三色标记顺着")
        self.play(FadeIn(dc, shift=UP * 0.2), run_time=0.7)
        self.wait_key("无向图为什么")
        pos = {0: (-4.6, -1.0), 1: (-5.6, -2.5), 2: (-3.6, -2.5)}
        nodes = {i: make_node(i, xy) for i, xy in pos.items()}
        lines = VGroup(*[Line(nodes[a].get_center(), nodes[b].get_center(), buff=R, color=C_GREY, stroke_width=3)
                         for a, b in [(0, 1), (1, 2), (2, 0)]])
        self.play(FadeIn(VGroup(lines, *nodes.values())), run_time=0.6)
        self.wait_key("双向的")
        self.play(lines.animate.set_color(C_TEAL), run_time=0.5)
        self.wait_key("只要不是父结点")
        txt = VGroup(T("无向图：见过、又不是父结点 → 环", 24),
                     T("visited + parent 就够，不用三色", 24, C_TEAL)).arrange(DOWN, buff=0.18, aligned_edge=LEFT)
        txt.move_to([1.3, -1.75, 0])
        self.play(FadeIn(txt[0], shift=UP * 0.2), run_time=0.6)
        self.wait_key("就够了")
        self.play(FadeIn(txt[1], shift=UP * 0.2), run_time=0.6)
        self.hold()
        self.play(FadeOut(VGroup(cplx, ka, dc, lines, *nodes.values(), txt)), run_time=0.6)

    # ---------------------------------------------------------------- 回顾
    def recap_beat(self):
        self.beat("recap")
        head = T("有向图判环", 44).move_to([0, 2.5, 0])
        self.play(FadeIn(head), run_time=0.5)
        cards = VGroup(self.card("卡恩", ["推不倒的骨牌", "= 环 + 环的下游"], C_GREEN, 5.2, 2.4),
                       self.card("三色标记", ["撞上灰点才是环", "撞上黑点只是见过"], C_BLUE, 5.2, 2.4))
        cards.arrange(RIGHT, buff=0.7).move_to([0, 0.1, 0])
        self.wait_key("卡恩")
        self.play(FadeIn(cards[0], shift=UP * 0.2), run_time=0.7)
        self.wait_key("三色标记")
        self.play(FadeIn(cards[1], shift=UP * 0.2), run_time=0.7)
        self.wait(max(0.1, self.left() - 0.2))
        src = T("数据结构与算法（B）2026fall · 第 7 周 图 4.4 节 · 2026spring 图讲义 三、2.2 节 · sunnywhy 382", 20,
                C_GREY).to_edge(DOWN, buff=0.2)
        self.clear_subs()
        self.play(FadeIn(src), run_time=0.6)
        self.wait(1.5)
