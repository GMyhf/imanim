"""位图索引：查询就是逐字的按位运算（3B1B 风格）。

由 make.py 驱动，时间轴约定见 cs101/cinematic/cine.py。位串、字运算次数、尾部幽灵位、游程段、签名位号与假阳性
都来自 bitmapdata（教材 ch11/bitmap_index/modern.hpp 逐函数插桩；test_bitmap.py 对拍 demo.cpp 输出）。
"""
from __future__ import annotations

import sys
from pathlib import Path

from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bitmapdata as B  # noqa: E402
from cine import *  # noqa: E402,F403

F = B.film()
ON, OFF = C_TEAL, "#1c2230"


def bit(v, s=0.42, on=ON, txt=True, size=22):
    sq = Square(s, stroke_color=C_GREY, stroke_width=1.4).set_fill(on if v else OFF, 0.85 if v else 1)
    if not txt:
        return VGroup(sq)
    return VGroup(sq, Text(str(v), font=MONO, font_size=size, color=BG if v else C_GREY).move_to(sq))


def strip(bits, s=0.42, on=ON, txt=True, buff=0.06):
    return VGroup(*[bit(b, s, on, txt) for b in bits]).arrange(RIGHT, buff=buff)


def set_bit(cell, v, on=ON):
    """返回把格子改成 v 的动画（只改颜色与数字，不拆组）。"""
    anims = [cell[0].animate.set_fill(on if v else OFF, 0.85 if v else 1)]
    if len(cell) > 1:
        anims.append(Transform(cell[1], Text(str(v), font=MONO, font_size=cell[1].font_size,
                                              color=BG if v else C_GREY).move_to(cell[1])))
    return anims


