"""存储分配：挑块、分裂、合并（3B1B 风格）。

由 make.py 驱动，时间轴约定见 cs101/cinematic/cine.py。画面里的块表都取自 allocdata——它把教材
code/ch12/optimal_bst/modern.hpp 的 ReusableNodePool 与 code/ch12/memory_allocator/modern.hpp 的
BoundaryAllocator 逐函数翻成 Python，test_alloc.py 与 C++ demo、test.cpp 的断言逐条对拍。
"""
from __future__ import annotations

import sys
from pathlib import Path

from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).resolve().parent))
import allocdata as A  # noqa: E402
from cine import *  # noqa: E402,F403

F = A.film()


def mono(s, size=22, color=WHITE):
    return Text(s, font=MONO, font_size=size, color=color)


def code_block(lines, size=21, buff=0.1):
    """Text 会吃掉行首空格：按缩进量手工右移，保住代码的层次。"""
    rows = VGroup(*[mono(s.lstrip(" ") or " ", size) for s in lines]).arrange(DOWN, aligned_edge=LEFT, buff=buff)
    cw = mono("M" * 10, size).width / 10
    for r, s in zip(rows, lines):
        r.shift(RIGHT * cw * (len(s) - len(s.lstrip(" "))))
    return rows


def block(x0, w, y, h, free, label=None, size=20, color=None):
    """一个内存块：已分配 = 灰色实心，空闲 = 青色描边。"""
    if free:
        r = Rectangle(width=w, height=h, stroke_color=color or C_TEAL, stroke_width=2.5).set_fill(color or C_TEAL, 0.12)
    else:
        r = Rectangle(width=w, height=h, stroke_color=C_GREY, stroke_width=1.5).set_fill(color or C_GREY, 0.45)
    r.move_to([x0 + w / 2, y, 0])
    g = VGroup(r)
    if label is not None:
        g.add(T(str(label), size, WHITE if free else WHITE).move_to(r))
    return g


def bar(snap, x0, x1, y, h=0.5, total=None, labels=True, min_label=150, hot=None, size=20):
    """块表快照 [(offset, size, free)] → 一条内存条。hot: {offset: 颜色} 把某些块涂成指定颜色。"""
    total = total or sum(s for _, s, _ in snap)
    k = (x1 - x0) / total
    g = VGroup()
    for off, sz, fr in snap:
        col = (hot or {}).get(off)
        lab = sz if (labels and (fr or col) and sz >= min_label * 0 + 1) else None
        if lab is not None and sz * k < 0.42:
            lab = None
        b = block(x0 + off * k, sz * k, y, h, fr, lab, size, col)
        b.off, b.size, b.free = off, sz, fr
        g.add(b)
    return g


