"""无向图判环：并查集与 parent 指针（3B1B 风格）。

由 cs201/cinematic/make.py 驱动，时间轴约定见 cs101/cinematic/cine.py。并查集逐条加边的 find 路径、路径减半、
parent 数组，DFS 的进入 / 看邻居（树边、父结点、成环）事件都来自 ucycledata（讲义 4.4 节原样插桩；
test_ucycle.py 对撞讲义 print 输出、5 点全部简单图穷举、随机多重图）。
"""
from __future__ import annotations

import sys
from pathlib import Path

from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ucycledata as D  # noqa: E402
from cine import *  # noqa: E402,F403

# 左半边：0–1–2–4 围成四边形，3–4–5 是下方的三角形
POS = {0: (-5.6, 0.75), 1: (-4.5, 2.45), 2: (-2.3, 2.45), 4: (-2.3, 0.05), 3: (-4.4, -1.85), 5: (-0.9, -1.85)}
R = 0.38
SET_COLS = [C_BLUE, C_PURPLE, C_TEAL, C_GREEN]
C_VIS = "#3A3F4C"                      # DFS 已访问的填充


def p(i, pos=POS):
    return np.array([*pos[i], 0])


def make_node(label, at, col=WHITE):
    c = Circle(R, stroke_color=col, stroke_width=3).set_fill(BG, 1)
    return VGroup(c, MathTex(str(label), color=col).scale(0.8)).move_to(at)


def seg(a, b, color=C_GREY, width=3.5):
    d = (b - a) / np.linalg.norm(b - a)
    return Line(a + R * d, b - R * d, color=color, stroke_width=width)


def ptr(a, b, color=C_YELLOW):
    """父指针：从孩子 a 指向父结点 b。"""
    d = (b - a) / np.linalg.norm(b - a)
    return Arrow(a + R * d, b - R * d, buff=0.02, color=color, stroke_width=5, tip_length=0.22,
                 max_tip_length_to_length_ratio=0.3, max_stroke_width_to_length_ratio=12)


def mono(s, size=24, col=WHITE):
    return Text(s, font=MONO, font_size=size, color=col)


def card(text, w=0.9, h=0.48, col=WHITE, size=20):
    box = RoundedRectangle(corner_radius=0.08, width=w, height=h, stroke_color=col, stroke_width=2).set_fill(BG, 1)
    return VGroup(box, mono(text, size, col).move_to(box))


