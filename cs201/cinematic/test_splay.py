"""AVL 删除与伸展树片的独立对撞：教材 test.cpp 的断言值；随机插删对撞 sorted 集合、AVL 平衡与高度上界；
独立写一遍「教科书式」自底向上伸展（带父指针），和插桩的递归写法逐次比形状；最瘦 AVL 树的结点数与
斐波那契数；旁白稿里写死的数。

用法（cwd = cs201/cinematic）：PYTHONPATH=../../cs101/cinematic python -m unittest test_splay
"""
import json
import random
import unittest
from pathlib import Path

import splaydata as S

NARR = " ".join(b["narration"] for b in json.loads((Path(__file__).parent / "splay.json").read_text())["beats"])


def avl_of(keys):
    t = S.AvlTree()
    for k in keys:
        t.insert(k)
    return t


class BottomUp:
    """父指针版自底向上伸展（Sleator–Tarjan 原文写法）：x 是根的孩子→单旋；同向→先转祖父；异向→先转父亲。"""

    def __init__(self, spec, root):
        self.l = {k: v[0] for k, v in spec.items()}
        self.r = {k: v[1] for k, v in spec.items()}
        self.p = {k: None for k in spec}
        for k in spec:
            for c in spec[k]:
                if c is not None:
                    self.p[c] = k
        self.root = root

    def rot(self, x):
        p, g = self.p[x], self.p[self.p[x]]
        if self.l[p] == x:
            b = self.r[x]
            self.l[p], self.r[x] = b, p
        else:
            b = self.l[x]
            self.r[p], self.l[x] = b, p
        if b is not None:
            self.p[b] = p
        self.p[p], self.p[x] = x, g
        if g is None:
            self.root = x
        elif self.l[g] == p:
            self.l[g] = x
        else:
            self.r[g] = x

    def splay(self, x):
        while self.p[x] is not None:
            p = self.p[x]
            g = self.p[p]
            if g is None:
                self.rot(x)
            elif (self.l[g] == p) == (self.l[p] == x):
                self.rot(p)
                self.rot(x)
            else:
                self.rot(x)
                self.rot(x)

    def shape(self):
        out = {None: self.root}

        def go(k):
            if k is None:
                return
            out[k] = (self.l[k], self.r[k])
            go(self.l[k])
            go(self.r[k])
        go(self.root)
        return out


