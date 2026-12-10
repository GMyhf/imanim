"""红黑树：用颜色换平衡（3B1B 风格）。

由 make.py 驱动，时间轴约定见 cs101/cinematic/cine.py。图 11.20 插入 4 与顺序插入 1..15 的每一帧都是 rbtreedata 的快照
（按原书两条插入规则补写；test_rbtree.py 与 CLRS 旋转写法逐次对撞、检查三条颜色约束）。
树的画法沿用 trav_scene.TreeView（横坐标 = 中序名次），结点按颜色填充。
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rbtreedata as R  # noqa: E402
from cine import *  # noqa: E402,F403
from trav_scene import TreeView  # noqa: E402

F = R.film()
BLACK_FILL = "#2b303c"


class RBView(TreeView):
    def __init__(self, shape, root, colors, **kw):
        self.col = dict(colors)
        super().__init__(shape, root, **kw)

    def make_node(self, k):
        red = self.col.get(k, "R") == "R"
        c = Circle(self.r, stroke_color=C_RED if red else WHITE, stroke_width=3)
        c.set_fill(C_RED if red else BLACK_FILL, 0.9 if red else 1)
        return VGroup(c, T(self.text(k), self.size))

    def _edge(self, k):
        """没有父边时返回透明的极短线而不是空 VMobject：旧根旋转成孩子时，空 VMobject.become(Line) 每帧会多套一层
        子对象，几十帧后递归溢出。始终是 Line，become 只换点。"""
        e = super()._edge(k)
        if not len(e.points):
            c = self.nodes[k].get_center() if k in self.nodes else ORIGIN
            return Line(c, c + RIGHT * 1e-3, stroke_width=0, stroke_opacity=0)
        return e

    def paint(self, colors):
        """换色动画只改颜色、不碰坐标：可以和 relayout 的平移放进同一次 play（要排在平移动画之后）。"""
        anims = []
        for k, c in colors.items():
            if k in self.nodes and self.col.get(k) != c:
                red = c == "R"
                circ = self.nodes[k][0]
                f0, s0, o0 = circ.get_fill_color(), circ.get_stroke_color(), circ.get_fill_opacity()
                f1, s1, o1 = ManimColor(C_RED if red else BLACK_FILL), ManimColor(C_RED if red else WHITE), \
                    (0.9 if red else 1)

                def upd(m, a, f0=f0, f1=f1, s0=s0, s1=s1, o0=o0, o1=o1):
                    m.set_fill(interpolate_color(f0, f1, a), o0 + (o1 - o0) * a)
                    m.set_stroke(interpolate_color(s0, s1, a))
                anims.append(UpdateFromAlphaFunc(circ, upd))
        self.col.update(colors)
        return anims

    def nils(self, side=0.22):
        out = VGroup()
        for k, (l, r) in self.shape.items():
            for j, ch in enumerate((l, r)):
                if ch is None and k in self.nodes:
                    p = self.nodes[k].get_center() + np.array([(-1 if j == 0 else 1) * self.dx * 0.42, -self.dy * 0.8, 0])
                    sq = Square(side, stroke_color=C_GREY, stroke_width=1.5).set_fill("#111318", 1).move_to(p)
                    ln = Line(self.nodes[k].get_center(), p, buff=self.r, stroke_color=C_GREY, stroke_width=1.5)
                    out.add(VGroup(ln, sq))
        return out


class RBTreeLesson(Lesson):
    def construct(self):
        for b in ("title", "rules", "height", "insert", "case2", "case1", "demo", "seq", "recap"):
            getattr(self, f"{b}_beat")()
        self.finish()

    def cue_start(self, key, default=None):
        return next((c["start"] for c in self.cue_times() if key in c["text"]), default)

    def wait_cue(self, key):
        t = self.cue_start(key)
        if t is not None:
            self.wait_until(t)

    # ---------------------------------------------------------------- 片头：顺序插入退化成链
    def title_beat(self):
        self.beat("title")
        shape = {None: 1, **{k: (None, k + 1 if k < R.SEQ_N else None) for k in range(1, R.SEQ_N + 1)}}
        chain = TreeView(shape, 1, dx=0.34, dy=0.36, top=2.9, cx=-3.6, r=0.15, size=13, show=())
        self.add(chain)
        self.wait_cue("二叉搜索树怕的是")
        for k in range(1, R.SEQ_N + 1):
            n = chain.add_node(k, chain.pos0[k])
            self.play(GrowFromCenter(n), run_time=0.12)
        lv = T(f"{F['seq_bst_height']} 层", 30, C_RED).move_to([-5.6, -1.6, 0])
        self.play(FadeIn(lv), run_time=0.4)
        self.wait_cue("AVL")
        avl = T("AVL：每个结点左右高度差 ≤ 1", 28).move_to([2.6, 1.4, 0])
        self.play(FadeIn(avl), run_time=0.6)
        self.wait_cue("红黑树把条件放宽")
        rb = T("红黑树：给每个结点涂一种颜色", 28, C_RED).move_to([2.6, 0.5, 0])
        dots = VGroup(Circle(0.3).set_fill(C_RED, 0.9).set_stroke(C_RED, 3),
                      Circle(0.3).set_fill(BLACK_FILL, 1).set_stroke(WHITE, 3)).arrange(RIGHT, buff=0.4)
        dots.move_to([2.6, -0.6, 0])
        self.play(FadeIn(rb), GrowFromCenter(dots[0]), GrowFromCenter(dots[1]), run_time=0.8)
        self.wait(max(0.1, self.left() - 0.6))
        chain.freeze()
        self.play(FadeOut(VGroup(chain, lv, avl, rb, dots)), run_time=0.6)

    # ---------------------------------------------------------------- 三条约束
    def rules_beat(self):
        self.beat("rules")
        tree = RBView(F["fig_shape"], 11, F["fig_color"], dx=0.62, dy=0.95, top=2.6, cx=-3.0, r=0.27, size=22)
        nils = tree.nils()
        self.play(FadeIn(tree), run_time=0.8)
        rules = VGroup(T("① 根是黑的", 28), T("② 红结点不能有红孩子", 28), T("③ 任一结点到每个空叶，黑结点数相同", 26))
        rules.arrange(DOWN, aligned_edge=LEFT, buff=0.35).move_to([3.4, 1.6, 0])
        self.wait_cue("第一")
        self.play(FadeIn(rules[0]), Indicate(tree.nodes[11], color=WHITE), run_time=0.7)
        self.wait_cue("第二")
        reds = [k for k, c in F["fig_color"].items() if c == "R"]
        self.play(FadeIn(rules[1]), *[Indicate(tree.nodes[k], color=C_RED) for k in reds], run_time=0.8)
        self.wait_cue("第三")
        self.play(FadeIn(rules[2]), run_time=0.6)
        self.wait_cue("小方块就是空叶")
        self.play(FadeIn(nils), run_time=0.8)
        # 两条路径数黑结点：11→2→1→空，11→14→15→空
        paths = [[11, 2, 1], [11, 14, 15], [11, 2, 7, 5]]
        cnt = VGroup()
        for i, p in enumerate(paths):
            ring = VGroup(*[tree.ring(k, C_YELLOW, 4) for k in p])
            b = sum(F["fig_color"][k] == "B" for k in p)
            t = T(" → ".join(map(str, p)) + f" → 空：黑 {b} 个", 24, C_YELLOW).move_to([3.4, -0.4 - 0.5 * i, 0])
            self.play(Create(ring), FadeIn(t), run_time=0.6)
            self.play(FadeOut(ring), run_time=0.3)
            cnt.add(t)
        self.wait(max(0.1, self.left() - 0.5))
        tree.freeze()
        self.play(FadeOut(VGroup(tree, nils, rules, cnt)), run_time=0.6)

    # ---------------------------------------------------------------- 为什么平衡：最长 ≤ 2 × 最短
    def height_beat(self):
        self.beat("height")

        def column(cols, x):
            g = VGroup()
            for i, c in enumerate(cols):
                red = c == "R"
                g.add(Circle(0.22).set_fill(C_RED if red else BLACK_FILL, 0.9 if red else 1)
                      .set_stroke(C_RED if red else WHITE, 3).move_to([x, 2.6 - 0.62 * i, 0]))
            return VGroup(*[Line(g[i].get_center(), g[i + 1].get_center(), buff=0.22, stroke_color=C_GREY)
                            for i in range(len(g) - 1)], g)
        short = column("BBB", -4.3)
        long_ = column("BRBRBR", -1.9)
        sl = T("最短：全黑", 24).move_to([-4.3, 0.7, 0])
        ll = T("最长：红黑相间", 24, C_RED).move_to([-1.9, -1.0, 0])
        self.wait_cue("最短的路径")
        self.play(FadeIn(short), FadeIn(sl), run_time=0.8)
        self.wait_cue("最长的路径")
        self.play(FadeIn(long_), FadeIn(ll), run_time=0.8)
        br = Brace(long_, RIGHT, color=C_YELLOW)
        bt = T("≤ 2 倍", 28, C_YELLOW).next_to(br, RIGHT, buff=0.15)
        self.play(GrowFromCenter(br), FadeIn(bt), run_time=0.7)
        self.wait_cue("由此可以证明")
        f = MathTex(r"h \le 2\log_2(n+1)", color=WHITE).scale(1.1).move_to([3.6, 1.0, 0])
        self.play(Write(f), run_time=1.0)
        self.wait_cue("查找、插入、删除")
        g = MathTex(r"O(\log n)", color=C_GREEN).scale(1.1).next_to(f, DOWN, buff=0.5)
        self.play(Write(g), run_time=0.7)
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(VGroup(short, long_, sl, ll, br, bt, f, g)), run_time=0.5)

    # ---------------------------------------------------------------- 插入：新结点着红，看叔父
    def insert_beat(self):
        self.beat("insert")
        shape = {None: "G", "G": ("P", "U"), "P": ("X", None), "U": (None, None), "X": (None, None)}
        cols = {"G": "B", "P": "B", "U": "R", "X": "R"}
        tree = RBView(shape, "G", cols, dx=1.2, dy=1.2, top=2.3, cx=-2.4, r=0.36, size=28, show=("G", "P", "U"))
        self.play(FadeIn(tree), run_time=0.6)
        self.wait_cue("新结点一律着红")
        x = tree.add_node("X", tree.pos0["X"])
        self.play(GrowFromCenter(x), run_time=0.6)
        t1 = T("新结点着红：黑结点数不变", 26, C_RED).move_to([3.4, 2.4, 0])
        self.play(FadeIn(t1), run_time=0.5)
        self.wait_cue("父结点是黑的")
        t2 = T("父黑：结束", 26, C_GREEN).move_to([3.4, 1.8, 0])
        self.play(FadeIn(t2), Indicate(tree.nodes["P"], color=WHITE), run_time=0.6)
        self.wait_cue("麻烦的是父结点也是红的")
        self.play(*tree.paint({"P": "R"}), run_time=0.6)
        t3 = T("父红：两个红连在一起", 26, C_RED).move_to([3.4, 1.2, 0])
        bad = Line(tree.nodes["P"].get_center(), tree.nodes["X"].get_center(), buff=0.36, stroke_color=C_YELLOW,
                   stroke_width=8)
        self.play(FadeIn(t3), Create(bad), run_time=0.6)
        self.wait_cue("这时要看叔父")
        ring = tree.ring("U", C_YELLOW)
        t4 = T("看叔父 U：父结点的兄弟", 26, C_YELLOW).move_to([3.4, 0.6, 0])
        self.play(Create(ring), FadeIn(t4), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.5))
        self.ins = (tree, VGroup(t1, t2, t3, t4, ring), bad)

    # ---------------------------------------------------------------- 情况 2：叔父红，换色上推
    def case2_beat(self):
        self.beat("case2")
        tree, texts, bad = self.ins
        self.play(FadeOut(texts), run_time=0.4)
        head = T("叔父红：只换颜色", 30, C_YELLOW).move_to([3.4, 2.6, 0])
        self.play(FadeIn(head), run_time=0.4)
        self.wait_cue("父和叔父改黑")
        self.play(*tree.paint({"P": "B", "U": "B"}), FadeOut(bad), run_time=0.8)
        self.play(*tree.paint({"G": "R"}), run_time=0.6)
        ok = T("G 以下每条路径黑数不变", 24).move_to([3.4, 1.9, 0])
        self.play(FadeIn(ok), run_time=0.5)
        self.wait_cue("可祖父变红以后")
        up = Arrow(tree.nodes["G"].get_top() + UP * 0.1, tree.nodes["G"].get_top() + UP * 1.0, buff=0,
                   stroke_color=C_RED, stroke_width=5)
        ut = T("G 当作新的 X，继续往上", 24, C_RED).move_to([3.4, 1.2, 0])
        self.play(GrowArrow(up), FadeIn(ut), run_time=0.7)
        self.wait_cue("一路推到根")
        rt = T("到根：涂回黑，树的黑高 +1", 24, C_GREY).move_to([3.4, 0.5, 0])
        self.play(FadeIn(rt), *tree.paint({"G": "B"}), run_time=0.7)
        self.wait(max(0.1, self.left() - 0.5))
        tree.freeze()
        self.play(FadeOut(VGroup(tree, head, ok, up, ut, rt)), run_time=0.5)

    # ---------------------------------------------------------------- 情况 1：叔父黑，三个数取中间
    def case1_beat(self):
        self.beat("case1")
        head = T("叔父黑：取中位数重构", 30, C_YELLOW).move_to([0, 3.2, 0])
        self.play(FadeIn(head), run_time=0.4)
        forms = {"LL": {None: 6, 6: (4, None), 4: (2, None), 2: (None, None)},
                 "LR": {None: 6, 6: (2, None), 2: (None, 4), 4: (None, None)},
                 "RL": {None: 2, 2: (None, 6), 6: (4, None), 4: (None, None)},
                 "RR": {None: 2, 2: (None, 4), 4: (None, 6), 6: (None, None)}}
        trees, labs = [], VGroup()
        for i, (name, sh) in enumerate(forms.items()):
            cx = -4.8 + 3.2 * i
            cols = {k: "R" for k in (2, 4, 6)}
            cols[sh[None]] = "B"
            t = RBView(sh, sh[None], cols, dx=0.62, dy=0.75, top=2.1, cx=cx, r=0.26, size=22)
            trees.append(t)
            labs.add(T(name, 24, C_GREY).move_to([cx, -0.6, 0]))
        self.wait_cue("取这两个红结点和祖父")
        self.play(*[FadeIn(t) for t in trees], FadeIn(labs), run_time=1.0)
        self.wait_cue("中位数提上来")
        final = {None: 4, 4: (2, 6), 2: (None, None), 6: (None, None)}
        anims = []
        for t in trees:
            anims += t.relayout(final)
            anims += t.paint({4: "B", 2: "R", 6: "R"})
        self.play(*anims, run_time=1.4)
        self.wait_cue("原书画了")
        same = T("四种形状，结果都是：4 在上着黑，2 和 6 在下着红", 26, C_TEAL).move_to([0, -1.4, 0])
        self.play(FadeIn(same), run_time=0.6)
        self.wait_cue("做完这一次")
        done = T("黑高不变 → 冲突彻底解决，不再往上", 26, C_GREEN).move_to([0, -2.1, 0])
        self.play(FadeIn(done), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.5))
        for t in trees:
            t.freeze()
        self.play(FadeOut(VGroup(head, labs, same, done, *trees)), run_time=0.5)

    # ---------------------------------------------------------------- 原书图 11.20：插入 4
    def demo_beat(self):
        self.beat("demo")
        cap = T("原书图 11.20　插入 4", 24, C_GREY).move_to([-4.9, 3.35, 0])
        tree = RBView(F["fig_shape"], 11, F["fig_color"], dx=0.78, dy=0.95, top=2.5, cx=-1.6, r=0.3, size=24)
        self.play(FadeIn(cap), FadeIn(tree), run_time=0.8)
        tag = None

        def say(s, col):
            nonlocal tag
            t = T(s, 26, col).move_to([4.1, 2.6, 0])
            self.play(FadeIn(t) if tag is None else Transform(tag, t), run_time=0.4)
            tag = tag or t
        for kind, info, shape, colors in F["ins4"]:
            if kind == "insert":
                k = info["key"]
                tree.col[k] = "R"
                pos = tree.layout(shape, shape[None])
                n = tree.add_node(k, pos[k])
                self.play(GrowFromCenter(n), *tree.relayout(shape), run_time=0.8)
                self.wait_cue("五是红的")
                say("4 和父结点 5 都红：冲突", C_RED)
            elif kind == "recolor":
                self.wait_cue("叔父八也是红的")
                ring = tree.ring(info["uncle"], C_YELLOW)
                self.play(Create(ring), run_time=0.4)
                say("叔父 8 红 → 换色", C_YELLOW)
                self.play(FadeOut(ring), *tree.paint(colors), run_time=0.9)
                self.wait_cue("可七的父结点")
                say("7 和父结点 2 又都红", C_RED)
                self.play(Indicate(tree.nodes[7], color=C_RED), Indicate(tree.nodes[2], color=C_RED), run_time=0.8)
            elif kind == "restructure":
                self.wait_cue("十四是黑的")
                ring = tree.ring(14, C_YELLOW)
                self.play(Create(ring), run_time=0.4)
                a, b, c = info["trio"]
                say(f"叔父 14 黑 → {a}、{b}、{c} 取中位数 {b}", C_YELLOW)
                trio = VGroup(*[tree.ring(k, C_TEAL) for k in (a, b, c)])
                self.play(FadeOut(ring), Create(trio), run_time=0.6)
                self.wait_cue("七提上来")
                self.play(FadeOut(trio), *tree.relayout(shape), *tree.paint(colors), run_time=1.6)
        self.wait_cue("三条约束全部恢复")
        say("三条约束全部恢复", C_GREEN)
        self.wait(max(0.1, self.left() - 0.5))
        tree.freeze()
        self.play(FadeOut(VGroup(tree, cap, tag)), run_time=0.5)

    # ---------------------------------------------------------------- 顺序插入 1..15
    def seq_beat(self):
        self.beat("seq")
        steps = F["seq"]
        chain = {None: 1, **{k: (None, k + 1 if k < R.SEQ_N else None) for k in range(1, R.SEQ_N + 1)}}
        left = TreeView(chain, 1, dx=0.2, dy=0.36, top=2.9, cx=-5.4, r=0.13, size=12)
        ll = T(f"二叉搜索树：{F['seq_bst_height']} 层", 24, C_RED).move_to([-5.0, -2.6, 0])
        self.play(FadeIn(left), FadeIn(ll), run_time=0.7)
        first = steps[0]
        tree = RBView(first["shape"], 1, first["color"], dx=0.52, dy=0.85, top=2.6, cx=1.6, r=0.22, size=18, show=())
        self.add(tree)
        rc = Integer(0, color=C_YELLOW).scale(0.7)
        cc = Integer(0, color=C_TEAL).scale(0.7)
        rl = VGroup(T("重构", 24, C_YELLOW), rc).arrange(RIGHT, buff=0.15).move_to([5.3, 3.3, 0])
        cl = VGroup(T("换色", 24, C_TEAL), cc).arrange(RIGHT, buff=0.15).move_to([5.3, 2.8, 0])
        self.play(FadeIn(rl), FadeIn(cl), run_time=0.4)
        budget = self.cue_start("一共重构了", self.now + 16) - self.now - 0.5
        step = max(0.35, min(1.1, budget / len(steps) / 2))
        nr = nc = 0
        for st in steps:
            k = st["key"]
            ins = next(e for e in st["log"] if e[0] == "insert")
            tree.col[k] = "R"
            pos = tree.layout(ins[2], ins[2][None])
            n = tree.add_node(k, pos[k])
            self.play(GrowFromCenter(n), *tree.relayout(ins[2]), run_time=step)
            for kind, info, shape, colors in st["log"][1:]:
                nr += kind == "restructure"
                nc += kind == "recolor"
                self.play(*tree.relayout(shape), *tree.paint(colors), rc.animate.set_value(nr),
                          cc.animate.set_value(nc), run_time=step)
        self.wait_cue("树只有六层")
        hl = T(f"红黑树：{F['seq_height']} 层（上界 {F['seq_bound']:.0f} 层）", 26, C_GREEN).move_to([1.6, -2.6, 0])
        self.play(FadeIn(hl), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.5))
        tree.freeze()
        left.freeze()
        self.play(FadeOut(VGroup(left, ll, tree, rl, cl, hl)), run_time=0.6)

    # ---------------------------------------------------------------- 收束：两种成本模型
    def recap_beat(self):
        self.beat("recap")
        a = VGroup(T("红黑树", 34, C_RED), T("最长路径 ≤ 2 × 最短", 26), T("叔父红换色，叔父黑重构", 26),
                   T("每步只碰几个结点 → 内存", 26, C_YELLOW)).arrange(DOWN, buff=0.3).move_to([-3.4, 1.0, 0])
        b = VGroup(T("B+ 树", 34, C_GREEN), T("一个结点一整页", 26), T("扇出几百，树只有三层", 26),
                   T("读一页远贵于比较 → 外存", 26, C_YELLOW)).arrange(DOWN, buff=0.3).move_to([3.4, 1.0, 0])
        self.play(FadeIn(a, shift=RIGHT * 0.2), run_time=1.0)
        self.wait_cue("而磁盘上")
        self.play(FadeIn(b, shift=LEFT * 0.2), run_time=1.0)
        self.wait_cue("两种树")
        fin = T("两种树，两种成本模型", 32, C_TEAL).move_to([0, -2.2, 0])
        self.play(Write(fin), run_time=1.0)
        self.wait(max(0.1, self.left()))
        self.play(FadeOut(VGroup(a, b, fin)), run_time=0.7)


del math
