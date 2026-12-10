"""最佳二叉搜索树片数字的独立对撞：C++ 演示程序输出（抄下逐行对拍，有 g++ 时现场编译再对一遍）；
穷举所有 BST 形状按定义求最小代价，对撞教材 DP 的代价表每一格与根表重建出的树；Catalan 数与插入次序；
课件 P51 的 A、B、C 小例两棵树的代价；旁白稿里写死的数。

用法（cwd = cs201/cinematic）：PYTHONPATH=../../cs101/cinematic python -m unittest test_optbst
"""
import itertools
import json
import math
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import optbstdata as D

DEMO_OUT = """申请到槽 0 和 1，剩余 0
归还后再申请得到槽 0，值为 44
最优 BST 总成本 57，根为键 2"""
SRC = Path.home() / "hongfei_1" / "dsa-modernization" / "code" / "ch12" / "optimal_bst"


def brute(p, q, lo, hi):
    """独立实现：键 lo..hi（1 起）上所有形状，按「成功 Σp(层+1) + 失败 Σq·层」直接算，取最小。返回 (代价, 根集合)。"""
    best, roots = None, set()

    def shapes(a, b):
        if a > b:
            yield None
            return
        for r in range(a, b + 1):
            for L in shapes(a, r - 1):
                for R in shapes(r + 1, b):
                    yield (r, L, R)

    def cost(t, d, a):
        # 返回 (代价, 下一个外部结点下标)；外部结点下标从 a 起按中序排
        if t is None:
            return q[a] * d, a + 1
        r, L, R = t
        cl, a = cost(L, d + 1, a)
        cr, a = cost(R, d + 1, a)
        return cl + cr + p[r - 1] * (d + 1), a
    for t in shapes(lo, hi):
        c, _ = cost(t, 0, lo - 1)
        if best is None or c < best:
            best, roots = c, {None if t is None else t[0]}
        elif c == best:
            roots.add(None if t is None else t[0])
    return best, roots


def bst_shape(order):
    root, kids = None, {}
    for k in order:
        kids[k] = [None, None]
        if root is None:
            root = k
            continue
        x = root
        while True:
            s = 0 if k < x else 1
            if kids[x][s] is None:
                kids[x][s] = k
                break
            x = kids[x][s]

    def enc(x):
        return None if x is None else (x, enc(kids[x][0]), enc(kids[x][1]))
    return enc(root)


class OptBSTTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.F = D.film()
        cls.text = " ".join(b["narration"] for b in json.loads(
            (Path(__file__).parent / "optbst.json").read_text(encoding="utf-8"))["beats"])

    def test_demo_output(self):
        cost, root = D.optimal_bst(D.P, D.Q)
        line = f"最优 BST 总成本 {cost[0][4]}，根为键 {root[0][4]}"
        self.assertEqual(line, DEMO_OUT.splitlines()[-1])

    @unittest.skipUnless(shutil.which("g++") and (SRC / "demo.cpp").exists(), "没有 g++ 或教材仓库")
    def test_cpp_demo_live(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / "demo"
            subprocess.run(["g++", "-std=c++17", "-o", str(exe), str(SRC / "demo.cpp")], check=True)
            out = subprocess.run([str(exe)], capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual(out, DEMO_OUT)

    def test_book_code_verbatim(self):
        import inspect
        inst = [ln for ln in inspect.getsource(D.optimal_bst).replace(", trace=None", "").splitlines()
                if "trace" not in ln and "cands" not in ln and not ln.strip().startswith('"')]
        self.assertEqual("\n".join(inst).strip(), D.BOOK_CODE.strip())
        if (SRC / "modern.py").exists():
            self.assertIn(D.BOOK_CODE, (SRC / "modern.py").read_text(encoding="utf-8"))

    def test_every_cell_against_brute_force(self):
        cost, root = self.F["cost"], self.F["root"]
        n = len(D.P)
        for i in range(n + 1):
            for j in range(i + 1, n + 1):
                c, rs = brute(D.P, D.Q, i + 1, j)
                self.assertEqual(cost[i][j], c, (i, j))
                self.assertIn(root[i][j], rs)

    def test_rebuilt_tree(self):
        self.assertEqual(D.shape_cost(self.F["shape"], D.P, D.Q), 57)
        self.assertEqual(self.F["shape"], {None: 2, 2: (1, 3), 1: (None, None), 3: (None, 4), 4: (None, None)})

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(80):
            n = rng.randint(0, 6)
            p = [rng.randint(0, 9) for _ in range(n)]
            q = [rng.randint(0, 9) for _ in range(n + 1)]
            cost, root = D.optimal_bst(p, q)
            self.assertEqual(cost[0][n], brute(p, q, 1, n)[0])
            if n:
                sh, _ = D.rebuild(root, 0, n)
                self.assertEqual(D.shape_cost(sh, p, q), cost[0][n])
        with self.assertRaises(ValueError):
            D.optimal_bst([1, 2], [3, 4])
        self.assertEqual(D.optimal_bst([], [7])[0][0][0], 0)

    def test_catalan_and_orders(self):
        for n in range(1, 7):
            self.assertEqual(len(D.all_shapes(1, n)), math.comb(2 * n, n) // (n + 1))
            self.assertEqual(len({bst_shape(o) for o in itertools.permutations(range(1, n + 1))}),
                             math.comb(2 * n, n) // (n + 1))
        same = [o for o in itertools.permutations((1, 2, 3)) if bst_shape(o) == (2, (1, None, None), (3, None, None))]
        self.assertEqual(same, [(2, 1, 3), (2, 3, 1)])
        self.assertEqual(len(D.all_shapes(1, 4)), 14)

    def test_abc(self):
        self.assertEqual((self.F["abc_bal"], self.F["abc_skew"], self.F["abc_W"]), (33, 29, 17))
        self.assertEqual(brute(D.ABC_P, D.ABC_Q, 1, 3)[0], 29)
        # 分项：平衡树成功 1+10+4=15、失败 9×2=18；歪树成功 5+2+6=13、失败 4+6+6=16
        self.assertEqual(1 * 1 + 5 * 2 + 2 * 2, 15)
        self.assertEqual(sum(D.ABC_Q) * 2, 18)
        self.assertEqual(5 * 1 + 1 * 2 + 2 * 3, 13)
        self.assertEqual(4 * 1 + 3 * 2 + 1 * 3 + 1 * 3, 16)

    def test_trace_numbers(self):
        tr = {(e["i"], e["j"]): e for e in self.F["trace"]}
        self.assertEqual([tr[(i, i + 1)]["cost"] for i in range(4)], [10, 12, 9, 6])
        self.assertEqual((tr[(0, 2)]["w"], tr[(0, 2)]["cost"], tr[(0, 2)]["root"]), (18, 28, 2))
        self.assertEqual([c[1:3] for c in tr[(0, 2)]["cands"]], [(0, 12), (10, 0)])
        self.assertEqual((tr[(0, 3)]["cost"], tr[(1, 4)]["cost"]), (43, 40))
        self.assertEqual(tr[(0, 4)]["w"], 28)
        self.assertEqual([c[3] for c in tr[(0, 4)]["cands"]], [68, 57, 62, 71])
        self.assertEqual(tr[(0, 4)]["cands"][1][1:3], (10, 19))

    def test_narration_numbers(self):
        for s in ("六种插入次序", "五种形状", "五、一、二", "四、三、一、一", "十七", "十五", "十八", "三十三",
                  "十三", "十六", "二十九", "一、五、四、三", "五、四、三、二、一", "十、十二、九、六", "总权十八",
                  "二十八", "四十三", "一到四是四十", "六十八", "五十七", "六十二", "七十一", "十四种形状", "根是二号"):
            self.assertIn(s, self.text)


if __name__ == "__main__":
    unittest.main()
