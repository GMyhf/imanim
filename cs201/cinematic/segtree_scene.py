"""线段树：把区间拆成对数个整块（3B1B 风格）。

由 make.py 驱动，时间轴约定见 cs101/cinematic/cine.py。建树、查询、修改、Lazy 记账与下传的每一步都来自
segtreedata 里课件代码的插桩轨迹（test_segtree.py 与暴力数组对撞）。n = 8 是 2 的幂，迭代写法的格子编号与
递归写法的结点编号恰好一致，所以两种线段树共用同一张图。
"""
from __future__ import annotations

import sys
from pathlib import Path

from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).resolve().parent))
import segtreedata as G  # noqa: E402
from cine import *  # noqa: E402,F403

F = G.film()
N = len(G.DATA)


def cell(v, w=0.8, h=0.56, color=C_GREY, size=24):
    r = Rectangle(width=w, height=h, stroke_color=color, stroke_width=2).set_fill(BG, 1)
    return VGroup(r, T(str(v), size))


def row(vals, y, x0, w=0.8, gap=0.08, size=24):
    g = VGroup(*[cell(v, w, size=size) for v in vals])
    for i, c in enumerate(g):
        c.move_to([x0 + i * (w + gap), y, 0])
    return g


def idx_row(cells, start=0, size=16, buff=0.12):
    return VGroup(*[T(str(start + i), size, C_GREY).next_to(c, UP, buff=buff) for i, c in enumerate(cells)])


