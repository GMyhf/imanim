"""DFS 拓扑排序：结束越晚，排得越前（3B1B 风格）。

由 cs201/cinematic/make.py 驱动，时间轴约定见 cs101/cinematic/cine.py。进入 / 跳过黑点 / 结束事件、发现与结束时间、
撞上灰点时的递归栈都来自 dfstopodata（讲义 dfs_topo_sort 原样插桩；test_dfstopo.py 对撞讲义输出、穷举与随机图）。
"""
from __future__ import annotations

import sys
from pathlib import Path

from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dfstopodata as D  # noqa: E402
from cine import *  # noqa: E402,F403

# 左边四种原料一列，往右按「最长路」分层：混合 | 倒面糊、热糖浆 | 翻面 | 开吃
POS = {0: (-6.0, 2.5), 1: (-6.0, 1.1), 2: (-6.0, -0.3), 3: (-6.0, -1.7), 4: (-3.6, 1.1),
       5: (-1.2, -0.3), 6: (-1.2, 2.5), 7: (1.2, -0.3), 8: (3.0, 1.1)}
NODE_H = 0.62
PX = 5.4                                     # 右侧面板（递归栈、说明）
ROW_Y, ROW_X0, ROW_DX = -2.6, -5.05, 1.12    # 结束顺序一行
C_GRAYST, C_BLACKST = "#6B7180", "#252932"   # 灰：访问中；黑：已结束


def box_point(node, toward):
    c = node.get_center()
    d = np.array(toward) - c
    w, h = node[0].width / 2, node[0].height / 2
    tx = w / abs(d[0]) if abs(d[0]) > 1e-6 else np.inf
    ty = h / abs(d[1]) if abs(d[1]) > 1e-6 else np.inf
    return c + d * min(tx, ty)


def make_node(i):
    t = T(D.NAMES[i], 24)
    box = RoundedRectangle(corner_radius=0.14, width=max(1.45, t.width + 0.4), height=NODE_H,
                           stroke_color=WHITE, stroke_width=2.5).set_fill(BG, 0)
    return VGroup(box, t).move_to([*POS[i], 0])


def make_arrow(nodes, u, v, color=C_GREY):
    a, b = nodes[u], nodes[v]
    s, e = box_point(a, b.get_center()), box_point(b, a.get_center())
    return Arrow(s, e, buff=0.05, stroke_width=3, color=color, tip_length=0.18,
                 max_tip_length_to_length_ratio=0.3, max_stroke_width_to_length_ratio=12)


def chip(i, w=1.0, size=18, col=WHITE):
    t = T(D.NAMES[i], size)
    if t.width > w - 0.14:
        t.scale_to_fit_width(w - 0.14)
    box = RoundedRectangle(corner_radius=0.1, width=w, height=0.46, stroke_color=col, stroke_width=2).set_fill(BG, 0)
    return VGroup(box, t.move_to(box))


def stack_slot(k):
    return np.array([PX, -2.35 + 0.56 * k, 0])


def row_slot(k):
    return np.array([ROW_X0 + ROW_DX * k, ROW_Y, 0])


def stamp(d, f=None, col=WHITE):
    return Text(f"{d}/{'' if f is None else f}", font=MONO, font_size=20, color=col)