class SplayTest(unittest.TestCase):
    # ------------------------------------------------------------ test.cpp 的断言
    def test_cpp_rotations(self):
        for keys in ([3, 2, 1], [1, 2, 3], [3, 1, 2], [1, 3, 2]):
            t = avl_of(keys)
            self.assertEqual(t.height(), 2)
            self.assertEqual(S.inorder(t.root), [1, 2, 3])
            self.assertEqual(t.root.key, 2)
        self.assertEqual(avl_of(range(1, 8)).height(), 3)

    def test_cpp_erase(self):
        t = avl_of([5, 3, 8, 2, 4, 7, 9, 1])
        self.assertEqual((t.size, t.height()), (8, 4))
        t.erase(7)
        t.erase(9)
        self.assertEqual(t.size, 6)
        self.assertLessEqual(t.height(), 3)
        t.erase(12345)
        self.assertEqual(t.size, 6)
        b = avl_of([2, 1, 3])
        b.erase(2)
        self.assertEqual(S.inorder(b.root), [1, 3])

    def test_cpp_splay(self):
        t = S.SplayTree()
        for k in (5, 3, 7, 2, 4, 6, 8):
            t.insert(k)
        self.assertEqual(t.size, 7)
        for k in (2, 8, 2):
            self.assertTrue(t.contains(k))
            self.assertEqual(t.root_key(), k)
        self.assertFalse(t.contains(100))
        self.assertEqual(S.inorder(t.root), [2, 3, 4, 5, 6, 7, 8])
        e = S.SplayTree()
        e.insert(1)
        e.insert(1)
        self.assertEqual((e.size, e.root_key()), (1, 1))

    # ------------------------------------------------------------ 随机对撞
    def test_random_avl(self):
        rng = random.Random(20260814)
        for _ in range(40):
            t, mirror = S.AvlTree(), set()
            for _ in range(300):
                k = rng.randint(0, 200)
                if rng.randint(0, 2) == 2:
                    t.erase(k)
                    mirror.discard(k)
                else:
                    t.insert(k)
                    mirror.add(k)
                self.assertTrue(t.balanced())
            self.assertEqual(S.inorder(t.root), sorted(mirror))
            self.assertEqual(t.size, len(mirror))
            if mirror:
                self.assertLessEqual(t.height(), S.avl_bound(len(mirror)))

    def test_random_splay(self):
        rng = random.Random(31415)
        t, mirror = S.SplayTree(), set()
        for _ in range(3000):
            k = rng.randint(0, 300)
            if rng.random() < 0.5:
                t.insert(k)
                mirror.add(k)
                self.assertEqual(t.root_key(), k)
            else:
                self.assertEqual(t.contains(k), k in mirror)
                if k in mirror:
                    self.assertEqual(t.root_key(), k)
        self.assertEqual(S.inorder(t.root), sorted(mirror))

    def test_bottom_up_agrees(self):
        """命中的键：教材递归写法与父指针自底向上伸展比形状。教材代码从根开始三代一组往下配对，余下的一次
        单旋落在最底下；原书文字（和 Sleator–Tarjan）是自底向上配对，单旋留在根上。目标离根偶数层时两者
        完全相同（片中链与第 7 层的例子都是 6 层）；奇数层时只保证目标到根、中序不变。"""
        rng = random.Random(7)
        cases = [(S.CHAIN7, 1, 7), (S.DEEP, S.DEEP_ROOT, S.DEEP_KEY)]
        for _ in range(200):
            keys = rng.sample(range(100), rng.randint(2, 25))
            sh = {}
            root = None
            for k in keys:                                  # 普通 BST 插入造随机形状
                sh[k] = [None, None]
                if root is None:
                    root = k
                    continue
                n = root
                while True:
                    j = 0 if k < n else 1
                    if sh[n][j] is None:
                        sh[n][j] = k
                        break
                    n = sh[n][j]
            cases.append(({k: tuple(v) for k, v in sh.items()}, root, rng.choice(keys)))
        for spec, root, key in cases:
            a = S.build(spec, root)
            a.contains(key)
            b = BottomUp(spec, root)
            b.splay(key)
            if (S.depth_of(S.build(spec, root).root, key) - 1) % 2 == 0:
                self.assertEqual(S.shape_of(a.root), b.shape())
            else:
                self.assertEqual(a.root.key, b.root)
                self.assertEqual(S.inorder(a.root), sorted(spec))

    # ------------------------------------------------------------ 片中数字
    def test_thin(self):
        n = S.thin_counts(7)
        self.assertEqual(n, [1, 2, 4, 7, 12, 20, 33])
        fib = [1, 1]
        while len(fib) < 12:
            fib.append(fib[-1] + fib[-2])
        self.assertEqual(n, [fib[h + 1] - 1 for h in range(1, 8)])    # F(h+2) − 1
        for h in range(1, 8):
            t = S.thin_tree(h)
            self.assertEqual((t.height(), t.size), (h, n[h - 1]))
            self.assertTrue(t.balanced())
            # 少一个结点就造不出高 h 的 AVL 树：穷举删掉任一结点后高度都会降（h ≤ 5 时）
        self.assertAlmostEqual(S.avl_bound(12), 5.16, places=2)

    def test_film_numbers(self):
        F = S.film()
        self.assertEqual(F["del_key"], 12)
        self.assertEqual(F["del_levels"], [11, 8])
        self.assertEqual(F["del_rotations"], 2)
        self.assertEqual(F["del_heights"], (5, 4))
        checks = [e[1] for e in F["del_log"] if e[0] == "check"]
        self.assertEqual([(c["key"], c["bf"]) for c in checks], [(11, -2), (8, -2)])
        rots = [e[1] for e in F["del_log"] if e[0] == "rotate"]
        self.assertEqual([r["dir"] for r in rots], ["right", "right"])
        self.assertEqual((F["chain_height"], F["mtr_height"]), (5, 7))
        self.assertEqual([e[0] for e in F["chain_log"]].count("zigzig"), 3)
        self.assertEqual((F["deep_depth"], F["deep_height"], F["deep_height_after"]), (7, 8, 6))
        kinds = [e[0] for e in F["deep_log"] if e[0] in ("zigzig", "zigzag")]
        self.assertEqual(kinds, ["zigzag", "zigzag", "zigzig"])     # 自顶向下记录，执行时自底向上
        self.assertEqual(sum(e[0] == "rotate" for e in F["deep_log"]), 6)
        self.assertEqual((F["seq_height"], F["seq_depth1"], F["seq_height_after"]), (8, 8, 5))
        self.assertEqual(F["deep_after"][None], S.DEEP_KEY)

    def test_narration(self):
        for s in ("删掉最右边的十二", "十一的平衡因子变成负二", "树高从五降到四", "一、二、四、七、十二、二十、三十三",
                  "一点四四", "大约是五点二", "树高从七降到五", "四十藏在第七层", "从八降到六", "八层的链",
                  "要走八层", "树高降到五", "三十和七十"):
            self.assertIn(s, NARR)


if __name__ == "__main__":
    unittest.main()
