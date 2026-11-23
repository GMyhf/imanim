"""Tarjan：一次深搜找出强连通分量（3B1B 风格）。

由 cs201/cinematic/make.py 驱动，时间轴约定见 cs101/cinematic/cine.py。例图与布局沿用 scc 片（同一张 8 点 12 边图、
同样的 POS / geom），进入 / 扫边 / low 更新 / 判根 / 弹栈事件都来自 tarjandata（讲义 tarjan 原样插桩；
test_tarjan.py 对撞讲义输出与逐步表、传递闭包暴力法、Kosaraju 与随机图）。
"""
from __future__ import annotations

import sys
from pathlib import Path

from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tarjandata as D  # noqa: E402
from cine import *  # noqa: E402,F403
from scc_scene import POS, R, LABEL_DIR, C_GRAYF, geom, edge, make_node, chip, p  # noqa: E402

STACK_X = 5.9
C_DFN, C_LOW = C_TEAL, C_YELLOW
ZH = "零一二三四五六七"


def comp_col(comp):
    if 0 in comp:
        return C_BLUE
    if 6 in comp:
        return C_YELLOW
    return C_PURPLE


def slot(k):
    return np.array([STACK_X, -2.4 + 0.42 * k, 0])


def set_tex(comp, col, scale=0.72):
    return MathTex(r"\{" + ",".join(map(str, comp)) + r"\}", color=col).scale(scale)