class DFSTopoLesson(Lesson):
    def construct(self):
        for b in ("title", "graph", "idea", "code", "run", "reverse", "why", "cycle", "deep", "recap"):
            getattr(self, f"{b}_beat")()
        self.finish()

    def at(self, key, nth=0):
        """旁白里第 nth 次出现 key 的时刻：在整段字幕拼起来的文字里找，再按字数插到所在那句里。"""
        cues = self.cue_times()
        full = "".join(c["text"] for c in cues)
        k = -1
        for _ in range(nth + 1):
            k = full.find(key, k + 1)
            if k < 0:
                return self.now
        for c in cues:
            n = len(c["text"])
            if k < n:
                return c["start"] + (c["end"] - c["start"]) * k / max(1, n)
            k -= n
        return self.now

    def wait_key(self, key, extra=0.0, nth=0):
        self.wait_until(self.at(key, nth) + extra)

    def hold(self, keep=0.6):
        self.wait(max(0.1, self.left() - keep))

    def build_graph(self, edges=D.EDGES):
        nodes = {i: make_node(i) for i in range(D.N)}
        arrows = {(u, v): make_arrow(nodes, u, v) for u, v in edges}
        return nodes, arrows

    def legend(self):
        g = VGroup()
        for name, fill, op, stroke in (("白：未访问", BG, 0, WHITE), ("灰：访问中", C_GRAYST, 1, WHITE),
                                       ("黑：已结束", C_BLACKST, 1, C_GREY)):
            sw = RoundedRectangle(corner_radius=0.06, width=0.42, height=0.3, stroke_color=stroke, stroke_width=2)
            sw.set_fill(fill, op)
            g.add(VGroup(sw, T(name, 20)).arrange(RIGHT, buff=0.18))
        return g.arrange(DOWN, buff=0.2, aligned_edge=LEFT)

    # ---------------------------------------------------------------- 片头
    def title_beat(self):
        self.beat("title")
        nodes, arrows = self.build_graph()
        g = VGroup(*arrows.values(), *nodes.values()).set_opacity(0.25)
        self.play(FadeIn(g), run_time=1.0)
        title = T("DFS 拓扑排序", 68).move_to([0, 0.6, 0])
        sub = T("结束越晚，排得越前", 34, C_YELLOW).next_to(title, DOWN, buff=0.3)
        self.wait_key("这一集")
        self.play(Write(title), FadeIn(sub, shift=UP * 0.2), run_time=1.2)
        self.hold()
        self.play(FadeOut(VGroup(g, title, sub)), run_time=0.6)

    # ---------------------------------------------------------------- 煎松饼图
    def graph_beat(self):
        self.beat("graph")
        self.nodes, self.arrows = self.build_graph()
        order = [0, 1, 2, 3, 4, 6, 5, 7, 8]
        self.play(LaggedStart(*[FadeIn(self.nodes[i], shift=UP * 0.15) for i in order], lag_ratio=0.12),
                  run_time=1.6)
        self.wait_key("先做的指向后做的")
        tip = T("先做 → 后做", 24, C_YELLOW).move_to([PX, 2.6, 0])
        self.play(FadeIn(tip), run_time=0.5)

        def light(es, key, col=C_YELLOW):
            self.wait_key(key)
            self.play(*[GrowArrow(self.arrows[e]) for e in es], *[self.arrows[e].animate.set_color(col) for e in es],
                      run_time=0.8)
            self.play(*[self.arrows[e].animate.set_color(C_GREY) for e in es], run_time=0.3)
        light([(0, 4), (1, 4), (2, 4)], "牛奶")
        light([(4, 5), (4, 6)], "混合好了")
        light([(3, 5)], "锅也要")
        light([(5, 7), (7, 8), (6, 8)], "翻了面")
        self.wait_key("九个点")
        cnt = VGroup(T(f"{D.N} 个步骤", 26), T(f"{len(D.EDGES)} 条边", 26)).arrange(DOWN, buff=0.2).move_to([PX, 1.4, 0])
        self.play(FadeIn(cnt), run_time=0.6)
        self.hold()
        self.play(FadeOut(VGroup(tip, cnt)), run_time=0.6)

    # ---------------------------------------------------------------- 剥洋葱 vs 探路
    def idea_beat(self):
        self.beat("idea")
        self.graph = VGroup(*self.arrows.values(), *self.nodes.values())
        self.graph.save_state()
        self.play(self.graph.animate.scale(0.42).move_to([-4.6, 2.35, 0]), run_time=0.9)
        # 左：洋葱
        rings = VGroup(*[Circle(r, stroke_color=col, stroke_width=4).set_fill(col, 0.08)
                         for r, col in ((1.25, C_GREEN), (0.85, C_TEAL), (0.45, C_BLUE))]).move_to([-4.6, -1.15, 0])
        lk = T("卡恩：剥洋葱", 26, C_GREEN).move_to([-4.6, 0.55, 0])
        self.wait_key("剥洋葱")
        self.play(FadeIn(lk), Create(rings), run_time=0.9)
        self.wait_key("一层一层")
        for r in rings:
            self.play(r.animate.set_stroke(opacity=0.12).set_fill(opacity=0), run_time=0.45)
        # 右：探路
        pts = [np.array([*p, 0]) for p in ((0.2, 1.9), (1.5, 0.9), (0.9, -0.3), (2.5, -1.0), (3.4, 0.5), (4.9, -0.1),
                                     (5.9, -1.5))]
        rk = T("深度优先：探路", 26, C_BLUE).move_to([3.0, 2.8, 0])
        dots = VGroup(*[Dot(p, radius=0.11, color=WHITE) for p in pts])
        path = VMobject(stroke_color=C_GREY, stroke_width=3).set_points_as_corners(pts)
        self.wait_key("探路")
        self.play(FadeIn(rk), FadeIn(dots), Create(path), run_time=0.9)
        walker = Dot(pts[0], radius=0.16, color=C_YELLOW)
        trail = VMobject(stroke_color=C_YELLOW, stroke_width=5).set_points_as_corners(pts)
        self.wait_key("走到黑")
        self.play(FadeIn(walker), run_time=0.2)
        self.play(MoveAlongPath(walker, trail), Create(trail), run_time=1.6, rate_func=linear)
        self.wait_key("没有出边")
        end = T("无路可走：放到最后做", 22, C_RED).next_to(pts[-1], LEFT, buff=0.3).shift(DOWN * 0.55)
        self.play(FadeIn(end), Flash(pts[-1], color=C_RED), run_time=0.8)
        self.wait_key("回溯")
        nums = VGroup()
        for k, p in enumerate(reversed(pts)):
            n_ = MathTex(str(k + 1), color=C_BLUE).scale(0.6).next_to(p, DOWN, buff=0.14)
            nums.add(n_)
        self.play(MoveAlongPath(walker, trail.copy().reverse_points()),
                  LaggedStart(*[FadeIn(n_, scale=1.5) for n_ in nums], lag_ratio=0.3),
                  *[d.animate.set_color(C_BLUE) for d in dots], run_time=2.0)
        self.wait_key("倒过来")
        ans = T("记下的顺序倒过来 = 答案", 24, C_YELLOW).move_to([3.0, -2.45, 0])
        self.play(FadeIn(ans, shift=UP * 0.2), run_time=0.6)
        self.hold()
        self.play(FadeOut(VGroup(rings, lk, rk, dots, path, walker, trail, end, nums, ans)), run_time=0.6)

    # ---------------------------------------------------------------- 讲义代码
    def code_beat(self):
        self.beat("code")
        code = Code(code_string=D.LECTURE_CODE.rstrip("\n"), language="python", formatter_style="monokai",
                    background="window", add_line_numbers=False, paragraph_config={"font": MONO, "font_size": 18})
        code.scale_to_fit_height(min(code.height, 6.5))
        if code.width > 8.9:
            code.scale_to_fit_width(8.9)
        code.move_to([2.35, 0.35, 0])
        self.play(FadeIn(code, shift=LEFT * 0.3), run_time=0.8)
        ln = code.code_lines
        hls = VGroup()
        self.leg = self.legend().move_to([-4.6, -0.9, 0])

        def mark(lines, key, col, extra=None):
            self.wait_key(key)
            hl = SurroundingRectangle(VGroup(*[ln[i] for i in lines]), color=col, buff=0.04, stroke_width=2)
            self.play(Create(hl), *(extra or []), run_time=0.6)
            hls.add(hl)
        mark([1, 2], "三种状态", C_BLUE, [FadeIn(self.leg)])
        mark([5], "先染灰", WHITE)
        mark([7, 8], "灰的说明", C_RED)
        mark([9, 10], "白的就", C_GREEN)
        mark([11, 12], "染黑", C_YELLOW)
        mark([14, 15, 16], "外层循环", C_PURPLE)
        mark([17], "倒过来返回", C_TEAL)
        self.hold(1.5)
        self.play(FadeOut(VGroup(code, hls)), run_time=0.6)
        self.play(Restore(self.graph), self.leg.animate.move_to([PX, 2.75, 0]), run_time=0.9)

    # ---------------------------------------------------------------- 跟着跑一遍
    def enter(self, u, parent, rt=0.45, labels=True):
        anims = [self.nodes[u][0].animate.set_fill(C_GRAYST, 1).set_stroke(C_YELLOW, 3.5)]
        if parent is not None:
            anims.append(self.arrows[(parent, u)].animate.set_color(C_YELLOW).set_stroke(width=4.5))
        c = chip(u, w=1.2, size=20).move_to(stack_slot(len(self.stack)))
        self.stack.append(c)
        anims.append(FadeIn(c, shift=DOWN * 0.2))
        if labels:
            lab = stamp(D.D_TIME[u]).next_to(self.nodes[u], UP, buff=0.08)
            self.tl[u] = lab
            anims.append(FadeIn(lab, scale=1.3))
        self.play(*anims, run_time=rt)

    def finish_node(self, u, rt=0.6, labels=True, to_row=True):
        c = self.stack.pop()
        anims = [self.nodes[u][0].animate.set_fill(C_BLACKST, 1).set_stroke(C_GREY, 2.5)]
        if labels:
            new = stamp(D.D_TIME[u], D.F_TIME[u], C_BLUE).move_to(self.tl[u])
            anims.append(Transform(self.tl[u], new))
        if to_row:
            k = len(self.row)
            self.row.append(c)
            anims.append(c.animate.move_to(row_slot(k)).scale(0.85).set_stroke(color=C_BLUE))
        else:
            anims.append(FadeOut(c))
        self.play(*anims, run_time=rt)

    def skip(self, u, v, rt=0.5):
        a = self.arrows[(u, v)]
        self.play(ShowPassingFlash(a.copy().set_color(WHITE).set_stroke(width=7), time_width=0.6),
                  Indicate(self.nodes[v][1], color=C_GREY, scale_factor=1.15), run_time=rt)

    def run_beat(self):
        self.beat("run")
        self.stack, self.row, self.tl = [], [], {}
        st_lab = T("递归栈", 22, C_GREY).move_to([PX, 0.65, 0])
        row_lab = T("结束顺序", 20, C_GREY).move_to([-6.42, ROW_Y, 0])
        self.play(FadeIn(st_lab), FadeIn(row_lab), run_time=0.5)
        self.st_lab, self.row_lab = st_lab, row_lab
        keys = {0: "从牛奶出发", 1: "进入混合", 2: "再到倒面糊", 3: "翻面，一直", 4: "走到开吃", 5: "第六步结束",
                6: "退回翻面", 7: "再退回倒面糊", 8: "后继热糖浆", 9: "开吃已经黑了", 10: "于是热糖浆",
                11: "混合、牛奶", 12: "牛奶相继", 13: "从鸡蛋", 16: "油出发", 19: "最后是热锅", 21: "是十八"}
        parent = {}
        path = []
        for k, e in enumerate(D.TR["events"]):
            if k in keys:
                self.wait_key(keys[k])
            if e[0] == "enter":
                u = e[1]
                parent[u] = path[-1] if path else None
                self.enter(u, parent[u])
                path.append(u)
            elif e[0] == "skip":
                self.skip(e[1], e[2])
            else:
                path.pop()
                self.finish_node(e[1])
        self.hold(0.3)

    # ---------------------------------------------------------------- 倒过来排成一行
    def reverse_beat(self):
        self.beat("reverse")
        self.graph_all = VGroup(*self.arrows.values(), *self.nodes.values(), *self.tl.values())
        self.play(FadeOut(self.graph_all), FadeOut(self.leg), FadeOut(self.st_lab), run_time=0.7)
        n = len(self.row)
        y = 0.4
        slot = lambda k: np.array([-5.2 + 1.3 * k, y, 0])  # noqa: E731
        lab = T("拓扑序", 22, C_GREEN).move_to([-6.45, y, 0])
        self.wait_key("倒过来")
        self.play(*[c.animate(path_arc=PI / 3).move_to(slot(n - 1 - k)).scale(1.13) for k, c in enumerate(self.row)],
                  ReplacementTransform(self.row_lab, lab), run_time=1.4)
        self.play(*[c[0].animate.set_stroke(C_GREEN) for c in self.row], run_time=0.4)
        pos = {v: k for k, v in enumerate(D.TOPO)}
        topo_chips = {v: self.row[n - 1 - pos[v]] for v in D.TOPO}
        arcs = VGroup()
        for u, v in D.EDGES:
            a, b = topo_chips[u], topo_chips[v]
            dist = pos[v] - pos[u]
            arcs.add(CurvedArrow(a.get_top() + np.array([0.14, 0.02, 0]), b.get_top() + np.array([-0.14, 0.02, 0]),
                                 angle=-min(2.0, 0.45 + 0.28 * dist), color=C_GREEN, stroke_width=2.5,
                                 tip_length=0.16))
        self.wait_key("九条边")
        self.play(LaggedStart(*[Create(a) for a in arcs], lag_ratio=0.12), run_time=2.0)
        ok = T(f"{len(D.EDGES)} 条边全部朝右", 24, C_GREEN).move_to([0, 3.35, 0])
        self.play(FadeIn(ok), run_time=0.5)
        self.wait_key("卡恩算法")
        kr = VGroup(*[chip(v, w=1.15, size=18, col=C_GREY) for v in D.KAHN])
        for k, c in enumerate(kr):
            c.move_to([-5.2 + 1.3 * k, -1.3, 0])
        kl = T("卡恩", 22, C_GREY).move_to([-6.45, -1.3, 0])
        self.play(FadeIn(kr, shift=UP * 0.2), FadeIn(kl), run_time=0.9)
        self.wait_key("两种都合法")
        both = T("两种都合法：拓扑序不唯一", 26, C_YELLOW).move_to([0, -2.3, 0])
        self.play(FadeIn(both), run_time=0.6)
        self.hold()
        self.play(FadeOut(VGroup(arcs, ok, kr, kl, both, lab, *self.row)), run_time=0.6)

    # ---------------------------------------------------------------- 为什么倒过来就对
    def why_beat(self):
        self.beat("why")
        for e, a in self.arrows.items():
            a.set_color(C_GREY).set_stroke(width=3)
        self.play(FadeIn(self.graph_all), run_time=0.7)
        u, v = 4, 5

        def tags(u, v):
            return VGroup(T("甲", 22, C_YELLOW).next_to(self.nodes[u], RIGHT, buff=0.1),
                          T("乙", 22, C_YELLOW).next_to(self.nodes[v], DOWN, buff=0.12))
        self.wait_key("从甲指向乙")
        tg = tags(u, v)
        self.play(self.arrows[(u, v)].animate.set_color(C_RED).set_stroke(width=6), FadeIn(tg), run_time=0.8)
        rows = VGroup()
        for a, b, col in (("乙是白：", "在甲的递归里先结束", C_GREEN), ("乙是黑：", "早就结束了", C_GREEN),
                          ("乙是灰：", "有环！不会发生", C_RED)):
            r = VGroup(T(a, 22), T(b, 20, col)).arrange(DOWN, buff=0.1, aligned_edge=LEFT)
            rows.add(r)
        rows.arrange(DOWN, buff=0.3, aligned_edge=LEFT).move_to([PX, 1.7, 0])
        self.wait_key("乙如果是白")
        self.play(FadeIn(rows[0], shift=LEFT * 0.2),
                  Indicate(self.tl[v], color=C_YELLOW), Indicate(self.tl[u], color=C_YELLOW), run_time=0.9)
        self.wait_key("乙如果是黑")
        u2, v2 = 6, 8
        tg2 = tags(u2, v2)
        tg2[1].next_to(self.nodes[v2], DOWN, buff=0.12)
        self.play(self.arrows[(u, v)].animate.set_color(C_GREY).set_stroke(width=3), FadeOut(tg),
                  self.arrows[(u2, v2)].animate.set_color(C_RED).set_stroke(width=6), FadeIn(tg2),
                  FadeIn(rows[1], shift=LEFT * 0.2), run_time=0.9)
        self.play(Indicate(self.tl[v2], color=C_YELLOW), Indicate(self.tl[u2], color=C_YELLOW), run_time=0.7)
        self.wait_key("不可能是灰")
        self.play(FadeIn(rows[2], shift=LEFT * 0.2), run_time=0.6)
        self.wait_key("所以乙总比")
        concl = VGroup(T("乙先结束", 24, C_YELLOW), T("倒过来：甲在前", 24, C_YELLOW)).arrange(DOWN, buff=0.12)
        concl.move_to([PX, -1.0, 0])
        self.play(FadeIn(concl, shift=UP * 0.2), run_time=0.8)
        self.hold()
        self.play(FadeOut(VGroup(self.graph_all, rows, concl, tg2)), run_time=0.6)

    # ---------------------------------------------------------------- 加一条边成环：栈上那一段就是环
    def cycle_beat(self):
        self.beat("cycle")
        self.nodes, self.arrows = self.build_graph()
        self.play(FadeIn(VGroup(*self.arrows.values(), *self.nodes.values())), run_time=0.7)
        u, v = D.CYCLE_EDGE
        s = self.nodes[u][0].get_bottom()
        e = self.nodes[v][0].get_bottom() + np.array([0.3, 0, 0])
        low = -2.45
        rail = VMobject(stroke_color=C_GREY, stroke_width=3.5).set_points_as_corners(
            [s, [s[0], low, 0], [e[0], low, 0], [e[0], e[1] - 0.55, 0]])
        back = VGroup(rail, Arrow([e[0], e[1] - 0.6, 0], e, buff=0.02, color=C_GREY, stroke_width=3.5,
                                  tip_length=0.2, max_tip_length_to_length_ratio=0.5))
        self.wait_key("加一条边")
        self.play(Create(back), run_time=1.2)
        self.arrows[D.CYCLE_EDGE] = back
        st_lab = T("递归栈", 22, C_GREY).move_to([PX, 0.65, 0])
        self.play(FadeIn(st_lab), run_time=0.4)
        self.stack, self.row, self.tl = [], [], {}
        self.wait_key("搜索走到翻面")
        path = []
        for ev in D.CYC_TR["events"]:
            if ev[0] == "enter":
                w = ev[1]
                self.enter(w, path[-1] if path else None, rt=0.35, labels=False)
                path.append(w)
            elif ev[0] == "finish":
                path.pop()
                self.finish_node(ev[1], rt=0.4, labels=False, to_row=False)
            elif ev[0] == "gray":
                break
        self.wait_key("看到混合是灰色")
        self.play(back.animate.set_color(C_RED), Indicate(self.nodes[v], color=C_RED), run_time=0.9)
        cyc = D.CYC_TR["cycle"]
        self.wait_key("这一段")
        seg = SurroundingRectangle(VGroup(*self.stack[-len(cyc):]), color=C_RED, buff=0.08, stroke_width=3)
        ring = [(a, b) for a, b in zip(cyc, cyc[1:])]
        self.play(Create(seg), *[self.arrows[x].animate.set_color(C_RED).set_stroke(width=5) for x in ring],
                  *[self.nodes[x][0].animate.set_stroke(C_RED, 4) for x in cyc], run_time=1.0)
        lab = T("栈上一段 + 这条边 = 环", 22, C_RED).next_to(seg, UP, buff=0.2)
        self.play(FadeIn(lab), run_time=0.5)
        self.wait_key("卡恩算法")
        kahn = VGroup(T("卡恩：", 22, C_GREY), T(f"剩 {len(D.STUCK)} 个点出不来", 22, C_GREY)).arrange(RIGHT, buff=0.1)
        kahn.move_to([PX - 0.2, 2.9, 0])
        boxes = VGroup(*[SurroundingRectangle(self.nodes[x], color=C_YELLOW, buff=0.07, stroke_width=2)
                         for x in D.STUCK])
        self.play(FadeIn(kahn), Create(boxes), run_time=0.9)
        self.wait_key("热糖浆和开吃")
        off = [x for x in D.STUCK if x not in cyc]
        notes = VGroup(*[T("不在环上", 18, C_YELLOW).next_to(self.nodes[x], UP, buff=0.1) for x in off])
        self.play(FadeIn(notes), *[Indicate(self.nodes[x], color=C_YELLOW) for x in off], run_time=0.9)
        self.wait_key("直接把环")
        self.play(*[Indicate(self.nodes[x], color=C_RED, scale_factor=1.12) for x in cyc],
                  Indicate(back, color=C_RED), run_time=1.0)
        self.hold()
        self.play(FadeOut(VGroup(*self.arrows.values(), *self.nodes.values(), *self.stack, st_lab, seg, lab, kahn,
                                 boxes, notes)), run_time=0.6)

    # ---------------------------------------------------------------- 递归深度
    def deep_beat(self):
        self.beat("deep")
        dots = VGroup(*[Dot([-6.3 + 0.42 * k, 2.2, 0], radius=0.07, color=C_BLUE) for k in range(28)])
        links = VGroup(*[Line(dots[k].get_center(), dots[k + 1].get_center(), stroke_width=2, color=C_GREY)
                         for k in range(len(dots) - 1)])
        more = T("……", 26, C_GREY).next_to(dots, RIGHT, buff=0.2)
        cap = T("上千个点的长链", 24).move_to([0, 1.45, 0])
        self.play(Create(links), FadeIn(dots), FadeIn(more), FadeIn(cap), run_time=1.0)
        self.wait_key("一千层")
        depth_lab = T("递归深度", 24, C_GREY).move_to([-1.3, 0.3, 0])
        num = Integer(0, group_with_commas=False, color=C_YELLOW).scale(0.9).next_to(depth_lab, RIGHT, buff=0.3)
        self.play(FadeIn(depth_lab), FadeIn(num), run_time=0.4)
        self.play(ChangeDecimalToValue(num, D.DEFAULT_LIMIT), run_time=1.4, rate_func=rush_into)
        err = Text("RecursionError", font=MONO, font_size=30, color=C_RED).move_to([0, -0.5, 0])
        self.play(FadeIn(err, scale=1.3), run_time=0.5)
        self.wait_key("调大")
        fix = VGroup(Text("sys.setrecursionlimit(10**6)", font=MONO, font_size=24, color=C_GREEN),
                     T("或者改用显式栈", 26, C_GREEN)).arrange(DOWN, buff=0.25).move_to([0, -1.8, 0])
        self.play(FadeIn(fix[0], shift=UP * 0.2), run_time=0.6)
        self.wait_key("显式栈")
        self.play(FadeIn(fix[1], shift=UP * 0.2), run_time=0.6)
        self.hold()
        self.play(FadeOut(VGroup(dots, links, more, cap, depth_lab, num, err, fix)), run_time=0.6)

    # ---------------------------------------------------------------- 回顾
    def recap_beat(self):
        self.beat("recap")
        cards = VGroup()
        for head, lines, col in (("拓扑序", ["进入染灰，结束染黑", "结束顺序倒过来"], C_GREEN),
                                 ("判环", ["撞上灰点 → 有环", "栈上那一段就是环"], C_RED)):
            box = RoundedRectangle(corner_radius=0.2, width=5.2, height=2.4, stroke_color=col, stroke_width=3)
            box.set_fill(col, 0.06)
            body = VGroup(T(head, 32, col), *[T(s, 26) for s in lines]).arrange(DOWN, buff=0.25).move_to(box)
            cards.add(VGroup(box, body))
        cards.arrange(RIGHT, buff=0.7).move_to([0, 0.2, 0])
        self.play(FadeIn(cards[0], shift=UP * 0.2), run_time=0.8)
        self.wait_key("撞上灰点")
        self.play(FadeIn(cards[1], shift=UP * 0.2), run_time=0.8)
        self.wait_key("复杂度")
        cplx = MathTex(r"O(V+E)", color=C_YELLOW).scale(1.2).move_to([0, 2.6, 0])
        self.play(Write(cplx), run_time=0.8)
        self.hold(0.2)
        src = T("数据结构与算法（B）2026fall · 第 7 周 图 4.5 节 · 2026spring 图讲义 三、1.2 节", 20, C_GREY)
        src.to_edge(DOWN, buff=0.2)
        self.clear_subs()
        self.play(FadeIn(src), run_time=0.6)
        self.wait(1.5)
