"""广义表：共享之后，谁来回收（3B1B 风格）。

由 make.py 驱动，时间轴约定见 cs101/cinematic/cine.py。画面里的数字都取自 genlistdata——它把教材
code/ch12/gen_list/modern.hpp（GenNode、cons、引用计数 release）与 code/ch12/storage_recovery/modern.hpp
（显式栈标记–清除）逐函数翻成 Python，test_genlist.py 与 C++ demo 输出逐行对拍。
"""
from __future__ import annotations

import sys
from pathlib import Path

from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).resolve().parent))
import genlistdata as G  # noqa: E402
from cine import *  # noqa: E402,F403

F = G.film()
CW, CH = 1.0, 0.44          # 表结点（头 | 尾）的宽高


def mono(s, size=22, color=WHITE):
    return Text(s, font=MONO, font_size=size, color=color)


def code_block(lines, size=21, buff=0.1):
    """Text 会吃掉行首空格：按缩进量手工右移，保住代码的层次。"""
    rows = VGroup(*[mono(s.lstrip(" ") or " ", size) for s in lines]).arrange(DOWN, aligned_edge=LEFT, buff=buff)
    cw = mono("M" * 10, size).width / 10
    for r, s in zip(rows, lines):
        r.shift(RIGHT * cw * (len(s) - len(s.lstrip(" "))))
    return rows


class Cell(VGroup):
    """表结点：左半格引出表头指针，右半格引出表尾指针；尾为空时画斜杠。"""

    def __init__(self, pos, nil_tail=False, color=C_BLUE):
        box = Rectangle(width=CW, height=CH, stroke_color=color, stroke_width=3)
        mid = Line(box.get_top(), box.get_bottom(), stroke_color=color, stroke_width=2)
        hd = Dot(radius=0.05, color=WHITE).move_to(box.get_center() + LEFT * CW / 4)
        parts = [box, mid, hd]
        if nil_tail:
            parts.append(Line(box.get_corner(UR) + LEFT * 0.06 + DOWN * 0.04, mid.get_bottom() + RIGHT * 0.06 + UP * 0.04,
                              stroke_color=C_GREY, stroke_width=2))
        else:
            parts.append(Dot(radius=0.05, color=WHITE).move_to(box.get_center() + RIGHT * CW / 4))
        super().__init__(*parts)
        self.move_to(pos)
        self.box = box

    def hpt(self):
        return self.box.get_center() + LEFT * CW / 4

    def tpt(self):
        return self.box.get_center() + RIGHT * CW / 4


class AtomMob(VGroup):
    def __init__(self, ch, pos, color=C_TEAL):
        c = Circle(radius=0.26, stroke_color=color, stroke_width=3)
        t = T(ch, 26, WHITE)
        super().__init__(c, t)
        self.move_to(pos)
        self.circ = c


def harrow(cell, target, color=WHITE):
    s = cell.hpt()
    e = target.get_top() if abs(target.get_x() - s[0]) < 0.6 else target.get_top() + (LEFT if target.get_x() > s[0] else RIGHT) * 0.12
    return Arrow(s, e, buff=0.06, stroke_width=3, color=color, tip_length=0.15, max_tip_length_to_length_ratio=0.3)


def tarrow(cell, target, color=WHITE):
    return Arrow(cell.tpt(), target.get_left(), buff=0.06, stroke_width=3, color=color, tip_length=0.15)


def badge(n, mob, color=C_YELLOW):
    return T(str(n), 22, color).next_to(mob, UR, buff=0.02)


