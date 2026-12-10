"""Patricia 树：只在分歧的位上分支（3B1B 风格）。

由 make.py 驱动，时间轴约定见 cs101/cinematic/cine.py。二叉 Trie、压缩后的位号、can/car/cat/do 每一步插入的形状、
首个不同位与查找路径都取自 patriciadata（教材 modern.py 逐函数插桩；test_patricia.py 对撞 C++ 演示输出与独立建树）。
树的画法沿用 trav_scene.TreeView（横坐标 = 中序名次）：叶画成圆角框，内部结点只写位号。
"""
from __future__ import annotations

import sys
from pathlib import Path

from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).resolve().parent))
import patriciadata as D  # noqa: E402
from cine import *  # noqa: E402,F403
from trav_scene import TreeView  # noqa: E402

F = D.film()


def M(s, size=24, color=WHITE):
    return Text(s, font=MONO, font_size=size, color=color)


def is_leaf(shape, k):
    return shape.get(k, (None, None)) == (None, None)


class PView(TreeView):
    """叶 = 圆角框 + 关键码；内部结点 = 圆 + 位号（label 为空时画实心小圆）。"""

    def __init__(self, shape, root, label=D.label, leafw=0.8, **kw):
        self.lab, self.leafw = label, leafw
        self.full = {k: tuple(v) for k, v in shape.items() if k is not None}
        super().__init__(shape, root, **kw)

    def make_node(self, k):
        if is_leaf(self.full, k):
            box = RoundedRectangle(corner_radius=0.1, width=self.leafw, height=2 * self.r * 0.9,
                                   stroke_color=C_TEAL, stroke_width=3).set_fill(BG, 1)
            return VGroup(box, T(str(k), self.size, C_TEAL))
        c = Circle(self.r, stroke_color=C_YELLOW, stroke_width=3).set_fill(BG, 1)
        s = self.lab(k)
        return VGroup(c, T(s, self.size, C_YELLOW)) if s else VGroup(c.set_fill(C_GREY, 0.6).set_stroke(C_GREY))

    def _edge(self, k):
        """没有父边时返回透明短线而不是空 VMobject（旧根变孩子时空 VMobject.become 会递归溢出）。"""
        e = super()._edge(k)
        if not len(e.points):
            c = self.nodes[k].get_center() if k in self.nodes else ORIGIN
            return Line(c, c + RIGHT * 1e-3, stroke_width=0, stroke_opacity=0)
        return e

    def grow(self, shape):
        """换到新形状：新结点就地长出，其余挪到新布局。"""
        self.full.update({k: tuple(v) for k, v in shape.items() if k is not None})
        pos = self.layout({k: tuple(v) for k, v in shape.items() if k is not None}, shape[None])
        fresh = [k for k in shape if k is not None and k not in self.nodes]
        new = [GrowFromCenter(self.add_node(k, pos[k])) for k in fresh]
        return self.relayout(shape) + new


def bit_cells(bits, x0, y, w=0.5, size=28, color=WHITE):
    return VGroup(*[M(b, size, color).move_to([x0 + i * w, y, 0]) for i, b in enumerate(bits)])


