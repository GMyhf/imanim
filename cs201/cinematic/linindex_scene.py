"""线性索引：先查一张小表（3B1B 风格）。

由 make.py 驱动，时间轴约定见 cs101/cinematic/cine.py。数字全部来自 linindexdata——它把教材
code/ch11/linear_index/modern.py 原样搬来并插桩（test_linindex.py 与 C++ demo 输出逐行对拍）。
多级索引的「金字塔」按真实页数画：每一层第 i 页横向覆盖它所管的那一段数据页，查找路径取自 find 的插桩轨迹。
"""
from __future__ import annotations

import sys
from pathlib import Path

from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).resolve().parent))
import linindexdata as L  # noqa: E402
from cine import *  # noqa: E402,F403
from pagetree import PageView  # noqa: E402

F = L.film()
X0, X1 = -3.2, 6.6                       # 金字塔横向范围
LEVEL_NAME = ["一级索引", "二级索引", "三级索引"]


def cell(s, w=0.9, h=0.46, color=WHITE, size=22, stroke=C_GREY, fill=None):
    box = RoundedRectangle(corner_radius=0.06, width=w, height=h, stroke_color=stroke, stroke_width=2)
    box.set_fill(fill or BG, 1)
    return VGroup(box, T(s, size, color).move_to(box))


class Pyramid(VGroup):
    """rows[k] = (页数, 每页覆盖的数据页数, 名字)；自底向上，第 0 行是数据页。"""

    def __init__(self, rows, ys, n_data):
        super().__init__()
        self.rows, self.labels = [], VGroup()
        unit = (X1 - X0) / n_data
        for (n, cover, name), y in zip(rows, ys):
            row = VGroup()
            for i in range(n):
                a, b = i * cover, min((i + 1) * cover, n_data)
                w = (b - a) * unit
                r = Rectangle(width=max(w - min(0.04, w * 0.25), 0.012), height=0.36, stroke_width=0)
                r.set_fill(C_BLUE if name.startswith("数据") else C_TEAL, 0.55)
                r.move_to([X0 + (a + b) / 2 * unit, y, 0])
                row.add(r)
            self.rows.append(row)
            lab = T(f"{name}  {n} 页", 22, C_GREY).move_to([-5.3, y, 0])
            self.labels.add(lab)
            self.add(row, lab)

    def page(self, row, i):
        return self.rows[row][i]


