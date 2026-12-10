"""多路树（B 树、B+ 树）的页式画法：一个结点画成一张「页卡」——圆角框里一格一个关键码。

快照格式（btreedata / bplusdata 的 snapshot()）：{root, nodes: 名→关键码, kids: 名→孩子名}。
布局：叶子按 DFS 次序从左到右排开（宽度随关键码数变化），内部结点居中在第一个与最后一个孩子之上。
morph(snap) 返回把当前画面变成新快照的动画：同名结点平移或形变，新结点淡入，消失的淡出；
边与叶链（B+ 树）用 updater 跟着结点走。形变结束后调用 settle()，把形变中的对象换成新建的干净对象。

孩子的引出点：B 树（plus=False）第 i 个孩子从第 i 条格线下引出（关键码夹着孩子）；
B+ 树（plus=True）第 i 个孩子从第 i 格正下方引出（k 个孩子 k 个关键码）。
"""
from __future__ import annotations

from manim import *  # noqa: F403

from cine import BG, C_GREY, C_TEAL, C_YELLOW, T  # noqa: F401

CARD = "#1b2130"


def dfs_leaves(snap) -> list:
    out = []

    def go(n):
        kids = snap["kids"].get(n)
        if not kids:
            out.append(n)
            return
        for c in kids:
            go(c)
    go(snap["root"])
    return out


def depths(snap) -> dict:
    d = {}

    def go(n, k):
        d[n] = k
        for c in snap["kids"].get(n, []):
            go(c, k + 1)
    go(snap["root"], 0)
    return d