class AllocLesson(Lesson):
    def construct(self):
        for b in ("title", "pool", "guard", "fit", "select", "split", "frag", "merge", "fail", "recap"):
            getattr(self, f"{b}_beat")()
        self.finish()

    def cue_start(self, key, default=None):
        return next((c["start"] for c in self.cue_times() if key in c["text"]), default)

    def wait_cue(self, key):
        t = self.cue_start(key)
        if t is not None:
            self.wait_until(t)

    def swap(self, old, new, *anims, rt=0.7):
        """块数变化时用交叉淡入淡出代替 Transform（后者会把多出来的块拖成细条）。"""
        self.play(FadeOut(old), FadeIn(new), *anims, run_time=rt)
        return new

    def end_beat(self, *mobs):
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(VGroup(*mobs)), run_time=0.5)

    # ---------------------------------------------------------------- 片头
    def title_beat(self):
        self.beat("title")
        name = T("存储分配", 56, C_YELLOW).move_to([0, 2.2, 0])
        self.play(Write(name), run_time=0.8)
        self.wait_cue("先看所有结点一样大")
        eq = VGroup(*[block(-5.0 + 0.9 * i, 0.8, 0.8, 0.5, i % 3 != 1) for i in range(6)])
        l1 = T("等长结点", 26, C_GREY).next_to(eq, DOWN, buff=0.2)
        self.play(FadeIn(eq, lag_ratio=0.1), FadeIn(l1), run_time=0.8)
        self.wait_cue("再看大小不一的块")
        ws = [1.2, 0.4, 0.9, 0.3, 1.5]
        var = VGroup()
        x = 0.6
        for i, w in enumerate(ws):
            var.add(block(x, w, 0.8, 0.5, i % 2 == 0))
            x += w + 0.06
        l2 = T("变长块", 26, C_GREY).next_to(var, DOWN, buff=0.2)
        self.play(FadeIn(var, lag_ratio=0.1), FadeIn(l2), run_time=0.8)
        self.wait_cue("挑哪一块")
        steps = VGroup(T("挑块", 34, C_YELLOW), T("·", 34, C_GREY), T("分裂", 34, C_TEAL), T("·", 34, C_GREY),
                       T("合并", 34, C_GREEN)).arrange(RIGHT, buff=0.35).move_to([0, -1.4, 0])
        for i in (0, 2, 4):
            self.play(FadeIn(steps[i], shift=UP * 0.15), *([FadeIn(steps[i - 1])] if i else []), run_time=0.45)
        self.end_beat(name, eq, l1, var, l2, steps)

    # ---------------------------------------------------------------- 句柄池
    def pool_beat(self):
        self.beat("pool")
        head = T("可利用空间表", 30, C_YELLOW).move_to([-4.6, 3.3, 0])
        av = T("avail", 24, C_PURPLE).move_to([-5.7, 2.4, 0])
        nodes = VGroup(*[Square(0.45, stroke_color=C_TEAL).move_to([-4.6 + 1.1 * i, 2.4, 0]) for i in range(4)])
        links = VGroup(Arrow(av.get_right(), nodes[0].get_left(), buff=0.08, stroke_width=2.5, tip_length=0.13, color=C_GREY),
                       *[Arrow(nodes[i].get_right(), nodes[i + 1].get_left(), buff=0.05, stroke_width=2.5, tip_length=0.13,
                               color=C_GREY) for i in range(3)])
        nil = T("∧", 26, C_GREY).next_to(nodes[-1], RIGHT, buff=0.2)
        self.play(FadeIn(head), FadeIn(av), FadeIn(nodes), FadeIn(links), FadeIn(nil), run_time=0.9)
        self.wait_cue("申请从链头摘")
        self.play(nodes[0].animate.shift(DOWN * 0.7).set_color(C_YELLOW), run_time=0.5)
        self.wait_cue("释放挂回链头")
        self.play(nodes[0].animate.shift(UP * 0.7).set_color(C_TEAL), run_time=0.5)
        self.wait_cue("显式的句柄池")
        self.play(FadeOut(VGroup(av, nodes, links, nil)), Transform(head, T("句柄池 ReusableNodePool", 30, C_YELLOW).move_to([-3.4, 3.3, 0])),
                  run_time=0.6)
        steps = F["pool"]["steps"]
        slot_x = [-4.6, -3.2, -1.8]
        slots = VGroup(*[Square(1.0, stroke_color=C_BLUE, stroke_width=3).move_to([x, 1.2, 0]) for x in slot_x])
        sl = VGroup(*[T(f"槽 {i}", 22, C_GREY).next_to(slots[i], UP, buff=0.15) for i in range(3)])
        st_lab = T("空闲栈", 24, C_GREY).move_to([2.2, 2.6, 0])
        base = Line([1.5, -1.0, 0], [2.9, -1.0, 0], stroke_color=C_GREY)
        walls = VGroup(Line([1.5, -1.0, 0], [1.5, 2.2, 0], stroke_color=C_GREY), Line([2.9, -1.0, 0], [2.9, 2.2, 0], stroke_color=C_GREY))
        self.play(FadeIn(slots), FadeIn(sl), FadeIn(st_lab), Create(base), Create(walls), run_time=0.7)

        def stack_mob(items):
            g = VGroup()
            for k, v in enumerate(reversed(items)):        # items 栈顶在前；从底往上画
                g.add(VGroup(Rectangle(width=1.2, height=0.6, stroke_color=C_TEAL).set_fill(C_TEAL, 0.15),
                             T(str(v), 26)).move_to([2.2, -0.65 + 0.66 * k, 0]))
            return g

        def top_tag(items):
            n = len(items)
            return T("← 栈顶", 22, C_YELLOW).move_to([3.7, -0.65 + 0.66 * (n - 1), 0]) if n else T("← 栈空", 22, C_RED).move_to([3.7, -0.65, 0])
        self.wait_cue("从大到小入栈")
        stk = VGroup()
        init = steps[0][2]
        for k in range(len(init)):
            part = init[len(init) - 1 - k:]
            new = stack_mob(part)
            self.play(FadeIn(new[-1], shift=DOWN * 0.4), run_time=0.35)
            stk.add(new[-1])
        tag = top_tag(init)
        self.play(FadeIn(tag), run_time=0.3)
        vals = VGroup()
        cues = ["申请 A", "申请 B", "归还槽零", "再申请 C"]
        log = VGroup()
        for i, ((op, arg), res, stack, cells) in enumerate(steps[1:]):
            self.wait_cue(cues[i])
            if op == "acquire":
                top = stk[-1]
                v = T(arg, 34, C_YELLOW).move_to(slots[res])
                line = T(f"acquire({arg}) → 槽 {res}", 24).move_to([-3.2, -0.2 - 0.45 * len(log), 0])
                self.play(top.animate.move_to(slots[res]).set_opacity(0), FadeIn(v, scale=0.6), FadeIn(line), run_time=0.7)
                self.remove(top)
                stk.remove(top)
                vals.add(v)
                v.slot = res
            else:
                v = next(m for m in vals if m.slot == arg)
                line = T(f"release({arg}) → true", 24, C_TEAL).move_to([-3.2, -0.2 - 0.45 * len(log), 0])
                nb = stack_mob(stack)[-1]
                self.play(FadeOut(v), FadeIn(nb, shift=DOWN * 0.4), FadeIn(line), run_time=0.7)
                vals.remove(v)
                stk.add(nb)
            log.add(line)
            self.play(Transform(tag, top_tag(stack)), run_time=0.3)
        self.wait_cue("旧句柄零已经失效")
        stale = T("旧句柄 0（A）已失效：同一个数字，新的占用期", 24, C_RED).move_to([-1.4, -2.3, 0])
        self.play(FadeIn(stale), Indicate(log[0], color=C_RED), run_time=0.7)
        self.pool_mobs = (head, slots, sl, st_lab, base, walls, stk, tag, vals, log, stale)
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(VGroup(log, stale)), run_time=0.5)

    # ---------------------------------------------------------------- 两道闸
    def guard_beat(self):
        self.beat("guard")
        head, slots, sl, st_lab, base, walls, stk, tag, vals, log, stale = self.pool_mobs
        code = code_block((
            "bool release(size_t i) {",
            "  if (i >= slots.size()) return false;  // 越界",
            "  if (!slots[i])         return false;  // 本来就空",
            "  slots[i].reset();  free.push_back(i);",
            "  return true;",
            "}"), 21, 0.1).move_to([-2.6, -1.4, 0])
        self.play(FadeIn(code), run_time=0.6)
        self.wait_cue("越界返回假")
        self.play(code[1].animate.set_color(C_YELLOW), run_time=0.4)
        self.wait_cue("槽本来就空")
        self.play(code[2].animate.set_color(C_YELLOW), run_time=0.4)
        self.wait_cue("栈里出现两个零")
        ghost = VGroup(*[VGroup(Rectangle(width=1.2, height=0.6, stroke_color=C_RED).set_fill(C_RED, 0.2),
                                T("0", 26, C_RED)).move_to([2.2, -0.65 + 0.66 * k, 0]) for k in (1, 2)])
        self.play(FadeIn(ghost, shift=DOWN * 0.3), FadeOut(tag), run_time=0.6)
        self.wait_cue("拿到同一个槽")
        u1 = T("使用者甲", 22, C_RED).move_to([-4.6, -0.1, 0])
        u2 = T("使用者乙", 22, C_RED).move_to([-4.6, 2.6, 0])
        a1 = Arrow(u1.get_top(), slots[0].get_bottom(), buff=0.06, color=C_RED, stroke_width=3, tip_length=0.14)
        a2 = Arrow(u2.get_bottom(), slots[0].get_top(), buff=0.06, color=C_RED, stroke_width=3, tip_length=0.14)
        self.play(FadeOut(sl[0]), FadeIn(u1), FadeIn(u2), GrowArrow(a1), GrowArrow(a2), run_time=0.7)
        self.wait_cue("互相覆盖")
        self.play(Wiggle(slots[0]), run_time=0.8)
        self.play(FadeOut(VGroup(ghost, u1, u2, a1, a2)), FadeIn(sl[0]), run_time=0.5)
        self.wait_cue("池子耗尽")
        nn = T("池耗尽：acquire() → nullopt（预期状态，不抛异常）", 24, C_GREEN).move_to([0.9, -2.75, 0])
        self.play(FadeIn(nn), run_time=0.6)
        self.end_beat(head, slots, sl, st_lab, base, walls, stk, vals, code, nn)

    # ---------------------------------------------------------------- 三种适应策略
    def fit_beat(self):
        self.beat("fit")
        fs = F["fit"]
        X0, X1 = -4.3, 6.4
        top = bar(fs["layout"], X0, X1, 2.3, h=0.55)
        req = T("请求 212", 30, C_YELLOW).move_to([-5.6, 3.35, 0])
        lt = T("空闲区", 22, C_GREY).move_to([-5.6, 2.3, 0])
        self.play(FadeIn(top), FadeIn(lt), run_time=0.8)
        self.wait_cue("现在请求")
        self.play(FadeIn(req, shift=DOWN * 0.2), run_time=0.5)
        names = [(A.FIRST, "首次适应", C_YELLOW, "首次适应从头找", 0.9),
                 (A.BEST, "最佳适应", C_GREEN, "最佳适应挑", -0.5),
                 (A.WORST, "最差适应", C_RED, "最差适应挑", -1.9)]
        made = VGroup()
        for fit, nm, col, cue, y in names:
            self.wait_cue(cue)
            info = fs[fit]
            row = bar(fs["layout"], X0, X1, y, h=0.55)
            lab = T(nm, 26, col).move_to([-5.6, y + 0.15, 0])
            sc = T(f"扫 {info['scanned']} 块", 20, C_GREY).move_to([-5.6, y - 0.25, 0])
            self.play(FadeIn(row), FadeIn(lab), run_time=0.5)
            ptr = Triangle(color=col, fill_opacity=1).scale(0.1).rotate(PI)
            ptr.next_to(row[0], UP, buff=0.04)
            self.add(ptr)
            chosen_i = next(i for i, b in enumerate(row) if b.off == info["offset"])
            seen = range(chosen_i + 1) if fit == A.FIRST else range(len(row))
            for i in seen:
                self.play(ptr.animate.next_to(row[i], UP, buff=0.04), run_time=0.22 if fit == A.FIRST else 0.14)
            self.play(FadeIn(sc), run_time=0.3)
            after = bar(info["after"], X0, X1, y, h=0.55, hot={info["offset"]: col})
            self.play(FadeOut(ptr), Indicate(row[chosen_i], color=col), run_time=0.5)
            self.play(Transform(row, after), run_time=0.7)
            rest = T(f"剩 {info['rest']}", 22, col).next_to(after[chosen_i + 1], UP, buff=0.06)
            self.play(FadeIn(rest), run_time=0.3)
            made.add(row, lab, sc, rest)
            if fit == A.BEST:
                self.wait_cue("碎片却最碎")
                self.play(Indicate(rest, color=C_RED), run_time=0.6)
        self.wait_cue("后两种都得扫完九块")
        self.play(*[Indicate(m, color=C_YELLOW) for m in (made[6], made[10])], run_time=0.8)
        self.end_beat(top, req, lt, made)

    # ---------------------------------------------------------------- select：只差一个比较符号
    def select_beat(self):
        self.beat("select")
        lines = ("for (i = 0; i < blocks.size(); ++i) {",
                 "  ++scanned;",
                 "  if (!blocks[i].free || blocks[i].size < bytes) continue;",
                 "  if (fit == First) return i;      // 命中就走",
                 "  if (!chosen) chosen = i;",
                 "  else if (fit == Best  && size < best)  chosen = i;",
                 "  else if (fit == Worst && size > best)  chosen = i;",
                 "}",
                 "return chosen;")
        code = code_block(lines, 21, 0.1).move_to([0, 0.95, 0])
        ttl = T("select()：三种策略唯一的分歧点", 28, C_YELLOW).move_to([0, 3.45, 0])
        self.play(FadeIn(ttl), FadeIn(code), run_time=0.8)
        self.wait_cue("首次适应命中就返回")
        self.play(code[3].animate.set_color(C_YELLOW), run_time=0.4)
        self.wait_cue("记一个候选")
        self.play(code[4].animate.set_color(C_TEAL), run_time=0.4)
        self.wait_cue("最佳遇到更小的就换")
        self.play(code[5].animate.set_color(C_GREEN), run_time=0.4)
        self.wait_cue("最差遇到更大的就换")
        self.play(code[6].animate.set_color(C_RED), run_time=0.4)
        self.wait_cue("一个比较符号")
        r1 = SurroundingRectangle(code[5][-14:-9], color=C_GREEN, buff=0.04)
        r2 = SurroundingRectangle(code[6][-14:-9], color=C_RED, buff=0.04)
        self.play(Create(r1), Create(r2), run_time=0.6)
        self.wait_cue("只有一块的话")
        one = bar([(0, 100, False), (100, 600, True), (700, 100, False)], -3.0, 3.0, -1.4, h=0.5)
        res = T("只有一块空闲区：三种策略都挑它 → 把 < 写成 > 也全绿", 24, C_RED).move_to([0, -2.3, 0])
        self.play(FadeIn(one), run_time=0.5)
        self.play(FadeIn(res), Indicate(one[1], color=C_RED), run_time=0.7)
        self.end_beat(ttl, code, r1, r2, one, res)

    # ---------------------------------------------------------------- 分裂与两种碎片
    def split_beat(self):
        self.beat("split")
        sp = F["split"]
        X0, X1 = -4.0, 4.0
        b0 = bar([(0, 100, True)], X0, X1, 2.2, h=0.6, size=24)
        tl = T("请求 30，空闲块 100", 26, C_YELLOW).move_to([0, 3.2, 0])
        self.play(FadeIn(b0), FadeIn(tl), run_time=0.6)
        self.wait_cue("块比请求大就分裂")
        b1 = bar(sp["after_p"], X0, X1, 2.2, h=0.6, hot={0: C_YELLOW}, size=24)
        b0 = self.swap(b0, b1, rt=0.8)
        self.wait_cue("前半截给请求者")
        ticks = VGroup(*[T(str(v), 20, C_GREY).move_to([X0 + v * 0.08, 1.65, 0]) for v in (0, 30, 100)])
        self.play(FadeIn(ticks), run_time=0.4)
        self.wait_cue("偏移是原偏移")
        f = T("新空闲块：偏移 0 + 30 = 30，长度 100 − 30 = 70", 24, C_TEAL).move_to([0, 1.0, 0])
        self.play(FadeIn(f), run_time=0.5)
        self.wait_cue("插在块表的下一项")
        tab = VGroup(mono("块表：", 22, C_GREY), mono("[0] (0, 30, 已分配)", 22, C_YELLOW), mono("[1] (30, 70, 空闲)", 22, C_TEAL))
        tab.arrange(RIGHT, buff=0.4).move_to([0, 0.3, 0])
        self.play(FadeIn(tab[:2]), run_time=0.4)
        self.play(FadeIn(tab[2], shift=LEFT * 0.2), run_time=0.5)
        self.wait_cue("块表始终按偏移升序")
        inv = T("块表按偏移升序、覆盖整段、无空洞 → 物理相邻 = 表里相邻", 22, C_GREY).move_to([0, -0.3, 0])
        self.play(FadeIn(inv), run_time=0.5)
        self.wait_cue("内部碎片")
        y = -1.3
        inner = VGroup(block(-5.6, 2.6, y, 0.55, False, color=C_YELLOW))
        waste = Rectangle(width=1.0, height=0.55, stroke_width=0).set_fill(C_RED, 0.5).move_to([-5.6 + 2.1, y, 0])
        il = T("内部碎片：多余的浪费在块里", 22, C_RED).move_to([-4.3, y - 0.65, 0])
        self.play(FadeIn(inner), FadeIn(waste), FadeIn(il), run_time=0.6)
        self.wait_cue("外部碎片")
        ext = VGroup()
        x = 0.8
        for w, fr in ((0.9, False), (0.25, True), (1.1, False), (0.2, True), (0.8, False), (0.3, True), (0.7, False)):
            ext.add(block(x, w, y, 0.55, fr, color=C_RED if fr else None))
            x += w
        el = T("外部碎片：零头太小，用不上", 22, C_RED).move_to([2.9, y - 0.65, 0])
        self.play(FadeIn(ext), FadeIn(el), run_time=0.6)
        self.end_beat(b0, tl, ticks, f, tab, inv, inner, waste, il, ext, el)

    # ---------------------------------------------------------------- 外部碎片量出来
    def frag_beat(self):
        self.beat("frag")
        cs = F["coalesce"]
        X0, X1 = -4.5, 4.5
        self.X = (X0, X1)
        b = bar(cs["snaps"][0], X0, X1, 1.6, h=0.7, size=26)
        names = VGroup(*[T(n, 24, C_GREY).move_to([X0 + 1.5 + 3 * i, 2.3, 0]) for i, n in enumerate(("左", "中", "右"))])
        ttl = T("90 字节 = 三块 × 30", 28, C_YELLOW).move_to([0, 3.2, 0])
        self.play(FadeIn(b), FadeIn(names), FadeIn(ttl), run_time=0.8)
        self.wait_cue("先放左块")
        b1 = bar(cs["snaps"][1], X0, X1, 1.6, h=0.7, size=26)
        b = self.swap(b, b1, rt=0.6)
        self.wait_cue("再放右块")
        b2 = bar(cs["snaps"][2], X0, X1, 1.6, h=0.7, size=26)
        b = self.swap(b, b2, rt=0.6)
        self.wait_cue("两个空洞不相邻")
        h = cs["holes"]
        st = VGroup(T(f"空闲总量 {h['free']}", 26, C_TEAL), T(f"最大一块 {h['largest']}", 26, C_RED)).arrange(RIGHT, buff=1.0)
        st.move_to([0, 0.5, 0])
        self.play(FadeIn(st[0]), run_time=0.4)
        self.play(FadeIn(st[1]), run_time=0.4)
        self.wait_cue("四十五字节的请求")
        k = (X1 - X0) / 90
        req = VGroup(Rectangle(width=45 * k, height=0.5, stroke_color=C_YELLOW).set_fill(C_YELLOW, 0.3), T("45", 24)).move_to([X0 + 22.5 * k, -0.6, 0])
        self.play(FadeIn(req), run_time=0.4)
        self.play(req.animate.move_to([X1 - 22.5 * k, -0.6, 0]), run_time=1.0)
        fail = T("allocate(45) → nullopt", 26, C_RED).move_to([0, -1.4, 0])
        self.play(FadeIn(fail), req.animate.set_color(C_RED), run_time=0.5)
        self.wait_cue("看的是最大空闲块")
        rule = T("装不装得下：看最大空闲块，不看空闲总量", 28, C_YELLOW).move_to([0, -2.3, 0])
        self.play(FadeIn(rule), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(VGroup(st, req, fail, rule)), run_time=0.5)
        self.frag_mobs = (b, names, ttl)

    # ---------------------------------------------------------------- 合并：先右后左
    def merge_beat(self):
        self.beat("merge")
        cs = F["coalesce"]
        b, names, ttl = self.frag_mobs
        X0, X1 = self.X
        k = (X1 - X0) / 90
        y = 1.6
        self.play(Transform(ttl, T("释放中间块：与相邻空闲块合并", 28, C_YELLOW).move_to([0, 3.2, 0])), run_time=0.5)
        mid = bar([(0, 30, True), (30, 30, True), (60, 30, True)], X0, X1, y, h=0.7, size=26, hot={30: C_YELLOW})
        b = self.swap(b, mid, rt=0.5)
        self.wait_cue("先吞掉右邻")
        m1 = bar([(0, 30, True), (30, 60, True)], X0, X1, y, h=0.7, size=26, hot={30: C_YELLOW})
        s1 = T("① 右邻空闲：中块吞掉右邻", 24, C_TEAL).move_to([0, 0.55, 0])
        b = self.swap(b, m1, FadeIn(s1), rt=0.8)
        self.wait_cue("再被左邻吞掉")
        m2 = bar(cs["snaps"][3], X0, X1, y, h=0.7, size=26)
        s2 = T("② 左邻空闲：左邻吞掉中块 → 一整块 90", 24, C_TEAL).move_to([0, 0.05, 0])
        b = self.swap(b, m2, FadeIn(s2), FadeOut(names), rt=0.8)
        self.wait_cue("刚才的请求立刻能满足")
        req = VGroup(Rectangle(width=45 * k, height=0.5, stroke_color=C_GREEN).set_fill(C_GREEN, 0.3), T("45", 24)).move_to([X0 + 22.5 * k, 2.55, 0])
        ok = T("allocate(45) ✓", 24, C_GREEN).next_to(req, RIGHT, buff=0.3)
        self.play(FadeIn(req, shift=DOWN * 0.2), FadeIn(ok), run_time=0.6)
        self.wait_cue("顺序不能反")
        code = VGroup(mono("if (右邻空闲) { 当前 += 右邻; erase(i+1); }", 21, C_GREEN),
                      mono("if (左邻空闲) { 左邻 += 当前; erase(i);   }", 21, C_GREEN)).arrange(DOWN, aligned_edge=LEFT, buff=0.1)
        code.move_to([0, -0.85, 0])
        self.play(FadeIn(code), run_time=0.5)
        self.wait_cue("先合左的话")
        lf = cs["left_first"]
        wrong = bar(lf, X0, X1, -2.1, h=0.55, size=22, hot={o: C_RED for o, _, _ in lf})
        wl = T("先合左：下标 i 已被删，再看 i+1 就看错位置 → 剩两块 ✗", 22, C_RED).move_to([0, -2.75, 0])
        self.play(FadeIn(wrong), run_time=0.6)
        self.wait_cue("看错了位置")
        self.play(FadeIn(wl), run_time=0.5)
        self.end_beat(b, ttl, s1, s2, req, ok, code, wrong, wl)

    # ---------------------------------------------------------------- 分配失败
    def fail_beat(self):
        self.beat("fail")
        xs = [-4.4, 0, 4.4]
        heads = VGroup(*[T(s, 32, c).move_to([x, 2.6, 0]) for s, c, x in
                         zip(("拒绝", "压缩", "回收"), (C_GREY, C_TEAL, C_RED), xs)])
        self.wait_cue("直接拒绝")
        rej = mono("return nullopt;", 24, C_GREY).move_to([xs[0], 1.3, 0])
        self.play(FadeIn(heads[0]), FadeIn(rej), run_time=0.6)
        self.wait_cue("把已分配的块搬到一起")
        lay = [(0, 20, False), (20, 15, True), (35, 25, False), (60, 20, True), (80, 15, False), (95, 25, True)]
        scat = bar(lay, xs[1] - 1.8, xs[1] + 1.8, 1.3, h=0.5, labels=False)
        self.play(FadeIn(heads[1]), FadeIn(scat), run_time=0.5)
        packed = bar([(0, 20, False), (20, 25, False), (45, 15, False), (60, 60, True)], xs[1] - 1.8, xs[1] + 1.8, 1.3, h=0.5, labels=False)
        self.play(Transform(scat, packed), run_time=1.0)
        self.wait_cue("或者回收")
        g = VGroup(VGroup(Circle(radius=0.28, stroke_color=C_RED), T("C", 22)).move_to([xs[2] - 0.6, 1.3, 0]),
                   VGroup(Circle(radius=0.28, stroke_color=C_RED), T("D", 22)).move_to([xs[2] + 0.6, 1.3, 0]))
        cyc = VGroup(CurvedArrow(g[0].get_top(), g[1].get_top(), angle=-1.0, color=WHITE, stroke_width=2.5, tip_length=0.12),
                     CurvedArrow(g[1].get_bottom(), g[0].get_bottom(), angle=-1.0, color=WHITE, stroke_width=2.5, tip_length=0.12))
        self.play(FadeIn(heads[2]), FadeIn(g), Create(cyc), run_time=0.7)
        self.wait_cue("上一支片的标记清除")
        ms = T("← 上一支：标记–清除", 24, C_RED).move_to([xs[2], 0.1, 0])
        self.play(FadeIn(ms), FadeOut(VGroup(g, cyc), scale=0.6), run_time=0.7)
        self.end_beat(heads, rej, scat, ms)

    # ---------------------------------------------------------------- 收束
    def recap_beat(self):
        self.beat("recap")
        items = [("句柄池", "弹栈申请，压栈归还，归还前先查占用", C_YELLOW, "等长结点用句柄池"),
                 ("适应策略", "首次 / 最佳 / 最差挑块，够大就分裂", C_TEAL, "变长块用三种"),
                 ("合并", "先合右，再合左", C_GREEN, "释放先合右")]
        rows = VGroup()
        for i, (a, b, col, cue) in enumerate(items):
            self.wait_cue(cue)
            r = VGroup(T(a, 34, col), T(b, 28)).arrange(RIGHT, buff=0.5).move_to([0, 1.6 - 1.2 * i, 0])
            rows.add(r)
            self.play(FadeIn(r, shift=UP * 0.2), run_time=0.7)
        self.wait(max(0.1, self.left()))
        self.play(FadeOut(rows), run_time=0.7)
