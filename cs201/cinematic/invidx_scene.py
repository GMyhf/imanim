"""倒排索引：从属性值找记录（3B1B 风格）。

由 make.py 驱动，时间轴约定见 cs101/cinematic/cine.py。数字全部来自 invidxdata——它把教材
code/ch11/inverted_index/modern.py 原样搬来并插桩（test_invidx.py 与 C++ demo 输出逐行对拍）。
双指针每一步取自 intersect_steps，求差每一步取自 difference_steps。
"""
from __future__ import annotations

import sys
from pathlib import Path

from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).resolve().parent))
import invidxdata as V  # noqa: E402
from cine import *  # noqa: E402,F403

F = V.film()


def cell(s, w=1.0, h=0.5, color=WHITE, size=24, stroke=C_GREY):
    box = RoundedRectangle(corner_radius=0.06, width=w, height=h, stroke_color=stroke, stroke_width=2)
    box.set_fill(BG, 1)
    return VGroup(box, T(s, size, color).move_to(box))


def plist(ids, x, y, color, w=0.95):
    g = VGroup(*[cell(f"{d:04d}", w, 0.5, size=22, stroke=color) for d in ids]).arrange(RIGHT, buff=0.12)
    g.move_to([x, y, 0], aligned_edge=LEFT)
    return g


def pointer(target, color, name, up=False):
    tri = Triangle(color=color, fill_opacity=1, stroke_width=0).scale(0.12)
    if up:
        tri.next_to(target, DOWN, 0.08)
    else:
        tri.rotate(PI).next_to(target, UP, 0.08)
    lab = T(name, 20, color).next_to(tri, DOWN if up else UP, 0.04)
    return VGroup(tri, lab)