class PageView(VGroup):
    def __init__(self, snap, cw=0.52, ch=0.5, gap=0.3, dy=1.2, top=2.5, cx=0.0, size=22, plus=False,
                 labels=True, chain=False):
        super().__init__()
        self.cw, self.ch, self.gap, self.dy, self.top, self.cx = cw, ch, gap, dy, top, cx
        self.size, self.plus, self.labels, self.chain = size, plus, labels, chain
        self.snap = snap
        self.nodes: dict[str, VGroup] = {}
        self.pending: list = []
        self.edge_layer = VGroup()
        self.chain_layer = VGroup()
        self.add(self.edge_layer, self.chain_layer)
        pos = self.layout(snap)
        for n, keys in snap["nodes"].items():
            self.nodes[n] = self.make(n, keys).move_to(pos[n])
            self.add(self.nodes[n])
        self.edge_layer.add_updater(lambda m: m.become(self._edges()))
        self.edge_layer.become(self._edges())
        if chain:
            self.chain_layer.add_updater(lambda m: m.become(self._chain()))
            self.chain_layer.become(self._chain())

    # ------------------------------------------------------------ 布局
    def width(self, keys) -> float:
        return max(1, len(keys)) * self.cw + 0.14

    def layout(self, snap) -> dict:
        leaves = dfs_leaves(snap)
        dep = depths(snap)
        ws = [self.width(snap["nodes"][n]) for n in leaves]
        total = sum(ws) + self.gap * (len(ws) - 1)
        x = self.cx - total / 2
        pos = {}
        for n, w in zip(leaves, ws):
            pos[n] = np.array([x + w / 2, self.top - self.dy * dep[n], 0])
            x += w + self.gap

        def place(n):
            if n in pos:
                return pos[n]
            ps = [place(c) for c in snap["kids"][n]]
            pos[n] = np.array([(ps[0][0] + ps[-1][0]) / 2, self.top - self.dy * dep[n], 0])
            return pos[n]
        place(snap["root"])
        return pos

    # ------------------------------------------------------------ 页卡
    def make(self, name, keys, color=WHITE):
        w = self.width(keys)
        box = RoundedRectangle(corner_radius=0.08, width=w, height=self.ch, stroke_color=C_GREY, stroke_width=2.5)
        box.set_fill(CARD, 1)
        x0 = -w / 2 + 0.07
        divs = VGroup(*[Line([x0 + i * self.cw, -self.ch / 2 + 0.06, 0], [x0 + i * self.cw, self.ch / 2 - 0.06, 0],
                             stroke_color=C_GREY, stroke_width=1.2, stroke_opacity=0.6)
                        for i in range(1, len(keys))])
        txt = VGroup(*[T(str(k), self.size, color).move_to([x0 + (i + 0.5) * self.cw, 0, 0])
                       for i, k in enumerate(keys)])
        g = VGroup(box, divs, txt)
        if self.labels:
            lab = Text(name, font="Noto Serif CJK SC", font_size=16, color=C_GREY, slant=ITALIC)
            lab.move_to([-w / 2 + 0.02, self.ch / 2 + 0.16, 0], aligned_edge=LEFT)
            g.add(lab)
        g.name, g.keys = name, list(keys)
        return g

    def key_mob(self, name, key):
        g = self.nodes[name]
        return g[2][g.keys.index(key)]

    def cell_x(self, name, i) -> float:
        g = self.nodes[name]
        return g[0].get_left()[0] + 0.07 + (i + 0.5) * self.cw

    def anchor(self, name, i) -> np.ndarray:
        g = self.nodes[name]
        left = g[0].get_left()[0] + 0.07
        x = left + (i + 0.5) * self.cw if self.plus else left + i * self.cw
        if not self.plus:
            x = min(max(x, g[0].get_left()[0] + 0.12), g[0].get_right()[0] - 0.12)
        return np.array([x, g[0].get_bottom()[1], 0])

    def _edges(self):
        out = VGroup()
        for p, kids in self.snap["kids"].items():
            if p not in self.nodes:
                continue
            for i, c in enumerate(kids):
                if c in self.nodes:
                    out.add(Line(self.anchor(p, i), self.nodes[c][0].get_top(), stroke_color=C_GREY,
                                 stroke_width=2.2))
        return out

    def _chain(self):
        out = VGroup()
        leaves = [n for n in dfs_leaves(self.snap) if n in self.nodes]
        for a, b in zip(leaves, leaves[1:]):
            pa, pb = self.nodes[a][0].get_right(), self.nodes[b][0].get_left()
            if pb[0] - pa[0] > 0.12:
                out.add(Arrow(pa, pb, buff=0.02, stroke_width=2.5, stroke_color=C_TEAL, tip_length=0.12,
                              max_tip_length_to_length_ratio=0.5))
        return out

    # ------------------------------------------------------------ 形变
    def morph(self, snap, hot=()):
        """换到新快照；hot 里的结点用黄色关键码新建（强调刚改过的页）。返回动画列表，结束后调用 settle()。"""
        pos = self.layout(snap)
        anims, self.pending = [], []
        old = self.nodes
        new_nodes = {}
        for n, keys in snap["nodes"].items():
            tgt = self.make(n, keys, C_YELLOW if n in hot else WHITE).move_to(pos[n])
            if n in old:
                if old[n].keys == list(keys) and n not in hot:
                    anims.append(old[n].animate.move_to(pos[n]))
                    new_nodes[n] = old[n]
                else:
                    anims.append(Transform(old[n], tgt))
                    new_nodes[n] = old[n]
                    self.pending.append((n, tgt))
            else:
                ghost = tgt.copy().scale(0.6).set_opacity(0)
                ghost.name, ghost.keys = n, list(keys)
                self.add(ghost)
                anims.append(Transform(ghost, tgt))
                new_nodes[n] = ghost
                self.pending.append((n, tgt))
        for n in old:
            if n not in snap["nodes"]:
                gone = old[n].copy().scale(0.6).set_opacity(0)
                anims.append(Transform(old[n], gone))
                self.pending.append((None, old[n]))
        self.nodes = new_nodes
        self.snap = snap
        return anims

    def settle(self):
        for n, tgt in self.pending:
            if n is None:                       # 消失的结点：形变成透明后从组里拿掉
                self.remove(tgt)
                continue
            cur = self.nodes[n]
            self.remove(cur)
            self.add(tgt)
            self.nodes[n] = tgt
        self.pending = []

    def calm(self, names=None):
        """把指定（缺省全部）结点的关键码颜色恢复成白色。"""
        anims = []
        for n in names or list(self.nodes):
            anims.append(self.nodes[n][2].animate.set_color(WHITE))
        return anims

    def ring(self, name, color=C_YELLOW):
        return SurroundingRectangle(self.nodes[name][0], color=color, buff=0.06, corner_radius=0.1, stroke_width=5)

    def freeze(self):
        self.edge_layer.clear_updaters()
        self.chain_layer.clear_updaters()