class BitmapLesson(Lesson):
    def construct(self):
        for b in ("title", "vectors", "andor", "words", "mask", "rle", "sig", "fp", "recap"):
            getattr(self, f"{b}_beat")()
        self.finish()

    def cue_start(self, key, default=None):
        return next((c["start"] for c in self.cue_times() if key in c["text"]), default)

    def wait_cue(self, key):
        t = self.cue_start(key)
        if t is not None:
            self.wait_until(t)

    def clear(self, rt=0.5):
        rest = [m for m in self.mobjects if m not in self.subs and m is not getattr(self.camera, "frame", None)]
        if rest:
            self.play(*[FadeOut(m) for m in rest], run_time=rt, audit=False)
            self.remove(*rest)

    def heading(self, s, color=WHITE):
        h = T(s, 34, color).move_to([0, 3.45, 0])
        self.play(FadeIn(h, shift=DOWN * 0.2), run_time=0.6)
        return h

    # ---------------------------------------------------------------- 片头：一个取值一条位串
    def title_beat(self):
        self.beat("title")
        vals = ["及格" if i % 3 == 0 else "不及格" for i in range(8)]
        rows = VGroup(*[VGroup(T(f"记录 {i}", 24, C_GREY), T(v, 24, C_TEAL if v == "及格" else C_RED))
                        .arrange(RIGHT, buff=0.35) for i, v in enumerate(vals)]).arrange(DOWN, buff=0.16,
                                                                                         aligned_edge=LEFT)
        rows.move_to([-4.3, 0.2, 0])
        for r in rows:
            r[1].align_to(rows[0][1], LEFT)
        self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.2) for r in rows], lag_ratio=0.12), run_time=1.6)
        self.wait_cue("给每个取值")
        s1 = strip([1 if v == "及格" else 0 for v in vals])
        s0 = strip([0 if v == "及格" else 1 for v in vals], on=C_RED)
        l1, l0 = T("及格", 26, C_TEAL), T("不及格", 26, C_RED)
        g = VGroup(VGroup(l1, s1).arrange(RIGHT, buff=0.3), VGroup(l0, s0).arrange(RIGHT, buff=0.3))
        g.arrange(DOWN, buff=0.5, aligned_edge=RIGHT).move_to([2.6, 0.6, 0])
        idx = VGroup(*[Text(str(i), font=MONO, font_size=18, color=C_GREY).next_to(c, UP, buff=0.12)
                       for i, c in enumerate(s1)])
        arr = Arrow([-2.4, 0.2, 0], [-0.6, 0.2, 0], color=C_YELLOW, buff=0)
        self.play(GrowArrow(arr), FadeIn(l1), FadeIn(l0), run_time=0.6)
        self.play(LaggedStart(*[FadeIn(c, scale=0.6) for c in s1], lag_ratio=0.08),
                  LaggedStart(*[FadeIn(c, scale=0.6) for c in s0], lag_ratio=0.08), FadeIn(idx), run_time=1.4)
        note = T("第 i 位是 1 ⇔ 第 i 条记录取这个值", 26, C_YELLOW).move_to([2.6, -1.0, 0])
        self.play(FadeIn(note), run_time=0.6)
        self.wait_cue("这就是位图索引")
        name = T("位图索引", 56, C_YELLOW).move_to([0, 3.1, 0])
        self.play(Write(name), run_time=1.0)
        self.wait_cue("查询从此")
        word = T("一次字运算 = 64 条记录", 32, C_TEAL).move_to([2.6, -2.1, 0])
        self.play(FadeIn(word, shift=UP * 0.2), run_time=0.8)

    # ---------------------------------------------------------------- 一个数据域 = 一组位向量
    def vectors_beat(self):
        self.beat("vectors")
        self.clear()
        h = self.heading("一个数据域 = 一组位向量")
        ys = [1.9 - 0.62 * r for r in range(6)]
        head = VGroup(T("#", 26, C_GREY).move_to([-6.1, 2.6, 0]), T("State", 26, C_BLUE).move_to([-5.0, 2.6, 0]),
                      T("Class", 26, C_PURPLE).move_to([-3.6, 2.6, 0]))
        tab = VGroup(*[VGroup(Text(str(r + 1), font=MONO, font_size=24, color=C_GREY).move_to([-6.1, y, 0]),
                              Text(B.STATE[r], font=MONO, font_size=26).move_to([-5.0, y, 0]),
                              Text(B.CLASS[r], font=MONO, font_size=26).move_to([-3.6, y, 0]))
                       for r, y in enumerate(ys)])
        self.play(FadeIn(head), LaggedStart(*[FadeIn(r) for r in tab], lag_ratio=0.15), run_time=1.4)
        xs = {"AK": -1.4, "AL": -0.5, "NY": 0.4, "A": 2.6, "B": 3.5}
        cols = {}
        for v, x in xs.items():
            vec = F["state_vecs"].get(v) or F["class_vecs"][v]
            on = C_BLUE if v in F["state_vecs"] else C_PURPLE
            col = VGroup(*[bit(b, 0.48, on).move_to([x, y, 0]) for b, y in zip(vec, ys)])
            lab = Text(v, font=MONO, font_size=26, color=on).move_to([x, 2.6, 0])
            cols[v] = VGroup(lab, col)
        st_box = SurroundingRectangle(VGroup(cols["AK"], cols["NY"]), color=C_BLUE, buff=0.12, stroke_width=2)
        cl_box = SurroundingRectangle(VGroup(cols["A"], cols["B"]), color=C_PURPLE, buff=0.12, stroke_width=2)
        st_l = T("State 的位向量", 24, C_BLUE).next_to(st_box, DOWN, buff=0.12)
        cl_l = T("Class 的位向量", 24, C_PURPLE).next_to(cl_box, DOWN, buff=0.12)
        self.wait_cue("一个数据域")
        self.play(*[FadeIn(cols[v]) for v in ("AK", "AL", "NY")], Create(st_box), FadeIn(st_l), run_time=1.2)
        self.wait_cue("NY 的位串")
        hl = SurroundingRectangle(cols["NY"][1], color=C_YELLOW, buff=0.06)
        ny_rows = VGroup(*[tab[r][1] for r in range(6) if B.STATE[r] == "NY"])
        self.play(Create(hl), ny_rows.animate.set_color(C_YELLOW), run_time=0.8)
        self.wait_cue("每一行恰好")
        self.play(FadeOut(hl), ny_rows.animate.set_color(WHITE), run_time=0.4)
        bands = VGroup(*[Rectangle(width=2.5, height=0.56, stroke_color=C_YELLOW, stroke_width=1.6)
                         .move_to([-0.5, y, 0]) for y in ys])
        self.play(LaggedStart(*[Create(b) for b in bands], lag_ratio=0.15), run_time=1.2)
        one = T("每行恰一个 1", 24, C_YELLOW).move_to([-0.5, -2.75, 0])
        self.play(FadeIn(one), run_time=0.4)
        self.wait_cue("类别这一列")
        self.play(FadeOut(bands), FadeOut(one), FadeOut(st_l), run_time=0.4)
        self.play(FadeIn(cols["A"]), FadeIn(cols["B"]), Create(cl_box), FadeIn(cl_l), run_time=1.0)
        self.wait_cue("取值有多少个")
        rule2 = VGroup(T("取值有几个", 28, C_YELLOW), T("就有几条位串", 28, C_YELLOW)).arrange(DOWN, buff=0.15)
        rule2.move_to([5.5, 0.4, 0])
        self.play(FadeIn(rule2), run_time=0.6)

    # ---------------------------------------------------------------- 手算 NY 且 A
    def andor_beat(self):
        self.beat("andor")
        self.clear()
        self.heading("State = NY  且  Class = A")
        ny, a = F["state_vecs"]["NY"], F["class_vecs"]["A"]
        x0 = -1.2
        rows = {}
        for key, vec, y, col in (("NY", ny, 2.0, C_BLUE), ("A", a, 1.2, C_PURPLE)):
            s = strip(vec, 0.6, col).move_to([x0 + 0.6, y, 0])
            lab = T(key, 30, col).next_to(s, LEFT, buff=0.5)
            rows[key] = VGroup(lab, s)
        idx = VGroup(*[Text(str(i), font=MONO, font_size=20, color=C_GREY).next_to(c, UP, buff=0.12)
                       for i, c in enumerate(rows["NY"][1])])
        self.play(FadeIn(rows["NY"]), FadeIn(idx), run_time=0.8)
        self.play(FadeIn(rows["A"]), run_time=0.8)
        self.wait_cue("逐位相与")
        line = Line([x0 - 1.4, 0.7, 0], [x0 + 2.6, 0.7, 0], color=C_GREY)
        res = strip([0] * 6, 0.6, C_YELLOW).move_to([x0 + 0.6, 0.15, 0])
        rl = T("AND", 28, C_YELLOW).next_to(res, LEFT, buff=0.42)
        self.play(Create(line), FadeIn(res), FadeIn(rl), run_time=0.6)
        for i in range(6):
            v = ny[i] & a[i]
            col = VGroup(rows["NY"][1][i], rows["A"][1][i])
            self.play(Indicate(col, color=WHITE, scale_factor=1.08), *set_bit(res[i], v, C_YELLOW), run_time=0.35)
        self.wait_cue("第零位和第四位")
        recs = VGroup(*[T(f"第 {r + 1} 条", 24, C_YELLOW).next_to(res[r], DOWN, buff=0.18) for r in F["ny_and_a"]])
        self.play(FadeIn(recs, shift=UP * 0.1), run_time=0.6)
        self.wait_cue("换成或")
        res2 = strip([ny[i] | a[i] for i in range(6)], 0.6, C_GREEN).move_to([x0 + 0.6, -1.35, 0])
        rl2 = T("OR", 28, C_GREEN).next_to(res2, LEFT, buff=0.42)
        self.play(FadeIn(rl2), LaggedStart(*[FadeIn(c, scale=0.6) for c in res2], lag_ratio=0.1), run_time=1.0)
        br = Brace(VGroup(*res2[:5]), DOWN, color=C_GREEN)
        bl = T("前五条", 24, C_GREEN).next_to(br, DOWN, buff=0.1)
        self.play(GrowFromCenter(br), FadeIn(bl), run_time=0.6)
        self.wait_cue("不用比较")
        cpu = VGroup(RoundedRectangle(width=3.0, height=1.5, corner_radius=0.15, stroke_color=C_TEAL),
                     T("一个机器字", 26, C_TEAL), T("一条指令", 26, C_TEAL)).move_to([5.0, 0.8, 0])
        cpu[1].move_to(cpu[0].get_center() + UP * 0.25)
        cpu[2].move_to(cpu[0].get_center() + DOWN * 0.25)
        self.play(Create(cpu[0]), FadeIn(cpu[1:]), run_time=0.8)

    # ---------------------------------------------------------------- 200 条记录 = 4 个字
    def word_grid(self, y_top=1.9):
        cs, gap = 0.118, 0.012
        rows = VGroup()
        for w in range(4):
            cells = VGroup()
            for b in range(64):
                i = w * 64 + b
                r = Rectangle(width=cs, height=0.38, stroke_width=0.6, stroke_color=C_GREY)
                if i < 200:
                    r.set_fill(ON if i % 3 == 0 else OFF, 1)
                else:
                    r.set_fill(BG, 1).set_stroke(opacity=0.35)
                cells.add(r)
            cells.arrange(RIGHT, buff=gap).move_to([0.55, y_top - 0.62 * w, 0])
            rows.add(cells)
        labs = VGroup(*[T(f"字 {w}", 24, C_GREY).next_to(rows[w], LEFT, buff=0.25) for w in range(4)])
        return rows, labs

    def words_beat(self):
        self.beat("words")
        self.clear()
        wh = self.heading("200 条记录：下标是 3 的倍数记为及格")
        rows, labs = self.word_grid()
        self.wait_cue("两百位")
        self.play(LaggedStart(*[FadeIn(r) for r in rows], lag_ratio=0.25), FadeIn(labs), run_time=1.6)
        br = Brace(rows, RIGHT, color=C_YELLOW)
        bt = VGroup(T("⌈200/64⌉", 26, C_YELLOW), T("= 4 个字", 26, C_YELLOW)).arrange(DOWN, buff=0.1)
        bt.next_to(br, RIGHT, buff=0.1)
        self.play(GrowFromCenter(br), FadeIn(bt), run_time=0.7)
        tot = T(f"两个取值 × 4 = 位图共 {F['pass']['words']} 个字", 28).move_to([0, -0.9, 0])
        self.play(FadeIn(tot), run_time=0.6)
        self.wait_cue("及格的是")
        pc = T(f"及格：0, 3, 6, …, 198 共 {F['pass']['passed']} 条", 28, C_TEAL).move_to([0, -1.55, 0])
        self.play(FadeIn(pc), run_time=0.6)
        self.wait_cue("不及格不必另查")
        ops = Integer(0, font_size=34, color=C_YELLOW)
        opl = T("字运算", 28, C_YELLOW)
        og = VGroup(opl, ops).arrange(RIGHT, buff=0.2).move_to([-3.5, -2.35, 0])
        self.play(FadeIn(og), run_time=0.3)
        for w in range(4):
            anims = []
            for b, r in enumerate(rows[w]):
                i = w * 64 + b
                if i < 200:
                    anims.append(r.animate.set_fill(OFF if i % 3 == 0 else C_RED, 1))
            self.play(*anims, Indicate(labs[w], color=C_YELLOW), ChangeDecimalToValue(ops, w + 1), run_time=0.55)
        fc = T(f"不及格 {F['pass']['failed']} 条", 30, C_RED).move_to([2.6, -2.35, 0])
        self.play(FadeIn(fc), run_time=0.6)
        self.rows, self.labs = rows, labs
        self.extra = [wh, br, bt, tot, pc, og, fc]

    # ---------------------------------------------------------------- 尾部掩码
    def mask_beat(self):
        self.beat("mask")
        self.play(*[FadeOut(m) for m in self.extra], run_time=0.4, audit=False)
        self.remove(*self.extra)
        h = self.heading("NOT 的陷阱：最后一个字只用了低 8 位", C_RED)
        last = self.rows[3]
        tail = VGroup(*last[8:])
        self.wait_cue("最后一个字")
        used = Brace(VGroup(*last[:8]), DOWN, color=C_TEAL)
        ul = T("用了 8 位", 22, C_TEAL).next_to(used, DOWN, buff=0.08)
        unused = Brace(tail, DOWN, color=C_GREY)
        ugl = T("56 位没用", 22, C_GREY).next_to(unused, DOWN, buff=0.08)
        self.play(GrowFromCenter(used), FadeIn(ul), GrowFromCenter(unused), FadeIn(ugl), run_time=0.8)
        self.wait_cue("取反以后")
        self.play(*[r.animate.set_fill(C_RED, 1).set_stroke(opacity=1) for r in tail], run_time=0.9)
        ghost = T(f"冒出 {F['pass']['phantom']} 条不存在的记录：不及格变成 {F['pass']['unmasked_failed']} 条",
                  28, C_RED).move_to([0, -1.6, 0])
        self.play(FadeIn(ghost), run_time=0.6)
        self.wait_cue("所以取反之后")
        code = VGroup(T("mask = (1 << 8) − 1", 28, C_YELLOW), T("= 0…0 1111 1111", 28, C_YELLOW))
        code.arrange(RIGHT, buff=0.3).move_to([0, -2.35, 0])
        self.play(FadeOut(ghost), FadeIn(code), run_time=0.7)
        mask = VGroup(*[Rectangle(width=r.width, height=0.38, stroke_width=0).set_fill(C_YELLOW, 0.35).move_to(r)
                        for r in last[:8]])
        self.play(FadeIn(mask), run_time=0.5)
        self.play(*[r.animate.set_fill(BG, 1).set_stroke(opacity=0.35) for r in tail], run_time=0.8)
        self.play(FadeOut(mask), run_time=0.3)
        ok = T(f"不及格回到 {F['pass']['failed']} 条", 28, C_TEAL).move_to([0, -1.6, 0])
        self.play(FadeIn(ok), run_time=0.5)
        self.wait_cue("余数为零")
        z = T("余数为 0：正好用满，不用掩", 26, C_GREY).move_to([-3.4, 2.75, 0])
        self.play(FadeIn(z), run_time=0.5)
        self.wait_cue("与和或")
        ao = T("AND / OR 不会凭空造出 1", 26, C_GREY).move_to([3.4, 2.75, 0])
        self.play(FadeIn(ao), run_time=0.5)

    # ---------------------------------------------------------------- 游程压缩
    def word_box(self, s, w=0.66, color=C_GREY, size=22, fill=OFF):
        r = Rectangle(width=w, height=0.5, stroke_color=color, stroke_width=1.6).set_fill(fill, 1)
        return VGroup(r, Text(s, font=MONO, font_size=size, color=color if color != C_GREY else WHITE).move_to(r))

    def rle_beat(self):
        self.beat("rle")
        self.clear()
        self.heading("字级游程：（重复几次, 字值）")
        self.wait_cue("一千条记录")
        words = VGroup(*[self.word_box("7" if i == 0 else "0", color=C_TEAL if i == 0 else C_GREY)
                         for i in range(F["rle"]["words"])]).arrange(RIGHT, buff=0.06).move_to([0, 2.3, 0])
        wl = T("稀疏位图：1000 条只有前 3 条命中 → 16 个字", 26).next_to(words, UP, buff=0.2)
        self.play(FadeIn(wl), LaggedStart(*[FadeIn(w) for w in words], lag_ratio=0.05), run_time=1.2)
        self.wait_cue("第零个字")
        b7 = T("0…0111 = 7", 22, C_TEAL).next_to(words[0], DOWN, buff=0.55, aligned_edge=LEFT)
        br = Brace(VGroup(*words[1:]), DOWN, color=C_GREY)
        bl = T("15 个 0", 22, C_GREY).next_to(br, DOWN, buff=0.08)
        self.play(FadeIn(b7), GrowFromCenter(br), FadeIn(bl), run_time=0.8)
        self.wait_cue("每段只记两样")
        (r1, v1), (r2, v2) = F["rle"]["pairs"]
        enc = VGroup(self.word_box(str(r1), color=C_YELLOW), self.word_box(str(v1), color=C_TEAL),
                     self.word_box(str(r2), color=C_YELLOW), self.word_box(str(v2), color=C_GREY))
        enc.arrange(RIGHT, buff=0.06)
        enc[2:].shift(RIGHT * 0.3)
        enc.move_to([-2.0, 0.45, 0])
        el = VGroup(T("次数", 20, C_YELLOW).next_to(enc[0], DOWN, buff=0.1),
                    T("字值", 20, C_TEAL).next_to(enc[1], DOWN, buff=0.1),
                    T("次数", 20, C_YELLOW).next_to(enc[2], DOWN, buff=0.1),
                    T("字值", 20, C_GREY).next_to(enc[3], DOWN, buff=0.1))
        self.play(TransformFromCopy(words[0], VGroup(enc[0], enc[1])), run_time=0.7)
        self.play(TransformFromCopy(VGroup(*words[1:]), VGroup(enc[2], enc[3])), FadeIn(el), run_time=0.9)
        res = T("16 字 → 4 字", 32, C_GREEN).move_to([2.8, 0.45, 0])
        self.play(FadeIn(res, shift=LEFT * 0.2), run_time=0.6)
        self.wait_cue("压缩不是万能的")
        alt = VGroup(*[self.word_box("AA…" if i % 2 == 0 else "55…", color=C_PURPLE, size=18)
                       for i in range(16)]).arrange(RIGHT, buff=0.06).move_to([0, -1.05, 0])
        al = T("0 和 1 交替的稠密位图：16 个字", 26, C_PURPLE).next_to(alt, UP, buff=0.2)
        self.play(FadeIn(al), FadeIn(alt), run_time=0.8)
        self.wait_cue("十六个字编成")
        enc2 = VGroup(*[Rectangle(width=0.32, height=0.4, stroke_width=1.2,
                                  stroke_color=C_YELLOW if i % 2 == 0 else C_PURPLE).set_fill(OFF, 1)
                        for i in range(F["rle_alt"]["encoded"])]).arrange(RIGHT, buff=0.04).move_to([0, -2.05, 0])
        self.play(TransformFromCopy(alt, enc2), run_time=1.0)
        res2 = T("16 字 → 32 字，反而变大", 28, C_RED).move_to([0, -2.65, 0])
        self.play(FadeIn(res2), run_time=0.6)

    # ---------------------------------------------------------------- 签名文件
    def sig_strip(self, bits, color, y):
        cells = VGroup(*[Rectangle(width=0.14, height=0.36, stroke_width=0.6, stroke_color=C_GREY)
                         .set_fill(color if b in bits else OFF, 1) for b in range(64)])
        return cells.arrange(RIGHT, buff=0.012).move_to([0.6, y, 0])

    def sig_beat(self):
        self.beat("sig")
        self.clear()
        self.heading("签名文件：每个词散列成 64 位里的两个 1")
        tb = F["sig_demo"]["bits"]
        self.wait_cue("每个词散列成")
        terms = [("数据", C_BLUE, 2.5), ("结构", C_BLUE, 2.0), ("算法", C_PURPLE, 1.5), ("分析", C_PURPLE, 1.0)]
        rows = {}
        for t, c, y in terms:
            s = self.sig_strip(tb[t], c, y)
            lab = T(t, 24, c).next_to(s, LEFT, buff=0.3)
            rows[t] = VGroup(lab, s)
        pos = VGroup(*[Text(str(b), font=MONO, font_size=16, color=C_GREY).next_to(rows["数据"][1][b], UP, buff=0.06)
                       for b in (0, 32, 63)])
        self.play(LaggedStart(*[FadeIn(rows[t]) for t, _, _ in terms], lag_ratio=0.25), FadeIn(pos), run_time=1.4)
        self.wait_cue("一篇文档的签名")
        d1 = self.sig_strip(tb["数据"] + tb["结构"], C_BLUE, 0.1)
        d2 = self.sig_strip(tb["算法"] + tb["分析"], C_PURPLE, -0.45)
        l1 = T("文档 1", 24, C_BLUE).next_to(d1, LEFT, buff=0.3)
        l2 = T("文档 2", 24, C_PURPLE).next_to(d2, LEFT, buff=0.3)
        self.play(TransformFromCopy(VGroup(rows["数据"][1], rows["结构"][1]), d1), FadeIn(l1), run_time=0.9)
        self.play(TransformFromCopy(VGroup(rows["算法"][1], rows["分析"][1]), d2), FadeIn(l2), run_time=0.9)
        orl = T("文档签名 = 各词位串按位或", 22, C_GREY).next_to(d2, DOWN, buff=0.12)
        self.play(FadeIn(orl), run_time=0.4)
        self.wait_cue("查询时")
        q = self.sig_strip(tb["数据"], C_YELLOW, -1.4)
        ql = T("查「数据」", 24, C_YELLOW).next_to(q, LEFT, buff=0.3)
        self.play(FadeIn(q), FadeIn(ql), run_time=0.6)
        rule = T("文档签名 & 查询 == 查询 → 进候选集", 26, C_YELLOW).move_to([0.3, -2.2, 0])
        self.play(FadeIn(rule), run_time=0.6)
        self.wait_cue("文档一含")
        cols = VGroup(*[Rectangle(width=0.18, height=2.1, stroke_color=C_YELLOW, stroke_width=2)
                        .move_to([q[b].get_x(), -0.65, 0]) for b in tb["数据"]])
        self.play(Create(cols), run_time=0.6)
        ok = T("✓ 候选", 24, C_GREEN).next_to(d1, RIGHT, buff=0.15)
        no = T("✗", 26, C_RED).next_to(d2, RIGHT, buff=0.15)
        self.play(FadeOut(orl), FadeIn(ok), FadeIn(no), run_time=0.6)

    # ---------------------------------------------------------------- 饱和与假阳性
    def fp_beat(self):
        self.beat("fp")
        self.clear()
        self.heading("签名一挤：假阳性出现，假阴性永远没有")
        sf = B.SignatureFile(2)
        corpus = []
        for d in range(200):
            terms = [f"w{(d * 11 + t * 3) % 60}" for t in range(20)]
            corpus.append(terms)
            sf.add(d, terms)
        cand = set(sf.candidates(["w7"]))
        truth = {d for d in range(200) if "w7" in corpus[d]}
        grid = VGroup(*[Square(0.27, stroke_width=0.8, stroke_color=C_GREY).set_fill(OFF, 1) for _ in range(200)])
        grid.arrange_in_grid(rows=10, cols=20, buff=0.05).move_to([-2.6, 0.35, 0])
        gl = T("200 篇文档，每篇 20 个词", 24, C_GREY).next_to(grid, DOWN, buff=0.2)
        self.play(FadeIn(grid, lag_ratio=0.01), FadeIn(gl), run_time=1.2)
        st = VGroup(T(f"每条签名平均 {F['sat']['density']} / 64 位是 1", 24),
                    T("查 w7", 28, C_YELLOW),
                    T(f"真含 w7：{F['sat']['truth']} 篇", 26, C_GREEN),
                    T(f"候选：{F['sat']['cands']} 篇", 26, C_YELLOW),
                    T(f"假阳性：{F['sat']['fp']} 篇", 26, C_RED),
                    T(f"假阴性：{F['sat']['fn']} 篇", 26, C_TEAL)).arrange(DOWN, buff=0.28, aligned_edge=LEFT)
        st.move_to([4.6, 0.3, 0])
        self.wait_cue("平均每条签名")
        self.play(FadeIn(st[0]), run_time=0.6)
        self.wait_cue("查 w")
        self.play(FadeIn(st[1]), run_time=0.4)
        self.play(*[grid[d].animate.set_fill(C_YELLOW, 0.9) for d in sorted(cand)], FadeIn(st[3]), run_time=1.0)
        self.wait_cue("多出的")
        self.play(*[grid[d].animate.set_fill(C_GREEN, 1) for d in sorted(truth)],
                  *[grid[d].animate.set_fill(C_RED, 1) for d in sorted(cand - truth)],
                  FadeIn(st[2]), FadeIn(st[4]), run_time=1.0)
        self.wait_cue("所以粗筛之后")
        flow = T("签名粗筛 → 回原文精查", 28, C_YELLOW).move_to([-2.6, -2.55, 0])
        self.play(FadeOut(gl), FadeIn(flow), run_time=0.6)
        self.wait_cue("绝不假阴性")
        self.play(FadeIn(st[5]), run_time=0.5)
        self.play(Indicate(st[5], color=C_TEAL), run_time=0.6)
        why = T("含这个词 ⇒ 它的位已或进签名", 22, C_TEAL).next_to(st, DOWN, buff=0.3)
        self.play(FadeIn(why), run_time=0.6)

    # ---------------------------------------------------------------- 总结
    def recap_beat(self):
        self.beat("recap")
        self.clear()
        self.heading("位图索引的账")
        sp = VGroup(T("空间 ≈ 记录数 × 取值数", 30, C_YELLOW),
                    T("100 万条 × 是否及格：两张位图各 125000 字节", 26, C_GREEN),
                    T("100 万条 × 学号：近 100 万张位图", 26, C_RED)).arrange(DOWN, buff=0.25)
        sp.move_to([0, 2.0, 0])
        self.play(FadeIn(sp[0]), run_time=0.6)
        self.wait_cue("一百万条记录")
        self.play(FadeIn(sp[1]), run_time=0.6)
        self.wait_cue("学号")
        self.play(FadeIn(sp[2]), run_time=0.6)
        self.wait_cue("所以位图守住")
        pts = VGroup(T("低基数属性 · 查询 = 逐字 AND / OR / NOT", 28),
                     T("NOT 之后掩尾部", 28, C_RED),
                     T("稀疏位图靠游程压缩，稠密的反而变大", 28, C_PURPLE),
                     T("签名文件：先粗筛、再回原文精查，不替代倒排", 28, C_TEAL))
        pts.arrange(DOWN, buff=0.3, aligned_edge=LEFT).move_to([0, -0.9, 0])
        for k, key in enumerate((None, "取反记得", "稀疏位图", "签名文件")):
            if key:
                self.wait_cue(key)
            self.play(FadeIn(pts[k], shift=RIGHT * 0.2), run_time=0.6)