class InvIdxLesson(Lesson):
    def construct(self):
        for b in ("title", "lists", "intersect", "cost", "ornot", "text", "phrase", "recap"):
            getattr(self, f"{b}_beat")()
        self.finish()

    def cue_start(self, key, default=None):
        return next((c["start"] for c in self.cue_times() if key in c["text"]), default)

    def wait_cue(self, key):
        t = self.cue_start(key)
        if t is not None:
            self.wait_until(t)

    def clear(self, rt=0.6):
        mobs = [m for m in self.mobjects if m not in self.subs]
        if mobs:
            self.play(*[FadeOut(m) for m in mobs], run_time=rt, audit=False)

    # ---------------------------------------------------------------- 教师登记表
    ROWS = [(310, "计算机系", "英语"), (330, "计算机系", ""), (341, "计算机系", ""), (421, "", "英语")]

    def table(self, y0=1.6):
        hdr = VGroup(*[T(s, 24, C_GREY) for s in ("职工号", "计算机系", "英语专长")])
        xs = [-4.8, -2.6, -0.4]
        for h, x in zip(hdr, xs):
            h.move_to([x, y0 + 0.6, 0])
        rows = VGroup()
        for i, (d, a, b) in enumerate(self.ROWS):
            y = y0 - i * 0.6
            r = VGroup(T(f"{d:04d}", 26).move_to([xs[0], y, 0]),
                       T("✓" if a else "—", 26, C_BLUE if a else C_GREY).move_to([xs[1], y, 0]),
                       T("✓" if b else "—", 26, C_PURPLE if b else C_GREY).move_to([xs[2], y, 0]))
            rows.add(r)
        line = Line([-5.8, y0 + 0.3, 0], [0.6, y0 + 0.3, 0], color=C_GREY, stroke_width=1.5)
        return VGroup(hdr, line, rows), rows

    def title_beat(self):
        self.beat("title")
        title = T("倒排索引", 54, C_BLUE).move_to([3.6, 2.7, 0])
        sub = T("从属性值找记录", 28, C_GREY).next_to(title, DOWN, 0.2)
        self.play(FadeIn(title), FadeIn(sub), run_time=0.8)
        self.wait_cue("反过来")
        tab, rows = self.table()
        tl = T("教师登记表（主文件）", 24, C_GREY).move_to([-2.6, 2.95, 0])
        self.play(FadeIn(tab), FadeIn(tl), run_time=0.9)
        self.wait_cue("所有的老师")
        q1 = T("找：计算机系的老师", 26, C_BLUE).move_to([3.6, 0.9, 0])
        q2 = T("找：擅长英语的人", 26, C_PURPLE).move_to([3.6, 0.2, 0])
        self.play(FadeIn(q1), run_time=0.5)
        self.play(FadeIn(q2), run_time=0.5)
        self.wait_cue("从头扫")
        bar = SurroundingRectangle(rows[0], color=C_RED, buff=0.1)
        self.play(Create(bar), run_time=0.3)
        for r in rows[1:]:
            self.play(bar.animate.move_to(r), run_time=0.4)
        scan = T("不建索引：每次全表扫描", 26, C_RED).move_to([-2.6, -1.6, 0])
        self.play(FadeOut(bar), FadeIn(scan), run_time=0.5)
        self.wait(self.left())

    # ---------------------------------------------------------------- 属性倒排表
    def lists_beat(self):
        self.clear()
        self.beat("lists")
        tab, rows = self.table(y0=1.9)
        self.play(FadeIn(tab), run_time=0.6)
        self.wait_cue("看原书")
        kc = cell("计算机系", 1.6, 0.52, C_BLUE, stroke=C_BLUE).move_to([1.9, -1.0, 0])
        ke = cell("英语专长", 1.6, 0.52, C_PURPLE, stroke=C_PURPLE).move_to([1.9, -2.0, 0])
        lc = plist(F["cs"], 3.0, -1.0, C_BLUE)
        le = plist(F["en"], 3.0, -2.0, C_PURPLE)
        self.wait_cue("计算机系，对应")
        self.play(FadeIn(kc), run_time=0.4)
        src = [rows[i][0] for i, r in enumerate(self.ROWS) if r[1]]
        self.play(*[FadeIn(c[0]) for c in lc], run_time=0.3)
        self.play(*[TransformFromCopy(s, c[1]) for s, c in zip(src, lc)], run_time=0.9)
        self.wait_cue("英语专长，对应")
        self.play(FadeIn(ke), run_time=0.4)
        src = [rows[i][0] for i, r in enumerate(self.ROWS) if r[2]]
        self.play(*[FadeIn(c[0]) for c in le], run_time=0.3)
        self.play(*[TransformFromCopy(s, c[1]) for s, c in zip(src, le)], run_time=0.9)
        self.wait_cue("从小到大")
        srt = T("表内按职工号升序", 22, C_GREY).move_to([4.6, -2.75, 0])
        self.play(FadeIn(srt), run_time=0.4)
        self.wait_cue("由属性值找记录")
        a1 = T("正排：记录 → 属性值", 24, C_GREY).move_to([3.6, 2.1, 0])
        a2 = T("倒排：属性值 → 记录", 28, C_YELLOW).move_to([3.6, 1.4, 0])
        self.play(FadeIn(a1), run_time=0.4)
        self.play(FadeIn(a2, shift=DOWN * 0.2), run_time=0.6)
        self.wait_cue("只存编号")
        note = T("表里只有编号，完整记录仍在主文件", 22, C_GREY).move_to([3.6, 0.6, 0])
        self.play(FadeIn(note), run_time=0.5)
        self.wait(self.left())

    # ---------------------------------------------------------------- 双指针求交
    def lists_pair(self, y1=1.3, y2=0.1, x=-3.0):
        lab1 = T("计算机系", 24, C_BLUE).move_to([x - 1.3, y1, 0])
        lab2 = T("英语专长", 24, C_PURPLE).move_to([x - 1.3, y2, 0])
        a = plist(F["cs"], x, y1, C_BLUE, w=1.15)
        b = plist(F["en"], x, y2, C_PURPLE, w=1.15)
        return VGroup(lab1, lab2, a, b), a, b

    def intersect_beat(self):
        self.clear()
        self.beat("intersect")
        hd = T("且 = 两张有序表求交", 30, C_YELLOW).move_to([0, 2.9, 0])
        g, a, b = self.lists_pair()
        self.play(FadeIn(hd), FadeIn(g), run_time=0.8)
        self.wait_cue("两个指针")
        pi = pointer(a[0], C_YELLOW, "i")
        pj = pointer(b[0], C_TEAL, "j", up=True)
        out_l = T("结果", 24, C_GREEN).move_to([-4.3, -1.5, 0])
        step = T("第 0 步", 24, C_GREY).move_to([4.6, 2.2, 0])
        self.play(FadeIn(pi), FadeIn(pj), FadeIn(out_l), FadeIn(step), run_time=0.6)
        res = VGroup()
        keys = ["第一步", "第二步", "第三步"]
        for n, (i, j, act) in enumerate(F["steps"][:-1]):
            self.wait_cue(keys[n])
            say = {"out": f"{F['cs'][i]} = {F['en'][j]}：输出，i、j 都前进",
                   "i": f"{F['cs'][i]} < {F['en'][j]}：只移 i",
                   "j": f"{F['en'][j]} < {F['cs'][i]}：只移 j"}[act]
            msg = T(say, 26, WHITE).move_to([0.8, -0.9, 0])
            self.play(Indicate(a[i], color=C_YELLOW), Indicate(b[j], color=C_TEAL),
                      Transform(step, T(f"第 {n + 1} 步", 24, C_GREY).move_to(step)), FadeIn(msg), run_time=0.7)
            anims = []
            ni, nj = F["steps"][n + 1][0], F["steps"][n + 1][1]
            if act == "out":
                c = cell(f"{F['cs'][i]:04d}", 1.15, 0.5, C_GREEN, 22, C_GREEN).move_to([-2.4, -1.5, 0])
                res.add(c)
                anims.append(TransformFromCopy(a[i], c))
            if ni < len(a):
                anims.append(pi.animate.next_to(a[ni], UP, 0.08).shift(UP * 0.0))
            else:
                anims.append(pi.animate.next_to(a[-1], UP, 0.08).shift(RIGHT * 1.3))
            if nj != j:
                anims.append(pj.animate.next_to(b[nj] if nj < len(b) else b[-1], DOWN, 0.08)
                             .shift(RIGHT * (1.3 if nj >= len(b) else 0)))
            self.play(*anims, run_time=0.7)
            self.play(FadeOut(msg), run_time=0.3)
        self.wait_cue("走完了")
        end = T("i 走完了，结束", 26, C_RED).move_to([0.8, -0.9, 0])
        self.play(FadeIn(end), run_time=0.5)
        self.wait_cue("结果是")
        self.play(Indicate(res, color=C_GREEN, scale_factor=1.2), run_time=0.8)
        self.wait(self.left())

    # ---------------------------------------------------------------- 代价 n+m；先交最短表
    def cost_beat(self):
        self.clear()
        self.beat("cost")
        l1 = T("每比较一次，至少一个指针前进", 28, WHITE).move_to([0, 2.8, 0])
        self.play(FadeIn(l1), run_time=0.6)
        self.wait_cue("长度之和")
        f1 = T("双指针：步数 ≤ n + m", 32, C_GREEN).move_to([-3.3, 1.9, 0])
        self.play(Write(f1), run_time=0.8)
        self.wait_cue("反面写法")
        n, m = 6, 5
        grid = VGroup(*[Square(0.26, stroke_width=1, stroke_color=C_RED).set_fill(C_RED, 0.25)
                        for _ in range(n * m)]).arrange_in_grid(m, n, buff=0.04).move_to([3.6, 1.2, 0])
        f2 = T("嵌套扫描：n × m", 32, C_RED).move_to([3.6, 2.0, 0])
        grid.next_to(f2, DOWN, 0.2)
        diag = VGroup(*[Square(0.26, stroke_width=1, stroke_color=C_GREEN).set_fill(C_GREEN, 0.5)
                        for _ in range(n + m - 1)]).arrange(RIGHT, buff=0.04).next_to(f1, DOWN, 0.35)
        self.play(FadeIn(f2), LaggedStart(*[FadeIn(s) for s in grid], lag_ratio=0.02), run_time=1.0)
        self.play(LaggedStart(*[FadeIn(s) for s in diag], lag_ratio=0.05), run_time=0.6)
        self.wait_cue("最短的表")
        lens = F["lens"]
        bars = VGroup()
        for k, (ln, c) in enumerate(zip(lens, (C_GREEN, C_BLUE, C_PURPLE))):
            w = 0.6 + 1.6 * np.log10(ln)              # 对数比例
            r = Rectangle(width=w, height=0.42, stroke_width=0).set_fill(c, 0.75)
            r.move_to([-4.6 + w / 2, -0.6 - 0.65 * k, 0])
            lab = T(f"{ln:,}", 22).next_to(r, RIGHT, 0.2)
            bars.add(VGroup(r, lab))
        bl = T("表长（对数刻度）", 20, C_GREY).move_to([-3.6, -0.05, 0])
        self.play(FadeIn(bars), FadeIn(bl), run_time=0.8)
        self.wait_cue("出发")
        start = SurroundingRectangle(bars[0], color=C_YELLOW, buff=0.08)
        hint = T("从最短的表出发：结果 ≤ 10，越交越小", 26, C_YELLOW).move_to([0, -2.65, 0])
        self.play(Create(start), FadeIn(hint), run_time=0.8)
        self.wait(self.left())

    # ---------------------------------------------------------------- 或、非
    def ornot_beat(self):
        self.clear()
        self.beat("ornot")
        g, a, b = self.lists_pair(y1=2.5, y2=1.7, x=-3.4)
        g.scale(0.9, about_point=[-3.4, 2.1, 0])
        self.play(FadeIn(g), run_time=0.6)
        ol = T("或 = 归并，相同只留一个", 24, C_GREEN).move_to([-3.3, 0.75, 0])
        uo = plist(F["or"], 0.4, 0.75, C_GREEN)
        self.play(FadeIn(ol), run_time=0.4)
        srcs = []
        for d in F["or"]:
            srcs.append(a[F["cs"].index(d)] if d in F["cs"] else b[F["en"].index(d)])
        self.play(*[TransformFromCopy(s, c) for s, c in zip(srcs, uo)], run_time=1.0)
        self.wait_cue("非要小心")
        warn = T("倒排表只知道谁擅长英语，不知道谁不擅长", 24, C_RED).move_to([0, -0.15, 0])
        self.play(FadeIn(warn), run_time=0.6)
        self.wait_cue("全体职工")
        al = T("全集", 24, WHITE).move_to([-4.7, -1.1, 0])
        allr = plist(F["all"], -3.9, -1.1, WHITE)
        el = T("减 英语专长", 24, C_PURPLE).move_to([-5.0, -1.9, 0])
        er = plist(F["en"], -3.9, -1.9, C_PURPLE)
        self.play(FadeIn(al), FadeIn(allr), FadeIn(el), FadeIn(er), run_time=0.7)
        keys = ["零三一零在表里", "不在", "零四二一在表里"]
        k = 0
        marks = VGroup()
        for n, (val, j, keep) in enumerate(F["dsteps"]):
            if n in (0, 1, 3):
                self.wait_cue(keys[k])
                k += 1
            c = allr[n]
            if keep:
                mk = SurroundingRectangle(c, color=C_GREEN, buff=0.05)
            else:
                mk = Cross(c, stroke_color=C_RED, stroke_width=4).scale(0.7)
            marks.add(mk)
            self.play(Create(mk), run_time=0.45)
        self.wait_cue("结果是")
        rl = T("不擅长英语", 24, C_GREEN).move_to([-4.6, -2.75, 0])
        rr = plist(F["not"], -3.3, -2.75, C_GREEN)
        self.play(FadeIn(rl), *[TransformFromCopy(allr[F["all"].index(d)], c) for d, c in zip(F["not"], rr)],
                  run_time=0.9)
        self.wait(self.left())

    # ---------------------------------------------------------------- 正文倒排
    def docs(self, y1=2.1, y2=1.1):
        out = VGroup()
        words = {}
        for (d, ws), y in zip(V.DOCS.items(), (y1, y2)):
            lab = T(f"{d} 号", 24, C_GREY).move_to([-5.6, y, 0])
            row = VGroup(*[cell(w, 1.3, 0.52, size=24) for w in ws]).arrange(RIGHT, buff=0.18).move_to([-2.0, y, 0])
            pos = VGroup(*[T(str(i), 18, C_GREY).next_to(c, UP, 0.06) for i, c in enumerate(row)])
            out.add(VGroup(lab, row, pos))
            words[d] = row
        return out, words

    def text_beat(self):
        self.clear()
        self.beat("text")
        hd = T("正文倒排：搜索引擎的底座", 30, C_BLUE).move_to([0, 2.95, 0])
        self.play(FadeIn(hd), run_time=0.5)
        self.wait_cue("三样东西")
        fmt = T("词 → [（文档号，次数，位置）…]", 28, C_YELLOW).move_to([0, 2.2, 0])
        self.play(FadeIn(fmt), run_time=0.6)
        self.wait_cue("一号是")
        d, words = self.docs(y1=1.1, y2=0.0)
        self.play(FadeIn(d[0]), run_time=0.6)
        self.wait_cue("二号是")
        self.play(FadeIn(d[1]), run_time=0.6)
        tb = F["text_table"]
        rows = VGroup()
        for k, w in enumerate(("the", "quick", "brown", "fox")):
            s = "  ".join(f"（{doc}, {cnt}, {pos}）" for doc, cnt, pos in tb[w])
            rows.add(VGroup(T(w, 24, C_TEAL).move_to([-4.6, -1.0 - 0.5 * k, 0]),
                            T(s, 22).move_to([-3.7, -1.0 - 0.5 * k, 0], aligned_edge=LEFT)))
        self.play(LaggedStart(*[FadeIn(r) for r in rows], lag_ratio=0.2), run_time=1.2)
        self.wait(self.left())
        self.text_rows = rows

    # ---------------------------------------------------------------- 短语查询
    def phrase_beat(self):
        self.clear()
        self.beat("phrase")
        d, words = self.docs()
        self.play(FadeIn(d), run_time=0.6)
        q1 = T("且（quick, brown）→ 求交", 26, WHITE).move_to([-3.0, 0.15, 0])
        self.play(FadeIn(q1), run_time=0.5)
        for doc in (1, 2):
            ws = V.DOCS[doc]
            self.play(*[words[doc][ws.index(w)][0].animate.set_stroke(C_YELLOW, 3) for w in ("quick", "brown")],
                      run_time=0.4)
        r1 = T(f"结果：{', '.join(f'{x} 号' for x in F['text_and'])}", 26, C_GREEN).move_to([2.6, 0.15, 0])
        self.play(FadeIn(r1), run_time=0.5)
        self.wait_cue("短语 quick brown")
        q2 = T("短语「quick brown」：brown 必须紧跟在 quick 后一位", 26, C_YELLOW).move_to([0, -0.75, 0])
        self.play(FadeIn(q2), run_time=0.6)
        self.wait_cue("一号里")
        tb = F["text_table"]
        ys = (-1.55, -2.3)
        verdict = VGroup()
        for doc, y in zip((1, 2), ys):
            pq = next(p for dd, _, p in tb["quick"] if dd == doc)[0]
            pb = next(p for dd, _, p in tb["brown"] if dd == doc)[0]
            ok = pb == pq + 1
            s = f"{doc} 号：quick 在 {pq}，brown 在 {pb}"
            t1 = T(s, 26).move_to([-1.6, y, 0])
            t2 = T("✓ 相邻" if ok else "✗ 对不上", 26, C_GREEN if ok else C_RED).next_to(t1, RIGHT, 0.4)
            if doc == 2:
                self.wait_cue("二号里")
            arc = CurvedArrow(words[doc][pq].get_bottom() + DOWN * 0.02, words[doc][pb].get_bottom() + DOWN * 0.02,
                              color=C_GREEN if ok else C_RED, angle=PI / 2 if pb > pq else -PI / 2,
                              stroke_width=3, tip_length=0.14)
            self.play(FadeIn(t1), Create(arc), run_time=0.7)
            self.play(FadeIn(t2), run_time=0.4)
            verdict.add(t1, t2, arc)
        self.wait_cue("只有一号")
        fin = T(f"短语查询：{', '.join(f'{x} 号' for x in F['phrase'])}", 30, C_YELLOW).move_to([4.4, -1.55, 0])
        self.play(FadeIn(fin), run_time=0.6)
        self.wait(self.left())

    # ---------------------------------------------------------------- 小结
    def recap_beat(self):
        self.clear()
        self.beat("recap")
        items = [
            ("且 = 交　或 = 并　非 = 全集 − 表", C_YELLOW, "集合运算"),
            ("有序表双指针：代价 n + m", C_GREEN, "两个指针"),
            ("多个条件：先交最短的表", C_BLUE, "最短"),
            ("要答短语查询，就得存位置", C_PURPLE, "位置"),
        ]
        mobs = VGroup(*[T(s, 32, c) for s, c, _ in items]).arrange(DOWN, buff=0.55, aligned_edge=LEFT).move_to([0, 0.4, 0])
        for m, (_, _, k) in zip(mobs, items):
            self.wait_cue(k)
            self.play(FadeIn(m, shift=RIGHT * 0.3), run_time=0.7)
        self.wait(self.left())
