"""AVL 删除与伸展树：两种保持矮的办法（3B1B 风格）。

由 make.py 驱动，时间轴约定见 cs101/cinematic/cine.py。删除、最瘦 AVL 树、伸展的每一帧都是 splaydata 的快照
（教材 modern.hpp 的 AvlTree / SplayTree 逐函数翻写并插桩；test_splay.py 对撞 C++ 测试断言、随机集合与上界）。
树的画法沿用 trav_scene.TreeView（横坐标 = 中序名次）。
"""
from __future__ import annotations

import sys
from pathlib import Path

from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).resolve().parent))
import splaydata as S  # noqa: E402
from cine import *  # noqa: E402,F403
from trav_scene import TreeView  # noqa: E402

F = S.film()


class SView(TreeView):
    def _edge(self, k):
        """没有父边时返回透明极短线：旧根转成孩子时，空 VMobject.become(Line) 每帧多套一层，最终递归溢出。"""
        e = super()._edge(k)
        if not len(e.points):
            c = self.nodes[k].get_center() if k in self.nodes else ORIGIN
            return Line(c, c + RIGHT * 1e-3, stroke_width=0, stroke_opacity=0)
        return e

    def tint(self, keys, color, opacity=0.35):
        """只改颜色不碰坐标（可与 relayout 同播，排在平移动画之后）。"""
        anims = []
        for k in keys:
            circ = self.nodes[k][0]
            s0, f0, o0 = circ.get_stroke_color(), circ.get_fill_color(), circ.get_fill_opacity()
            s1 = ManimColor(color)

            def upd(m, a, s0=s0, s1=s1, f0=f0, o0=o0):
                m.set_stroke(interpolate_color(s0, s1, a))
                m.set_fill(interpolate_color(f0, s1, a), o0 + (opacity - o0) * a)
            anims.append(UpdateFromAlphaFunc(circ, upd))
        return anims

    def pluck(self, scene, k):
        """把结点从树里拿掉并淡出（先脱离 VGroup，免得 FadeOut 拆散整组）。"""
        n = self.drop_node(k)
        self.remove(n)
        scene.add(n)
        return n


class DotView(SView):
    def make_node(self, k):
        return VGroup(Circle(self.r, stroke_color=C_TEAL, stroke_width=2).set_fill(C_TEAL, 0.5))


def bf_of(shape):
    h = {}

    def go(k):
        if k is None:
            return 0
        if k not in h:
            l_, r = shape[k]
            h[k] = 1 + max(go(l_), go(r))
        return h[k]
    return {k: go(shape[k][1]) - go(shape[k][0]) for k in shape if k is not None}