def hull_of(comp, col, pos=POS, pad=0.3):
    xs = [pos[v][0] for v in comp]
    ys = [pos[v][1] for v in comp]
    w, h = max(xs) - min(xs) + 2 * R + pad, max(ys) - min(ys) + 2 * R + pad
    r_ = RoundedRectangle(corner_radius=0.4, width=w, height=h, stroke_color=col, stroke_width=3)
    return r_.set_fill(col, 0.07).move_to([(max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, 0])


def dl_label(dfn, low, low_col=C_LOW):
    g = VGroup(Text(str(dfn), font=MONO, font_size=22, color=C_DFN),
               Text("/", font=MONO, font_size=22, color=C_GREY),
               Text(str(low), font=MONO, font_size=22, color=low_col)).arrange(RIGHT, buff=0.05)
    return g


class TarjanLesson(Lesson):
    def construct(self):
        for b in ("title", "graph", "idea", "rules", "run", "onstack", "order", "code", "compare", "recap"):
            getattr(self, f"{b}_beat")()
        self.finish()

    def at(self, key, default=None):
        for c in self.cue_times():
            if key in c["text"]:
                k = c["text"].index(key)
                return c["start"] + (c["end"] - c["start"]) * k / max(1, len(c["text"]))
        return self.now if default is None else default

    def wait_key(self, key, extra=0.0):
        self.wait_until(self.at(key) + extra)

    def hold(self, keep=0.6):
        self.wait(max(0.1, self.left() - keep))

    def build_graph(self):
        nodes = {i: make_node(i, p(i)) for i in range(D.N)}
        arr = {}
        es = set(D.EDGES)
        for u, v in D.EDGES:
            s, e, g = geom(u, v, pair=(v, u) in es)
            arr[(u, v)] = edge(s, e, g)
        return nodes, arr

    # ---------------------------------------------------------------- 片头
    def title_beat(self):
        self.beat("title")
        steps = VGroup()
        for s in ("第一遍深搜", "整张图反过来", "第二遍深搜"):
            t = T(s, 24, C_GREY)
            box = RoundedRectangle(corner_radius=0.12, width=t.width + 0.5, height=0.7, stroke_color=C_GREY,
                                   stroke_width=2.5).set_fill(BG, 0)
            steps.add(VGroup(box, t.move_to(box)))
        steps.arrange(RIGHT, buff=0.9).move_to([0, -0.6, 0])
        links = VGroup(*[Arrow(steps[k].get_right(), steps[k + 1].get_left(), buff=0.1, color=C_GREY, stroke_width=3,
                               tip_length=0.18) for k in range(2)])
        tag = T("上一集", 22, C_GREY).next_to(steps, UP, buff=0.35)
        self.play(FadeIn(tag), LaggedStart(*[FadeIn(s, shift=RIGHT * 0.2) for s in steps], lag_ratio=0.3),
                  run_time=1.6)
        self.play(*[GrowArrow(a) for a in links], run_time=0.6)
        self.wait_key("只走一遍")
        one_t = T("一遍深搜", 28, C_YELLOW)
        one_box = RoundedRectangle(corner_radius=0.14, width=one_t.width + 0.7, height=0.85, stroke_color=C_YELLOW,
                                   stroke_width=3).set_fill(BG, 0)
        one = VGroup(one_box, one_t.move_to(one_box)).move_to([0, -0.6, 0])
        self.play(FadeOut(VGroup(steps, links, tag)), run_time=0.5)
        self.play(FadeIn(one, scale=0.8), run_time=0.6)
        self.wait_key("就把每一块摘下来")
        blobs = VGroup(*[Circle(0.32, stroke_color=c, stroke_width=3).set_fill(c, 0.25)
                         for c in (C_PURPLE, C_YELLOW, C_BLUE)]).arrange(RIGHT, buff=0.5).move_to([0, -2.0, 0])
        self.play(LaggedStart(*[FadeIn(b, target_position=one.get_center(), scale=0.3) for b in blobs], lag_ratio=0.35),
                  run_time=1.3)
        title = Text("Tarjan", font=MONO, font_size=78, color=WHITE).move_to([0, 2.3, 0])
        sub = T("一次深搜找出强连通分量", 32, C_YELLOW).next_to(title, DOWN, buff=0.28)
        self.play(Write(title), FadeIn(sub, shift=UP * 0.2), run_time=1.0)
        self.hold()
        self.play(FadeOut(VGroup(one, blobs, title, sub)), run_time=0.6)

    # ---------------------------------------------------------------- 同一张图
    def graph_beat(self):
        self.beat("graph")
        self.nodes, self.arr = self.build_graph()
        self.play(LaggedStart(*[FadeIn(self.nodes[i], scale=0.6) for i in range(D.N)], lag_ratio=0.1), run_time=1.2)
        self.play(*[GrowArrow(a) if isinstance(a, Arrow) else Create(a) for a in self.arr.values()], run_time=1.0)
        cnt = VGroup(T("8 个点", 26), T(f"{len(D.EDGES)} 条边", 26)).arrange(DOWN, buff=0.18).move_to([5.3, 1.6, 0])
        self.play(FadeIn(cnt), run_time=0.5)
        hulls = [hull_of(c, comp_col(c)) for c in D.SCCS]
        keys = {C_BLUE: "零一二三绕成", C_PURPLE: "四和五互相指", C_YELLOW: "六和七也"}
        for col, key in keys.items():
            k = next(i for i, c in enumerate(D.SCCS) if comp_col(c) == col)
            self.wait_key(key)
            inner = [e for e in D.EDGES if e[0] in D.SCCS[k] and e[1] in D.SCCS[k]]
            self.play(Create(hulls[k]), *[self.arr[e].animate.set_color(col).set_stroke(width=5) for e in inner],
                      run_time=0.8)
        self.hold()
        self.play(FadeOut(VGroup(cnt, *hulls)), *[a.animate.set_color(C_GREY).set_stroke(width=3)
                                                  for a in self.arr.values()], run_time=0.6)

    # ---------------------------------------------------------------- dfn、low、栈
    def idea_beat(self):
        self.beat("idea")
        r1 = VGroup(Text("dfn", font=MONO, font_size=26, color=C_DFN), T("第几个被访问", 22)).arrange(RIGHT, buff=0.2)
        r2 = VGroup(Text("low", font=MONO, font_size=26, color=C_LOW), T("子树经栈中点", 22)).arrange(RIGHT, buff=0.2)
        r3 = T("能回到的最小 dfn", 22)
        info = VGroup(r1, r2, r3).arrange(DOWN, buff=0.2, aligned_edge=LEFT)
        r3.align_to(r2[1], LEFT)
        info.move_to([4.95, 2.6, 0])
        self.wait_key("dfn 是它")
        self.play(FadeIn(r1, shift=LEFT * 0.2), run_time=0.6)
        sample = dl_label(0, 0).next_to(self.nodes[0], LABEL_DIR[0], buff=0.12)
        self.play(FadeIn(sample[0]), Indicate(self.nodes[0], color=C_DFN), run_time=0.7)
        self.wait_key("low 是从它")
        self.play(FadeIn(VGroup(r2, r3), shift=LEFT * 0.2), FadeIn(sample[1:]), run_time=0.7)
        self.wait_key("另外有一个栈")
        head = T("栈", 24, C_GREY).move_to([STACK_X, slot(8)[1] + 0.1, 0])
        base = Line([STACK_X - 0.55, -2.7, 0], [STACK_X + 0.55, -2.7, 0], color=C_GREY, stroke_width=3)
        self.play(FadeIn(head), Create(base), run_time=0.6)
        c0 = chip(0).move_to(slot(0))
        self.wait_key("压进去")
        self.play(GrowFromPoint(c0, self.nodes[0].get_center()), self.nodes[0][0].animate.set_fill(C_GRAYF, 0.9),
                  run_time=0.6)
        self.wait_key("才出栈")
        self.play(c0.animate.shift(RIGHT * 0.9).set_opacity(0), run_time=0.6)
        self.remove(c0)
        self.info, self.stack_panel = info, VGroup(head, base)
        self.hold()
        self.play(FadeOut(sample), self.nodes[0][0].animate.set_fill(BG, 0), run_time=0.5)

    # ---------------------------------------------------------------- 三种情况
    def rules_beat(self):
        self.beat("rules")
        graph = VGroup(*self.arr.values(), *self.nodes.values())
        self.play(FadeOut(graph), FadeOut(self.info), FadeOut(self.stack_panel), run_time=0.6)
        head = VGroup(T("扫到边", 30), MathTex(r"u \to v", color=WHITE).scale(1.0)).arrange(RIGHT, buff=0.25)
        head.move_to([0, 3.0, 0])
        self.play(FadeIn(head), run_time=0.5)
        rows_spec = [
            ("未访问", C_GREEN, "先递归，回来后", r"\mathrm{low}[u] \gets \min(\mathrm{low}[u],\ \mathrm{low}[v])",
             "v 没访问过"),
            ("在栈中", C_RED, "用它的编号", r"\mathrm{low}[u] \gets \min(\mathrm{low}[u],\ \mathrm{dfn}[v])",
             "v 还在栈里"),
            ("已出栈", C_GREY, "属于另一块", None, "v 已经出栈"),
        ]
        rows = VGroup()
        for k, (name, col, note, tex, _) in enumerate(rows_spec):
            y = 1.9 - 0.95 * k
            tag = VGroup(MathTex("v", color=col).scale(0.9), T(name, 26, col)).arrange(RIGHT, buff=0.15)
            tag.move_to([0, y, 0]).align_to([-5.8, 0, 0], LEFT)
            nt = T(note, 22, C_GREY).move_to([0, y, 0]).align_to([-2.9, 0, 0], LEFT)
            fx = (MathTex(tex).scale(0.78) if tex else T("忽略", 26, C_GREY)).next_to(nt, RIGHT, buff=0.3)
            rows.add(VGroup(tag, nt, fx))
        for (_, _, _, _, key), r_ in zip(rows_spec, rows):
            self.wait_key(key)
            self.play(FadeIn(r_, shift=UP * 0.15), run_time=0.7)
        self.wait_key("回溯到 u 时")
        root = VGroup(T("回溯到 u：", 26), MathTex(r"\mathrm{low}[u] = \mathrm{dfn}[u]", color=C_YELLOW).scale(0.9),
                      T("→ u 是根", 26, C_YELLOW)).arrange(RIGHT, buff=0.25).move_to([0, -1.25, 0])
        box = SurroundingRectangle(root, color=C_YELLOW, buff=0.2, corner_radius=0.12, stroke_width=2.5)
        self.play(FadeIn(root, shift=UP * 0.15), Create(box), run_time=0.8)
        self.wait_key("弹栈到 u 为止")
        pop = T("弹栈直到弹出 u，弹出的点 = 一块", 24, C_GREEN).move_to([0, -2.35, 0])
        self.play(FadeIn(pop, shift=UP * 0.15), run_time=0.6)
        self.hold()
        self.play(FadeOut(VGroup(head, rows, root, box, pop)), run_time=0.6)

    # ---------------------------------------------------------------- 跟着跑一遍
    def run_beat(self):
        self.beat("run")
        for a in self.arr.values():
            a.set_color(C_GREY).set_stroke(width=3)
        self.play(FadeIn(VGroup(*self.arr.values(), *self.nodes.values())), FadeIn(self.info),
                  FadeIn(self.stack_panel), run_time=0.7)
        self.lab = {}
        self.stk: list[tuple[int, VGroup]] = []
        self.ring = Circle(R + 0.1, stroke_color=C_YELLOW, stroke_width=4).move_to(self.nodes[0])
        self.results = VGroup()
        self.res_tag = T("产出", 22, C_GREY).move_to([-6.25, -2.55, 0])
        self.hulls = {}
        keys = {("enter", 0): "从零出发", ("edge", 3, 0): "三指向零", ("edge", 3, 6): "三到六",
                ("edge", 4, 5): "四指向五", ("check", 5): "回到五", ("pop", 5): "弹出四和五",
                ("edge", 7, 6): "七指向六", ("check", 6): "回到六", ("pop", 6): "弹出七和六",
                ("check", 3): "回到三", ("edge", 2, 5): "二到五", ("check", 0): "最后回到零", ("pop", 0): "弹出三"}
        first = True
        for e in D.EV:
            sig = e[:3] if e[0] == "edge" else e[:2]
            if sig in keys:
                self.wait_key(keys[sig])
            if first:
                self.play(Create(self.ring), FadeIn(self.res_tag), run_time=0.3)
                first = False
            self.event(e, slow=sig in keys)
        self.wait_key("弹出三")
        self.play(FadeOut(self.ring), run_time=0.3)
        self.hold(0.3)

    def event(self, e, slow=False):
        kind, u = e[0], e[1]
        rt = 0.6 if slow else 0.38
        if kind == "enter":
            lab = dl_label(e[2], e[2]).next_to(self.nodes[u], LABEL_DIR[u], buff=0.12)
            self.lab[u] = lab
            c = chip(u).move_to(slot(len(self.stk)))
            self.stk.append((u, c))
            self.play(self.ring.animate.move_to(self.nodes[u]), self.nodes[u][0].animate.set_fill(C_GRAYF, 0.9),
                      FadeIn(lab), GrowFromPoint(c, self.nodes[u].get_center()), run_time=rt)
        elif kind == "edge":
            v, k = e[2], e[3]
            a = self.arr[(u, v)]
            if k == "tree":
                self.play(a.animate.set_color(C_GREEN).set_stroke(width=5), run_time=rt)
            elif k == "onstk":
                self.play(a.animate.set_color(C_RED).set_stroke(width=5), Indicate(self.nodes[v][0], color=C_RED),
                          run_time=max(rt, 0.6))
            else:
                self.play(a.animate.set_color(C_GREY).set_stroke(width=2, opacity=0.45),
                          Indicate(self.nodes[v], color=C_GREY, scale_factor=1.1), run_time=max(rt, 0.5))
        elif kind == "low":
            new = e[3]
            old = self.lab[u][2]
            nt = Text(str(new), font=MONO, font_size=22, color=C_LOW).move_to(old)
            self.play(Transform(old, nt), Flash(old.get_center(), color=C_LOW, flash_radius=0.25, line_length=0.1),
                      run_time=max(rt, 0.5))
        elif kind == "check":
            if e[4]:
                bx = SurroundingRectangle(self.lab[u], color=C_YELLOW, buff=0.05, stroke_width=2.5)
                self.play(self.ring.animate.move_to(self.nodes[u]), Create(bx), run_time=0.6)
                self.root_box = bx
            else:
                self.play(self.ring.animate.move_to(self.nodes[u]), run_time=rt)
        else:  # pop
            comp = e[2]
            col = comp_col(comp)
            popped = [self.stk.pop() for _ in comp]
            assert [x for x, _ in popped] == comp
            item = set_tex(comp, col)
            self.results.add(item)
            target = self.results.copy().arrange(RIGHT, buff=0.55).next_to(self.res_tag, RIGHT, buff=0.35)
            item.move_to(target[-1])
            hull = hull_of(comp, col)
            self.hulls[col] = hull
            self.play(*[c.animate.move_to(item).set_opacity(0) for _, c in popped], FadeIn(item),
                      *[self.nodes[v][0].animate.set_fill(col, 0.3).set_stroke(col) for v in comp],
                      Create(hull), FadeOut(self.root_box), run_time=0.9)
            self.remove(*[c for _, c in popped])

    # ---------------------------------------------------------------- 为什么只认栈中点
    def onstack_beat(self):
        self.beat("onstack")
        main = VGroup(*self.arr.values(), *self.nodes.values(), *self.lab.values(), *self.hulls.values(), self.info,
                      self.stack_panel, self.results, self.res_tag)
        self.play(FadeOut(main), run_time=0.6)
        tp = {0: (-3.2, 1.7), 1: (-5.0, -1.0), 2: (-1.4, -1.0)}
        pos = lambda i: np.array([*tp[i], 0])  # noqa: E731
        nodes = {i: make_node(i, pos(i)) for i in tp}
        arr = {}
        for u, vs in enumerate(D.TRAP_ADJ):
            for v in vs:
                s, e, g = geom(u, v, pos=pos)
                arr[(u, v)] = edge(s, e, g)
        ldir = {0: UP, 1: DOWN, 2: DOWN}
        self.wait_key("看三条边")
        self.play(*[FadeIn(n, scale=0.6) for n in nodes.values()], run_time=0.6)
        self.play(*[GrowArrow(a) for a in arr.values()], run_time=0.8)
        tr = D.tarjan_trace(D.TRAP_ADJ)
        dfn = tr["dfn"]
        labs = {i: dl_label(dfn[i], dfn[i]).next_to(nodes[i], ldir[i], buff=0.12) for i in tp}
        self.wait_key("一没有出边")
        self.play(FadeIn(labs[0]), nodes[0][0].animate.set_fill(C_GRAYF, 0.9), run_time=0.5)
        self.play(arr[(0, 1)].animate.set_color(C_GREEN).set_stroke(width=5), run_time=0.4)
        self.play(FadeIn(labs[1]), nodes[1][0].animate.set_fill(C_GRAYF, 0.9), run_time=0.5)
        h1 = hull_of([1], C_GREEN, pos={1: tp[1]}, pad=0.25)
        out1 = T("已出栈", 20, C_GREEN).next_to(h1, LEFT, buff=0.15)
        self.play(Create(h1), nodes[1][0].animate.set_fill(C_GREEN, 0.3).set_stroke(C_GREEN), FadeIn(out1), run_time=0.7)
        self.wait_key("再走到二")
        self.play(arr[(0, 2)].animate.set_color(C_GREEN).set_stroke(width=5), run_time=0.4)
        self.play(FadeIn(labs[2]), nodes[2][0].animate.set_fill(C_GRAYF, 0.9), run_time=0.5)
        self.wait_key("看到二到一")
        self.play(arr[(2, 1)].animate.set_color(C_RED).set_stroke(width=5), Indicate(nodes[1], color=C_RED), run_time=0.7)
        # 错误写法：拿已出栈的 1 的编号更新
        wrong = D.tarjan_trace(D.TRAP_ADJ, only_on_stack=False)
        wl = wrong["low"][2]
        self.wait_key("要是拿一的编号")
        bad = Text(str(wl), font=MONO, font_size=22, color=C_RED).move_to(labs[2][2])
        old = labs[2][2].copy()
        self.play(Transform(labs[2][2], bad), run_time=0.6)
        neq = VGroup(MathTex(rf"\mathrm{{low}}[2] = {wl}", color=C_RED).scale(0.8), MathTex(r"\neq", color=C_RED).scale(0.8),
                     MathTex(rf"\mathrm{{dfn}}[2] = {dfn[2]}", color=C_RED).scale(0.8)).arrange(RIGHT, buff=0.2)
        neq.move_to([3.9, 1.6, 0])
        self.play(FadeIn(neq, shift=UP * 0.15), run_time=0.6)
        self.wait_key("和零错并")
        merged = [c for c in wrong["sccs"] if len(c) > 1][0]
        wrong_h = DashedVMobject(RoundedRectangle(corner_radius=0.5, width=3.3, height=4.5, stroke_color=C_RED,
                                                  stroke_width=3), num_dashes=40).move_to([-2.3, 0.5, 0])
        wtxt = VGroup(T("错并成", 24, C_RED), set_tex(sorted(merged), C_RED, 0.8), T("✗", 30, C_RED)).arrange(RIGHT, buff=0.2)
        wtxt.move_to([3.9, 0.6, 0])
        self.play(Create(wrong_h), FadeIn(wtxt), run_time=0.9)
        # 正确写法：已出栈就忽略
        self.wait_key("一已经出栈")
        self.play(FadeOut(wrong_h), Transform(labs[2][2], old.set_color(C_LOW)),
                  VGroup(neq, wtxt).animate.set_opacity(0.3), arr[(2, 1)].animate.set_color(C_GREY).set_stroke(width=2),
                  run_time=0.7)
        ign = VGroup(T("已出栈 → 忽略", 24, C_GREEN)).move_to([3.9, -0.6, 0])
        self.play(FadeIn(ign, shift=UP * 0.15), run_time=0.5)
        self.wait_key("三个点各自成块")
        hs = [hull_of([i], C_GREEN, pos={i: tp[i]}, pad=0.25) for i in (2, 0)]
        right = VGroup(*[set_tex(c, C_GREEN, 0.8) for c in D.TRAP_RIGHT]).arrange(RIGHT, buff=0.4).move_to([3.9, -1.6, 0])
        self.play(*[Create(h) for h in hs], *[nodes[i][0].animate.set_fill(C_GREEN, 0.3).set_stroke(C_GREEN) for i in (2, 0)],
                  FadeIn(right, shift=UP * 0.15), run_time=0.9)
        self.hold()
        self.play(FadeOut(VGroup(*nodes.values(), *arr.values(), *labs.values(), h1, out1, *hs, neq, wtxt, ign, right)),
                  run_time=0.6)

    # ---------------------------------------------------------------- 产出次序 = 逆拓扑序
    def order_beat(self):
        self.beat("order")
        nodes, arr = self.build_graph()
        hulls = []
        for c in D.SCCS:
            col = comp_col(c)
            hulls.append(hull_of(c, col))
            for v in c:
                nodes[v][0].set_fill(col, 0.3).set_stroke(col)
        tag = T("塔扬产出", 22, C_GREY).move_to([-5.95, -2.55, 0])
        outs = VGroup(*[set_tex(c, comp_col(c)) for c in D.SCCS]).arrange(RIGHT, buff=0.55).next_to(tag, RIGHT, buff=0.3)
        self.play(FadeIn(VGroup(*hulls, *arr.values(), *nodes.values())), FadeIn(tag), FadeIn(outs), run_time=0.8)
        self.wait_key("四五、六七")
        self.play(LaggedStart(*[Indicate(o, scale_factor=1.25) for o in outs], lag_ratio=0.5), run_time=1.4)
        # 缩点 DAG：上游 → 下游
        ys = {C_BLUE: 2.0, C_YELLOW: 0.05, C_PURPLE: -1.9}
        bx = 4.95
        blobs = {}
        for c in D.SCCS:
            col = comp_col(c)
            circ = Circle(0.6, stroke_color=col, stroke_width=3).set_fill(col, 0.15)
            lab = set_tex(sorted(c), col, 0.55)
            if lab.width > 1.0:
                lab.scale_to_fit_width(1.0)
            blobs[col] = VGroup(circ, lab).move_to([bx, ys[col], 0])
        comp_ix = {k: comp_col(c) for k, c in enumerate(D.SCCS)}
        cedges = []
        for a, b in D.condensed(D.ADJ, D.SCCS):
            pa, pb = blobs[comp_ix[a]].get_center(), blobs[comp_ix[b]].get_center()
            if abs(pa[1] - pb[1]) > 3:
                cedges.append(CurvedArrow(pa + np.array([0.55, -0.25, 0]), pb + np.array([0.55, 0.25, 0]), angle=-0.7,
                                          color=WHITE, stroke_width=3, tip_length=0.18))
            else:
                d = (pb - pa) / np.linalg.norm(pb - pa)
                cedges.append(Arrow(pa + 0.62 * d, pb - 0.62 * d, buff=0, color=WHITE, stroke_width=3, tip_length=0.18,
                                    max_tip_length_to_length_ratio=0.3))
        self.wait_key("缩点以后")
        self.play(*[ReplacementTransform(h.copy(), blobs[comp_col(c)]) for h, c in zip(hulls, D.SCCS)], run_time=1.0)
        self.play(*[GrowArrow(e) if isinstance(e, Arrow) else Create(e) for e in cedges], run_time=0.6)
        up = T("上游", 18, C_GREY).next_to(blobs[C_BLUE], UP, buff=0.12)
        down = T("下游", 18, C_GREY).next_to(blobs[C_PURPLE], DOWN, buff=0.12)
        self.play(FadeIn(up), FadeIn(down), run_time=0.4)

        def badges(seq, x, col):
            g = VGroup()
            for k, c in enumerate(seq):
                b = VGroup(Circle(0.2, stroke_color=col, stroke_width=2).set_fill(BG, 1),
                           MathTex(str(k + 1), color=col).scale(0.55))
                b.move_to([x, ys[comp_col(c)], 0])
                g.add(b)
            return g
        tb = badges(D.SCCS, bx - 0.95, C_YELLOW)
        th = T("塔扬", 20, C_YELLOW).move_to([bx - 0.95, 3.45, 0])
        self.wait_key("先成块的总在下游")
        self.play(FadeIn(th), LaggedStart(*[FadeIn(b, scale=1.4) for b in tb], lag_ratio=0.4), run_time=1.2)
        self.wait_key("逆拓扑序")
        rt_ = T("逆拓扑序", 22, C_YELLOW).move_to([0.6, 3.3, 0])
        self.play(FadeIn(rt_, shift=UP * 0.15), run_time=0.5)
        kb = badges(D.KOSARAJU, bx + 1.65, C_GREEN)
        kh = T("两遍", 20, C_GREEN).move_to([bx + 1.65, 3.45, 0])
        self.wait_key("上一集两遍搜索")
        self.play(FadeIn(kh), LaggedStart(*[FadeIn(b, scale=1.4) for b in kb], lag_ratio=0.4), run_time=1.2)
        self.wait_key("是拓扑序")
        kt = T("拓扑序", 22, C_GREEN).next_to(rt_, RIGHT, buff=0.6)
        self.play(FadeIn(kt, shift=UP * 0.15), run_time=0.5)
        self.hold()
        self.play(FadeOut(VGroup(*hulls, *arr.values(), *nodes.values(), tag, outs, *blobs.values(), *cedges, up, down,
                                 tb, th, kb, kh, rt_, kt)), run_time=0.6)

    # ---------------------------------------------------------------- 代码
    def code_beat(self):
        self.beat("code")
        code = Code(code_string=D.CODE_SHOWN, language="python", formatter_style="monokai", background="window",
                    add_line_numbers=False, paragraph_config={"font": MONO, "font_size": 18})
        code.scale_to_fit_height(min(code.height, 6.4))
        if code.width > 7.8:
            code.scale_to_fit_width(7.8)
        code.move_to([2.55, 0.3, 0])
        head = VGroup(T("一个递归函数", 30), T("讲义 4.6 节 tarjan", 20, C_GREY)).arrange(DOWN, buff=0.2).move_to([-4.6, 2.2, 0])
        self.play(FadeIn(code, shift=LEFT * 0.3), FadeIn(head), run_time=0.8)
        ln = code.code_lines

        def band(i0, i1, col):
            g = VGroup(*ln[i0:i1 + 1])
            top = (g.get_top()[1] + ln[i0 - 1].get_bottom()[1]) / 2 if i0 > 0 else g.get_top()[1] + 0.06
            bot = (g.get_bottom()[1] + ln[i1 + 1].get_top()[1]) / 2 if i1 + 1 < len(ln) else g.get_bottom()[1] - 0.06
            left, right = code.get_left()[0] + 0.15, code.get_right()[0] - 0.15
            return Rectangle(width=right - left, height=top - bot, color=col, stroke_width=2.5).set_fill(col, 0.1).move_to(
                [(left + right) / 2, (top + bot) / 2, 0])
        steps = [((2, 5), "进门编号", C_TEAL, "① 编号、压栈"), ((6, 11), "扫邻居", C_RED, "② 三种情况更新 low"),
                 ((12, 19), "最后判根", C_YELLOW, "③ 判根、弹栈")]
        notes = VGroup()
        cur = None
        for (i0, i1), key, col, note in steps:
            self.wait_key(key)
            b = band(i0, i1, col)
            nt = T(note, 24, col)
            notes.add(nt)
            notes.arrange(DOWN, buff=0.35, aligned_edge=LEFT).move_to([-4.6, 0.3, 0])
            self.play(Create(b) if cur is None else ReplacementTransform(cur, b), FadeIn(nt, shift=RIGHT * 0.2), run_time=0.6)
            cur = b
        self.wait_key("每个点进出栈")
        cx = MathTex(r"O(V+E)", color=C_YELLOW).scale(1.1).move_to([-4.6, -1.8, 0])
        self.play(FadeOut(cur), FadeIn(cx, shift=UP * 0.2), run_time=0.7)
        self.hold()
        self.play(FadeOut(VGroup(code, head, notes, cx)), run_time=0.6)

    # ---------------------------------------------------------------- 对比
    def compare_beat(self):
        self.beat("compare")
        rows = [("深搜遍数", "两遍", "一遍"), ("反图", "要建", "不用"), ("产出次序", "拓扑序", "逆拓扑序"),
                ("难点", "道理直观", "low 的含义")]
        xs = [-3.6, 0.2, 3.9]
        y0, dy = 1.4, 0.85
        head = VGroup(T("科萨拉朱", 30, C_GREEN).move_to([xs[1], 2.5, 0]),
                      Text("Tarjan", font=MONO, font_size=32, color=C_YELLOW).move_to([xs[2], 2.5, 0]))
        rule = Line([-5.2, 2.0, 0], [5.6, 2.0, 0], color=C_GREY, stroke_width=1.5)
        names = VGroup(*[T(r[0], 26, C_GREY).move_to([xs[0], y0 - k * dy, 0]) for k, r in enumerate(rows)])
        kcol = VGroup(*[T(r[1], 26).move_to([xs[1], y0 - k * dy, 0]) for k, r in enumerate(rows)])
        tcol = VGroup(*[T(r[2], 26).move_to([xs[2], y0 - k * dy, 0]) for k, r in enumerate(rows)])
        self.play(FadeIn(names), Create(rule), run_time=0.7)
        self.wait_key("科萨拉朱走两遍")
        self.play(FadeIn(head[0]), LaggedStart(*[FadeIn(t, shift=DOWN * 0.1) for t in kcol], lag_ratio=0.35),
                  run_time=1.6)
        self.wait_key("塔扬只走一遍")
        self.play(FadeIn(head[1]), LaggedStart(*[FadeIn(t, shift=DOWN * 0.1) for t in tcol], lag_ratio=0.35),
                  run_time=1.6)
        self.wait_key("只靠几个数组")
        self.play(Indicate(tcol[1], color=C_YELLOW), Indicate(tcol[0], color=C_YELLOW), run_time=0.8)
        self.wait_key("难点在")
        self.play(tcol[3].animate.set_color(C_YELLOW), Indicate(tcol[3], color=C_YELLOW), run_time=0.8)
        both = VGroup(T("复杂度都是", 24, C_GREY), MathTex(r"O(V+E)", color=C_GREEN)).arrange(RIGHT, buff=0.25)
        both.move_to([0.2, -2.1, 0])
        self.play(FadeIn(both), run_time=0.5)
        self.hold()
        self.play(FadeOut(VGroup(head, rule, names, kcol, tcol, both)), run_time=0.6)

    # ---------------------------------------------------------------- 回顾
    def recap_beat(self):
        self.beat("recap")
        title = VGroup(Text("Tarjan", font=MONO, font_size=40), T("一次深度优先搜索", 34)).arrange(RIGHT, buff=0.3)
        title.move_to([0, 2.6, 0])
        rows = VGroup(
            T("① 访问即入栈，记下 dfn 和 low", 28, C_TEAL),
            T("② 只认栈里的点：已出栈的边忽略", 28, C_RED),
            T("③ 回溯时 low = dfn：从栈里摘下一块", 28, C_YELLOW),
        ).arrange(DOWN, buff=0.45, aligned_edge=LEFT).move_to([0, 0.3, 0])
        self.play(FadeIn(title), run_time=0.6)
        self.wait_key("访问即入栈")
        self.play(FadeIn(rows[0], shift=RIGHT * 0.2), run_time=0.6)
        self.wait_key("只认栈里的点")
        self.play(FadeIn(rows[1], shift=RIGHT * 0.2), run_time=0.6)
        self.wait_key("回溯时")
        self.play(FadeIn(rows[2], shift=RIGHT * 0.2), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.2))
        src = T("数据结构与算法（B）2026fall · 第 7 周 图 4.6 节 · 2026spring 图讲义 3.2 节", 20, C_GREY).to_edge(DOWN, buff=0.2)
        self.clear_subs()
        self.play(FadeIn(src), run_time=0.6)
        self.wait(1.5)
