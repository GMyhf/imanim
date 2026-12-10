"""红黑树片数字的独立对撞：原书图 11.20 插入 4 的过程与结果；随机插入对撞 sorted 集合、三条颜色约束、
树高上界 2·log2(n+1)；用 CLRS 的旋转写法独立实现一遍，逐次插入后颜色与形状完全相同；旁白稿里写死的数。

用法（cwd = cs201/cinematic）：PYTHONPATH=../../cs101/cinematic python -m unittest test_rbtree
"""
import json
import random
import unittest
from pathlib import Path

import rbtreedata as R


class CLRS:
    """《算法导论》13.3 节的 RB-INSERT-FIXUP：两次单旋转 + 换色，和原书「取中位数重构」应得到同一棵树。"""

    def __init__(self):
        self.root, self.l, self.r, self.p, self.c = None, {}, {}, {}, {}

    def rot(self, x, left):
        a, b = (self.l, self.r) if left else (self.r, self.l)
        y = b[x]
        b[x] = a[y]
        if a[y] is not None:
            self.p[a[y]] = x
        self.p[y] = self.p[x]
        if self.p[x] is None:
            self.root = y
        elif x == self.l[self.p[x]]:
            self.l[self.p[x]] = y
        else:
            self.r[self.p[x]] = y
        a[y] = x
        self.p[x] = y

    def insert(self, z):
        y, x = None, self.root
        while x is not None:
            y, x = x, (self.l[x] if z < x else self.r[x])
        self.p[z], self.l[z], self.r[z], self.c[z] = y, None, None, "R"
        if y is None:
            self.root = z
        elif z < y:
            self.l[y] = z
        else:
            self.r[y] = z
        while self.p[z] is not None and self.c[self.p[z]] == "R":
            p, g = self.p[z], self.p[self.p[z]]
            left = p == self.l[g]
            u = self.r[g] if left else self.l[g]
            if u is not None and self.c[u] == "R":
                self.c[p] = self.c[u] = "B"
                self.c[g] = "R"
                z = g
                continue
            if z == (self.r[p] if left else self.l[p]):
                z = p
                self.rot(z, left)
            self.c[self.p[z]] = "B"
            self.c[g] = "R"
            self.rot(g, not left)
        self.c[self.root] = "B"

    def shape(self):
        return {None: self.root, **{k: (self.l[k], self.r[k]) for k in self.c}}


class RBTest(unittest.TestCase):
    def setUp(self):
        self.F = R.film()
        self.text = " ".join(b["narration"] for b in json.loads(
            (Path(__file__).parent / "rbtree.json").read_text(encoding="utf-8"))["beats"])

    def test_fig1120(self):
        kinds = [e[0] for e in self.F["ins4"]]
        self.assertEqual(kinds, ["insert", "recolor", "restructure"])
        self.assertEqual(self.F["ins4"][2][1]["trio"], (2, 7, 11))
        self.assertEqual(self.F["ins4"][2][1]["form"], "LR")
        s, c = self.F["after_shape"], self.F["after_color"]
        self.assertEqual(s[None], 7)
        self.assertEqual((s[7], s[2], s[11], s[5], s[14]), ((2, 11), (1, 5), (8, 14), (4, None), (None, 15)))
        self.assertEqual({k for k, v in c.items() if v == "R"}, {2, 11, 4, 15})

    def test_same_as_clrs(self):
        rnd = random.Random(3)
        for trial in range(30):
            keys = rnd.sample(range(500), 60)
            a, b = R.RBTree(), CLRS()
            for k in keys:
                a.insert(k)
                b.insert(k)
                self.assertEqual(a.shape(), b.shape())
                self.assertEqual(a.color, b.c)
                self.assertTrue(a.valid())
            self.assertEqual(a.inorder(), sorted(keys))
            self.assertLessEqual(a.height(), R.bound(len(keys)))

    def test_sequential(self):
        self.assertEqual(self.F["seq_height"], 6)
        self.assertEqual(self.F["seq_bst_height"], 15)
        self.assertAlmostEqual(self.F["seq_bound"], 8.0)
        self.assertEqual((self.F["seq_restructures"], self.F["seq_recolors"]), (9, 8))

    def test_narration_numbers(self):
        for s in ("十五层", "六层", "二乘以以二为底", "九次", "八次"):
            self.assertIn(s, self.text)


if __name__ == "__main__":
    unittest.main()