class LinIndexLesson(Lesson):
    def construct(self):
        for b in ("title", "dense", "varlen", "multi", "count", "wide", "miss", "two", "tree", "recap"):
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

    def counter(self, n, pos=(5.2, 3.1)):
        return T(f"读页 {n}", 30, C_YELLOW).move_to([pos[0], pos[1], 0])

    # ---------------------------------------------------------------- 片头
    def title_beat(self):
        self.beat("title")
        title = T("线性索引", 54, C_BLUE).move_to([-3.6, 2.6, 0])
        sub = T("先查一张小表，再直接去读那一页", 26, C_GREY).next_to(title, DOWN, 0.25)
        pages = VGroup(*[Rectangle(width=0.62, height=0.42, stroke_color=C_GREY, stroke_width=1.5)
                         .set_fill(C_BLUE, 0.18) for _ in range(40)]).arrange_in_grid(5, 8, buff=0.12)
        pages.move_to([3.4, 0.4, 0])
        disk = T("主文件（磁盘）", 24, C_BLUE).next_to(pages, UP, 0.2)
        self.play(FadeIn(title), FadeIn(sub), run_time=0.8)
        self.play(LaggedStart(*[FadeIn(p) for p in pages], lag_ratio=0.02), FadeIn(disk), run_time=1.2)
        self.wait_cue("一页一页")
        scan = SurroundingRectangle(pages[0], color=C_RED, buff=0.03)
        self.play(Create(scan), run_time=0.3)
        for k in (8, 16, 24, 32, 39):
            self.play(scan.animate.move_to(pages[k]), run_time=0.25)
        self.play(FadeOut(scan), run_time=0.3)
        self.wait_cue("小表")
        keys = [10, 40, 70, 90, 120]
        idx = VGroup(*[cell(str(k), 1.1) for k in keys]).arrange(DOWN, buff=0.08).move_to([-3.6, -0.75, 0])
        it = T("索引（排好序）", 24, C_TEAL).next_to(idx, UP, 0.2)
        self.play(FadeIn(idx), FadeIn(it), run_time=0.8)
        self.wait_cue("哪一页")
        idx[2][0].set_stroke(C_YELLOW, 3)
        arr = Arrow(idx[2].get_right(), pages[19].get_left(), buff=0.08, color=C_YELLOW, stroke_width=4)
        self.play(GrowArrow(arr), pages[19].animate.set_fill(C_YELLOW, 0.8), run_time=0.9)
        self.wait_cue("衡量")
        ruler = T("尺子：查一次读了几页磁盘", 30, C_YELLOW).move_to([0, -2.6, 0])
        self.play(Write(ruler), run_time=1.0)
        self.wait(self.left())

    # ---------------------------------------------------------------- 稠密 vs 稀疏
    def dense_beat(self):
        self.clear()
        self.beat("dense")
        # 稠密：主文件乱序，3 页各 2 条
        main_d = [[50, 20], [80, 10], [60, 30]]
        main_s = [[10, 20], [30, 50], [60, 80]]

        def file(pages, x):
            g = VGroup()
            for p, recs in enumerate(pages):
                pg = VGroup(*[cell(str(k), 1.0, 0.44, size=22) for k in recs]).arrange(DOWN, buff=0.04)
                frame = SurroundingRectangle(pg, color=C_BLUE, buff=0.06, corner_radius=0.06, stroke_width=2)
                g.add(VGroup(frame, pg))
            g.arrange(DOWN, buff=0.22).move_to([x, 0.2, 0])
            return g

        hd = T("稠密索引：每条记录一项", 28, C_TEAL).move_to([-3.6, 2.85, 0])
        fd = file(main_d, -2.0)
        keys = sorted(k for p in main_d for k in p)
        ix = VGroup(*[cell(str(k), 0.9) for k in keys]).arrange(DOWN, buff=0.12).move_to([-5.4, 0.2, 0])
        self.play(FadeIn(hd), FadeIn(fd), run_time=0.8)
        self.play(LaggedStart(*[FadeIn(c) for c in ix], lag_ratio=0.15), run_time=1.0)
        where = {k: (p, i) for p, recs in enumerate(main_d) for i, k in enumerate(recs)}
        arrows = VGroup(*[Arrow(ix[n].get_right(), fd[where[k][0]][1][where[k][1]].get_left(), buff=0.05,
                                stroke_width=2, color=C_TEAL, tip_length=0.12) for n, k in enumerate(keys)])
        self.play(LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.1), run_time=1.4)
        nd = T("主文件可以乱序", 24, C_GREEN).move_to([-3.6, -2.6, 0])
        self.play(FadeIn(nd), run_time=0.5)

        self.wait_cue("稀疏索引")
        hs = T("稀疏索引：每页一项", 28, C_PURPLE).move_to([3.6, 2.85, 0])
        fs = file(main_s, 5.2)
        ixs = VGroup(*[cell(str(p[0]), 0.9) for p in main_s])
        for c, pg in zip(ixs, fs):
            c.move_to([2.2, pg.get_center()[1], 0])
        self.play(FadeIn(hs), FadeIn(fs), run_time=0.8)
        self.play(FadeIn(ixs), run_time=0.6)
        sarr = VGroup(*[Arrow(c.get_right(), pg[0].get_left(), buff=0.05, stroke_width=2.5, color=C_PURPLE,
                              tip_length=0.14) for c, pg in zip(ixs, fs)])
        self.play(LaggedStart(*[GrowArrow(a) for a in sarr], lag_ratio=0.2), run_time=0.9)
        self.wait_cue("最小的关键码")
        self.play(*[Indicate(pg[1][0], color=C_YELLOW) for pg in fs], run_time=1.0)
        self.wait_cue("前提")
        ns = T("主文件必须按关键码排好", 24, C_RED).move_to([3.6, -2.6, 0])
        self.play(FadeIn(ns), run_time=0.5)
        self.wait(self.left())

    # ---------------------------------------------------------------- 变长记录（图 11.1）
    def varlen_beat(self):
        self.clear()
        self.beat("varlen")
        hd = T("图 11.1　变长记录", 30, C_BLUE).move_to([0, 2.9, 0])
        self.play(FadeIn(hd), run_time=0.5)
        order = [92, 73, 37, 55]
        widths = [2.6, 1.5, 3.0, 2.0]
        x = -5.6
        recs = VGroup()
        for k, w in zip(order, widths):
            r = Rectangle(width=w, height=0.7, stroke_color=C_BLUE, stroke_width=2).set_fill(C_BLUE, 0.2)
            r.move_to([x + w / 2, 1.2, 0])
            recs.add(VGroup(r, T(str(k), 26).move_to(r)))
            x += w + 0.05
        phys = T("物理顺序：记录一条接一条，长短不一", 24, C_GREY).move_to([0, 2.15, 0])
        self.wait_cue("长短不一")
        self.play(LaggedStart(*[FadeIn(r) for r in recs], lag_ratio=0.25), FadeIn(phys), run_time=1.4)
        self.wait_cue("没法用")
        bad = T("起始地址 + 下标 × 长度", 26, C_RED).move_to([-2.2, 0.0, 0])
        cross = Cross(bad, stroke_color=C_RED, stroke_width=4)
        self.play(FadeIn(bad), run_time=0.5)
        self.play(Create(cross), run_time=0.5)
        self.wait_cue("索引按")
        self.play(FadeOut(bad), FadeOut(cross), run_time=0.4)
        sk = sorted(order)
        ix = VGroup(*[cell(str(k), 1.3, 0.52, size=24) for k in sk]).arrange(RIGHT, buff=0.5).move_to([0, -1.4, 0])
        il = T("索引：按关键码排好，每项记下地址", 24, C_TEAL).move_to([0, -2.4, 0])
        self.play(FadeIn(ix), FadeIn(il), run_time=0.8)
        arrows = VGroup()
        for c, k in zip(ix, sk):
            r = recs[order.index(k)][0]
            arrows.add(Arrow(c.get_top(), r.get_corner(DL) + RIGHT * 0.12, buff=0.06, stroke_width=2.5,
                             color=C_TEAL, tip_length=0.14))
        self.play(LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.25), run_time=1.4)
        self.wait_cue("分开")
        self.play(Indicate(ix, color=C_YELLOW, scale_factor=1.05), run_time=1.0)
        self.wait(self.left())

    # ---------------------------------------------------------------- 多级索引示意
    def multi_beat(self):
        self.clear()
        self.beat("multi")
        P = Pyramid([(32, 1, "数据"), (8, 4, "一级索引"), (2, 16, "二级索引"), (1, 32, "顶层")],
                    [-1.8, -0.6, 0.6, 1.8], 32)
        self.play(FadeIn(P.rows[0]), FadeIn(P.labels[0]), run_time=0.6)
        self.play(FadeIn(P.rows[1]), FadeIn(P.labels[1]), run_time=0.6)
        self.wait_cue("再建一层")
        self.play(FadeIn(P.rows[2]), FadeIn(P.labels[2]), run_time=0.6)
        self.wait_cue("顶层只剩一页")
        self.play(FadeIn(P.rows[3]), FadeIn(P.labels[3]), run_time=0.6)
        mem = DashedVMobject(SurroundingRectangle(P.rows[3], color=C_YELLOW, buff=0.15), num_dashes=30)
        ml = T("常驻内存", 22, C_YELLOW).next_to(mem, UP, 0.1)
        disk = T("以下都在磁盘上", 22, C_GREY).move_to([4.6, 1.15, 0])
        self.play(Create(mem), FadeIn(ml), FadeIn(disk), run_time=0.8)
        self.wait_cue("往下每走一层")
        path = [(2, 1), (1, 5), (0, 22)]
        cnt = self.counter(0)
        self.play(FadeIn(cnt), P.page(3, 0).animate.set_fill(C_YELLOW, 0.9), run_time=0.5)
        prev = P.page(3, 0)
        for n, (r, i) in enumerate(path, 1):
            pg = P.page(r, i)
            ln = Line(prev.get_bottom(), pg.get_top(), color=C_YELLOW, stroke_width=3)
            self.play(Create(ln), pg.animate.set_fill(C_YELLOW if r else C_RED, 0.95),
                      Transform(cnt, self.counter(n)), run_time=0.6)
            prev = pg
        self.wait_cue("代价")
        eq = T("读页数 = 索引层数", 30, C_YELLOW).move_to([0, -2.7, 0])
        self.play(Write(eq), run_time=0.8)
        self.wait(self.left())

    # ---------------------------------------------------------------- 250 → 63 → 16 → 4 → 1
    def pyramid(self, trace_rows, epp):
        a = F["sparse4"] if epp == 4 else F["sparse64"]
        lp = a["level_pages"]
        rows = [(F["sparse4"]["data_pages"], 1, "数据")]
        for lvl, n in enumerate(lp):
            top = lvl == len(lp) - 1
            rows.append((n, epp ** (lvl + 1), "顶层" if top else LEVEL_NAME[lvl]))
        ys = [-1.9 + 1.0 * k for k in range(len(rows))]
        return Pyramid(rows, ys, rows[0][0]), a

    def walk(self, P, trace, nlev):
        """沿 find 的插桩轨迹点亮各页；P 的第 r 行 = 第 r−1 层索引（0 行是数据）。"""
        cnt = self.counter(0)
        top = P.page(nlev, 0)
        self.play(FadeIn(cnt), top.animate.set_fill(C_YELLOW, 0.95), run_time=0.5)
        prev, tags = top, VGroup()
        for n, t in enumerate(trace, 1):
            pg = P.page(t[1] + 1, t[2]) if t[0] == "index" else P.page(0, t[1])
            lab = T(f"第 {t[2] if t[0] == 'index' else t[1]} 页", 20, C_YELLOW if t[0] == "index" else C_RED)
            lab.next_to(pg, RIGHT, 0.12).shift(UP * 0.32)
            ln = Line(prev.get_bottom(), pg.get_top(), color=C_YELLOW, stroke_width=3)
            self.play(Create(ln), pg.animate.set_fill(C_YELLOW if t[0] == "index" else C_RED, 1.0),
                      FadeIn(lab), Transform(cnt, self.counter(n)), run_time=0.7)
            tags.add(ln, lab)
            prev = pg
        return cnt, tags

    def count_beat(self):
        self.clear()
        self.beat("count")
        P, a = self.pyramid(None, 4)
        info = T("1000 条记录，每页 4 条；索引页也放 4 项", 24, C_GREY).move_to([0, 3.0, 0])
        self.play(FadeIn(info), run_time=0.5)
        self.wait_cue("二百五十个数据页")
        self.play(FadeIn(P.rows[0]), FadeIn(P.labels[0]), run_time=0.8)
        for k, key in enumerate(("六十三页", "十六页", "四页", "顶层"), 1):
            self.wait_cue(key)
            self.play(FadeIn(P.rows[k]), FadeIn(P.labels[k]), run_time=0.7)
        mem = T("常驻内存", 20, C_YELLOW).next_to(P.rows[4], UP, 0.12)
        self.play(FadeIn(mem), run_time=0.4)
        self.wait_cue("五千")
        q = T("查 5000", 28, C_YELLOW).move_to([-5.3, 3.0, 0])
        self.play(FadeOut(info), FadeIn(q), run_time=0.4)
        cnt, tags = self.walk(P, a["trace"], len(a["level_pages"]))
        self.wait_cue("一共读四页")
        self.play(Indicate(cnt, scale_factor=1.3), run_time=0.8)
        self.wait(self.left())
        self.P_old = VGroup(P, mem, q, cnt, tags)

    def wide_beat(self):
        self.beat("wide")
        hd = T("索引页：4 项 → 64 项", 28, C_TEAL).move_to([0, 3.0, 0])
        self.play(FadeIn(hd), run_time=0.5)
        self.wait_cue("只占四页")
        P, a = self.pyramid(None, 64)
        self.play(FadeOut(self.P_old), FadeIn(P), run_time=1.0, audit=False)
        self.wait_cue("两层")
        cnt, tags = self.walk(P, a["trace"], len(a["level_pages"]))
        self.wait_cue("页装得越多")
        moral = T("一页装得越多 → 层数越少 → 读页越少", 28, C_YELLOW).move_to([0, -2.75, 0])
        self.play(Write(moral), run_time=1.0)
        self.wait(self.left())

    # ---------------------------------------------------------------- 查不到时：稠密 1 页，稀疏要读数据页
    def miss_beat(self):
        self.clear()
        self.beat("miss")
        d = F["dense"]
        hl = T("稠密索引（64 项/页）", 28, C_TEAL).move_to([-3.6, 2.9, 0])
        hr = T("稀疏索引", 28, C_PURPLE).move_to([3.6, 2.9, 0])
        q = T("查 5005（不存在）", 26, C_YELLOW).move_to([0, 2.25, 0])
        self.play(FadeIn(hl), FadeIn(hr), FadeIn(q), run_time=0.6)
        # 左：读底层索引第 7 页，相邻的项是 4990 5000 5010
        page = VGroup(*[cell(s, 0.95, 0.5, size=22) for s in ("…", "4990", "5000", "5010", "…")]).arrange(RIGHT, buff=0.06)
        page.move_to([-3.6, 0.9, 0])
        pl = T(f"索引第 {d['miss_trace'][0][2]} 页", 22, C_GREY).next_to(page, UP, 0.15)
        cl = self.counter(0, (-3.6, -2.6))
        self.wait_cue("五千零五")
        self.play(FadeIn(page), FadeIn(pl), FadeIn(cl), run_time=0.6)
        self.play(Transform(cl, self.counter(d["miss"], (-3.6, -2.6))), *[c[0].animate.set_stroke(C_TEAL, 3) for c in page], run_time=0.5)
        gap = Arrow(page[2].get_bottom() + RIGHT * 0.5 + DOWN * 0.9, page[2].get_corner(DR) + RIGHT * 0.03,
                    buff=0.04, color=C_RED, stroke_width=3, tip_length=0.14)
        no = T("这里没有 5005", 24, C_RED).next_to(gap.get_start(), DOWN, 0.1)
        self.play(GrowArrow(gap), FadeIn(no), run_time=0.7)
        self.wait_cue("不用读")
        nd = T("一个数据页都不用读", 24, C_GREEN).move_to([-3.6, -1.6, 0])
        self.play(FadeIn(nd), run_time=0.5)
        self.wait_cue("命中时")
        hit = T(f"查 5000 命中：读 {d['hit']} 页", 24, C_YELLOW).move_to([-3.6, -2.05, 0])
        self.play(FadeIn(hit), run_time=0.5)
        # 右：稀疏只知道「可能在第 125 页」
        self.wait_cue("只能告诉你")
        ent = cell("5000 → 第 125 页", 2.6, 0.5, size=22).move_to([3.6, 1.3, 0])
        self.play(FadeIn(ent), run_time=0.5)
        self.wait_cue("在不在")
        dp = VGroup(*[cell(str(k), 0.95, 0.5, size=22) for k in (5000, 5010, 5020, 5030)]).arrange(RIGHT, buff=0.06)
        dp.move_to([3.6, -0.1, 0])
        frame = SurroundingRectangle(dp, color=C_RED, buff=0.08)
        arr = Arrow(ent.get_bottom(), frame.get_top(), buff=0.05, color=C_PURPLE, stroke_width=3)
        need = T("必须把数据页读上来才知道", 24, C_RED).move_to([3.6, -1.3, 0])
        self.play(GrowArrow(arr), FadeIn(dp), Create(frame), run_time=0.8)
        self.play(FadeIn(need), run_time=0.5)
        sr = T(f"四层稀疏索引查 5005：读 {F['sparse_miss']} 页", 22, C_GREY).move_to([3.6, -2.2, 0])
        self.play(FadeIn(sr), run_time=0.5)
        self.wait(self.left())

    # ---------------------------------------------------------------- 两级索引能管多少
    def two_beat(self):
        self.clear()
        self.beat("two")
        t = F["two"]
        lines = [
            (f"块 4096 字节 ÷ 记录 68 字节 → {t['per_data']} 条/块", "六十条"),
            (f"块 4096 字节 ÷ 索引项 8 字节 → {t['per_index']} 项/块", "五百一十二项"),
        ]
        ys = [2.85, 2.25]
        for (s, key), y in zip(lines, ys):
            self.wait_cue(key)
            self.play(FadeIn(T(s, 26, WHITE).move_to([0, y, 0])), run_time=0.6)
        self.wait_cue("顶层一块")
        top = cell("顶层", 1.2, 0.5, color=C_YELLOW, stroke=C_YELLOW).move_to([0, 1.2, 0])
        mids = VGroup(*[Rectangle(width=0.5, height=0.36, stroke_width=1.5, stroke_color=C_TEAL).set_fill(C_TEAL, 0.4)
                        for _ in range(7)]).arrange(RIGHT, buff=0.35).move_to([0, 0.0, 0])
        dots_m = T("…", 26).move_to(mids[5])
        mids[5].set_opacity(0)
        e1 = VGroup(*[Line(top.get_bottom(), m.get_top(), stroke_width=1.5, color=C_GREY) for i, m in enumerate(mids) if i != 5])
        ml = T("512 个索引块", 22, C_TEAL).next_to(mids, RIGHT, 0.3)
        self.play(FadeIn(top), run_time=0.4)
        self.play(Create(e1), FadeIn(mids), FadeIn(dots_m), FadeIn(ml), run_time=0.8)
        self.wait_cue("又指")
        leaves = VGroup()
        for i, m in enumerate(mids):
            if i == 5:
                continue
            for k in range(5):
                r = Rectangle(width=0.08, height=0.36, stroke_width=0).set_fill(C_BLUE, 0.7)
                r.move_to(m.get_center() + DOWN * 1.2 + RIGHT * (k - 2) * 0.13)
                leaves.add(r, Line(m.get_bottom(), r.get_top(), stroke_width=0.8, color=C_GREY))
        dl = T("每块再指 512 个数据块", 22, C_BLUE).move_to([0, -1.85, 0])
        self.play(FadeIn(leaves), FadeIn(dl), run_time=0.8)
        f1 = T(f"512 × 512 = {t['data_blocks']} = 256K 个数据块", 26, C_BLUE).move_to([0, -2.35, 0])
        self.play(FadeOut(dl), FadeIn(f1), run_time=0.6)
        self.wait_cue("乘以六十")
        f2 = T(f"256K × 60 = {t['records']} ≈ 15M 条记录", 30, C_YELLOW).move_to([0, -2.8, 0])
        self.play(f1.animate.shift(UP * 0.0), FadeIn(f2), run_time=0.8)
        side = T(f"线性索引本身 512 块 × 4KB = 2MB", 22, C_GREY).move_to([-4.3, 1.2, 0])
        self.play(FadeIn(side), run_time=0.5)
        self.wait(self.left())

    # ---------------------------------------------------------------- 静态多分树：扇出与批量装入
    def tree_beat(self):
        self.clear()
        self.beat("tree")
        fan = F["fan"]
        hd = T("静态多分树：一个索引页 = 一个结点", 28, C_BLUE).move_to([0, 2.95, 0])
        self.play(FadeIn(hd), run_time=0.5)
        self.wait_cue("扇出")
        f1 = T(f"4096 ÷ 16 = {fan['raw']} 项，扣掉页头 ≈ {fan['usable']} 项 → 扇出 ≈ {fan['fanout']}", 26,
               C_YELLOW).move_to([0, 2.3, 0])
        self.play(Write(f1), run_time=1.2)
        self.wait_cue("批量装入")
        keys = [10, 20, 30, 50, 70, 90]
        row = VGroup(*[cell(str(k), 0.7, 0.48) for k in keys]).arrange(RIGHT, buff=0.12).move_to([0, 1.2, 0])
        rl = T("先排好序", 22, C_GREY).next_to(row, LEFT, 0.3)
        self.play(FadeIn(row), FadeIn(rl), run_time=0.7)
        view = PageView(F["bulk"]["snap"], cw=0.62, ch=0.52, gap=0.6, dy=1.35, top=-0.2, cx=0, size=22,
                        plus=True, labels=False)
        leaves = [view.nodes[n] for n in F["bulk"]["snap"]["leaves"]]
        root = view.nodes[F["bulk"]["snap"]["root"]]
        self.wait_cue("按页")
        flights = []
        for j, lf in enumerate(leaves):
            for i in range(2):
                flights.append(TransformFromCopy(row[2 * j + i][1], lf[2][i]))
        self.play(*[FadeIn(lf[0]) for lf in leaves], run_time=0.4)
        self.play(*flights, run_time=1.0)
        chain = view._chain()
        self.play(FadeIn(chain), run_time=0.4)
        ll = T("叶页填满", 22, C_GREY).next_to(leaves[-1], RIGHT, 0.3)
        self.play(FadeIn(ll), run_time=0.4)
        self.wait_cue("最大关键码")
        for lf in leaves:
            self.play(Indicate(lf[2][-1], color=C_YELLOW), run_time=0.35)
        flights = [TransformFromCopy(lf[2][-1], root[2][j]) for j, lf in enumerate(leaves)]
        self.play(FadeIn(root[0]), FadeIn(root[1]), run_time=0.4)
        self.play(*flights, run_time=0.8)
        self.play(Create(view._edges()), run_time=0.6)
        self.wait_cue("三阶树")
        res = T(f"三阶树：{F['bulk']['str']}", 24, C_YELLOW).move_to([0, -2.75, 0])
        self.play(FadeIn(res), Indicate(root, color=C_YELLOW, scale_factor=1.08), run_time=1.0)
        self.wait(self.left())

    # ---------------------------------------------------------------- 小结
    def recap_beat(self):
        self.clear()
        self.beat("recap")
        items = [
            ("静态多分树：一次建好，查得快", C_BLUE),
            ("插入删除打破「一页正好满」→ 溢出区 → 整棵重组", C_RED),
            ("想边插边删还平衡 → B 树", C_GREEN),
            ("尺子：读页数 = 层数；一页装得多，层数就少", C_YELLOW),
        ]
        keys = ["静态多分树", "溢出区", "B 树", "尺子"]
        mobs = VGroup(*[T(s, 30, c) for s, c in items]).arrange(DOWN, buff=0.55, aligned_edge=LEFT).move_to([0, 0.4, 0])
        for m, k in zip(mobs, keys):
            self.wait_cue(k)
            self.play(FadeIn(m, shift=RIGHT * 0.3), run_time=0.7)
        self.wait(self.left())