class SegTreeLesson(Lesson):
    LEVEL_Y = [2.3, 1.05, -0.2, -1.45]

    def construct(self):
        for b in ("title", "prefix", "build", "query", "update", "lazy", "push", "compare"):
            getattr(self, f"{b}_beat")()
        self.finish()

    def cue_start(self, key, default=None):
        return next((c["start"] for c in self.cue_times() if key in c["text"]), default)

    def wait_cue(self, key):
        t = self.cue_start(key)
        if t is not None:
            self.wait_until(t)

    # ---------------------------------------------------------------- 工具
    def set_val(self, c, v, color=WHITE):
        new = T(str(v), 24, color).move_to(c[0])
        return Transform(c[1], new)

    def fill(self, c, color, op=0.35):
        return c[0].animate.set_fill(color, op).set_stroke(color)

    def unfill(self, c):
        return c[0].animate.set_fill(BG, 1).set_stroke(C_GREY)

    def pos(self, k):
        d = k.bit_length() - 1
        span = 2 ** d
        w = 1.3 * 8 / span
        return np.array([(k - span + 0.5) * w - 5.2, self.LEVEL_Y[d], 0])

    def make_tree(self, vals):
        cells = {k: cell(vals[k], 0.9, 0.56).move_to(self.pos(k)) for k in range(1, 2 * N)}
        lines = VGroup(*[Line(cells[k // 2].get_bottom(), cells[k].get_top(), stroke_color=C_GREY, stroke_width=2)
                         for k in range(2, 2 * N)])
        labs = {k: T(str(k), 16, C_GREY).next_to(cells[k], LEFT, buff=0.08) for k in cells}
        return cells, lines, labs

    # ---------------------------------------------------------------- 片头
    def title_beat(self):
        self.beat("title")
        a = row(G.DATA, 1.0, -3.1, w=0.8)
        ix = idx_row(a)
        self.play(LaggedStart(*[FadeIn(c, shift=DOWN * 0.2) for c in a], lag_ratio=0.1), FadeIn(ix), run_time=1.4)
        self.wait_cue("问下标二到七的和")
        br = Brace(VGroup(*a[2:7]), DOWN, color=C_YELLOW)
        q = T("a[2:7] 的和 = ?", 28, C_YELLOW).next_to(br, DOWN, buff=0.15)
        self.play(GrowFromCenter(br), FadeIn(q), run_time=0.7)
        self.wait_cue("再把某个数改掉")
        self.play(self.fill(a[2], C_RED), run_time=0.5)
        self.wait_cue("怎么做才能两头都快")
        t = T("查询、修改都要快", 30, C_TEAL).move_to([0, -2.2, 0])
        self.play(FadeIn(t), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(VGroup(a, ix, br, q, t)), run_time=0.5)

    # ---------------------------------------------------------------- 前缀和
    def prefix_beat(self):
        self.beat("prefix")
        a = row(G.DATA, 2.2, -3.1, w=0.8)
        al = T("a", 26, C_GREY).next_to(a, LEFT, buff=0.3)
        ia = idx_row(a)
        p = row(F["prefix"], 0.4, -3.55, w=0.8)
        pl = T("前缀和", 26, C_GREY).next_to(p, LEFT, buff=0.3)
        ip = idx_row(p)
        self.play(FadeIn(a), FadeIn(al), FadeIn(ia), run_time=0.6)
        self.wait_cue("开头补一个零")
        self.play(LaggedStart(*[FadeIn(c) for c in p], lag_ratio=0.12), FadeIn(ip), FadeIn(pl), run_time=1.4)
        l_, r = G.Q
        self.wait_cue("就是第七项减第二项")
        self.play(self.fill(p[r], C_GREEN), self.fill(p[l_], C_RED), run_time=0.6)
        eq = T(f"{F['prefix'][r]} − {F['prefix'][l_]} = {F['prefix_q']}", 30, C_GREEN).move_to([0, -0.6, 0])
        self.play(FadeIn(eq), run_time=0.5)
        self.wait_cue("可是把下标二的四改成九")
        k, v = G.UPD
        self.play(self.unfill(p[r]), self.unfill(p[l_]), FadeOut(eq), self.set_val(a[k], v, C_RED),
                  self.fill(a[k], C_RED), run_time=0.7)
        self.play(LaggedStart(*[self.fill(p[i], C_RED) for i in range(k + 1, N + 1)], lag_ratio=0.15), run_time=1.2)
        cnt = T(f"后面 {F['prefix_touched']} 个前缀和全要重算", 26, C_RED).move_to([0, -0.6, 0])
        self.play(FadeIn(cnt), run_time=0.5)
        self.wait_cue("前缀和查询是常数")
        tab = VGroup(
            VGroup(T("", 24), T("查询", 24, C_GREY), T("修改", 24, C_GREY)),
            VGroup(T("原数组", 24), T("O(n)", 24, C_RED), T("O(1)", 24, C_GREEN)),
            VGroup(T("前缀和", 24), T("O(1)", 24, C_GREEN), T("O(n)", 24, C_RED)),
            VGroup(T("线段树", 24, C_TEAL), T("O(log n)", 24, C_TEAL), T("O(log n)", 24, C_TEAL)))
        for i, rr in enumerate(tab):
            for j, m in enumerate(rr):
                m.move_to([-2.0 + 2.0 * j, -1.4 - 0.5 * i, 0])
        self.play(FadeIn(VGroup(tab[0], tab[1], tab[2])), run_time=0.7)
        self.wait_cue("就要线段树")
        self.play(FadeIn(tab[3]), run_time=0.5)
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(VGroup(a, al, ia, p, pl, ip, cnt, tab)), run_time=0.5)

    # ---------------------------------------------------------------- 迭代线段树：2n 个格子
    def build_beat(self):
        self.beat("build")
        tree0 = F["tree0"]
        cells, lines, labs = self.make_tree(tree0)
        self.cells, self.lines, self.labs = cells, lines, labs
        for k in range(1, N):
            cells[k][1].set_opacity(0)
        head = T("tree[1..15]：叶子在 8..15，孩子 2i、2i+1，父亲 i // 2", 24, C_GREY).move_to([0, 3.3, 0])
        self.play(FadeIn(head), run_time=0.5)
        self.wait_cue("八个数放在")
        self.play(*[FadeIn(cells[k]) for k in range(N, 2 * N)], *[FadeIn(labs[k]) for k in range(N, 2 * N)],
                  run_time=0.9)
        self.wait_cue("建树从七往一")
        self.play(*[FadeIn(cells[k]) for k in range(1, N)], *[FadeIn(labs[k]) for k in range(1, N)],
                  Create(lines), run_time=0.9)
        budget = max(3.0, (self.cue_start("每个格子管着", self.now + 8) - self.now) - 0.5)
        st = min(0.9, budget / (N - 1) / 1.2)
        for _, i, v in F["build_log"]:
            # 逐个 Indicate 场景里已有的结点：临时 VGroup 不在场景里，会被提到顶层盖住数字
            self.play(Indicate(cells[2 * i], color=C_TEAL, scale_factor=1.05),
                      Indicate(cells[2 * i + 1], color=C_TEAL, scale_factor=1.05), cells[i][1].animate.set_opacity(1),
                      run_time=st)
        self.wait_cue("每个格子管着")
        span = VGroup()
        for k in (2, 3, 6):
            d = k.bit_length() - 1
            lo = (k - 2 ** d) * (N >> d)
            hi = lo + (N >> d) - 1
            span.add(T(f"[{lo},{hi}]", 18, C_YELLOW).next_to(cells[k], RIGHT, buff=0.08))
        self.play(FadeIn(span), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(span), FadeOut(head), run_time=0.5)

    # ---------------------------------------------------------------- 区间查询：两端一起往上爬
    def query_beat(self):
        self.beat("query")
        cells = self.cells
        head = T("query(2, 7)：半开区间，两端加 n 后一起往上爬", 24, C_GREY).move_to([0, 3.3, 0])
        res = VGroup(T("res =", 26, C_YELLOW), T("0", 26, C_YELLOW)).arrange(RIGHT, buff=0.15).move_to([4.6, -2.5, 0])
        self.play(FadeIn(head), FadeIn(res), run_time=0.5)
        ml = T("l", 30, C_GREEN)
        mr = T("r", 30, C_RED)

        def put(m, k, side):
            if k >= 2 * N:
                return m.animate.move_to(cells[2 * N - 1].get_center() + RIGHT * 0.8)
            return m.animate.next_to(cells[k], DOWN, buff=0.08).shift(side * 0.18)
        log = F["q_log"]
        cues = {0: "两端先加 n", 1: "取十四", 2: "变成五和七", 3: "只能单独取五", 4: "取六号", 5: "再除以二"}
        first = True
        taken = []
        for i, (kind, *args) in enumerate(log):
            if i in cues:
                self.wait_cue(cues[i])
            if kind in ("level", "stop"):
                l_, r = args
                if first:
                    ml.next_to(cells[l_], DOWN, buff=0.08).shift(LEFT * 0.18)
                    mr.next_to(cells[r], DOWN, buff=0.08).shift(RIGHT * 0.18)
                    self.play(FadeIn(ml), FadeIn(mr), run_time=0.5)
                    first = False
                else:
                    self.play(put(ml, l_, LEFT), put(mr, r, RIGHT), run_time=0.7)
            else:
                k, v = args
                taken.append(k)
                self.play(self.fill(cells[k], C_YELLOW, 0.4), Transform(res[1], T(str(v), 26, C_YELLOW)
                                                                       .move_to(res[1]).align_to(res[1], LEFT)),
                          run_time=0.7)
        self.wait_cue("六加六加十")
        parts = " + ".join(str(F["tree0"][k]) for k in taken)
        eq = T(f"{parts} = {F['q']}", 28, C_YELLOW).move_to([0, -2.5, 0])
        self.play(FadeIn(eq), run_time=0.5)
        self.wait_cue("每层最多取两块")
        two = T("每层至多取两块 → O(log n)", 24, C_GREEN).move_to([-4.3, -2.5, 0])
        self.play(FadeIn(two), run_time=0.5)
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(VGroup(head, res, ml, mr, eq, two)), *[self.unfill(cells[k]) for k in taken],
                  run_time=0.5)

    # ---------------------------------------------------------------- 单点修改
    def update_beat(self):
        self.beat("update")
        cells = self.cells
        k, v = G.UPD
        head = T(f"update({k}, {v})：改叶子 {k + N}，再一路往上合并", 24, C_GREY).move_to([0, 3.3, 0])
        self.play(FadeIn(head), run_time=0.5)
        self.wait_cue("就是改十号叶子")
        log = F["u_log"]
        _, p, val = log[0]
        self.play(self.fill(cells[p], C_RED), self.set_val(cells[p], val), run_time=0.7)
        cues = ["五号用自己", "二号得", "一号得"]
        for (_, q, val, sib), cue in zip(log[1:], cues):
            self.wait_cue(cue)
            self.play(Indicate(cells[sib][0], color=C_TEAL, scale_factor=1.08), run_time=0.4)
            self.play(self.fill(cells[q], C_RED), self.set_val(cells[q], val), run_time=0.6)
        self.wait_cue("只碰了树高")
        t1 = T(f"只碰了 {len(log)} 个格子：O(log n)", 24, C_GREEN).move_to([-4.0, -2.5, 0])
        self.play(FadeIn(t1), run_time=0.5)
        self.wait_cue("合并函数只要满足结合律")
        t2 = T("func 只要满足结合律：和、max、min、gcd", 24, C_TEAL).move_to([2.4, -2.5, 0])
        self.play(FadeIn(t2), run_time=0.5)
        self.wait_cue("课件的第二个例子")
        t3 = T(f"max 版：[5, 1, 4, 2] 查 [1, 4) → {F['max_demo']}", 24, C_YELLOW).move_to([2.4, -2.5, 0])
        self.play(FadeOut(t2), FadeIn(t3), run_time=0.5)
        self.wait_cue("树状数组靠前缀相减")
        t4 = T("树状数组靠前缀相减：只能做和、异或", 24, C_GREY).move_to([2.4, -2.5, 0])
        self.play(FadeOut(t3), FadeIn(t4), run_time=0.5)
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(VGroup(head, t1, t4)), run_time=0.5)

    # ---------------------------------------------------------------- 递归线段树 + Lazy：只在整块上记账
    def lazy_beat(self):
        self.beat("lazy")
        cells, labs = self.cells, self.labs
        rng = F["ranges"]
        # 回到原数组，编号换成区间
        newlabs = {k: T(f"{lo}" if lo == hi else f"{lo}–{hi}", 16, C_GREY).next_to(cells[k], LEFT, buff=0.08)
                   for k, (lo, hi) in rng.items() if k < 2 * N}
        anims = [self.unfill(c) for c in cells.values()]
        anims += [self.set_val(cells[k], F["lz_sum0"][k]) for k in cells]
        anims += [FadeOut(labs[k]) for k in labs] + [FadeIn(newlabs[k]) for k in newlabs]
        head = T("递归线段树：每个结点管一段闭区间", 24, C_GREY).move_to([0, 3.3, 0])
        self.wait_cue("这时用递归线段树")
        self.play(*anims, FadeIn(head), run_time=1.0)
        self.wait_cue("给闭区间一到五")
        l_, r, v = G.ADD
        h2 = T(f"add({l_}, {r}, {v})：a[1..5] 每个加 10", 24, C_YELLOW).move_to([0, 3.3, 0])
        self.play(Transform(head, h2), run_time=0.5)
        badges = {}
        self.wait_cue("从根往下走")
        budget = max(4.0, (self.cue_start("根变成八十六", self.now + 12) - self.now) - 0.5)
        st = min(1.0, budget / len(F["add_log"]))
        tagged = []
        for kind, k, *rest in F["add_log"]:
            if kind == "down":
                self.play(Indicate(cells[k][0], color=C_GREY, scale_factor=1.06), run_time=st)
            elif kind == "tag":
                b = T(f"+{v}", 18, C_YELLOW).next_to(cells[k], DOWN, buff=0.04)
                badges[k] = b
                tagged.append(k)
                self.play(self.fill(cells[k], C_YELLOW, 0.3), self.set_val(cells[k], F["lz_sum1"][k], C_YELLOW),
                          FadeIn(b), run_time=st)
            else:
                self.play(self.set_val(cells[k], rest[0], C_TEAL), run_time=st)
        self.wait_cue("根变成八十六")
        t = T(f"只在 {len(tagged)} 个结点上记账；根 = 36 + 50 = {F['lz_sum1'][1]}", 24, C_GREEN).move_to([0, -2.6, 0])
        self.play(FadeIn(t), run_time=0.5)
        self.wait(max(0.1, self.left() - 0.5))
        self.badges, self.tagged, self.head, self.newlabs = badges, tagged, head, newlabs
        self.play(FadeOut(t), run_time=0.4)

    # ---------------------------------------------------------------- 查询：路过才下传
    def push_beat(self):
        self.beat("push")
        cells, badges = self.cells, self.badges
        res = T("", 26)

        def show(s, col):
            nonlocal res
            t = T(s, 26, col).move_to([0, -2.6, 0])
            self.play(FadeOut(res), FadeIn(t), run_time=0.4)
            res = t

        def hits(log):
            return [(k, s) for kind, k, *rest in log if kind == "hit" for s in [rest[-1]]]
        self.wait_cue("查询二到六")
        h = [k for k, _ in hits(F["q2_log"])]
        self.play(*[cells[k][0].animate.set_stroke(C_GREEN, 5) for k in h], run_time=0.7)
        show(" + ".join(str(s) for _, s in hits(F["q2_log"])) + f" = {F['q2']}　账不用交", C_GREEN)
        self.wait_cue("查全部")
        self.play(*[cells[k][0].animate.set_stroke(C_YELLOW if k in self.tagged else C_GREY, 2) for k in h],
                  cells[1][0].animate.set_stroke(C_GREEN, 5), run_time=0.6)
        show(f"根上直接是 {F['q3']}", C_GREEN)
        self.wait_cue("可要是查三到四")
        self.play(cells[1][0].animate.set_stroke(C_GREY, 2), run_time=0.4)
        show("查 [3, 4]：要穿过记了账的结点", C_YELLOW)
        self.wait_cue("先把账交给两个孩子")
        for kind, k, *rest in F["q4_log"]:
            if kind == "down":
                self.play(Indicate(cells[k][0], color=C_GREY, scale_factor=1.06), run_time=0.35)
            elif kind == "push":
                v = rest[0]
                anims = [FadeOut(badges.pop(k)), self.unfill(cells[k]), self.set_val(cells[k], F["lz_sum4"][k])]
                for c in (2 * k, 2 * k + 1):
                    b = T(f"+{v}", 18, C_YELLOW).next_to(cells[c], DOWN, buff=0.04)
                    badges[c] = b
                    anims += [FadeIn(b), self.fill(cells[c], C_YELLOW, 0.3),
                              self.set_val(cells[c], F["lz_sum4"][c], C_YELLOW)]
                self.play(*anims, run_time=0.9)
            else:
                self.play(cells[k][0].animate.set_stroke(C_GREEN, 5), run_time=0.5)
        self.wait_cue("查到的是")
        show(" + ".join(str(s) for _, s in hits(F["q4_log"])) + f" = {F['q4']}", C_GREEN)
        self.wait_cue("账拖到非走不可")
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(VGroup(*cells.values(), self.lines, *badges.values(), res, self.head,
                                 *self.newlabs.values())), run_time=0.6)

    # ---------------------------------------------------------------- 对照
    def compare_beat(self):
        self.beat("compare")
        rows = [["", "树状数组", "迭代线段树", "递归 + Lazy"],
                ["空间", "n", "2n", "4n"],
                ["运算", "可减", "结合律", "结合律"],
                ["区间修改", "差分技巧", "难", "✓"],
                ["代码量", "最短", "短", "长"]]
        cols = [C_GREY, C_BLUE, C_TEAL, C_YELLOW]
        g = VGroup()
        for i, rr in enumerate(rows):
            for j, s in enumerate(rr):
                col = cols[j] if i == 0 else (C_GREY if j == 0 else WHITE)
                if s == "✓":
                    col = C_GREEN
                g.add(T(s, 28 if i == 0 else 26, col).move_to([-4.5 + 3.0 * j, 2.2 - 0.85 * i, 0]))
        lines = VGroup(*[Line([-6.0, 2.2 - 0.85 * i + 0.42, 0], [6.0, 2.2 - 0.85 * i + 0.42, 0],
                              stroke_color=C_GREY, stroke_width=1, stroke_opacity=0.5) for i in range(1, 5)])
        self.wait_cue("树状数组空间")
        self.play(FadeIn(g[:4]), FadeIn(lines), FadeIn(VGroup(*[g[4 * i] for i in range(1, 5)])), run_time=0.7)
        for j, cue in ((1, "树状数组空间"), (2, "迭代线段树空间"), (3, "递归线段树加")):
            self.wait_cue(cue)
            self.play(FadeIn(VGroup(*[g[4 * i + j] for i in range(1, 5)]), shift=UP * 0.2), run_time=0.7)
        self.wait_cue("单点修改首选")
        fin = T("单点修改：前两种；区间加、区间赋值：才上 Lazy", 28, C_TEAL).move_to([0, -2.3, 0])
        self.play(FadeIn(fin), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.6))
        self.play(FadeOut(VGroup(g, lines, fin)), run_time=0.6)