class SplayLesson(Lesson):
    def construct(self):
        for b in ("title", "seven", "delete", "thin", "splay", "chain", "deep", "amort", "compare"):
            getattr(self, f"{b}_beat")()
        self.finish()

    def cue_start(self, key, default=None):
        return next((c["start"] for c in self.cue_times() if key in c["text"]), default)

    def wait_cue(self, key):
        t = self.cue_start(key)
        if t is not None:
            self.wait_until(t)

    def bf_tags(self, tree, shape, keys=None, size=20):
        bf = bf_of(shape)
        g = VGroup()
        for k, v in bf.items():
            if keys is not None and k not in keys:
                continue
            col = C_RED if abs(v) > 1 else C_YELLOW
            s = f"{v:+d}" if v else "0"
            g.add(T(s.replace("-", "−"), size, col).next_to(tree.nodes[k], UR, buff=0.0))
        return g

    # ---------------------------------------------------------------- 片头：平衡因子
    def title_beat(self):
        self.beat("title")
        shape = F["thin_shapes"][4]
        tree = SView(shape, shape[None], dx=0.75, dy=1.0, top=2.4, cx=-3.2, r=0.3, size=24)
        self.play(Create(tree.edge_layer), *[GrowFromCenter(n) for n in tree.nodes.values()], run_time=1.2)
        self.wait_cue("平衡因子")
        tags = self.bf_tags(tree, shape)
        f = VGroup(T("平衡因子 = 右子树高 − 左子树高", 26), T("只许 −1、0、1", 26, C_YELLOW)) \
            .arrange(DOWN, buff=0.25).move_to([3.3, 2.0, 0])
        self.play(FadeIn(tags), FadeIn(f), run_time=0.9)
        self.wait_cue("插入时最多转一次")
        ins = T("插入：最多转一次", 26, C_GREEN).move_to([3.3, 0.7, 0])
        self.play(FadeIn(ins), run_time=0.5)
        self.wait_cue("这一集看三件事")
        items = VGroup(T("① 旋转为什么一定对", 26, C_TEAL), T("② 删除为什么麻烦", 26, C_RED),
                       T("③ 不记账的伸展树", 26, C_PURPLE)).arrange(DOWN, aligned_edge=LEFT, buff=0.3)
        items.move_to([3.3, -1.0, 0])
        for it in items:
            self.play(FadeIn(it, shift=RIGHT * 0.2), run_time=0.5)
        self.wait(max(0.1, self.left() - 0.5))
        tree.freeze()
        self.play(FadeOut(VGroup(tree, tags, f, ins, items)), run_time=0.5)

    # ---------------------------------------------------------------- 7 个部分排成数组
    def seven_beat(self):
        self.beat("seven")

        def node(s, col):
            return VGroup(Circle(0.3, stroke_color=col, stroke_width=3).set_fill(BG, 1), MathTex(s, color=col))

        def sub(i):
            tri = Triangle(stroke_color=C_GREY, stroke_width=2).set_fill(C_GREY, 0.2).scale(0.42)
            return VGroup(tri, MathTex(f"T_{i}", color=WHITE).scale(0.7).move_to(tri.get_center() + DOWN * 0.08))
        a, b, c = node("a", C_RED), node("b", C_YELLOW), node("c", C_TEAL)
        t = [sub(i) for i in range(4)]
        # RL 形：a 的右孩子 b，b 的左孩子 c
        pos = {"a": [-5.0, 2.3], "b": [-3.4, 1.3], "c": [-4.2, 0.2], 0: [-5.8, 1.1], 3: [-2.6, 0.1],
               1: [-4.9, -1.0], 2: [-3.5, -1.0]}
        parts = {"a": a, "b": b, "c": c, 0: t[0], 1: t[1], 2: t[2], 3: t[3]}
        for k, m in parts.items():
            m.move_to([*pos[k], 0])
        pairs = [("a", 0), ("a", "b"), ("b", "c"), ("b", 3), ("c", 1), ("c", 2)]

        def edges(pp, pairs):
            out = VGroup()
            for u, v in pairs:
                p = pp[u].get_center()
                q = pp[v].get_top() if isinstance(v, int) else pp[v].get_center()
                d = normalize(q - p)
                out.add(Line(p + 0.3 * d, q if isinstance(v, int) else q - 0.3 * d, stroke_color=C_GREY,
                             stroke_width=3))
            return out
        e0 = edges(parts, pairs)
        lab = T("RL 型：a 失衡，朝重的方向走两步得 b、c", 24, C_GREY).move_to([-3.4, 3.3, 0])
        self.play(FadeIn(lab), Create(e0), *[FadeIn(m) for m in parts.values()], run_time=1.2)
        self.wait_cue("七个部分")
        seven = T("3 个结点 + 4 棵子树 = 7 个部分", 26, C_YELLOW).move_to([3.4, 2.4, 0])
        self.play(FadeIn(seven), run_time=0.5)
        self.wait_cue("按中序排成一行")
        order = [0, "a", 1, "c", 2, "b", 3]
        row = {k: parts[k].copy() for k in order}
        self.play(*[row[k].animate.move_to([-4.2 + 1.4 * i, -2.3, 0]) for i, k in enumerate(order)], run_time=1.6)
        lt = MathTex(r"<", color=C_GREY)
        lts = VGroup(*[lt.copy().move_to([-3.5 + 1.4 * i, -2.3, 0]) for i in range(6)])
        self.play(FadeIn(lts), run_time=0.5)
        self.wait_cue("中间那个结点当根")
        fin = {"c": [3.4, 1.2], "a": [2.1, 0.1], "b": [4.7, 0.1], 0: [1.5, -1.1], 1: [2.7, -1.1],
               2: [4.1, -1.1], 3: [5.3, -1.1]}
        new = {k: row[k].copy() for k in order}
        self.play(*[new[k].animate.move_to([*fin[k], 0]) for k in order], run_time=1.6)
        e1 = edges(new, [("c", "a"), ("c", "b"), ("a", 0), ("a", 1), ("b", 2), ("b", 3)])
        self.play(Create(e1), run_time=0.7)
        self.wait_cue("中序次序没变")
        ok = T("中序不变 → BST 性质保持", 24, C_GREEN).move_to([3.4, 2.4, 0])
        self.play(FadeOut(seven), FadeIn(ok), run_time=0.5)
        self.wait_cue("新子树的高度")
        ok2 = T("高度回到插入以前 → 祖先不受影响", 24, C_GREEN).move_to([3.4, 3.3, 0])
        self.play(FadeIn(ok2), run_time=0.5)
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(VGroup(lab, e0, e1, lts, ok, ok2, *parts.values(), *row.values(), *new.values())),
                  run_time=0.5)

    # ---------------------------------------------------------------- 删除：一路向上每层都可能转
    def delete_beat(self):
        self.beat("delete")
        shape = F["del_tree"]
        tree = SView(shape, shape[None], dx=0.72, dy=0.95, top=2.6, cx=-2.2, r=0.28, size=22)
        cap = T(f"最瘦的 AVL 树（高 {F['del_h']}，{len(shape) - 1} 个结点）", 24, C_GREY).move_to([-2.2, 3.35, 0])
        self.play(FadeIn(cap), Create(tree.edge_layer), *[GrowFromCenter(n) for n in tree.nodes.values()],
                  run_time=1.0)
        rule = VGroup(T("删除没有新键可比：", 24), T("看较高一侧孩子的平衡因子", 24, C_YELLOW)) \
            .arrange(DOWN, aligned_edge=LEFT, buff=0.2).move_to([4.4, 2.3, 0])
        self.wait_cue("看较高那一侧")
        self.play(FadeIn(rule), run_time=0.6)
        k = F["del_key"]
        self.wait_cue("删掉最右边的")
        ring = tree.ring(k, C_RED)
        self.play(Create(ring), run_time=0.5)
        log = F["del_log"]
        n = tree.pluck(self, k)
        self.play(FadeOut(n), FadeOut(ring), *tree.relayout(log[0][2]), run_time=0.8)
        checks = [e for e in log if e[0] == "check"]
        rots = [e for e in log if e[0] == "rotate"]
        steps = VGroup()
        for i, (ch, ro, cue, cue2) in enumerate(zip(checks, rots, ("十一的平衡因子", "回到根八"),
                                                    ("右旋一次", "再右旋一次"))):
            self.wait_cue(cue)
            at = ch[1]["key"]
            tag = T("−2", 24, C_RED).next_to(tree.nodes[at], UR, buff=0.0)
            r2 = tree.ring(at, C_RED)
            self.play(FadeIn(tag), Create(r2), run_time=0.5)
            self.wait_cue(cue2)
            st = T(f"在 {at} 处右旋，{ro[1]['up']} 上来", 24, C_TEAL).move_to([4.4, 0.9 - 0.6 * i, 0])
            self.play(FadeOut(tag), FadeOut(r2), FadeIn(st), *tree.relayout(ro[2]), run_time=1.2)
            steps.add(st)
        self.wait_cue("树高从五降到四")
        h0, h1 = F["del_heights"]
        ht = T(f"转了 {len(F['del_levels'])} 层，树高 {h0} → {h1}", 26, C_YELLOW).move_to([4.4, -0.6, 0])
        self.play(FadeIn(ht), run_time=0.5)
        self.wait_cue("最坏情况下")
        cmp_ = VGroup(T("插入：最多转 1 次", 24, C_GREEN), T("删除：可能每层都转", 24, C_RED)) \
            .arrange(DOWN, aligned_edge=LEFT, buff=0.2).move_to([4.4, -1.7, 0])
        self.play(FadeIn(cmp_), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.5))
        tree.freeze()
        self.play(FadeOut(VGroup(tree, cap, rule, steps, ht, cmp_)), run_time=0.5)

    # ---------------------------------------------------------------- 最瘦的 AVL 树
    def thin_beat(self):
        self.beat("thin")
        trees, labs = [], VGroup()
        xs = [-6.0, -4.5, -2.7, -0.3, 3.4]
        for h, x in zip(range(1, 6), xs):
            sh = F["thin_shapes"][h]
            t = DotView(sh, sh[None], dx=0.3, dy=0.42, top=2.9, cx=x, r=0.11)
            trees.append(t)
            labs.add(T(f"h={h}：{F['thin_counts'][h - 1]} 个", 22, C_GREY).move_to([x, 0.6, 0]))
        for t, l_ in zip(trees, labs):
            self.play(FadeIn(t), FadeIn(l_), run_time=0.5)
        self.wait_cue("左右子树的高度必须差一")
        big = trees[-1]
        sh = F["thin_shapes"][5]

        def sub(k):
            return [] if k is None else [k, *sub(sh[k][0]), *sub(sh[k][1])]
        self.play(*big.tint(sub(sh[sh[None]][0]), C_BLUE, 0.6), *big.tint(sub(sh[sh[None]][1]), C_YELLOW, 0.6),
                  run_time=0.8)
        note = T("左：高 4 的最瘦树　右：高 3 的最瘦树", 20).move_to([3.4, -0.1, 0])
        self.play(FadeIn(note), run_time=0.5)
        self.wait_cue("于是结点数满足递推")
        rec = MathTex(r"N(h) = N(h-1) + N(h-2) + 1", color=WHITE).scale(0.9).move_to([-2.6, -0.4, 0])
        self.play(Write(rec), run_time=1.0)
        self.wait_cue("依次是")
        seq = F["thin_counts"]
        fib = [v + 1 for v in seq]
        r1 = MathTex(*[(str(v) + (r",\ " if i < len(seq) - 1 else "")) for i, v in enumerate(seq)], color=C_YELLOW)
        r1.scale(0.85).move_to([-2.6, -1.2, 0])
        self.play(Write(r1), run_time=1.6)
        self.wait_cue("正好是斐波那契数减一")
        r2 = MathTex(*[(f"{v}" + (r",\ " if i < len(fib) - 1 else "")) for i, v in enumerate(fib)],
                     color=C_TEAL).scale(0.85).next_to(r1, DOWN, buff=0.3)
        r2l = T("斐波那契数，各减一得上一行", 20, C_TEAL).next_to(r2, DOWN, buff=0.2)
        self.play(Write(r2), FadeIn(r2l), run_time=1.0)
        self.wait_cue("倒推回来")
        bound = MathTex(r"h \le 1.44\,\log_2 n", color=C_GREEN).scale(1.0).move_to([3.4, -1.4, 0])
        self.play(Write(bound), run_time=0.9)
        self.wait_cue("刚才那棵十二个结点")
        chk = T(f"n = 12：h = 5，上界 ≈ {S.avl_bound(12):.1f}", 24, C_GREEN).move_to([3.4, -2.3, 0])
        self.play(FadeIn(chk), Indicate(big, color=C_GREEN), run_time=0.8)
        self.wait(max(0.1, self.left() - 0.5))
        for t in trees:
            t.freeze()
        self.play(FadeOut(VGroup(*trees, labs, note, rec, r1, r2, r2l, bound, chk)), run_time=0.5)

    # ---------------------------------------------------------------- 伸展：三种旋转
    def splay_beat(self):
        self.beat("splay")
        head = T("访问一个键 → 沿路旋转，把它提到根", 28, C_YELLOW).move_to([0, 3.2, 0])
        self.wait_cue("规则只有一条")
        self.play(FadeIn(head), run_time=0.6)
        forms = [
            ("单旋：父亲就是根", {None: "y", "y": ("x", None), "x": (None, None)},
             [{None: "x", "x": (None, "y"), "y": (None, None)}]),
            ("一字形：先转祖父，再转父亲", {None: "z", "z": ("y", None), "y": ("x", None), "x": (None, None)},
             [{None: "y", "y": ("x", "z"), "x": (None, None), "z": (None, None)},
              {None: "x", "x": (None, "y"), "y": (None, "z"), "z": (None, None)}]),
            ("之字形：先转父亲，再转祖父", {None: "z", "z": ("y", None), "y": (None, "x"), "x": (None, None)},
             [{None: "z", "z": ("x", None), "x": ("y", None), "y": (None, None)},
              {None: "x", "x": ("y", "z"), "y": (None, None), "z": (None, None)}]),
        ]
        views, labs = [], VGroup()
        for i, (name, sh, _) in enumerate(forms):
            cx = -4.4 + 4.4 * i
            v = SView(sh, sh[None], dx=0.8, dy=0.85, top=1.7, cx=cx, r=0.3, size=26)
            v.nodes["x"][0].set_stroke(C_YELLOW).set_fill(C_YELLOW, 0.3)
            views.append(v)
            labs.add(T(name, 22, C_TEAL).move_to([cx, 2.4, 0]))
        for (name, sh, steps), v, lab, cue in zip(forms, views, labs, ("转一次就行", "叫一字形", "叫之字形")):
            self.wait_cue(cue)
            self.play(FadeIn(v), FadeIn(lab), run_time=0.6)
            for st in steps:
                self.play(*v.relayout(st), run_time=1.0)
        self.wait_cue("提升两层")
        two = T("一字形、之字形：目标都升两层", 26, C_YELLOW).move_to([0, -1.6, 0])
        self.play(FadeIn(two), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.5))
        for v in views:
            v.freeze()
        self.play(FadeOut(VGroup(head, labs, two, *views)), run_time=0.5)

    # ---------------------------------------------------------------- 1..7 右链：一字形把链折短
    def chain_beat(self):
        self.beat("chain")
        sh = S.CHAIN7
        shape = {None: 1, **sh}
        a = SView(shape, 1, dx=0.48, dy=0.6, top=2.6, cx=-3.4, r=0.22, size=18)
        b = SView(shape, 1, dx=0.48, dy=0.6, top=2.6, cx=3.4, r=0.22, size=18)
        for v in (a, b):
            v.nodes[7][0].set_stroke(C_YELLOW).set_fill(C_YELLOW, 0.3)
        la = T("伸展（一字形）", 26, C_TEAL).move_to([-3.4, 3.3, 0])
        lb = T("逐层单旋转", 26, C_GREY).move_to([3.4, 3.3, 0])
        self.play(FadeIn(a), FadeIn(b), FadeIn(la), FadeIn(lb), run_time=0.8)
        self.wait_cue("伸展树自底向上")
        ra = [e for e in F["chain_log"] if e[0] == "rotate"]
        rb = F["mtr_log"]
        for x, y in zip(ra, rb):
            self.play(*a.relayout(x[2]), *b.relayout(y[2]), run_time=0.9)
        ha = T(f"树高 7 → {F['chain_height']}", 26, C_GREEN).move_to([-3.4, -2.5, 0])
        self.wait_cue("树高从七降到五")
        self.play(FadeIn(ha), run_time=0.5)
        self.wait_cue("如果只是逐层单旋转")
        hb = T(f"树高 7 → {F['mtr_height']}：还是一条链", 26, C_RED).move_to([3.4, -2.5, 0])
        self.play(FadeIn(hb), run_time=0.5)
        self.wait(max(0.1, self.left() - 0.5))
        a.freeze()
        b.freeze()
        self.play(FadeOut(VGroup(a, b, la, lb, ha, hb)), run_time=0.5)

    # ---------------------------------------------------------------- 第 7 层的 40 升到根
    def deep_beat(self):
        self.beat("deep")
        sh = dict(S.DEEP)
        shape = {None: S.DEEP_ROOT, **sh}
        tree = SView(shape, S.DEEP_ROOT, dx=0.5, dy=0.7, top=2.8, cx=-2.0, r=0.22, size=17)
        key = S.DEEP_KEY
        tree.nodes[key][0].set_stroke(C_YELLOW).set_fill(C_YELLOW, 0.3)
        self.play(Create(tree.edge_layer), *[GrowFromCenter(n) for n in tree.nodes.values()], run_time=1.0)
        lv = T(f"{key} 在第 {F['deep_depth']} 层，树高 {F['deep_height']}", 26, C_YELLOW).move_to([4.4, 2.6, 0])
        self.play(FadeIn(lv), run_time=0.5)
        rots = [e for e in F["deep_log"] if e[0] == "rotate"]
        names = [("同向，做一次一字形", "一字形：45、50"), ("拐了弯，做之字形", "之字形：35、60"),
                 ("再做一次之字形", "之字形：30、70")]
        out = VGroup()
        depth = F["deep_depth"]
        for i, (cue, s) in enumerate(names):
            self.wait_cue(cue)
            depth -= 2
            t = T(f"{s}　→ 第 {depth} 层", 24, C_TEAL).move_to([4.4, 1.6 - 0.6 * i, 0])
            self.play(FadeIn(t), run_time=0.4)
            for e in rots[2 * i:2 * i + 2]:
                self.play(*tree.relayout(e[2]), run_time=0.9)
            out.add(t)
        self.wait_cue("整棵树的高度")
        ht = T(f"树高 {F['deep_height']} → {F['deep_height_after']}", 26, C_GREEN).move_to([4.4, -0.4, 0])
        self.play(FadeIn(ht), run_time=0.5)
        self.wait(max(0.1, self.left() - 0.5))
        tree.freeze()
        self.play(FadeOut(VGroup(tree, lv, out, ht)), run_time=0.5)

    # ---------------------------------------------------------------- 均摊：单次可能线性
    def amort_beat(self):
        self.beat("amort")
        ins = F["seq_inserts"]
        tree = SView(ins[-1], ins[-1][None], dx=0.45, dy=0.58, top=2.7, cx=-3.6, r=0.2, size=17, show=())
        self.add(tree)
        x0 = 0.4
        lines = VGroup()

        def say(s, col, y):
            t = T(s, 24, col)
            t.move_to([x0 + t.width / 2, y, 0])
            self.play(FadeIn(t), run_time=0.4)
            lines.add(t)
        self.wait_cue("按一到八的顺序插入")
        for k, shp in enumerate(ins, start=1):
            pos = tree.layout(shp, shp[None])
            n = tree.add_node(k, pos[k])
            self.play(GrowFromCenter(n), *tree.relayout(shp), run_time=0.55)
        say(f"插入 1..8：每次都很便宜，树却高 {F['seq_height']}", C_GREY, 2.6)
        self.wait_cue("这时访问一")
        tree.nodes[1][0].set_stroke(C_YELLOW).set_fill(C_YELLOW, 0.3)
        say(f"访问 1：走 {F['seq_depth1']} 层，单次是线性的", C_RED, 1.9)
        for e in [e for e in F["seq_log"] if e[0] == "rotate"]:
            self.play(*tree.relayout(e[2]), run_time=0.6)
        self.wait_cue("访问完")
        say(f"访问完树高 {F['seq_height_after']}：前面省下的这次还上", C_GREEN, 1.2)
        self.wait_cue("这就是均摊")
        f = MathTex(r"m\ \text{ops} = O(m\log n)", color=C_YELLOW).scale(0.9)
        f.move_to([x0 + f.width / 2, 0.4, 0])
        self.play(Write(f), run_time=0.8)
        self.wait_cue("所以热点键")
        say("热点键反复出现 → 伸展树占便宜", C_TEAL, -0.4)
        self.wait_cue("实时系统")
        say("每次都要有上界 → AVL、红黑树", C_TEAL, -1.0)
        self.wait_cue("半伸展")
        say("半伸展：一字形只转一次就往上走", C_PURPLE, -1.7)
        self.wait(max(0.1, self.left() - 0.5))
        tree.freeze()
        self.play(FadeOut(VGroup(tree, lines, f)), run_time=0.5)

    # ---------------------------------------------------------------- 三种改进的 BST 与红黑树
    def compare_beat(self):
        self.beat("compare")
        cards = [
            ("最佳 BST", C_BLUE, ["按访问概率", "动态规划选根", "只适合静态集合"], "最佳二叉搜索树"),
            ("AVL 树", C_GREEN, ["高度差 ≤ 1", "最坏 O(log n)", "多存一个高度"], "AVL 树严格"),
            ("伸展树", C_PURPLE, ["访问局部性", "均摊 O(log n)", "什么都不多存"], "伸展树依靠"),
            ("红黑树", C_RED, ["要求更松", "树高 ≈ 2 log n", "插删频繁常用"], "第十一章的红黑树"),
        ]
        groups = VGroup()
        for i, (name, col, rows, cue) in enumerate(cards):
            g = VGroup(T(name, 30, col), *[T(r, 22) for r in rows]).arrange(DOWN, buff=0.35)
            g.move_to([-5.1 + 3.4 * i, 0.6, 0])
            box = SurroundingRectangle(g, color=col, buff=0.3, corner_radius=0.15, stroke_width=2)
            self.wait_cue(cue)
            self.play(FadeIn(g, shift=UP * 0.2), Create(box), run_time=0.8)
            groups.add(g, box)
        self.wait(max(0.1, self.left() - 0.6))
        self.play(FadeOut(groups), run_time=0.6)
