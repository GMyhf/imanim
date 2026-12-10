"""B+ 树：路标在上，记录在叶（3B1B 风格）。

由 make.py 驱动，时间轴约定见 cs101/cinematic/cine.py。每一帧都是 bplusdata 的快照——它把教材
code/ch11/bplus_tree/modern.hpp 逐函数翻成 Python（test_bplus.py 与 C++ demo 输出逐行对拍）。
页卡与叶链画法见 pagetree.PageView（plus=True：k 个孩子 k 个关键码，孩子从第 i 格正下方引出）。
"""
from __future__ import annotations

import sys
from pathlib import Path

from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bplusdata as P  # noqa: E402
from cine import *  # noqa: E402,F403
from pagetree import PageView, dfs_leaves  # noqa: E402

F = P.film()
KW = dict(cw=0.48, gap=0.26, dy=1.12, top=2.3, size=21, plus=True, chain=True)


class BPlusLesson(Lesson):
    def construct(self):
        for b in ("title", "define", "find", "range", "insert", "count", "copy", "delete", "capacity", "recap"):
            getattr(self, f"{b}_beat")()
        self.finish()

    def cue_start(self, key, default=None):
        return next((c["start"] for c in self.cue_times() if key in c["text"]), default)

    def wait_cue(self, key):
        t = self.cue_start(key)
        if t is not None:
            self.wait_until(t)

    def morph(self, view, snap, hot=(), rt=0.9):
        self.play(*view.morph(snap, hot), run_time=rt)
        view.settle()

    def tag(self, s, color=C_RED, pos=(3.9, 3.4)):
        t = T(s, 26, color).move_to([pos[0], pos[1], 0])
        if getattr(self, "_tag", None) is None:
            self.play(FadeIn(t), run_time=0.4)
            self._tag = t
        else:
            self.play(Transform(self._tag, t), run_time=0.4)

    def untag(self):
        if getattr(self, "_tag", None) is not None:
            self.play(FadeOut(self._tag), run_time=0.3)
            self._tag = None

    # ---------------------------------------------------------------- 片头：B 树爬上爬下 vs 叶链
    def title_beat(self):
        self.beat("title")

        def mini(x0, plus):
            root = RoundedRectangle(width=1.0, height=0.4, corner_radius=0.06, stroke_color=C_GREY).move_to([x0, 1.4, 0])
            kids = VGroup(*[RoundedRectangle(width=0.8, height=0.4, corner_radius=0.06, stroke_color=C_GREY)
                            .move_to([x0 + (i - 1.5) * 1.05, 0.2, 0]) for i in range(4)])
            edges = VGroup(*[Line(root.get_bottom(), k.get_top(), stroke_color=C_GREY, stroke_width=2) for k in kids])
            g = VGroup(edges, root, kids)
            if plus:
                g.add(VGroup(*[Arrow(kids[i].get_right(), kids[i + 1].get_left(), buff=0.02, stroke_color=C_TEAL,
                                     stroke_width=3, tip_length=0.12) for i in range(3)]))
            return g, root, kids
        bt, broot, bkids = mini(-3.4, False)
        pt, proot, pkids = mini(3.4, True)
        bl = T("B 树：记录也在内部结点", 26, C_BLUE).move_to([-3.4, 2.4, 0])
        pl = T("B+ 树：记录全在叶上", 26, C_GREEN).move_to([3.4, 2.4, 0])
        self.play(FadeIn(bt), FadeIn(bl), run_time=0.8)
        self.wait_cue("上上下下")
        zig = VMobject(stroke_color=C_RED, stroke_width=4)
        pts = [bkids[0].get_center(), broot.get_center(), bkids[1].get_center(), broot.get_center(),
               bkids[2].get_center(), broot.get_center(), bkids[3].get_center()]
        zig.set_points_as_corners([p + DOWN * 0.0 for p in pts])
        dot = Dot(pts[0], color=C_RED, radius=0.08)
        self.play(Create(zig), MoveAlongPath(dot, zig), run_time=2.2)
        self.wait_cue("换一种分工")
        self.play(FadeIn(pt), FadeIn(pl), run_time=0.8)
        line = Line(pkids[0].get_center(), pkids[3].get_center())
        dot2 = Dot(pkids[0].get_center(), color=C_TEAL, radius=0.08)
        self.play(MoveAlongPath(dot2, line), run_time=1.4)
        self.wait_cue("内部结点只当路标")
        sign = T("路标", 22, C_YELLOW).next_to(proot, UP, buff=0.12).shift(RIGHT * 0.9)
        self.play(FadeIn(sign), Indicate(proot, color=C_YELLOW), run_time=0.8)
        self.wait_cue("关系数据库")
        db = T("关系数据库的磁盘索引：大多是 B+ 树", 30).move_to([0, -1.4, 0])
        self.play(Write(db), run_time=1.2)
        self.wait(max(0.1, self.left() - 0.6))
        self.play(FadeOut(VGroup(bt, pt, bl, pl, zig, dot, dot2, sign, db)), run_time=0.6)

    # ---------------------------------------------------------------- 定义：k 个孩子 k 个关键码，最大码复写
    def define_beat(self):
        self.beat("define")
        cap = T("原书图 11.9　3 阶 B+ 树", 24, C_GREY).move_to([-4.9, 3.4, 0])
        view = PageView(F["fig"], **KW)
        self.view = view
        self.play(FadeIn(cap), FadeIn(view), run_time=1.0)
        self.wait_cue("叶子放两到三个")
        rules = T("至多 3 个孩子 · 叶放 2～3 个关键码", 24).move_to([0, -2.1, 0])
        self.play(FadeIn(rules), run_time=0.5)
        self.wait_cue("有 k 个孩子的内部结点")
        rule2 = T("k 个孩子 ↔ k 个关键码 = 各子树最大码的复写", 26, C_YELLOW).move_to([0, -2.6, 0])
        self.play(FadeIn(rule2), run_time=0.6)
        self.wait_cue("根是四十")
        cols = [C_BLUE, C_TEAL, C_GREEN]
        snap = F["fig"]
        boxes = VGroup()
        for i, (c, col) in enumerate(zip(snap["kids"]["a"], cols)):
            sub = [c] + snap["kids"][c]
            g = VGroup(*[view.nodes[n] for n in sub])
            boxes.add(SurroundingRectangle(g, color=col, buff=0.1, corner_radius=0.12, stroke_width=2.5))
            mx = snap["nodes"][c][-1]
            self.play(Create(boxes[-1]), view.key_mob("a", mx).animate.set_color(col),
                      view.key_mob(snap["kids"][c][-1], mx).animate.set_color(col), run_time=0.8)
        self.wait(max(0.1, self.left() - 0.6))
        self.play(FadeOut(VGroup(boxes, rules, rule2)), *view.calm(), run_time=0.5)
        self.cap = cap

    # ---------------------------------------------------------------- 点查询：一定走到叶
    def find_beat(self):
        self.beat("find")
        view = self.view
        info = F["find48"]
        head = T("找 48", 30, C_YELLOW).move_to([5.3, 3.4, 0])
        self.play(FadeIn(head), run_time=0.3)
        notes = ["第一个 ≥ 48 的路标：70", "第一个 ≥ 48 的路标：50", "叶上找到 48"]
        ring = view.ring(info["path"][0])
        self.play(Create(ring), run_time=0.4)
        lines = VGroup()
        for i, p in enumerate(info["path"]):
            if i:
                self.play(ring.animate.become(view.ring(p)), run_time=0.6)
            ln = T(notes[i], 22).move_to([-4.6, 2.85 - 0.4 * i, 0])
            lines.add(ln)
            hl = view.key_mob(p, {0: 70, 1: 50, 2: 48}[i])
            self.play(FadeIn(ln, shift=RIGHT * 0.1), hl.animate.set_color(C_YELLOW), run_time=0.5)
            self.wait(0.6)
        self.play(FadeOut(self.cap), run_time=0.2)
        cnt = T(f"树高 3 → 读 {info['reads']} 页", 26, C_YELLOW).move_to([0, -2.2, 0])
        self.play(FadeIn(cnt), run_time=0.5)
        self.wait_cue("看似多走了几步")
        why = T("内部页只放短关键码 + 孩子指针 → 一页放得多，树更矮", 24, C_TEAL).move_to([0, -2.7, 0])
        self.play(FadeIn(why), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(VGroup(head, ring, lines, cnt, why)), *view.calm(), run_time=0.5)

    # ---------------------------------------------------------------- 范围扫描：沿叶链横着走
    def range_beat(self):
        self.beat("range")
        view = self.view
        info = F["range"]
        head = T("范围 [33, 62]", 30, C_TEAL).move_to([5.0, 3.4, 0])
        self.wait_cue("找三十三到")
        self.play(FadeIn(head), run_time=0.4)
        pages = info["pages"]
        down = [p for p in pages if p not in dfs_leaves(view.snap)]
        cnt_lab = T("读页", 24, C_GREY).move_to([-5.8, 3.4, 0])
        cnt = Integer(0, color=C_YELLOW).scale(0.8).next_to(cnt_lab, RIGHT, buff=0.15)
        self.play(FadeIn(cnt_lab), FadeIn(cnt), run_time=0.3)
        ring = view.ring(pages[0])
        self.play(Create(ring), cnt.animate.set_value(1), run_time=0.5)
        for i, p in enumerate(pages[1:len(down)], start=2):
            self.play(ring.animate.become(view.ring(p)), cnt.animate.set_value(i), run_time=0.6)
        row = VGroup()
        self.wait_cue("沿着叶链往右")
        lo, hi = 33, 62
        got = 0
        for i, p in enumerate(pages[len(down):], start=len(down) + 1):
            self.play(ring.animate.become(view.ring(p, C_TEAL)), cnt.animate.set_value(i), run_time=0.55)
            for k in view.snap["nodes"][p]:
                m = view.key_mob(p, k)
                if k > hi:
                    self.play(m.animate.set_color(C_RED), run_time=0.3)
                    stop = T(f"{k} > {hi}，停", 24, C_RED).next_to(view.nodes[p], DOWN, buff=0.25)
                    self.play(FadeIn(stop), run_time=0.3)
                    row.add(stop)
                    break
                if k >= lo:
                    c = m.copy().set_color(C_TEAL)
                    tgt = [-2.4 + 0.75 * got, -2.2, 0]
                    got += 1
                    self.play(m.animate.set_color(C_TEAL), c.animate.move_to(tgt).scale(1.2), run_time=0.35)
                    row.add(c)
        self.wait_cue("一共读了六页")
        sm = T(f"共 {info['reads']} 页：2 页向下 + 4 页横走", 26, C_YELLOW).move_to([0, -2.8, 0])
        self.play(FadeIn(sm), run_time=0.5)
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(VGroup(head, ring, row, sm, cnt, cnt_lab)), *view.calm(), run_time=0.5)

    # ---------------------------------------------------------------- 插入 15：一路复写到根
    def insert_beat(self):
        self.beat("insert")
        view = self.view
        rec = F["ins15"]
        reads = [e[1]["node"] for e in rec["log"] if e[0] == "read"]
        self.wait_cue("插入十五")
        k = T("15", 28, C_YELLOW).move_to(view.nodes["a"].get_top() + UP * 0.45)
        self.play(FadeIn(k, scale=1.4), run_time=0.35)
        for p in reads:
            self.play(k.animate.move_to(view.nodes[p].get_top() + UP * 0.28),
                      Indicate(view.nodes[p][0], color=C_YELLOW, scale_factor=1.05), run_time=0.45)
        msgs = {"e": "叶子 4 个：对半分，10、20 复写到父结点", "b": "父结点 4 个孩子：照样对半分",
                "a": "根也分裂：40、90 组成新根"}
        cues = {"e": "分裂", "b": "父结点变成", "a": "再往上"}
        for kind, info, snap in rec["log"]:
            if kind == "leaf_insert":
                self.remove(k)
                self.morph(view, snap, hot=(info["node"],), rt=0.6)
            elif kind == "split":
                self.wait_cue(cues[info["node"]])
                self.tag(msgs[info["node"]], C_RED, pos=(2.6, 3.4))
                self.morph(view, snap, hot=(info["node"], info["right"]), rt=0.9)
            elif kind == "adopt":
                self.morph(view, snap, hot=(info["node"],), rt=0.7)
            elif kind == "new_root":
                self.morph(view, snap, hot=("t",), rt=1.0)
        self.play(*view.calm(), run_time=0.3)
        self.wait(max(0.1, self.left() - 0.5))
        self.untag()

    # ---------------------------------------------------------------- 读三写七
    def count_beat(self):
        self.beat("count")
        view = self.view
        rec = F["ins15"]
        reads = [e[1]["node"] for e in rec["log"] if e[0] == "read"]
        rr = VGroup(*[view.ring(n, C_YELLOW) for n in reads])
        rt = T(f"读 {'、'.join(reads)}：{rec['reads']} 页", 26, C_YELLOW).move_to([-4.4, 3.4, 0])
        self.play(Create(rr), FadeIn(rt), run_time=0.8)
        self.wait_cue("写的是")
        wn = ["e", "e′", "b", "b′", "a", "a′", "t"]
        wr = VGroup(*[view.ring(n, C_TEAL) for n in wn])
        wt = T(f"写 e、e′、b、b′、a、a′、t：{rec['writes']} 页", 26, C_TEAL).move_to([3.4, 3.4, 0])
        self.play(FadeOut(rr), Create(wr), FadeIn(wt), run_time=1.0)
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(VGroup(wr, rt, wt)), run_time=0.4)

    # ---------------------------------------------------------------- 复写 vs 上移
    def copy_beat(self):
        self.beat("copy")
        view = self.view
        cmp_ = VGroup(T("B 树分裂：中位数上移，离开原层", 26, C_BLUE),
                      T("B+ 树分裂：只复写，真身仍在叶上", 26, C_GREEN)).arrange(DOWN, buff=0.18).move_to([0, -2.3, 0])
        self.play(FadeIn(cmp_[0]), run_time=0.6)
        self.wait_cue("B 加树分裂只是复写")
        self.play(FadeIn(cmp_[1]), run_time=0.6)
        pairs = [(n, k) for k in (10, 20) for n, ks in view.snap["nodes"].items() if k in ks]
        self.play(*[view.key_mob(n, k).animate.set_color(C_YELLOW) for n, k in pairs], run_time=0.6)
        self.wait_cue("叶链从左扫到右")
        self.play(*view.calm(), run_time=0.3)
        leaves = dfs_leaves(view.snap)
        mobs = [view.key_mob(n, k) for n in leaves for k in view.snap["nodes"][n]]
        self.play(LaggedStart(*[m.animate.set_color(C_TEAL) for m in mobs], lag_ratio=0.12), run_time=2.4)
        self.wait(max(0.1, self.left() - 0.6))
        view.freeze()
        self.play(FadeOut(VGroup(view, cmp_)), run_time=0.6)

    # ---------------------------------------------------------------- 删除 75：合并，再借
    def delete_beat(self):
        self.beat("delete")
        view = PageView(F["fig"], **KW)
        self.view = view
        self.play(FadeIn(view), run_time=0.7)
        rec = F["del75"]
        steps = {"underflow": 0, "look": 0}
        for kind, info, snap in rec["log"]:
            if kind == "read":
                r = view.ring(info["node"], C_YELLOW)
                self.play(Create(r), run_time=0.3)
                self.play(FadeOut(r), run_time=0.2)
            elif kind == "leaf_erase":
                self.play(view.key_mob(info["node"], info["key"]).animate.set_color(C_RED), run_time=0.3)
                self.morph(view, snap, rt=0.6)
            elif kind == "underflow":
                if steps["underflow"] == 0:
                    self.tag("叶只剩 80：低于下限 2 个")
                else:
                    self.wait_cue("父结点因此")
                    self.tag("父结点只剩 1 个孩子：也下溢")
                steps["underflow"] += 1
                self.play(view.nodes[info["node"]][0].animate.set_stroke(C_RED, 4), run_time=0.4)
            elif kind == "look":
                if steps["look"] == 0:
                    self.wait_cue("它没有左兄弟")
                    self.tag("右兄弟也只有 2 个：借不到", C_GREY)
                else:
                    self.wait_cue("它的左兄弟有三个")
                    self.tag("左兄弟有 3 个孩子：借一个", C_GREEN)
                steps["look"] += 1
                r = view.ring(info["node"], C_GREEN if info["rich"] else C_GREY)
                self.play(Create(r), run_time=0.4)
                self.play(FadeOut(r), run_time=0.3)
            elif kind == "merge":
                self.wait_cue("只能合并")
                self.morph(view, snap, hot=(info["node"],), rt=1.0)
            elif kind == "borrow":
                self.morph(view, snap, hot=(info["node"], info["frm"], "a"), rt=1.1)
                self.wait_cue("根里的路标")
                self.play(Indicate(view.key_mob("a", 60), color=C_YELLOW, scale_factor=1.4), run_time=0.8)
        for n in view.nodes.values():
            n[0].set_stroke(C_GREY, 2.5)
        self.wait_cue("读五页")
        self.tag(f"读 {rec['reads']} 页、写 {rec['writes']} 页（并掉的页释放，不写回）", C_YELLOW, pos=(1.5, 3.4))
        self.wait(max(0.1, self.left() - 0.5))
        view.freeze()
        self.play(FadeOut(view), *view.calm(), run_time=0.6)
        self.untag()

    # ---------------------------------------------------------------- 容量账
    def capacity_beat(self):
        self.beat("capacity")
        c = F["cap"]
        page = VGroup(Rectangle(width=6.4, height=0.6, stroke_color=C_GREY, stroke_width=2))
        page.move_to([0, 2.6, 0])
        cells = VGroup()
        x = -3.2
        for i in range(9):
            w = 0.4 if i % 2 == 0 else 0.3
            col = C_TEAL if i % 2 == 0 else C_YELLOW
            cells.add(Rectangle(width=w, height=0.6, stroke_width=0).set_fill(col, 0.5).move_to([x + w / 2, 2.6, 0]))
            x += w + 0.02
        dots = T("……", 24, C_GREY).move_to([1.4, 2.6, 0])
        lab = T("一页 4096 字节：指针 8 字节 · 关键码 4 字节", 24).next_to(page, UP, buff=0.15)
        self.play(Create(page), FadeIn(cells, lag_ratio=0.1), FadeIn(dots), FadeIn(lab), run_time=1.2)
        self.wait_cue("一页最多放")
        eq = MathTex(r"4m + 8(m+1) \le 4096 \;\Rightarrow\; m = 340", color=WHITE).scale(0.85).move_to([0, 1.5, 0])
        kids = T(f"{c['max_keys']} 个关键码，{c['max_kids']} 个孩子", 26, C_YELLOW).move_to([0, 0.9, 0])
        self.play(Write(eq), run_time=1.0)
        self.play(FadeIn(kids), run_time=0.5)
        self.wait_cue("四分之三满")
        avg = MathTex(r"341 \times \tfrac34 \approx 255", color=C_TEAL).scale(0.85).move_to([0, 0.2, 0])
        self.play(Write(avg), run_time=0.8)
        self.wait_cue("三层的树")
        rows = VGroup(
            VGroup(T("第 1 层", 24, C_GREY), T("1 个根", 26)),
            VGroup(T("第 2 层", 24, C_GREY), T("255 个结点", 26)),
            VGroup(T("第 3 层（叶）", 24, C_GREY), MathTex(r"255^2 = 65025", color=WHITE).scale(0.8)),
            VGroup(T("记录", 24, C_GREY), T("255³ ≈ 1658 万条", 28, C_YELLOW)))
        for r in rows:
            r.arrange(RIGHT, buff=0.4)
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.22).move_to([0, -1.3, 0])
        for i, r in enumerate(rows):
            if i == 3:
                self.wait_cue("记录约")
            self.play(FadeIn(r, shift=RIGHT * 0.2), run_time=0.5)
        self.wait_cue("三次访外")
        fin = T("3 次访外；上两层常驻内存 → 只读 1 页叶子", 26, C_GREEN).move_to([0, -2.75, 0])
        self.play(FadeIn(fin), run_time=0.6)
        self.wait(max(0.1, self.left() - 0.5))
        self.play(FadeOut(VGroup(page, cells, dots, lab, eq, kids, avg, rows, fin)), run_time=0.6)

    # ---------------------------------------------------------------- 收束
    def recap_beat(self):
        self.beat("recap")
        items = [("记录全在叶上", "内部结点 = 子树最大码的复写", C_YELLOW, "记录全在叶子上"),
                 ("叶子串成链", "范围扫描沿链横走，不回头爬树", C_TEAL, "叶子串成链"),
                 ("插删", "只复写不上移；借不到就合并，叶链接好", C_RED, "插入只复写")]
        rows = VGroup()
        for i, (a, b, col, cue) in enumerate(items):
            self.wait_cue(cue)
            r = VGroup(T(a, 32, col), T(b, 26)).arrange(RIGHT, buff=0.5)
            r.move_to([0, 2.0 - 1.1 * i, 0])
            rows.add(r)
            self.play(FadeIn(r, shift=UP * 0.2), run_time=0.7)
        self.wait_cue("下一支片")
        nxt = T("下一支：红黑树 —— 内存里用颜色维持平衡", 26, C_GREY).move_to([0, -1.9, 0])
        self.play(FadeIn(nxt), run_time=0.6)
        self.wait(max(0.1, self.left()))
        self.play(FadeOut(VGroup(rows, nxt)), run_time=0.7)