class UCycleLesson(Lesson):
    def construct(self):
        for b in ("title", "why", "uf_idea", "uf_run", "dfs_idea", "dfs_run", "forest", "pitfall", "compare", "recap"):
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

    # ---------------------------------------------------------------- 图
    def build_graph(self, faint=False):
        self.nodes = {i: make_node(i, p(i)) for i in range(D.N)}
        self.edges = {}
        for u, v in D.EDGES:
            e = seg(p(u), p(v))
            if faint:
                e.set_stroke(opacity=0.25)
            self.edges[(u, v)] = e
        return VGroup(*self.edges.values()), VGroup(*self.nodes.values())

    def edge(self, u, v):
        return self.edges[(u, v)] if (u, v) in self.edges else self.edges[(v, u)]

    # ---------------------------------------------------------------- 片头：绕一圈回到起点
    def title_beat(self):
        self.beat("title")
        pts = [np.array([2.0 * np.cos(a), 2.0 * np.sin(a) * 0.62 - 0.9, 0]) for a in np.linspace(PI / 2, PI / 2 + TAU, 6)[:-1]]
        ring = VGroup(*[Line(pts[k], pts[(k + 1) % 5], color=C_GREY, stroke_width=3.5) for k in range(5)])
        dots = VGroup(*[Dot(q, radius=0.13, color=WHITE) for q in pts])
        self.play(Create(ring), FadeIn(dots), run_time=1.0)
        self.wait_key("从一个点出发")
        walker = Dot(pts[0], radius=0.17, color=C_YELLOW)
        path = VMobject().set_points_as_corners([*pts, pts[0]])
        trail = TracedPath(walker.get_center, stroke_color=C_YELLOW, stroke_width=6)
        self.add(trail, walker)
        self.play(MoveAlongPath(walker, path), run_time=3.2, rate_func=linear)
        self.play(Flash(walker, color=C_YELLOW, flash_radius=0.4), run_time=0.6)
        title = T("无向图判环", 68).move_to([0, 2.3, 0])
        sub = T("并查集与 parent 指针", 32, C_YELLOW).next_to(title, DOWN, buff=0.25)
        self.wait_key("这一集")
        self.play(Write(title), FadeIn(sub, shift=UP * 0.2), run_time=1.2)
        self.hold()
        trail.clear_updaters()
        self.play(FadeOut(VGroup(ring, dots, walker, trail, title, sub)), run_time=0.6)

    # ---------------------------------------------------------------- 为什么要记 parent
    def why_beat(self):
        self.beat("why")
        a, b = make_node(0, [-2.2, 1.0, 0]), make_node(1, [2.2, 1.0, 0])
        e = seg(a.get_center(), b.get_center())
        self.play(FadeIn(a), FadeIn(b), Create(e), run_time=0.8)
        self.wait_key("存两次")
        adj = VGroup(mono("0: [1]", 28), mono("1: [0]", 28)).arrange(RIGHT, buff=1.6).move_to([0, -0.4, 0])
        self.play(FadeIn(adj[0], shift=UP * 0.2), run_time=0.5)
        self.wait_key("一的邻居")
        self.play(FadeIn(adj[1], shift=UP * 0.2), run_time=0.5)
        self.wait_key("照搬")
        self.play(a[0].animate.set_fill(C_VIS, 1).set_stroke(C_YELLOW), run_time=0.4)
        go = ptr(a.get_center(), b.get_center(), C_YELLOW)
        self.play(GrowArrow(go), b[0].animate.set_fill(C_VIS, 1).set_stroke(C_YELLOW), run_time=0.7)
        self.wait_key("回头看到零")
        back = ptr(b.get_center(), a.get_center(), C_RED).shift(DOWN * 0.32)
        wrong = T("0 已访问 → 有环？", 28, C_RED).move_to([0, -1.5, 0])
        cross = T("✗ 误判", 28, C_RED).next_to(wrong, RIGHT, buff=0.4)
        self.play(GrowArrow(back), FadeIn(wrong), run_time=0.8)
        self.play(FadeIn(cross, scale=1.4), run_time=0.4)
        self.wait_key("从谁那里来的")
        right = T("0 是来时的路：父结点", 28, C_GREEN).move_to([0, -2.3, 0])
        self.play(FadeIn(right, shift=UP * 0.2), back.animate.set_color(C_GREEN), run_time=0.8)
        self.hold()
        self.play(FadeOut(VGroup(a, b, e, adj, go, back, wrong, cross, right)), run_time=0.6)

    # ---------------------------------------------------------------- 并查集：思路与代码
    def uf_idea_beat(self):
        self.beat("uf_idea")
        code = Code(code_string=D.UF_SHOWN, language="python", formatter_style="monokai", background="window",
                    add_line_numbers=False, paragraph_config={"font": MONO, "font_size": 18})
        code.scale_to_fit_width(6.2).move_to([3.3, 0.2, 0])
        if code.height > 6.0:
            code.scale_to_fit_height(6.0).move_to([3.15, 0.2, 0])
        self.code = code
        self.play(FadeIn(code, shift=LEFT * 0.3), run_time=0.8)
        ln = code.code_lines
        edges, nodes = self.build_graph(faint=True)
        self.wait_key("自成一个集合")
        self.play(LaggedStart(*[FadeIn(nodes[i], scale=0.6) for i in range(D.N)], lag_ratio=0.1), run_time=1.2)
        self.hls = VGroup()

        def mark(lines, key, col):
            self.wait_key(key)
            hl = SurroundingRectangle(VGroup(*[ln[i] for i in lines]), color=col, buff=0.04, stroke_width=2)
            self.play(Create(hl), run_time=0.5)
            self.hls.add(hl)
        mark([13, 14], "逐条加边", C_YELLOW)
        mark([6, 9], "两端的根不同", C_GREEN)
        mark([7, 8], "早已同根", C_RED)
        mark([15], "绕成了环", C_RED)
        self.hold(0.8)
        self.play(FadeOut(VGroup(code, self.hls)), run_time=0.6)
        self.play(FadeIn(edges), run_time=0.4)

    # ---------------------------------------------------------------- 并查集：逐条加边
    def uf_run_beat(self):
        self.beat("uf_run")
        cnt = T(f"{D.N} 个点、{len(D.EDGES)} 条边", 24, C_GREY).move_to([-3.3, -2.75, 0])
        self.play(FadeIn(cnt), run_time=0.5)
        x0, dx = 1.45, 0.86
        idx = VGroup(*[MathTex(str(i), color=C_GREY).scale(0.6).move_to([x0 + dx * i, 2.75, 0]) for i in range(D.N)])
        lab = mono("parent", 22, C_GREY).move_to([0.4, 2.15, 0])
        cells = VGroup(*[card(str(i), w=0.76, h=0.56, size=24).move_to([x0 + dx * i, 2.15, 0]) for i in range(D.N)])
        chips = VGroup(*[card(f"{u}–{v}", w=0.78, h=0.46, col=C_GREY, size=19) for u, v in D.EDGES])
        chips.arrange(RIGHT, buff=0.1).move_to([3.6, 1.05, 0])
        elab = T("边表", 20, C_GREY).next_to(chips, UP, buff=0.12).align_to(chips, LEFT)
        self.play(FadeIn(idx), FadeIn(lab), FadeIn(cells), FadeIn(chips), FadeIn(elab), run_time=0.8)
        parent = list(range(D.N))
        colors: dict[int, str] = {}
        palette = iter(SET_COLS)
        status = VGroup()

        def set_status(*lines):
            nonlocal status
            new = VGroup(*lines).arrange(DOWN, buff=0.22, aligned_edge=LEFT).move_to([3.6, -0.75, 0])
            self.play(FadeOut(status), FadeIn(new, shift=UP * 0.15), run_time=0.35)
            status = new

        def set_cell(i, val, col=C_YELLOW, rt=0.45):
            nc = card(str(val), w=0.76, h=0.56, size=24, col=col).move_to(cells[i])
            self.play(Transform(cells[i], nc), run_time=rt)

        def recolor_anims():
            def root(x):
                while parent[x] != x:
                    x = parent[x]
                return x
            return [self.nodes[i][0].animate.set_stroke(colors[root(i)], 3.5).set_fill(colors[root(i)], 0.28)
                    for i in range(D.N) if root(i) in colors]

        keys = ["零并到一", "一并到二", "三并到四", "五并到四", "第五条边二四", "第六条边零四"]
        for ev, key in zip(D.UF_EV, keys):
            k, (u, v) = ev["k"], ev["e"]
            self.wait_key(key)
            e = self.edge(u, v)
            if ev["cycle"]:
                self.play(chips[k][0].animate.set_stroke(C_YELLOW, 3), e.animate.set_stroke(C_YELLOW, 6, opacity=1),
                          run_time=0.35)
                break
            ra, rb = ev["ra"], ev["rb"]
            parent[ra] = rb
            if rb not in colors:
                colors[rb] = colors.pop(ra) if ra in colors else next(palette)
            else:
                colors.pop(ra, None)
            col = colors[rb]
            new = VGroup(mono(f"find({u}) = {ra}   find({v}) = {rb}", 22),
                         VGroup(T("根不同 → 合并", 22, C_GREEN), mono(f"parent[{ra}] = {rb}", 22, C_GREEN)).arrange(RIGHT, buff=0.3))
            new.arrange(DOWN, buff=0.22, aligned_edge=LEFT).move_to([3.6, -0.75, 0])
            nc = card(str(rb), w=0.76, h=0.56, size=24, col=col).move_to(cells[ra])
            self.play(chips[k][0].animate.set_stroke(col, 2.5), e.animate.set_stroke(col, 4.5, opacity=1),
                      Transform(cells[ra], nc), FadeOut(status), FadeIn(new), *recolor_anims(), run_time=0.7)
            status = new
        # 第六条边：0–4，路径减半后同根
        ev = D.UF_EV[D.CYCLE_EDGE_K]
        chain = [0]
        while parent[chain[-1]] != chain[-1]:
            chain.append(parent[chain[-1]])
        self.wait_key("父指针链")
        set_status(VGroup(mono("find(0)：", 22), mono(" → ".join(map(str, chain)), 22, C_YELLOW)).arrange(RIGHT, buff=0.1))
        hops = VGroup(*[ptr(p(a), p(b), C_YELLOW) for a, b in zip(chain, chain[1:])])
        self.play(LaggedStart(*[GrowArrow(h) for h in hops], lag_ratio=0.4), run_time=1.2)
        x, old, new = ev["halve"][0]
        self.wait_key("路径减半")
        jump = ptr(p(x), p(new), C_TEAL)
        half = VGroup(T("路径减半", 22, C_TEAL), mono(f"parent[{x}]: {old} → {new}", 22, C_TEAL)).arrange(RIGHT, buff=0.3)
        half.next_to(status, DOWN, buff=0.25).align_to(status, LEFT)
        self.play(Create(jump), FadeOut(hops[0]), FadeIn(half), run_time=0.9)
        parent[x] = new
        set_cell(x, new, col=C_TEAL)
        self.wait_key("四的根就是自己")
        same = VGroup(mono(f"find(0) = {ev['ra']}   find(4) = {ev['rb']}", 22),
                      T("同根 → 这条边成环", 24, C_RED)).arrange(DOWN, buff=0.2, aligned_edge=LEFT)
        same.next_to(half, DOWN, buff=0.25).align_to(half, LEFT)
        e = self.edge(0, 4)
        k = D.CYCLE_EDGE_K
        self.play(FadeIn(same), e.animate.set_stroke(C_RED, 7), chips[k][0].animate.set_stroke(C_RED, 3), run_time=0.8)
        ring = [(0, 1), (1, 2), (2, 4), (0, 4)]
        self.play(*[self.edge(a, b).animate.set_stroke(C_RED, 6) for a, b in ring],
                  Flash(self.nodes[0], color=C_RED), run_time=0.8)
        ret = mono("return True", 26, C_RED).move_to([3.6, -2.65, 0])
        self.wait_key("返回真")
        self.play(FadeIn(ret, scale=1.2), run_time=0.5)
        self.hold()
        self.play(FadeOut(VGroup(idx, lab, cells, chips, elab, status, half, same, ret, hops[1:], jump, cnt)), run_time=0.6)
        # 图复原：白点、灰边，留给 DFS
        self.play(*[n[0].animate.set_stroke(WHITE, 3).set_fill(BG, 1) for n in self.nodes.values()],
                  *[e.animate.set_stroke(C_GREY, 3.5, opacity=1) for e in self.edges.values()], run_time=0.6)

    # ---------------------------------------------------------------- DFS + parent：代码
    def dfs_idea_beat(self):
        self.beat("dfs_idea")
        code = Code(code_string=D.DFS_SHOWN, language="python", formatter_style="monokai", background="window",
                    add_line_numbers=False, paragraph_config={"font": MONO, "font_size": 18})
        code.scale_to_fit_width(6.3).move_to([3.25, 0.3, 0])
        if code.height > 6.0:
            code.scale_to_fit_height(6.0).move_to([3.25, 0.3, 0])
        self.play(FadeIn(code, shift=LEFT * 0.3), run_time=0.8)
        ln = code.code_lines
        hls = VGroup()

        def mark(lines, key, col):
            self.wait_key(key)
            hl = SurroundingRectangle(VGroup(*[ln[i] for i in lines]), color=col, buff=0.04, stroke_width=2)
            self.play(Create(hl), run_time=0.5)
            hls.add(hl)
        mark([0], "把父结点一起传", C_YELLOW)
        mark([3, 4], "就递归进去", C_GREEN)
        mark([6], "刚走过的边", C_GREY)
        mark([7], "这就是环", C_RED)
        self.hold(0.8)
        self.play(FadeOut(VGroup(code, hls)), run_time=0.6)

    # ---------------------------------------------------------------- DFS + parent：跑一遍
    def dfs_run_beat(self):
        self.beat("dfs_run")
        head = T("递归栈", 24, C_GREY).move_to([3.4, 1.6, 0])
        self.play(FadeIn(head), run_time=0.4)
        frames, ptrs = [], {}
        note = VGroup()

        def frame_at(k):
            return np.array([3.4, -2.35 + 0.62 * k, 0])

        def say(*lines, col=WHITE):
            nonlocal note
            new = VGroup(*lines).arrange(DOWN, buff=0.15).move_to([3.4, 2.65, 0])
            self.play(FadeOut(note), FadeIn(new), run_time=0.3)
            note = new

        keys = {0: ("从零出发", 0), 1: ("走到一", 0), 2: ("二、四", 0), 4: ("二、四", 0.6),
                3: ("四先去三", 0), 5: ("三再去五", 0)}
        looks_par = {(5, 3): "五看到三"}
        for e in D.DFS_EV:
            if e[0] == "enter":
                _, u, par = e
                key, extra = keys[u]
                self.wait_key(key, extra)
                f = card(f"dfs({u}, {par})", w=2.1, h=0.5, col=C_YELLOW, size=20).move_to(frame_at(len(frames)))
                anims = [self.nodes[u][0].animate.set_fill(C_VIS, 1).set_stroke(C_YELLOW, 3.5), FadeIn(f, shift=UP * 0.2)]
                if par >= 0:
                    ar = ptr(p(u), p(par))
                    ptrs[u] = ar
                    anims += [GrowArrow(ar), self.edge(u, par).animate.set_stroke(opacity=0.0)]
                    if frames:
                        anims.append(frames[-1][0].animate.set_stroke(C_GREY))
                frames.append(f)
                self.play(*anims, run_time=0.5)
            elif e[0] == "look" and e[3] == "parent":
                _, u, v, _ = e
                if (u, v) in looks_par:
                    self.wait_key(looks_par[(u, v)])
                    say(mono(f"{u} 看 {v}", 22), T("是父结点：放过", 22, C_GREY))
                    self.play(Indicate(ptrs[u], color=WHITE, scale_factor=1.15), run_time=0.6)
            elif e[0] == "look" and e[3] == "cycle":
                _, u, v, _ = e
                self.wait_key("再看到四")
                say(mono(f"{u} 看 {v}", 22), T(f"访问过，又不是父结点 {D.DFS_PAR[u]}", 22, C_RED))
                bad = self.edge(u, v)
                self.play(bad.animate.set_stroke(C_RED, 7), Flash(self.nodes[v], color=C_RED), run_time=0.7)
        self.wait_key("顺着父指针")
        cyc = D.DFS_CYCLE                        # [5, 3, 4]
        self.play(*[ptrs[x].animate.set_color(C_RED) for x in cyc[:-1]],
                  *[frames[-1 - k][0].animate.set_stroke(C_RED, 3) for k in range(len(cyc))], run_time=0.9)
        ring = T("环：" + " → ".join(map(str, cyc + [cyc[0]])), 24, C_RED)
        say(ring)
        self.wait_key("它和并查集")
        uf = [(0, 1), (1, 2), (2, 4), (0, 4)]
        def dashed(a, b):
            d = (p(b) - p(a)) / np.linalg.norm(p(b) - p(a))
            nrm = np.array([-d[1], d[0], 0]) * 0.13
            return DashedLine(p(a) + R * d + nrm, p(b) - R * d + nrm, dash_length=0.12, color=C_BLUE, stroke_width=4)
        other = VGroup(*[dashed(a, b) for a, b in uf])
        tag = VGroup(T("DFS 找到：" + " → ".join(map(str, cyc + [cyc[0]])), 22, C_RED),
                     T("并查集找到：0 → 1 → 2 → 4 → 0", 22, C_BLUE)).arrange(DOWN, buff=0.12)
        tag.move_to([3.4, 2.65, 0])
        self.play(Create(other), FadeOut(note), FadeIn(tag), run_time=1.0)
        note = tag
        self.wait_key("答案相同")
        self.play(Indicate(tag, color=C_YELLOW, scale_factor=1.05), run_time=0.6)
        self.hold()
        self.play(FadeOut(VGroup(*self.nodes.values(), *self.edges.values(), *ptrs.values(), *frames, head, note,
                                 other)), run_time=0.6)

    # ---------------------------------------------------------------- 森林与外层循环
    def forest_beat(self):
        self.beat("forest")
        line = mono("for u in graph:   # 每一块都起一次", 24, C_GREY).move_to([0, 2.8, 0])
        self.play(FadeIn(line), run_time=0.5)
        fp = {0: (-3.6, 1.35), 1: (-1.8, 1.35), 2: (0.0, 1.35), 3: (2.6, 1.35)}
        nodes = {i: make_node(i, p(i, fp)) for i in fp}
        es = VGroup(seg(p(0, fp), p(1, fp)), seg(p(1, fp), p(2, fp)))
        self.wait_key("讲义第二个例子")
        self.play(FadeIn(VGroup(*nodes.values())), Create(es), run_time=0.8)
        res, ev, par = D.dfs_trace(D.FOREST)
        starts = [e[1] for e in ev if e[0] == "start"]
        cols = [C_BLUE, C_GREEN]
        self.wait_key("两次搜索")
        tags = []
        for k, s in enumerate(starts):
            nxt = ev.index(("start", starts[k + 1])) if k + 1 < len(starts) else len(ev)
            comp = [e[1] for e in ev[ev.index(("start", s)):nxt] if e[0] == "enter"]
            tag = T(f"第 {k + 1} 次", 20, cols[k]).next_to(nodes[s], UP, buff=0.18)
            tags.append(tag)
            self.play(*[nodes[i][0].animate.set_stroke(cols[k], 3.5).set_fill(cols[k], 0.25) for i in comp],
                      FadeIn(tag), run_time=0.7)
        self.wait_key("返回假")
        ret = mono(f"return {res}", 26, C_GREEN).move_to([0, 0.2, 0])
        self.play(FadeIn(ret, scale=1.2), run_time=0.5)
        self.wait_key("就是森林")
        n, edges = len(D.FOREST), [(0, 1), (1, 2)]
        c = D.components(n, edges)
        f1 = VGroup(T("无环 ⇔ 森林：", 26, C_YELLOW), MathTex(r"E = V - C", color=C_YELLOW).scale(0.9)).arrange(RIGHT, buff=0.2)
        f1.move_to([0, -0.75, 0])
        self.play(FadeIn(f1, shift=UP * 0.2), run_time=0.7)
        self.wait_key("两条边")
        f2 = MathTex(rf"{len(edges)} = {n} - {c}", color=WHITE).scale(0.9).move_to([0, -1.45, 0])
        self.play(Write(f2), run_time=0.7)
        self.wait_key("例图七条边")
        E, V, C = len(D.EDGES), D.N, D.components(D.N, D.EDGES)
        f3 = VGroup(T("例图：", 24), MathTex(rf"{E} > {V} - {C} = {V - C}", color=C_RED).scale(0.9)).arrange(RIGHT, buff=0.15)
        f3.move_to([0, -2.15, 0])
        self.play(FadeIn(f3, shift=UP * 0.2), run_time=0.7)
        self.wait_key("两个独立的环")
        f4 = T(f"多出 {D.extra_edges()} 条 → {D.extra_edges()} 个独立的环", 24, C_RED).next_to(f3, RIGHT, buff=0.4)
        grp = VGroup(f3, f4)
        self.play(grp.animate.move_to([0, -2.15, 0]), FadeIn(f4), run_time=0.7)
        self.hold()
        self.play(FadeOut(VGroup(line, *nodes.values(), es, ret, f1, f2, f3, f4, *tags)), run_time=0.6)

    # ---------------------------------------------------------------- 重边与自环
    def pitfall_beat(self):
        self.beat("pitfall")
        a, b = make_node(0, [-4.8, 1.0, 0]), make_node(1, [-1.6, 1.0, 0])
        top = ArcBetweenPoints(a.get_center() + np.array([0.3, 0.25, 0]), b.get_center() + np.array([-0.3, 0.25, 0]),
                               angle=-0.6, color=C_GREY, stroke_width=3.5)
        bot = ArcBetweenPoints(a.get_center() + np.array([0.3, -0.25, 0]), b.get_center() + np.array([-0.3, -0.25, 0]),
                               angle=0.6, color=C_GREY, stroke_width=3.5)
        self.play(FadeIn(a), FadeIn(b), Create(top), Create(bot), run_time=0.8)
        g = D.graph_of([(0, 1), (0, 1)], 2)
        adj = VGroup(mono(f"0: {g[0]}", 24), mono(f"1: {g[1]}", 24)).arrange(RIGHT, buff=0.8).move_to([-3.2, -0.55, 0])
        self.play(FadeIn(adj), run_time=0.5)
        self.wait_key("一两次看到零")
        self.play(a[0].animate.set_fill(C_VIS, 1).set_stroke(C_YELLOW), run_time=0.3)
        self.play(top.animate.set_color(C_YELLOW).set_stroke(width=5), b[0].animate.set_fill(C_VIS, 1).set_stroke(C_YELLOW),
                  run_time=0.5)
        skip = T("1 看 0：父结点，放过 ×2", 22, C_GREY).move_to([-3.2, -1.35, 0])
        self.play(FadeIn(skip), Indicate(top, color=WHITE), run_time=0.6)
        self.play(Indicate(bot, color=WHITE), run_time=0.6)
        self.wait_key("回到零")
        catch = T("回到 0 看到第二份 1：判出", 22, C_GREEN).move_to([-3.2, -2.05, 0])
        self.play(bot.animate.set_color(C_RED).set_stroke(width=6), FadeIn(catch), run_time=0.8)
        self.wait_key("邻接矩阵")
        mg = D.matrix_graph([(0, 1), (0, 1)], 2)
        mat = MathTex(r"\begin{bmatrix} 0 & 1 \\ 1 & 0 \end{bmatrix}", color=WHITE).scale(0.8).move_to([1.4, 1.6, 0])
        mtxt = VGroup(T("邻接矩阵：两条并成一条", 22, C_RED),
                      T(f"0: {mg[0]}  1: {mg[1]} → 漏判", 22, C_RED)).arrange(DOWN, buff=0.12, aligned_edge=LEFT)
        mtxt.next_to(mat, RIGHT, buff=0.35)
        self.play(FadeIn(mat), FadeIn(mtxt), run_time=0.8)
        self.wait_key("并查集直接读边")
        uf = VGroup(T("并查集读边表：", 22, C_BLUE), mono("(0,1) 合并   (0,1) 同根 → 成环", 20, C_BLUE)).arrange(
            DOWN, buff=0.12, aligned_edge=LEFT).move_to([3.0, 0.0, 0])
        self.play(FadeIn(uf, shift=UP * 0.2), run_time=0.7)
        self.wait_key("自环")
        s = make_node(0, [1.0, -1.7, 0])
        loop = CurvedArrow(s.get_center() + np.array([0.3, 0.25, 0]), s.get_center() + np.array([-0.3, 0.25, 0]),
                           angle=2.6 * PI / 2, color=C_GREEN, stroke_width=3.5, tip_length=0.16)
        stxt = VGroup(T("自环：看到自己", 22, C_GREEN), T("访问过、不是父结点 → 判对", 22, C_GREEN)).arrange(
            DOWN, buff=0.1, aligned_edge=LEFT).next_to(s, RIGHT, buff=0.35)
        self.play(FadeIn(s), Create(loop), FadeIn(stxt), run_time=0.8)
        self.hold()
        self.play(FadeOut(VGroup(a, b, top, bot, adj, skip, catch, mat, mtxt, uf, s, loop, stxt)), run_time=0.6)

    # ---------------------------------------------------------------- 怎么选
    def compare_beat(self):
        self.beat("compare")
        cards = VGroup()
        for head, lines, cx, col in (("并查集", ["边一条条动态加入", "克鲁斯卡尔判环", "不必建邻接表"], r"O(E\cdot\alpha(V))", C_BLUE),
                                     ("DFS + parent", ["图已存成邻接表", "静态图", "顺手得到搜索树"], r"O(V+E)", C_YELLOW)):
            box = RoundedRectangle(corner_radius=0.2, width=5.4, height=4.0, stroke_color=col, stroke_width=3)
            box.set_fill(col, 0.06)
            body = VGroup(T(head, 32, col), *[T(s, 24) for s in lines], MathTex(cx, color=col).scale(0.9))
            body.arrange(DOWN, buff=0.28).move_to(box)
            cards.add(VGroup(box, body))
        cards.arrange(RIGHT, buff=0.7).move_to([0, 0.0, 0])
        head = T("怎么选？", 36).move_to([0, 2.65, 0])
        self.play(FadeIn(head), run_time=0.5)
        self.wait_key("边一条条")
        self.play(FadeIn(cards[0], shift=UP * 0.2), run_time=0.8)
        self.wait_key("图已经存成")
        self.play(FadeIn(cards[1], shift=UP * 0.2), run_time=0.8)
        self.hold()
        self.play(FadeOut(VGroup(cards, head)), run_time=0.6)

    # ---------------------------------------------------------------- 回顾
    def recap_beat(self):
        self.beat("recap")
        head = T("无向图判环", 40).move_to([0, 2.5, 0])
        self.play(FadeIn(head), run_time=0.6)
        cards = VGroup()
        for name, rule, col in (("并查集", "两端同根 → 这条边成环", C_BLUE), ("深度优先", "见过、又不是来时的路 → 环", C_YELLOW)):
            box = RoundedRectangle(corner_radius=0.2, width=5.6, height=2.0, stroke_color=col, stroke_width=3)
            box.set_fill(col, 0.06)
            body = VGroup(T(name, 32, col), T(rule, 26)).arrange(DOWN, buff=0.3).move_to(box)
            cards.add(VGroup(box, body))
        cards.arrange(RIGHT, buff=0.6).move_to([0, 0.2, 0])
        self.wait_key("并查集")
        self.play(FadeIn(cards[0], shift=UP * 0.2), run_time=0.8)
        self.wait_key("深度优先")
        self.play(FadeIn(cards[1], shift=UP * 0.2), run_time=0.8)
        self.wait(max(0.1, self.left() - 0.2))
        src = T("数据结构与算法（B）2026fall · 第 7 周 图 4.4 节 · 2026spring 图讲义 三、2.1 节", 20, C_GREY).to_edge(DOWN, buff=0.2)
        self.clear_subs()
        self.play(FadeIn(src), run_time=0.6)
        self.wait(1.5)