class PatriciaLesson(Lesson):
    def construct(self):
        for b in ("title", "bintrie", "compress", "bits", "insert", "search", "recap"):
            getattr(self, f"{b}_beat")()
        self.finish()

    def cue_start(self, key, default=None):
        return next((c["start"] for c in self.cue_times() if key in c["text"]), default)

    def wait_cue(self, key):
        t = self.cue_start(key)
        if t is not None:
            self.wait_until(t)

    # ---------------------------------------------------------------- 片头：两种分解
    def title_beat(self):
        self.beat("title")
        h1 = T("对象空间分解：二叉搜索树", 28, C_BLUE).move_to([-3.6, 2.9, 0])
        h2 = T("关键码空间分解：Trie", 28, C_TEAL).move_to([3.4, 2.9, 0])
        self.play(FadeIn(h1), FadeIn(h2), run_time=0.8)
        n = D.NUMS
        shape = {None: n[0], **{k: (None, n[i + 1] if i + 1 < len(n) else None) for i, k in enumerate(n)}}
        chain = TreeView(shape, n[0], dx=0.62, dy=0.68, top=2.1, cx=-3.6, r=0.25, size=20, show=())
        self.add(chain)
        self.wait_cue("按升序插入")
        for k in n:
            self.play(GrowFromCenter(chain.add_node(k, chain.pos0[k])), run_time=0.3)
        lv = T("七层的链", 28, C_RED).move_to([-5.2, -1.6, 0])
        self.play(FadeIn(lv), run_time=0.4)
        self.wait_cue("Trie 按关键码空间分")
        line = NumberLine(x_range=[0, 64, 8], length=6.0, include_numbers=False, color=C_GREY).move_to([3.4, 1.2, 0])
        nums = VGroup(*[T(str(v), 18, C_GREY).next_to(line.n2p(v), DOWN, buff=0.15) for v in (0, 32, 64)])
        dots = VGroup(*[Dot(line.n2p(v), 0.07, color=C_TEAL) for v in n])
        self.play(Create(line), FadeIn(nums), FadeIn(dots), run_time=0.8)
        cuts = VGroup()
        for v, h in ((32, 0.5), (16, 0.35), (48, 0.35), (8, 0.22), (24, 0.22), (40, 0.22), (56, 0.22)):
            cuts.add(Line(line.n2p(v) + UP * h, line.n2p(v) + DOWN * h, color=C_YELLOW, stroke_width=3))
        self.play(LaggedStart(*[Create(c) for c in cuts], lag_ratio=0.25), run_time=1.4)
        fixed = T("划分点事先定好，与插入次序无关", 24, C_YELLOW).move_to([3.4, 0.0, 0])
        self.play(FadeIn(fixed), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.6))
        chain.freeze()
        self.play(FadeOut(VGroup(h1, h2, chain, lv, line, nums, dots, cuts, fixed)), run_time=0.6)

    # ---------------------------------------------------------------- 二叉 Trie：按区间对半分
    def bintrie_beat(self):
        self.beat("bintrie")
        shape = F["bt_shape"]
        line = NumberLine(x_range=[0, 64, 8], length=10.0, include_numbers=False, color=C_GREY).move_to([0, 3.0, 0])
        ends = VGroup(T("0", 20, C_GREY).next_to(line.n2p(0), LEFT, buff=0.15),
                      T("64", 20, C_GREY).next_to(line.n2p(64), RIGHT, buff=0.15))
        dots = VGroup(*[Dot(line.n2p(v), 0.07, color=C_TEAL) for v in D.NUMS])
        self.play(Create(line), FadeIn(ends), FadeIn(dots), run_time=0.8)
        tree = PView(shape, shape[None], label=lambda k: "", leafw=0.6, dx=0.7, dy=0.95, top=2.1, cx=-2.2,
                     r=0.22, size=22, show=())
        self.add(tree)
        depth = {}

        def dep(k, d):
            if k is None:
                return
            depth[k] = d
            dep(shape[k][0], d + 1)
            dep(shape[k][1], d + 1)
        dep(shape[None], 0)
        bits = VGroup()

        def bit_labels(ks):
            g = VGroup()
            for k in ks:
                p = tree.parent_of(k)
                if p is None:
                    continue
                a, b = tree.pos0[p], tree.pos0[k]
                side = LEFT if shape[p][0] == k else RIGHT
                g.add(T("0" if side is LEFT else "1", 20, C_PURPLE).move_to((a + b) / 2 + side * 0.22 + UP * 0.08))
            return g
        self.wait_cue("根把范围劈成两半")
        cut = Line(line.n2p(32) + UP * 0.3, line.n2p(32) + DOWN * 0.3, color=C_YELLOW, stroke_width=4)
        self.play(Create(cut), GrowFromCenter(tree.add_node(shape[None], tree.pos0[shape[None]])), run_time=0.6)
        lv1 = [k for k in shape if k is not None and depth.get(k) == 1]
        g = bit_labels(lv1)
        bits.add(g)
        self.play(*[GrowFromCenter(tree.add_node(k, tree.pos0[k])) for k in lv1], FadeIn(g), run_time=0.8)
        self.wait_cue("再一层层")
        cuts = VGroup(cut)
        for d in range(2, max(depth.values()) + 1):
            ks = [k for k in shape if k is not None and depth.get(k) == d]
            mids = [(int(p.split("-")[0]) + int(p.split("-")[1])) // 2 for p in shape
                    if isinstance(p, str) and depth[p] == d - 1]
            cs = VGroup(*[Line(line.n2p(m) + UP * 0.22, line.n2p(m) + DOWN * 0.22, color=C_YELLOW, stroke_width=3)
                          for m in mids])
            cuts.add(cs)
            g = bit_labels(ks)
            bits.add(g)
            self.play(Create(cs), *[GrowFromCenter(tree.add_node(k, tree.pos0[k])) for k in ks], FadeIn(g),
                      run_time=0.9)
        self.wait_cue("十七是零一")
        out = VGroup()
        for i, v in enumerate((17, 63)):
            path, k = [], v
            while k is not None:
                path.append(k)
                k = tree.parent_of(k)
            ring = VGroup(*[Circle(0.3, stroke_color=C_YELLOW, stroke_width=4).move_to(tree.nodes[x]) for x in path])
            t = T(f"{v} = {D.code(v)}，路径 {F['bt_paths'][v]}", 24, C_YELLOW).move_to([4.7, 1.6 - 0.6 * i, 0])
            self.play(Create(ring), FadeIn(t), run_time=0.7)
            self.play(FadeOut(ring), run_time=0.3)
            out.add(t)
        self.wait_cue("按字母分支的字典树")
        trie = T("字母 Trie：一个字母走一步（另有专片）", 21, C_GREY).move_to([4.3, -0.7, 0])
        self.play(FadeIn(trie), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.6))
        self.bt, self.bt_bits = tree, bits
        self.play(FadeOut(VGroup(line, ends, dots, cuts, out, trie)), run_time=0.6)

    # ---------------------------------------------------------------- 压掉单孩子结点
    def compress_beat(self):
        self.beat("compress")
        tree, bits = self.bt, self.bt_bits
        rows = VGroup(*[M(f"{v:>2} = {D.code(v)}", 24, WHITE) for v in D.NUMS])
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.16).move_to([4.6, 0.9, 0])
        self.play(FadeIn(rows), run_time=0.8)
        self.wait_cue("看四十一和四十五")
        i41, i45 = D.NUMS.index(41), D.NUMS.index(45)
        self.play(rows[i41].animate.set_color(C_YELLOW), rows[i45].animate.set_color(C_YELLOW), run_time=0.5)
        self.wait_cue("下一位两个数都是一")
        single = F["bt_single"][0]
        ring = Circle(0.34, stroke_color=C_RED, stroke_width=5).move_to(tree.nodes[single])
        note = T("只有一个孩子：这一位不分支", 24, C_RED).move_to([-2.2, -2.5, 0])
        self.play(Create(ring), FadeIn(note), run_time=0.7)
        self.wait_cue("Patricia 就把")
        self.play(FadeOut(bits), FadeOut(note), run_time=0.4)
        node = tree.drop_node(single)
        self.play(node.animate.scale(0.05).set_opacity(0), FadeOut(ring), *tree.relayout(F["bt_comp"]), run_time=1.0)
        tree.remove(node)
        self.wait_cue("圆圈里的数就是位号")
        labs = VGroup(*[T(str(b), 20, C_YELLOW).move_to(tree.nodes[k]) for k, b in F["bt_bit"].items()])
        for k in F["bt_bit"]:
            tree.nodes[k][0].set_fill(BG, 1)
        self.play(*[tree.nodes[k][0].animate.set_stroke(C_YELLOW).set_fill(BG, 1) for k in F["bt_bit"]],
                  FadeIn(labs), run_time=0.8)
        self.wait_cue("压完以后")
        cnt = T(f"7 个键 → {F['num_internal']} 个内部结点", 26, C_GREEN).move_to([4.6, -1.6, 0])
        self.play(FadeIn(cnt), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.6))
        tree.freeze()
        self.play(FadeOut(VGroup(tree, labs, rows, cnt)), run_time=0.6)

    # ---------------------------------------------------------------- 按位取值；'a' 与 'c' 第一次不同在第 6 位
    def bits_beat(self):
        self.beat("bits")
        rule = VGroup(M("bit_of(key, i)", 26, C_TEAL),
                      T("第 i ÷ 8 个字节，右移 7 − i mod 8，取最低一位", 24)).arrange(RIGHT, buff=0.35)
        rule.move_to([0, 2.9, 0])
        self.play(FadeIn(rule), run_time=0.7)
        x0, w = -5.2, 0.55
        idx = bit_cells([str(i) for i in range(8)], x0, 1.9, w, 20, C_GREY)
        ra = bit_cells(D.char_bits("a"), x0, 1.2, w)
        rc = bit_cells(D.char_bits("c"), x0, 0.5, w)
        la = T("a", 30, C_TEAL).next_to(ra, LEFT, buff=0.4)
        lc = T("c", 30, C_TEAL).next_to(rc, LEFT, buff=0.4)
        self.wait_cue("字母 a")
        self.play(FadeIn(idx), FadeIn(la), FadeIn(ra), run_time=0.6)
        self.play(FadeIn(lc), FadeIn(rc), run_time=0.6)
        self.wait_cue("从第零位比起")
        same = SurroundingRectangle(VGroup(ra[:6], rc[:6]), color=C_GREEN, buff=0.1)
        self.play(Create(same), run_time=0.6)
        k = F["ac"]
        diff = SurroundingRectangle(VGroup(ra[k], rc[k]), color=C_RED, buff=0.1)
        self.play(Create(diff), ra[k].animate.set_color(C_RED), rc[k].animate.set_color(C_RED), run_time=0.6)
        dt = T(f"第一次不同：第 {k} 位", 26, C_RED).move_to([-3.0, -0.3, 0])
        self.play(FadeIn(dt), run_time=0.5)
        self.wait_cue("只要一个记着六的结点")
        mini = PView({None: "b6.0", "b6.0": ("a", "c"), "a": (None, None), "c": (None, None)}, "b6.0",
                     leafw=0.6, dx=1.0, dy=1.2, top=1.6, cx=3.6, r=0.32, size=26)
        e0 = T("0", 22, C_PURPLE).move_to((mini.pos0["b6.0"] + mini.pos0["a"]) / 2 + LEFT * 0.3)
        e1 = T("1", 22, C_PURPLE).move_to((mini.pos0["b6.0"] + mini.pos0["c"]) / 2 + RIGHT * 0.3)
        self.play(FadeIn(mini), FadeIn(e0), FadeIn(e1), run_time=0.8)
        self.wait_cue("还有个细节")
        y = -1.3
        pa = bit_cells(D.char_bits("a") + "00000000", -4.6, y, 0.34, 22)
        pb = bit_cells(D.char_bits("a") + D.char_bits("b"), -4.6, y - 0.55, 0.34, 22)
        for c in pa[8:]:
            c.set_color(C_GREY)
        l1 = T("a", 26, C_TEAL).next_to(pa, LEFT, buff=0.35)
        l2 = T("ab", 26, C_TEAL).next_to(pb, LEFT, buff=0.35)
        tag = T("越过键长读 0", 22, C_GREY).next_to(pa[8:], UP, buff=0.15)
        self.play(FadeIn(VGroup(pa, pb, l1, l2, tag)), run_time=0.8)
        j = F["a_ab"]
        self.play(pa[j].animate.set_color(C_RED), pb[j].animate.set_color(C_RED), run_time=0.5)
        jt = T(f"第 {j} 位分开", 24, C_RED).next_to(pb, RIGHT, buff=0.5)
        self.play(FadeIn(jt), run_time=0.5)
        self.wait(max(0.1, self.left() - 0.6))
        mini.freeze()
        self.play(FadeOut(VGroup(rule, idx, ra, rc, la, lc, same, diff, dt, mini, e0, e1, pa, pb, l1, l2, tag, jt)),
                  run_time=0.6)

    # ---------------------------------------------------------------- 插入 can、car、cat、do
    def insert_beat(self):
        self.beat("insert")
        log = F["log"]
        final = F["shape"]
        tree = PView(final, final[None], leafw=0.82, dx=0.95, dy=1.05, top=2.5, cx=-2.6, r=0.34, size=24, show=())
        self.add(tree)
        legend = T("左 = 0　右 = 1", 22, C_PURPLE).move_to([-5.6, 3.2, 0])
        words = VGroup(*[T(w, 28, C_GREY) for w in D.WORDS]).arrange(RIGHT, buff=0.5).move_to([3.6, 3.0, 0])
        self.play(FadeIn(legend), FadeIn(words), run_time=0.6)
        self.wait_cue("第一个词直接当根")
        first = log[0]
        tree.root = first["shape"][None]
        self.play(*tree.grow(first["shape"]), words[0].animate.set_color(C_TEAL), run_time=0.7)
        panel = VGroup()
        # 每一次插入：比较的两个字节、首个不同位、重走停在哪
        pairs = {"car": ("can", 2), "cat": ("car", 2), "do": ("can", 0)}
        cues = {"car": "插 car", "cat": "插 cat", "do": "插 do"}
        for i, e in enumerate(log[1:], start=1):
            w = e["key"]
            self.wait_cue(cues[w])
            self.play(words[i].animate.set_color(C_YELLOW), FadeOut(panel), run_time=0.4)
            # 降到叶：沿 descend 路径点亮
            path, k = [], tree.root
            while not is_leaf(tree.shape, k):
                path.append(k)
                b = int(D.label(k))
                k = tree.shape[k][1] if D.bit_of(w, b) else tree.shape[k][0]
            path.append(k)
            rings = VGroup(*[tree.ring(x, C_YELLOW, 5) if not is_leaf(tree.shape, x) else
                             SurroundingRectangle(tree.nodes[x], color=C_YELLOW, buff=0.06) for x in path])
            self.play(LaggedStart(*[Create(r) for r in rings], lag_ratio=0.4), run_time=0.8)
            leaf, byte = pairs[w]
            assert leaf == e["leaf"]
            d = e["diff"]
            col = d - 8 * byte
            r1 = bit_cells(D.char_bits(leaf[byte]), 2.7, 1.6, 0.42, 24)
            r2 = bit_cells(D.char_bits(w[byte]), 2.7, 1.0, 0.42, 24)
            l1 = T(f"{leaf}：{leaf[byte]}", 24, C_TEAL).next_to(r1, LEFT, buff=0.3)
            l2 = T(f"{w}：{w[byte]}", 24, C_YELLOW).next_to(r2, LEFT, buff=0.3)
            r1[col].set_color(C_RED)
            r2[col].set_color(C_RED)
            box = SurroundingRectangle(VGroup(r1[col], r2[col]), color=C_RED, buff=0.08)
            dt = T(f"首个不同位 = {8 * byte} + {col} = {d}" if byte else f"首个不同位 = {d}", 24, C_RED)
            dt.move_to([3.6, 0.3, 0])
            panel = VGroup(l1, l2, r1, r2, box, dt)
            self.play(FadeIn(VGroup(l1, l2, r1, r2)), run_time=0.6)
            self.play(Create(box), FadeIn(dt), run_time=0.6)
            if is_leaf(tree.shape, tree.root):
                walk = "从根重走：根就是叶，停在根"
            elif e["walk"]:
                walk = "从根重走：" + "、".join(f"{b} < {d}" for b in e["walk"]) + f"，往下，停在叶 {k}"
            else:
                walk = f"从根重走：根的位号 {D.label(tree.root)} ≥ {d}，停在根"
            wt = T(walk, 22).move_to([3.6, -0.3, 0])
            side = T(f"{w} 第 {d} 位 = {int(e['new_right'])} → 放{'右' if e['new_right'] else '左'}边", 22, C_YELLOW)
            side.move_to([3.6, -0.85, 0])
            panel.add(wt, side)
            self.play(FadeIn(wt), run_time=0.5)
            tree.root = e["shape"][None]
            self.play(FadeOut(rings), *tree.grow(e["shape"]), FadeIn(side), words[i].animate.set_color(C_TEAL),
                      run_time=1.0)
        self.wait_cue("位号始终递增")
        inc = VGroup(*[tree.ring(k, C_GREEN, 5) for k in tree.nodes if not is_leaf(tree.full, k)])
        self.play(Create(inc), run_time=0.6)
        self.wait_cue("四个词，三个内部结点")
        self.play(FadeOut(panel), FadeOut(inc), run_time=0.4)
        cnt = VGroup(T(f"Patricia：{F['internal']} 个内部结点", 26, C_GREEN),
                     T(f"字母 Trie：{F['trie_nodes']} 个结点", 26, C_GREY)).arrange(DOWN, buff=0.3)
        cnt.move_to([3.6, 0.6, 0])
        self.play(FadeIn(cnt), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(VGroup(cnt, words)), run_time=0.5)
        self.ptree, self.legend = tree, legend

    # ---------------------------------------------------------------- 查找：降到叶，再比一次
    def search_beat(self):
        self.beat("search")
        tree = self.ptree
        out = VGroup()
        for qi, (q, cue) in enumerate((("car", "查 car"), ("ca", "查 ca"))):
            self.wait_cue(cue)
            hit, bits, leaf = F[q]
            head = T(f"查 {q}", 28, C_YELLOW).move_to([2.4 + 3.0 * qi, 2.6, 0])
            self.play(FadeIn(head), run_time=0.4)
            k, lines, rings = tree.root, VGroup(head), VGroup()
            for j, b in enumerate(bits):
                v = int(D.bit_of(q, b))
                over = b // 8 >= len(q)
                t = T(f"第 {b} 位{'越界' if over else ''} = {v} → {'右' if v else '左'}", 21)
                t.move_to([2.4 + 3.0 * qi, 1.9 - 0.55 * j, 0])
                r = tree.ring(k, C_YELLOW, 5)
                self.play(Create(r), FadeIn(t), run_time=0.6)
                rings.add(r)
                lines.add(t)
                k = tree.shape[k][1] if v else tree.shape[k][0]
            assert k == leaf
            box = SurroundingRectangle(tree.nodes[k], color=C_GREEN if hit else C_RED, buff=0.06)
            ok = T(f"叶 {leaf} {'=' if hit else '≠'} {q}：{'命中' if hit else '失败'}", 21, C_GREEN if hit else C_RED)
            ok.move_to([2.4 + 3.0 * qi, 1.9 - 0.55 * len(bits), 0])
            self.play(Create(box), FadeIn(ok), run_time=0.6)
            lines.add(ok)
            self.play(FadeOut(rings), FadeOut(box), run_time=0.4)
            out.add(lines)
        self.wait_cue("所以最后这次完整比较")
        must = T("降到叶以后必须再比一次完整关键码", 26, C_RED).move_to([3.6, -1.4, 0])
        self.play(FadeIn(must), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.6))
        tree.freeze()
        self.play(FadeOut(VGroup(tree, self.legend, out, must)), run_time=0.6)

    # ---------------------------------------------------------------- 收束
    def recap_beat(self):
        self.beat("recap")
        items = VGroup(T("Trie：按关键码空间分解，形状不看插入次序", 28),
                       T("Patricia：压掉单孩子层，内部结点只记位号", 28, C_YELLOW),
                       T("内部结点数 = 键数 − 1，与键长无关", 28, C_GREEN),
                       T("插入：降到叶求首个不同位 → 从根重走，插到位号递增处", 26),
                       T("查找：降到叶，再比一次完整关键码", 26, C_RED)).arrange(DOWN, buff=0.42).move_to([0, 0.6, 0])
        cues = ("Trie 按关键码空间分解", "Patricia 把", "个数恒为", "插入时", "查找降到叶")
        for it, c in zip(items, cues):
            self.wait_cue(c)
            self.play(FadeIn(it, shift=UP * 0.15), run_time=0.6)
        self.wait(max(0.1, self.left()))
        self.play(FadeOut(items), run_time=0.7)