class GenListLesson(Lesson):
    def construct(self):
        for b in ("title", "headtail", "kinds", "node", "share", "cycle", "mark", "recap"):
            getattr(self, f"{b}_beat")()
        self.finish()

    def cue_start(self, key, default=None):
        return next((c["start"] for c in self.cue_times() if key in c["text"]), default)

    def wait_cue(self, key):
        t = self.cue_start(key)
        if t is not None:
            self.wait_until(t)

    def end_beat(self, *mobs):
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(VGroup(*mobs)), run_time=0.5)

    # ---------------------------------------------------------------- 片头
    def title_beat(self):
        self.beat("title")
        js = VGroup(mono('{ "id": 7,', 26), mono('  "tags": ["x", ["y", "z"]] }', 26)).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
        js.move_to([-3.0, 2.2, 0])
        # 语法树小样
        pts = {"+": [3.6, 2.7, 0], "a": [2.8, 1.7, 0], "*": [4.4, 1.7, 0], "b": [3.9, 0.8, 0], "c": [4.9, 0.8, 0]}
        ast = VGroup()
        for u, v in (("+", "a"), ("+", "*"), ("*", "b"), ("*", "c")):
            ast.add(Line(pts[u], pts[v], stroke_color=C_GREY, stroke_width=2, buff=0.22))
        for k, p in pts.items():
            ast.add(VGroup(Circle(radius=0.22, stroke_color=C_BLUE, stroke_width=2).move_to(p), T(k, 22).move_to(p)))
        self.play(FadeIn(js, shift=RIGHT * 0.2), run_time=0.8)
        self.wait_cue("编译器的语法树")
        self.play(FadeIn(ast), run_time=0.8)
        self.wait_cue("教材把这类东西叫广义表")
        name = T("广义表", 56, C_YELLOW).move_to([0, -0.3, 0])
        rule = T("元素 = 原子  或  另一个广义表", 32).move_to([0, -1.2, 0])
        self.play(Write(name), run_time=0.8)
        self.play(FadeIn(rule, shift=UP * 0.2), run_time=0.6)
        self.wait_cue("一旦允许子表被共享")
        q = T("共享？成环？ → 谁来回收", 30, C_RED).move_to([0, -2.2, 0])
        self.play(FadeIn(q), run_time=0.6)
        self.end_beat(js, ast, name, rule, q)

    # ---------------------------------------------------------------- 头尾分解
    def headtail_beat(self):
        self.beat("headtail")
        s = F["L"]
        chars = T(s, 52).move_to([0, 2.6, 0])          # 无空格：每个字形就是一个字符
        self.play(FadeIn(chars), run_time=0.6)
        # 下标：(a,(b,c),d) → a 在 1，子表 3..7，d 在 9
        self.wait_cue("表头是第一个元素")
        h = T(f"head(L) = {F['head']}", 30, C_YELLOW).move_to([-3.2, 1.4, 0])
        self.play(chars[1].animate.set_color(C_YELLOW), FadeIn(h), run_time=0.6)
        self.wait_cue("表尾是去掉表头")
        t = T(f"tail(L) = {F['tail']}", 30, C_TEAL).move_to([2.6, 1.4, 0])
        self.play(*[chars[i].animate.set_color(C_TEAL) for i in range(3, 10)], FadeIn(t), run_time=0.6)
        self.wait_cue("再拆子表")
        sub = VGroup(T(f"head((b,c)) = {F['sub_head']}", 28), T(f"tail((b,c)) = {F['sub_tail']}", 28))
        sub.arrange(RIGHT, buff=1.0).move_to([0, 0.4, 0])
        box = SurroundingRectangle(chars[3:8], color=C_BLUE, buff=0.08)
        self.play(Create(box), FadeIn(sub[0]), run_time=0.6)
        self.play(FadeIn(sub[1]), run_time=0.5)
        self.wait_cue("注意尾永远是表")
        ring = SurroundingRectangle(sub[1][-3:], color=C_RED, buff=0.06)
        note = T("尾永远是表：(c)，不是 c", 26, C_RED).move_to([2.6, -0.4, 0])
        self.play(Create(ring), FadeIn(note), run_time=0.6)
        self.wait_cue("唯一拆成头加尾")
        rec = T("非空表 = 头 + 尾  →  递归：先处理头，再处理尾", 28, C_GREEN).move_to([0, -1.1, 0])
        self.play(FadeIn(rec, shift=UP * 0.15), run_time=0.6)
        self.wait_cue("三个指标")
        stats = VGroup(
            VGroup(T("长度", 26, C_GREY), T(str(F["length"]), 34, C_YELLOW), T("只数最外层", 22, C_GREY)),
            VGroup(T("深度", 26, C_GREY), T(str(F["depth"]), 34, C_YELLOW), T("进到子表里", 22, C_GREY)),
            VGroup(T("原子", 26, C_GREY), T(str(F["atoms"]), 34, C_YELLOW), T("走遍所有层", 22, C_GREY)))
        for g in stats:
            g.arrange(RIGHT, buff=0.25)
        stats.arrange(RIGHT, buff=0.9).move_to([0, -2.1, 0])
        cues = ["长度三", "深度二", "原子四个"]
        for i, g in enumerate(stats):
            self.wait_cue(cues[i])
            self.play(FadeIn(g, shift=UP * 0.15), run_time=0.5)
        self.end_beat(chars, h, t, sub, box, ring, note, rec, stats)

    # ---------------------------------------------------------------- 四类
    def kinds_beat(self):
        self.beat("kinds")
        xs = [-5.1, -1.7, 1.7, 5.1]

        def node(p, lab=None, r=0.13):
            if lab is None:
                return Dot(p, radius=r, color=C_BLUE)
            return VGroup(Circle(radius=0.2, stroke_color=C_TEAL, stroke_width=2).move_to(p), T(lab, 20).move_to(p))

        def ln(a, b):
            return Arrow(a, b, buff=0.2, stroke_width=2.5, color=C_GREY, tip_length=0.13)

        panels = []
        y0 = 1.3
        # 线性表 (a,b,c)
        x = xs[0]
        r = [x, y0, 0]
        kids = [[x - 0.8, y0 - 1.2, 0], [x, y0 - 1.2, 0], [x + 0.8, y0 - 1.2, 0]]
        panels.append(VGroup(node(r), *[ln(r, k) for k in kids], *[node(k, c) for k, c in zip(kids, "abc")]))
        # 纯表 (a,(b,c))
        x = xs[1]
        r, s = [x, y0, 0], [x + 0.5, y0 - 1.0, 0]
        a, b, c = [x - 0.6, y0 - 1.0, 0], [x, y0 - 2.0, 0], [x + 1.0, y0 - 2.0, 0]
        panels.append(VGroup(node(r), node(s), ln(r, a), ln(r, s), ln(s, b), ln(s, c), node(a, "a"), node(b, "b"), node(c, "c")))
        # 再入表 ((b,c),(b,c),d)：两条边指向同一子表
        x = xs[2]
        r, s = [x, y0, 0], [x - 0.3, y0 - 1.0, 0]
        d = [x + 0.8, y0 - 1.0, 0]
        b, c = [x - 0.8, y0 - 2.0, 0], [x + 0.2, y0 - 2.0, 0]
        e1 = CurvedArrow(np.array(r) + LEFT * 0.15, np.array(s) + UP * 0.15 + LEFT * 0.1, angle=0.6, color=C_YELLOW, stroke_width=2.5, tip_length=0.13)
        e2 = CurvedArrow(np.array(r) + DOWN * 0.12, np.array(s) + RIGHT * 0.15, angle=-0.6, color=C_YELLOW, stroke_width=2.5, tip_length=0.13)
        panels.append(VGroup(node(r), node(s), e1, e2, ln(r, d), ln(s, b), ln(s, c), node(d, "d"), node(b, "b"), node(c, "c")))
        # 循环表 L = (a, L)
        x = xs[3]
        r = [x, y0 - 0.4, 0]
        a = [x - 0.6, y0 - 1.6, 0]
        loop = CurvedArrow(np.array(r) + RIGHT * 0.14 + DOWN * 0.06, np.array(r) + UP * 0.14 + RIGHT * 0.02, angle=4.6,
                           color=C_RED, stroke_width=3, tip_length=0.14).scale(2.6, about_point=np.array(r) + RIGHT * 0.05 + UP * 0.05)
        panels.append(VGroup(node(r), ln(r, a), node(a, "a"), loop))
        names = ["线性表", "纯表", "再入表", "循环表（递归表）"]
        forms = ["元素全是原子", "每个子表只出现一次 = 树", "子表可共享 = DAG", "子表可包含自己 = 有回路"]
        exs = ["(a,b,c)", "(a,(b,c))", "((b,c),(b,c),d)", "L:(a,L)"]
        cues = ["线性表", "纯表", "再入表", "循环表"]
        cols = [C_GREY, C_GREEN, C_YELLOW, C_RED]
        heads = VGroup()
        for i in range(4):
            self.wait_cue(cues[i])
            hd = T(names[i], 28, cols[i]).move_to([xs[i], 2.75, 0])
            fm = T(forms[i], 20, C_GREY).move_to([xs[i], -1.35, 0])
            ex = mono(exs[i], 22).move_to([xs[i], -1.85, 0])
            heads.add(hd, fm, ex)
            self.play(FadeIn(hd), FadeIn(panels[i]), FadeIn(fm), FadeIn(ex), run_time=0.7)
        self.wait_cue("深度是无穷大")
        inf = T("深度 = ∞", 24, C_RED).move_to([xs[3], 2.25, 0])
        arrow = Arrow([-6.0, -2.6, 0], [6.0, -2.6, 0], color=C_GREY, stroke_width=3, buff=0)
        lab = T("限制越来越少", 22, C_GREY).next_to(arrow, UP, buff=0.06).shift(RIGHT * 4.6)
        self.play(FadeIn(inf), GrowArrow(arrow), FadeIn(lab), run_time=0.8)
        self.end_beat(heads, *panels, inf, arrow, lab)

    # ---------------------------------------------------------------- GenNode 与 cons
    def node_beat(self):
        self.beat("node")
        code = code_block((
            "struct GenNode {",
            "  Tag tag;        // Atom / List",
            "  char value;     // 原子的值",
            "  GenNode* head;  // 表头",
            "  GenNode* tail;  // 表尾，空表 = nullptr",
            "  size_t refs;    // 引用计数",
            "};"), 21, 0.12).move_to([-4.0, 1.4, 0])
        self.play(FadeIn(code[0]), FadeIn(code[6]), run_time=0.5)
        for i, key in ((1, "一个标签"), (2, "原子结点存"), (3, "表结点存两根指针"), (4, "空表就是空指针"), (5, "引用计数")):
            self.wait_cue(key)
            if i == 3:
                self.play(FadeIn(code[3], shift=RIGHT * 0.1), FadeIn(code[4], shift=RIGHT * 0.1), run_time=0.5)
            elif i == 4:
                self.play(Indicate(code[4], color=C_YELLOW), run_time=0.5)
            else:
                self.play(FadeIn(code[i], shift=RIGHT * 0.1), run_time=0.4)
        self.wait_cue("沿表尾串起来")
        y1, y2, y3 = 2.4, 1.1, -0.1
        L1, L2, L3 = Cell([0.4, y1, 0]), Cell([2.2, y1, 0]), Cell([5.4, y1, 0], nil_tail=True)
        S1, S2 = Cell([2.2, y2, 0]), Cell([3.9, y2, 0], nil_tail=True)
        a = AtomMob("a", [L1.hpt()[0], y2, 0])
        d = AtomMob("d", [L3.hpt()[0], y2, 0])
        b = AtomMob("b", [S1.hpt()[0], y3, 0])
        c = AtomMob("c", [S2.hpt()[0], y3, 0])
        top = VGroup(L1, L2, L3, tarrow(L1, L2), tarrow(L2, L3))
        heads = VGroup(harrow(L1, a), a, harrow(L2, S1), S1, tarrow(S1, S2), S2, harrow(S1, b), b, harrow(S2, c), c,
                       harrow(L3, d), d)
        lab = mono("L = (a,(b,c),d)", 24, C_YELLOW).move_to([2.9, 3.3, 0])
        self.play(FadeIn(lab), LaggedStart(*[FadeIn(m) for m in top], lag_ratio=0.3), run_time=1.4)
        self.play(LaggedStart(*[FadeIn(m) for m in heads], lag_ratio=0.12), run_time=2.0)
        self.wait_cue("拼接函数 cons")
        cons = VGroup(mono("cons(head, tail):", 22, C_YELLOW),
                      mono("  node = new GenNode{List, head, tail}", 21),
                      mono("  retain(head); retain(tail);", 21, C_TEAL)).arrange(DOWN, aligned_edge=LEFT, buff=0.1)
        cons.move_to([-3.4, -1.6, 0])
        self.play(FadeIn(cons, shift=UP * 0.15), run_time=0.7)
        self.wait_cue("各加一次计数")
        bs = VGroup(*[badge(1, m) for m in (L1, L2, L3, S1, S2)])
        self.play(FadeIn(bs), Indicate(cons[2], color=C_YELLOW), run_time=0.7)
        self.wait_cue("这叫共享")
        sh = T("共享，不是拷贝", 30, C_GREEN).move_to([3.2, -1.6, 0])
        self.play(FadeIn(sh), run_time=0.5)
        self.end_beat(code, top, heads, lab, cons, bs, sh)

    # ---------------------------------------------------------------- 共享与释放
    def share_beat(self):
        self.beat("share")
        sh = F["share"]
        H1, H2 = Cell([-2.4, 2.2, 0]), Cell([0.6, 2.2, 0], nil_tail=True)
        S1, S2 = Cell([-1.0, 0.6, 0]), Cell([0.9, 0.6, 0], nil_tail=True)
        b = AtomMob("b", [S1.hpt()[0], -0.7, 0])
        c = AtomMob("c", [S2.hpt()[0], -0.7, 0])
        sub = VGroup(S1, S2, tarrow(S1, S2), harrow(S1, b), b, harrow(S2, c), c)
        handle = VGroup(RoundedRectangle(width=1.3, height=0.5, corner_radius=0.1, stroke_color=C_PURPLE),
                        mono("shared", 22, C_PURPLE)).move_to([-4.4, 0.6, 0])
        h_ar = Arrow(handle.get_right(), S1.get_left(), buff=0.06, color=C_PURPLE, stroke_width=3, tip_length=0.15)
        refs = {"S1": 1}
        bS1 = badge(1, S1)
        self.wait_cue("先读入子表")
        self.play(FadeIn(sub), FadeIn(handle), GrowArrow(h_ar), FadeIn(bS1), run_time=0.9)
        self.wait_cue("再把它拼两次")
        a2 = harrow(H2, S1)
        self.play(FadeIn(H2), GrowArrow(a2), Transform(bS1, badge(sh["refs_after_inner"], S1)), run_time=0.7)
        a1 = Arrow(H1.hpt(), S1.box.get_top() + LEFT * 0.3, buff=0.06, stroke_width=3, color=WHITE, tip_length=0.15)
        t12 = tarrow(H1, H2)
        txt = mono(sh["text"], 26, C_YELLOW).move_to([-0.9, 3.25, 0])
        self.play(FadeIn(H1), GrowArrow(a1), GrowArrow(t12), Transform(bS1, badge(sh["refs_after_host"], S1)),
                  FadeIn(txt), run_time=0.8)
        bH = VGroup(badge(1, H1), badge(1, H2))
        self.play(FadeIn(bH), run_time=0.3)
        self.wait_cue("计数是三")
        three = VGroup(h_ar, a1, a2)
        self.play(*[a.animate.set_color(C_YELLOW) for a in three], Indicate(bS1, scale_factor=1.6), run_time=0.9)
        who = T("shared 句柄 + 两个表结点 = 3 处", 24, C_YELLOW).move_to([-3.6, -1.7, 0])
        self.play(FadeIn(who), run_time=0.5)
        self.play(h_ar.animate.set_color(C_PURPLE), a1.animate.set_color(WHITE), a2.animate.set_color(WHITE), run_time=0.4)
        self.wait_cue("像树那样递归删除")
        p1 = VGroup(H1.copy(), a1.copy()).set_color(C_RED)
        p2 = VGroup(H2.copy(), a2.copy()).set_color(C_RED)
        twice = T(f"按树递归删：b c 被删 {F['naive_hits_shared']} 次 ✗", 26, C_RED).move_to([-3.6, -2.3, 0])
        self.play(ShowPassingFlash(p1, time_width=0.8), run_time=0.8)
        self.play(ShowPassingFlash(p2, time_width=0.8), Indicate(S1, color=C_RED), run_time=0.8)
        self.play(FadeIn(twice), run_time=0.5)
        self.wait_cue("计数减到零时")
        rule = mono("while (node && --node->refs == 0) { delete … }", 21, C_GREEN).move_to([3.4, -1.7, 0])
        self.play(FadeOut(who), FadeOut(twice), FadeIn(rule), run_time=0.6)
        # 右下日志
        logs = VGroup()

        def log(s, col=WHITE):
            m = T(s, 22, col)
            if len(logs):
                m.next_to(logs[-1], DOWN, aligned_edge=LEFT, buff=0.1)
            else:
                m.move_to([-6.2, -1.7, 0], aligned_edge=LEFT)
            logs.add(m)
            return FadeIn(m, shift=RIGHT * 0.1)
        self.wait_cue("先析构 shared")
        self.play(FadeOut(handle), FadeOut(h_ar), Transform(bS1, badge(sh["drop_shared"][0][2], S1)),
                  log("析构 shared：b c 计数 3→2，不删"), run_time=0.8)
        self.wait_cue("再析构外层表")
        self.wait_cue("删掉第一个结点")
        dead = lambda *ms: [m.animate.set_opacity(0.15) for m in ms]  # noqa: E731
        self.play(*dead(H1, a1, t12, bH[0]), Transform(bS1, badge(1, S1)), log("删 H1，表头 b c 计数 2→1"), run_time=0.8)
        self.wait_cue("顺着表尾删第二个结点")
        self.play(*dead(H2, a2, bH[1]), Transform(bS1, badge(0, S1, C_RED)), log("删 H2，表头 b c 计数 1→0"), run_time=0.8)
        self.wait_cue("这才被删")
        self.play(*dead(sub), FadeOut(bS1), log("删 b c 子表：只删一次 ✓", C_GREEN), run_time=0.9)
        dels = sh["del_host"]
        order = T("删除顺序：" + " → ".join(dels), 22, C_GREY).move_to([3.4, -2.3, 0])
        self.play(FadeIn(order), run_time=0.5)
        self.end_beat(H1, H2, a1, a2, t12, bH, sub, txt, rule, logs, order)

    # ---------------------------------------------------------------- 环：计数掉不到零
    def cycle_beat(self):
        self.beat("cycle")
        code = code_block((
            "void release(GenNode* node) {",
            "  while (node && --node->refs == 0) {",
            "    head = node->head; tail = node->tail;",
            "    delete node;",
            "    release(head);   // 表头：递归",
            "    node = tail;     // 表尾：循环",
            "  }",
            "}"), 22, 0.1).move_to([-2.6, 1.6, 0])
        self.play(FadeIn(code), run_time=0.7)
        self.play(code[4].animate.set_color(C_YELLOW), code[5].animate.set_color(C_TEAL), run_time=0.5)
        long = T("30000 个元素的长表：栈深只跟嵌套层数走", 24, C_TEAL).move_to([-2.6, -0.2, 0])
        self.play(FadeIn(long), run_time=0.5)
        self.wait_cue("收不回的情形")
        self.play(FadeOut(long), code.animate.set_opacity(0.35), run_time=0.5)
        Cm = VGroup(Circle(radius=0.42, stroke_color=C_RED, stroke_width=3), T("C", 30)).move_to([3.4, 0.9, 0])
        Dm = VGroup(Circle(radius=0.42, stroke_color=C_RED, stroke_width=3), T("D", 30)).move_to([5.6, 0.9, 0])
        e1 = CurvedArrow(Cm.get_top() + RIGHT * 0.2, Dm.get_top() + LEFT * 0.2, angle=-1.0, color=WHITE, stroke_width=3, tip_length=0.16)
        e2 = CurvedArrow(Dm.get_bottom() + LEFT * 0.2, Cm.get_bottom() + RIGHT * 0.2, angle=-1.0, color=WHITE, stroke_width=3, tip_length=0.16)
        self.wait_cue("C 指着 D")
        self.play(FadeIn(Cm), FadeIn(Dm), Create(e1), Create(e2), run_time=1.0)
        self.wait_cue("外面谁也够不着")
        rc, rd = F["cycle"]
        root = VGroup(Square(0.6, stroke_color=C_GREY), T("根", 24, C_GREY)).move_to([1.2, -0.9, 0])
        cross = Cross(Line([1.7, -0.6, 0], [2.9, 0.5, 0]), stroke_color=C_RED, stroke_width=4, scale_factor=0.35)
        miss = DashedLine(root.get_right(), Cm.get_bottom() + LEFT * 0.2, color=C_GREY)
        self.play(FadeIn(root), Create(miss), FadeIn(cross), run_time=0.7)
        self.wait_cue("计数永远是一")
        b1 = T(f"refs = {rc}", 24, C_YELLOW).next_to(Cm, UP, buff=0.55)
        b2 = T(f"refs = {rd}", 24, C_YELLOW).next_to(Dm, UP, buff=0.55)
        self.play(FadeIn(b1), FadeIn(b2), run_time=0.5)
        never = T("永远掉不到 0 → 漏掉", 26, C_RED).move_to([4.5, -1.3, 0])
        self.play(FadeIn(never), Indicate(b1, color=C_RED), Indicate(b2, color=C_RED), run_time=0.8)
        self.wait_cue("自底向上拼表")
        bu = T("cons 自底向上建表 → 造不出环", 24, C_GREEN).move_to([-2.6, -1.4, 0])
        self.play(FadeIn(bu), run_time=0.5)
        self.wait_cue("换一种思路")
        nxt = T("有环？换思路：从根出发看可达性", 26, C_YELLOW).move_to([0, -2.3, 0])
        self.play(FadeIn(nxt), run_time=0.5)
        self.end_beat(code, Cm, Dm, e1, e2, root, cross, miss, b1, b2, never, bu, nxt)

    # ---------------------------------------------------------------- 标记–清除
    def mark_beat(self):
        self.beat("mark")
        ms = F["ms"]
        head = T("标记–清除：只问从根能不能走到", 30, C_YELLOW).move_to([0, 3.3, 0])
        self.play(FadeIn(head), run_time=0.6)
        pos = {"R": [-5.6, 1.6, 0], "A": [-3.8, 1.6, 0], "B": [-2.0, 1.6, 0], "C": [-4.8, -0.6, 0], "D": [-2.8, -0.6, 0]}
        objs = {}
        for k in "ABCD":
            objs[k] = VGroup(Circle(radius=0.36, stroke_color=WHITE, stroke_width=3), T(k, 28)).move_to(pos[k])
        R = VGroup(Square(0.62, stroke_color=C_PURPLE, stroke_width=3), T("R", 26, C_PURPLE)).move_to(pos["R"])
        rl = T("根", 22, C_PURPLE).next_to(R, UP, buff=0.12)
        ar = lambda a, b: Arrow(a.get_right(), b.get_left(), buff=0.06, stroke_width=3, color=C_GREY, tip_length=0.15)  # noqa: E731
        eRA, eAB = ar(R, objs["A"]), ar(objs["A"], objs["B"])
        eCD = CurvedArrow(objs["C"].get_top() + RIGHT * 0.15, objs["D"].get_top() + LEFT * 0.15, angle=-0.9, color=C_GREY, stroke_width=3, tip_length=0.15)
        eDC = CurvedArrow(objs["D"].get_bottom() + LEFT * 0.15, objs["C"].get_bottom() + RIGHT * 0.15, angle=-0.9, color=C_GREY, stroke_width=3, tip_length=0.15)
        heap = DashedVMobject(RoundedRectangle(width=4.6, height=4.0, corner_radius=0.2, stroke_color=C_GREY)).move_to([-2.9, 0.45, 0])
        hl = T("堆", 22, C_GREY).move_to([-1.0, -1.15, 0])
        self.wait_cue("根就是栈上的指针")
        self.play(FadeIn(R), FadeIn(rl), run_time=0.5)
        self.wait_cue("例子里根 R")
        self.play(FadeIn(heap), FadeIn(hl), *[FadeIn(o) for o in objs.values()], GrowArrow(eRA), GrowArrow(eAB),
                  Create(eCD), Create(eDC), run_time=1.2)
        # 右侧表
        cols_x = [1.2, 3.4, 5.4]
        hdr = VGroup(*[T(s, 24, C_GREY).move_to([x, 2.2, 0]) for s, x in zip(("阶段", "待处理栈", "已标记"), cols_x)])
        rule = Line([0.2, 1.9, 0], [6.4, 1.9, 0], stroke_color=C_GREY, stroke_width=1.5)
        self.wait_cue("显式栈")
        self.play(FadeIn(hdr), Create(rule), run_time=0.5)
        rows = VGroup()

        def mark(k):
            return objs[k][0].animate.set_fill(C_YELLOW, 0.35).set_stroke(C_YELLOW)

        def row(i, cells):
            y = 1.5 - 0.55 * i
            r = VGroup(*[T(s, 24, col).move_to([x, y, 0]) for (s, col), x in zip(cells, cols_x)])
            rows.add(r)
            return FadeIn(r, shift=RIGHT * 0.1)
        tr = ms["trace"]
        cue_of = ["A 先标记", "弹出 A", "弹出 B"]
        for i, (what, stack, marked) in enumerate(tr):
            self.wait_cue(cue_of[i])
            stage = what if isinstance(what, str) else f"弹出 {what[1]}"
            cells = [(stage, WHITE), (" ".join(stack) or "空", C_TEAL), ("、".join(marked), C_YELLOW)]
            anims = [row(i, cells)]
            if i == 0:
                anims += [mark("A"), eRA.animate.set_color(C_YELLOW)]
            elif what[2]:
                anims += [mark(k) for k in what[2]] + [eAB.animate.set_color(C_YELLOW)]
            self.play(*anims, run_time=0.7)
        self.wait_cue("清除阶段")
        self.play(row(3, [("清除", WHITE), ("留 " + "、".join(ms["keep"]), C_GREEN), ("收 " + "、".join(ms["swept"]), C_RED)]),
                  run_time=0.6)
        self.wait_cue("标记清零")
        self.play(*[objs[k][0].animate.set_fill(opacity=0).set_stroke(C_GREEN) for k in ms["keep"]], run_time=0.6)
        self.wait_cue("一起回收")
        gone = VGroup(objs["C"], objs["D"], eCD, eDC)
        self.play(gone.animate.set_color(C_RED), run_time=0.4)
        self.play(FadeOut(gone, scale=0.6), run_time=0.7)
        cnt = T(f"回收 {ms['reclaimed']} 个：计数不为零，照样回收", 24, C_RED).move_to([3.4, -1.0, 0])
        self.play(FadeIn(cnt), run_time=0.5)
        self.wait_cue("先标记再入栈")
        tip = T("先标记，再入栈 —— 环上的结点不会被反复压栈", 26, C_YELLOW).move_to([0, -2.3, 0])
        self.play(FadeIn(tip), run_time=0.6)
        self.end_beat(head, R, rl, objs["A"], objs["B"], eRA, eAB, heap, hl, hdr, rule, rows, cnt, tip)

    # ---------------------------------------------------------------- 收束
    def recap_beat(self):
        self.beat("recap")
        items = [("头 + 尾", "递归照着定义写：先头后尾", C_YELLOW, "拆成头加尾"),
                 ("引用计数", "共享结点只删一次", C_TEAL, "引用计数保证"),
                 ("标记–清除", "按可达性回收，环也收得回", C_RED, "交给标记清除")]
        rows = VGroup()
        for i, (a, b, col, cue) in enumerate(items):
            self.wait_cue(cue)
            r = VGroup(T(a, 34, col), T(b, 28)).arrange(RIGHT, buff=0.5).move_to([0, 1.6 - 1.2 * i, 0])
            rows.add(r)
            self.play(FadeIn(r, shift=UP * 0.2), run_time=0.7)
        self.wait(max(0.1, self.left()))
        self.play(FadeOut(rows), run_time=0.7)
