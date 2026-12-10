"""B 树：分裂向上长，合并向下缩（3B1B 风格）。

由 make.py 驱动，时间轴约定见 cs101/cinematic/cine.py。检索路径、插入分裂、删除的交换/借/合并每一帧都是
btreedata 的快照（按教材 11.4.1 文字算法补写；test_btree.py 对撞原书图 11.5–11.8 与访外公式）。
页卡画法见 pagetree.PageView。
"""
from __future__ import annotations

import sys
from pathlib import Path

from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).resolve().parent))
import btreedata as B  # noqa: E402
from cine import *  # noqa: E402,F403
from pagetree import PageView  # noqa: E402

F = B.film()


class BTreeLesson(Lesson):
    def construct(self):
        for b in ("title", "define", "search", "insert", "split", "cost", "del1", "del2", "delcost", "recap"):
            getattr(self, f"{b}_beat")()
        self.finish()

    def cue_start(self, key, default=None):
        return next((c["start"] for c in self.cue_times() if key in c["text"]), default)

    def wait_cue(self, key):
        t = self.cue_start(key)
        if t is not None:
            self.wait_until(t)

    def morph(self, view, snap, hot=(), rt=0.9, audit=True):
        self.play(*view.morph(snap, hot), run_time=rt, audit=audit)
        view.settle()

    def calm(self, view, rt=0.3):
        self.play(*view.calm(), run_time=rt)

    # ---------------------------------------------------------------- 片头：二叉太高，一页一个结点
    def title_beat(self):
        self.beat("title")
        disk = VGroup(*[Rectangle(width=0.9, height=0.55, stroke_color=C_GREY, stroke_width=2).set_fill(CARD_FILL, 1)
                        .move_to([-5.2 + 0.25 * i, 2.2 - 0.12 * i, 0]) for i in range(4)])
        dl = T("磁盘页", 24, C_GREY).next_to(disk, DOWN, buff=0.2)
        cost = T("读一页 ≈ 内存里比较几十万次", 30, C_YELLOW).move_to([1.2, 2.6, 0])
        self.play(FadeIn(disk, lag_ratio=0.2), FadeIn(dl), run_time=0.8)
        self.play(Write(cost), run_time=1.2)
        self.wait_cue("二叉树")

        def btree_pts(levels, fan, x0, y0, w, dy):
            pts, lines = [], VGroup()
            layer = [(x0, y0)]
            pts.append(layer)
            for d in range(1, levels):
                nxt = []
                span = w / (fan ** d)
                for (x, y) in layer:
                    for j in range(fan):
                        cx = x + (j - (fan - 1) / 2) * span
                        nxt.append((cx, y - dy))
                        lines.add(Line([x, y, 0], [cx, y - dy, 0], stroke_width=1.5, stroke_color=C_BLUE))
                layer = nxt
                pts.append(layer)
            dots = VGroup(*[Dot([x, y, 0], radius=0.05, color=C_BLUE) for L in pts for (x, y) in L])
            return VGroup(lines, dots)
        bin_tree = btree_pts(6, 2, -3.6, 1.3, 2.6, 0.55)
        dots = VGroup(*[Dot([-3.6, -1.95 - 0.12 * i, 0], radius=0.03, color=C_BLUE) for i in range(3)])
        bl = T("二叉：一百万个叶页要 20 层", 26, C_BLUE).move_to([-3.6, -2.55, 0])
        self.play(Create(bin_tree), run_time=1.6)
        self.play(FadeIn(dots), FadeIn(bl), run_time=0.6)
        self.wait_cue("一个结点就是一整页")
        wide = VGroup()
        root = Rectangle(width=2.6, height=0.4, stroke_color=C_GREEN, stroke_width=3).move_to([3.4, 1.3, 0])
        wide.add(root)
        kids = VGroup(*[Rectangle(width=0.5, height=0.3, stroke_color=C_GREEN, stroke_width=2)
                        .move_to([1.4 + 0.66 * i, 0.0, 0]) for i in range(7)])
        wide.add(kids)
        wide.add(VGroup(*[Line(root.get_bottom() + RIGHT * (i - 3) * 0.3, k.get_top(), stroke_width=1.5,
                               stroke_color=C_GREEN) for i, k in enumerate(kids)]))
        leaves = VGroup(*[Line([1.15 + 0.66 * i + 0.08 * j, -0.15, 0], [1.15 + 0.66 * i + 0.08 * j - 0.04, -0.9, 0],
                               stroke_width=1, stroke_color=C_GREEN) for i in range(7) for j in range(6)])
        wide.add(leaves)
        wl = T("百叉：100³ = 一百万，3 层", 26, C_GREEN).move_to([3.4, -2.55, 0])
        self.play(Create(wide), run_time=1.4)
        self.play(FadeIn(wl), run_time=0.5)
        name = T("B 树：为磁盘页设计的平衡多分树", 34).move_to([1.6, 1.95, 0])
        self.play(FadeOut(cost), FadeIn(name, shift=DOWN * 0.2), run_time=0.8)
        self.wait(max(0.1, self.left() - 0.6))
        self.play(FadeOut(VGroup(disk, dl, bin_tree, dots, bl, wide, wl, name)), run_time=0.6)

    # ---------------------------------------------------------------- 定义五条
    def define_beat(self):
        self.beat("define")
        head = T("m 阶 B 树", 40).move_to([-3.6, 3.0, 0])
        rules = ["① 每个结点至多 m 个孩子",
                 "② 非根结点至少 ⌈m/2⌉ 个孩子（半满）",
                 "③ 根至少 2 个孩子",
                 "④ 所有叶子在同一层",
                 "⑤ k 个孩子 ↔ 恰好 k−1 个关键码"]
        rl = VGroup(*[T(r, 26) for r in rules]).arrange(DOWN, aligned_edge=LEFT, buff=0.28).move_to([-3.4, 0.6, 0])
        self.play(FadeIn(head), run_time=0.5)
        for r in rl:
            self.play(FadeIn(r, shift=RIGHT * 0.2), run_time=0.5)
        # 一个结点：关键码夹着孩子
        self.wait_cue("关键码把孩子隔开")
        node = VGroup(*[Square(0.62, stroke_color=C_GREY, stroke_width=2) for _ in range(2)]).arrange(RIGHT, buff=0)
        node.move_to([3.6, 1.9, 0])
        ks = VGroup(T("18", 26).move_to(node[0]), T("33", 26).move_to(node[1]))
        xs = [node.get_left()[0], node[0].get_right()[0], node.get_right()[0]]
        labels = ["< 18", "18 ~ 33", "> 33"]
        cols = [C_BLUE, C_TEAL, C_GREEN]
        kids = VGroup()
        for i, (x, lab, c) in enumerate(zip(xs, labels, cols)):
            box = RoundedRectangle(width=1.3, height=0.5, corner_radius=0.1, stroke_color=c, stroke_width=2)
            box.move_to([2.2 + 1.4 * i, 0.3, 0])
            kids.add(VGroup(Line([x, node.get_bottom()[1], 0], box.get_top(), stroke_color=c, stroke_width=2.5),
                            box, T(lab, 22, c).move_to(box)))
        self.play(FadeIn(node), FadeIn(ks), run_time=0.5)
        self.play(LaggedStart(*[FadeIn(k, shift=DOWN * 0.15) for k in kids], lag_ratio=0.25), run_time=1.2)
        self.wait_cue("三阶 B 树")
        tt = T("m = 3：每个结点 1～2 个关键码 —— 2-3 树", 26, C_YELLOW).move_to([2.9, -0.9, 0])
        self.play(FadeIn(tt, shift=UP * 0.15), Indicate(rl[4], color=C_YELLOW), run_time=0.8)
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(VGroup(head, rl, node, ks, kids, tt)), run_time=0.5)

    # ---------------------------------------------------------------- 检索：数访外次数
    def search_beat(self):
        self.beat("search")
        cap = T("原书图 11.5　3 阶 B 树", 24, C_GREY).move_to([-4.9, 3.35, 0])
        view = PageView(F["fig115"], cw=0.56, dy=1.3, top=2.2, size=24, cx=-1.6)
        self.view = view
        self.play(FadeIn(cap), FadeIn(view), run_time=1.0)
        found, path, acc = F["search"][31]
        self.wait_cue("找三十一")
        head = T("找 31", 30, C_YELLOW).move_to([5.3, 3.3, 0])
        self.play(FadeIn(head), run_time=0.3)
        ring = view.ring(path[0])
        self.play(Create(ring), run_time=0.4)
        notes = ["18 < 31 < 33  走中间", "31 > 30  走最右", "找到 31"]
        lines = VGroup()
        for i, p in enumerate(path):
            if i:
                self.play(ring.animate.become(view.ring(p)), run_time=0.6)
            ln = T(notes[i], 22).move_to([5.0, 2.8 - 0.42 * i, 0])
            lines.add(ln)
            self.play(FadeIn(ln, shift=LEFT * 0.1), run_time=0.4)
            self.wait(0.5)
        self.play(view.key_mob(path[-1], 31).animate.set_color(C_YELLOW), run_time=0.3)
        data = VGroup(Rectangle(width=1.1, height=0.55, stroke_color=C_TEAL, stroke_width=2.5),
                      T("数据页", 20, C_TEAL))
        data.move_to(view.nodes[path[-1]].get_center() + DOWN * 1.25)
        arr = Arrow(view.nodes[path[-1]].get_bottom(), data.get_top(), buff=0.06, stroke_color=C_TEAL, stroke_width=3)
        self.play(GrowArrow(arr), FadeIn(data), run_time=0.6)
        tally = T(f"3 个索引页 + 1 个数据页 = {acc} 次访外", 24, C_YELLOW).move_to([4.5, 2.8 - 0.42 * 3 - 0.1, 0])
        self.play(FadeIn(tally), run_time=0.5)
        self.wait_cue("找十二")
        found, path2, acc2 = F["search"][12]
        self.play(FadeOut(VGroup(lines, tally, arr, data)), view.key_mob(path[-1], 31).animate.set_color(WHITE),
                  head.animate.become(T("找 12", 30, C_YELLOW).move_to([5.3, 3.3, 0])),
                  ring.animate.become(view.ring(path2[0])), run_time=0.6)
        self.play(ring.animate.become(view.ring(path2[1])), run_time=0.6)
        self.play(view.key_mob(path2[-1], 12).animate.set_color(C_YELLOW), run_time=0.3)
        t2 = T(f"在内部结点命中：{acc2} 次访外", 24, C_YELLOW).move_to([4.6, 2.8, 0])
        self.play(FadeIn(t2), run_time=0.4)
        self.wait_cue("内部结点也带着")
        note = T("B 树的内部关键码也带记录地址", 24, C_TEAL).move_to([4.6, 2.38, 0])
        self.play(FadeIn(note), run_time=0.5)
        self.wait_cue("树高为 h")
        bound = VGroup(T("访外 ≤", 30, C_YELLOW), MathTex(r"h+1", color=C_YELLOW)).arrange(RIGHT, buff=0.15)
        bound.move_to([0, -2.4, 0])
        self.play(Write(bound), run_time=0.8)
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(VGroup(ring, head, t2, note, bound, cap)), view.key_mob("b", 12).animate.set_color(WHITE),
                  run_time=0.5)

    # ---------------------------------------------------------------- 插入 14、55：就地解决
    def drop_key(self, view, key, path, rt=0.45):
        k = T(str(key), 28, C_YELLOW).move_to(view.nodes[path[0]].get_top() + UP * 0.45)
        self.play(FadeIn(k, scale=1.4), run_time=0.35)
        for p in path:
            self.play(k.animate.move_to(view.nodes[p].get_top() + UP * 0.28), Indicate(view.nodes[p][0],
                      color=C_YELLOW, scale_factor=1.05), run_time=rt)
        return k

    def play_insert(self, view, rec, rt=0.45, on_split=None):
        reads = [e[1]["node"] for e in rec["log"] if e[0] == "read"]
        k = self.drop_key(view, rec["key"], reads, rt)
        for kind, info, snap in rec["log"]:
            if kind == "leaf_insert":
                self.remove(k)
                self.morph(view, snap, hot=(info["node"],), rt=0.6)
            elif kind == "split":
                if on_split:
                    on_split(info)
                hot = (info["node"], info["right"], info.get("up", "t"))
                sep = view.key_mob(info["node"], info["sep"])
                self.play(sep.animate.set_color(C_RED).scale(1.25), run_time=0.35)
                self.morph(view, snap, hot=hot, rt=0.9)
        self.calm(view)

    def insert_beat(self):
        self.beat("insert")
        view = self.view
        r14, r55, _ = F["ins"]
        self.wait_cue("插入十四")
        self.play_insert(view, r14)
        self.wait_cue("插入五十五")
        tag = T("上溢！取中位数 52 上推", 26, C_RED).move_to([4.6, 3.3, 0])
        self.play_insert(view, r55, on_split=lambda info: self.play(FadeIn(tag), run_time=0.4))
        self.wait(max(0.1, self.left() - 0.7))
        self.play(FadeOut(tag), run_time=0.4)

    # ---------------------------------------------------------------- 插入 19：一路裂到根
    def split_beat(self):
        self.beat("split")
        view = self.view
        rec = F["ins"][2]
        reads = [e[1]["node"] for e in rec["log"] if e[0] == "read"]
        self.wait_cue("再插入十九")
        k = self.drop_key(view, rec["key"], reads, 0.4)
        msgs = {"g": "叶子上溢：中位数 20 上推", "c": "父结点上溢：中位数 23 上推", "a": "根也上溢：23 成为新根"}
        tag = None
        for kind, info, snap in rec["log"]:
            if kind == "leaf_insert":
                self.remove(k)
                self.morph(view, snap, hot=(info["node"],), rt=0.6)
            elif kind == "split":
                t = T(msgs[info["node"]], 26, C_RED).move_to([4.4, 3.3, 0])
                sep = view.key_mob(info["node"], info["sep"])
                self.play(sep.animate.set_color(C_RED).scale(1.25),
                          FadeIn(t) if tag is None else Transform(tag, t), run_time=0.5)
                tag = tag or t
                self.morph(view, snap, hot=(info["node"], info["right"], info.get("up", "t")), rt=1.1)
                self.wait(0.6)
        self.calm(view)
        self.wait_cue("B 树只在根分裂时长高")
        hl = DashedLine([-6.8, view.nodes["e"].get_y(), 0], [6.8, view.nodes["e"].get_y(), 0],
                        stroke_color=C_TEAL, stroke_width=2, dash_length=0.12)
        hl.shift(DOWN * 0.42)
        lt = T("所有叶子同一层", 24, C_TEAL).next_to(hl, DOWN, buff=0.12).shift(RIGHT * 4.6)
        up = Arrow([6.3, -1.8, 0], [6.3, 2.0, 0], stroke_color=C_YELLOW, stroke_width=4, buff=0)
        ut = T("向根生长", 24, C_YELLOW).next_to(up, LEFT, buff=0.12).shift(UP * 1.6)
        self.play(Create(hl), FadeIn(lt), run_time=0.7)
        self.play(GrowArrow(up), FadeIn(ut), run_time=0.7)
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(VGroup(hl, lt, up, ut, tag)), run_time=0.5)

    # ---------------------------------------------------------------- 插入访外：3h+1
    def cost_beat(self):
        self.beat("cost")
        view = self.view
        rec = F["ins"][2]
        reads = [e[1]["node"] for e in rec["log"] if e[0] == "read"]
        self.wait_cue("向下读路径")
        rd = T(f"读：a、c、g　{len(reads)} 次", 26, C_YELLOW).move_to([-4.3, 3.3, 0])
        rings = VGroup(*[view.ring(n, C_YELLOW) for n in ("a", "c", "g")])
        self.play(FadeIn(rd), Create(rings), run_time=0.8)
        self.wait_cue("每分裂一个非根结点")
        wn = ["g", "g′", "c", "c′", "a", "a′", "t"]
        wr = VGroup(*[view.ring(n, C_TEAL) for n in wn])
        wt = T(f"写：g、g′、c、c′、a、a′、t　{rec['writes']} 次", 26, C_TEAL).move_to([-4.0, 2.8, 0])
        self.play(FadeOut(rings), LaggedStart(*[Create(r) for r in wr[:4]], lag_ratio=0.2), run_time=1.0)
        self.wait_cue("根分裂时")
        self.play(LaggedStart(*[Create(r) for r in wr[4:]], lag_ratio=0.2), FadeIn(wt), run_time=1.0)
        self.wait_cue("合起来")
        f = MathTex(r"h + 2(h-1) + 3 = 3h+1", color=WHITE).scale(0.95).move_to([3.2, 3.2, 0])
        self.play(Write(f), run_time=1.0)
        self.wait_cue("原来树高三")
        g = MathTex(r"h=3:\ 3 + 7 = 10", color=C_YELLOW).scale(0.95).next_to(f, DOWN, buff=0.25)
        self.play(Write(g), run_time=0.8)
        self.wait(max(0.1, self.left() - 0.6))
        view.freeze()
        self.play(FadeOut(VGroup(view, rd, wr, wt, f, g)), run_time=0.6)

    # ---------------------------------------------------------------- 删除 120：交换，借
    def pool_row(self, keys, mid, y=-2.35):
        cells = VGroup(*[VGroup(Square(0.62, stroke_color=C_GREY, stroke_width=2), T(str(k), 22))
                         for k in keys]).arrange(RIGHT, buff=0.06).move_to([0, y, 0])
        cells[mid][0].set_stroke(C_YELLOW, 4)
        cells[mid][1].set_color(C_YELLOW)
        return cells

    def play_delete(self, view, rec, on=None):
        for kind, info, snap in rec["log"]:
            if on and on(kind, info, snap):
                continue
            if kind == "swap":
                a = view.key_mob(info["node"], rec["key"])
                b = view.key_mob(info["leaf"], info["succ"])
                self.play(a.animate.set_color(C_RED), b.animate.set_color(C_YELLOW), run_time=0.4)
                # 不用 Swap：它会把两个子对象提到场景顶层，结点淡出后残留。用副本飞过去，原件先藏起来。
                ca, cb = a.copy(), b.copy()
                self.add(ca, cb)
                a.set_opacity(0)
                b.set_opacity(0)
                self.play(ca.animate(path_arc=PI / 3).move_to(b.get_center()),
                          cb.animate(path_arc=PI / 3).move_to(a.get_center()), run_time=1.0)
                self.morph(view, snap, hot=(info["node"],), rt=0.3, audit=False)   # 副本与新文字重合的一瞬
                self.remove(ca, cb)
                self.play(view.key_mob(info["leaf"], rec["key"]).animate.set_color(C_RED), run_time=0.2)
            elif kind == "leaf_erase":
                self.morph(view, snap, rt=0.7)
            elif kind == "underflow":
                self.play(view.nodes[info["node"]][0].animate.set_stroke(C_RED, 4), run_time=0.4)
            elif kind == "look":
                r = view.ring(info["node"], C_GREEN if info["rich"] else C_GREY)
                self.play(Create(r), run_time=0.4)
                self.play(FadeOut(r), run_time=0.3)
            elif kind in ("borrow", "merge", "collapse"):
                hot = tuple(x for x in (info.get("left"), info.get("right"), info.get("node"), info.get("parent"),
                                        info.get("root")) if x)
                self.morph(view, snap, hot=hot, rt=1.1)
        self.calm(view)
        for n in view.nodes.values():
            n[0].set_stroke(C_GREY, 2.5)

    def del1_beat(self):
        self.beat("del1")
        cap = T("5 阶 B 树：非根结点至少 2 个关键码", 26, C_GREY).move_to([-3.5, 3.35, 0])
        view = PageView(F["fig118"], cw=0.62, dy=1.5, top=2.0, size=22, gap=0.26)
        self.view = view
        self.play(FadeIn(cap), FadeIn(view), run_time=0.9)
        rec = F["del"][0]
        self.wait_cue("删一百二十")
        st = {"tag": None}

        def tag(s, color=C_RED):
            t = T(s, 26, color).move_to([3.9, 3.35, 0])
            self.play(FadeIn(t) if st["tag"] is None else Transform(st["tag"], t), run_time=0.4)
            st["tag"] = st["tag"] or t

        def on(kind, info, snap):
            if kind == "swap":
                tag("① 不在叶层：与后继 134 交换", C_YELLOW)
            elif kind == "underflow":
                self.wait_cue("删掉以后")
                tag("② 叶子只剩 1 个：下溢")
            elif kind == "look":
                self.wait_cue("先看左兄弟")
                tag("③ 左兄弟有 4 个，借得出", C_GREEN)
            elif kind == "borrow":
                self.wait_cue("排成一列")
                pool = [108, 110, 115, 118, 134, 146]
                row = self.pool_row(pool, 3)
                self.play(FadeIn(row, shift=UP * 0.2), run_time=0.6)
                self.play(Indicate(row[3], color=C_YELLOW, scale_factor=1.2), run_time=0.7)
                self.morph(self.view, snap, hot=("g", "h", "c"), rt=1.1)
                self.play(FadeOut(row), run_time=0.4)
                return True
            return False
        self.play_delete(view, rec, on)
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(st["tag"]), run_time=0.4)
        self.cap = cap

    # ---------------------------------------------------------------- 删除 150：合并两次，树变矮
    def del2_beat(self):
        self.beat("del2")
        view = self.view
        rec = F["del"][1]
        st = {"tag": None, "merges": 0}

        def tag(s, color=C_RED):
            t = T(s, 26, color).move_to([3.9, 3.35, 0])
            self.play(FadeIn(t) if st["tag"] is None else Transform(st["tag"], t), run_time=0.4)
            st["tag"] = st["tag"] or t

        def on(kind, info, snap):
            if kind == "swap":
                tag("与后继 156 交换", C_YELLOW)
            elif kind == "look":
                if st["merges"] == 0:
                    self.wait_cue("它只有左兄弟")
                tag("兄弟恰在下限：借不到", C_GREY)
            elif kind == "merge":
                if st["merges"] == 0:
                    self.wait_cue("那就合并")
                    tag(f"合并：左兄弟 + {info['sep']} + 本结点")
                else:
                    self.wait_cue("于是再合并")
                    tag(f"再合并：连根里的 {info['sep']} 一起拉下来")
                st["merges"] += 1
            elif kind == "underflow" and st["merges"]:
                self.wait_cue("父结点因此")
                tag("父结点只剩 1 个：也下溢")
            elif kind == "collapse":
                self.morph(view, snap, rt=1.0)
                return True
            return False
        self.wait_cue("接着删一百五十")
        self.play_delete(view, rec, on)
        self.wait_cue("树矮了一层")
        down = Arrow([-6.2, 2.7, 0], [-6.2, 1.5, 0], stroke_color=C_RED, stroke_width=4, buff=0)
        dt = T("树矮一层", 24, C_RED).next_to(down, RIGHT, buff=0.12)
        self.play(GrowArrow(down), FadeIn(dt), run_time=0.7)
        self.wait(max(0.1, self.left() - 0.5))
        view.freeze()
        self.play(FadeOut(VGroup(view, down, dt, st["tag"], self.cap)), run_time=0.6)

    # ---------------------------------------------------------------- 删除访外：4h−2
    def delcost_beat(self):
        self.beat("delcost")
        head = T("删除最坏的访外次数（左右兄弟都看）", 30).move_to([0, 2.9, 0])
        self.play(FadeIn(head), run_time=0.5)
        items = [("读路径", "h", C_YELLOW, "读路径"), ("读兄弟", "2(h-1)", C_BLUE, "左右两个兄弟"),
                 ("写合并结果", "h-1", C_TEAL, "写回合并结果"), ("写根", "1", C_GREEN, "最后写根")]
        rows = VGroup()
        for i, (lab, tex, c, cue) in enumerate(items):
            self.wait_cue(cue)
            r = VGroup(T(lab, 26, c), MathTex(tex, color=c).scale(0.9)).arrange(RIGHT, buff=0.4)
            r.move_to([-2.6, 1.7 - 0.62 * i, 0], aligned_edge=LEFT).shift(LEFT * 1.0)
            rows.add(r)
            self.play(FadeIn(r, shift=RIGHT * 0.2), run_time=0.5)
        self.wait_cue("加起来")
        tot = MathTex(r"h + 2(h-1) + (h-1) + 1 = 4h-2", color=WHITE).scale(0.95).move_to([0, -0.9, 0])
        self.play(Write(tot), run_time=1.0)
        self.wait_cue("树高四")
        vals = MathTex(rf"h=4:\ {F['cost']['del4']} \qquad h=5:\ {F['cost']['del5']}", color=C_YELLOW).scale(0.95)
        vals.next_to(tot, DOWN, buff=0.35)
        self.play(Write(vals), run_time=0.8)
        self.wait_cue("比插入多出来的")
        ins = VGroup(T("插入：", 26, C_GREY), MathTex(r"3h+1", color=C_GREY).scale(0.85)).arrange(RIGHT, buff=0.1)
        ins.move_to([3.6, 1.1, 0])
        self.play(FadeIn(ins), Indicate(rows[1], color=C_BLUE), run_time=0.9)
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(VGroup(head, rows, tot, vals, ins)), run_time=0.5)

    # ---------------------------------------------------------------- 收束
    def recap_beat(self):
        self.beat("recap")
        a = VGroup(T("插入", 32, C_YELLOW), T("上溢 → 分裂 → 中位数上推", 28), T("裂到根：长高 ↑", 28, C_YELLOW))
        b = VGroup(T("删除", 32, C_RED), T("下溢 → 先借，借不到就合并", 28), T("并到根：变矮 ↓", 28, C_RED))
        for g in (a, b):
            g.arrange(DOWN, buff=0.3)
        a.move_to([-3.4, 1.4, 0])
        b.move_to([3.4, 1.4, 0])
        self.play(FadeIn(a, shift=RIGHT * 0.2), run_time=0.8)
        self.wait_cue("删除下溢")
        self.play(FadeIn(b, shift=LEFT * 0.2), run_time=0.8)
        self.wait_cue("分裂和合并都只碰")
        line = T("只碰一条路径上的几页 · 所有叶子始终同层", 30, C_TEAL).move_to([0, -0.9, 0])
        self.play(Write(line), run_time=1.2)
        self.wait_cue("下一支片")
        nxt = T("下一支：B+ 树 —— 记录全在叶上，叶子串成链", 26, C_GREY).move_to([0, -2.0, 0])
        self.play(FadeIn(nxt, shift=UP * 0.15), run_time=0.7)
        self.wait(max(0.1, self.left()))
        self.play(FadeOut(VGroup(a, b, line, nxt)), run_time=0.7)


CARD_FILL = "#1b2130"
