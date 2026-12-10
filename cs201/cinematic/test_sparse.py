"""多维数组与稀疏矩阵片数字的独立对撞：地址公式对撞「真把数组按次序摊平」、三角/对称压缩对撞逐格计数、
十字链表随机写对撞二维数组（行链列链一致、steps 只走本行本列）、课件 P14 的三步操作、现场编译教材 test.cpp；
旁白稿里写死的数。

用法（cwd = cs201/cinematic）：PYTHONPATH=../../cs101/cinematic python -m unittest test_sparse
"""
import itertools
import json
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import sparsedata as S

SRC = Path.home() / "hongfei_1/dsa-modernization/code/ch12/sparse_matrix"


class SparseTest(unittest.TestCase):
    def setUp(self):
        self.F = S.film()
        self.text = " ".join(b["narration"] for b in json.loads(
            (Path(__file__).parent / "sparse.json").read_text(encoding="utf-8"))["beats"])

    def test_address_by_flattening(self):
        for dims in ((2, 3), (2, 3, 4), (3, 1, 2, 5)):
            all_idx = list(itertools.product(*[range(n) for n in dims]))      # 字典序 = 行优先
            for pos, idx in enumerate(all_idx):
                self.assertEqual(S.row_major(idx, dims), pos)
            col_order = sorted(all_idx, key=lambda t: t[::-1])               # 最左下标变化最快
            for pos, idx in enumerate(col_order):
                self.assertEqual(S.col_major(idx, dims), pos)
            for idx in all_idx:
                self.assertEqual(S.horner(idx, dims)[-1], S.row_major(idx, dims))
        with self.assertRaises(IndexError):
            S.row_major((2, 0, 0), (2, 3, 4))

    def test_addr3(self):
        a = self.F["addr3"]
        self.assertEqual((a["strides"], a["terms"], a["elems"], a["bytes"], a["horner"]),
                         ([12, 4, 1], [12, 8, 3], 23, 92, [1, 5, 23]))
        self.assertEqual((a["col_strides"], a["col"], a["probe_row"], a["probe_col"]), ([1, 2, 6], 23, 12, 1))

    def test_triangle(self):
        for n in range(1, 9):
            k = 0
            for i in range(n):
                for j in range(i + 1):
                    self.assertEqual(S.lower_index(i, j), k)
                    self.assertEqual(S.sym_index(j, i), k)
                    k += 1
            self.assertEqual(k, (n * n + n) // 2)
        t = self.F["tri"]
        self.assertEqual(t["grid"], [[0], [1, 2], [3, 4, 5], [6, 7, 8, 9]])
        self.assertEqual((t["size"], t["before_row3"], t["q"], t["sym"]), (10, 6, 7, 7))

    def test_p14_ops(self):
        st = self.F["cross"]["states"]
        self.assertEqual([s["t"] for s in st], [4, 4, 5, 4])
        self.assertEqual(st[1]["ev"]["kind"], "update")
        ins = st[2]["ev"]
        self.assertEqual((ins["kind"], ins["row_prev"], ins["col_prev"], ins["right"], ins["down"]),
                         ("insert", (0, 1), None, (0, 4), (3, 3)))
        er = st[3]["ev"]
        self.assertEqual((er["kind"], er["row_prev"], er["col_prev"]), ("erase", None, (0, 1)))
        self.assertEqual(self.F["cross"]["row0"], [(1, 9), (3, 4), (4, 2)])
        self.assertEqual(self.F["cross"]["col1"], [(0, 9)])

    def test_random_vs_dense(self):
        rnd = random.Random(7)
        R, C = 9, 11
        m, dense = S.SparseMatrix(R, C), [[0] * C for _ in range(R)]
        for _ in range(3000):
            r, c = rnd.randrange(R), rnd.randrange(C)
            v = rnd.choice([0, 0, rnd.randint(-5, 5)])
            m.set(r, c, v)
            dense[r][c] = v
        self.assertEqual(m.count, sum(1 for row in dense for v in row if v))
        for r in range(R):
            self.assertEqual(m.row_of(r), [(c, v) for c, v in enumerate(dense[r]) if v])
            for c in range(C):
                self.assertEqual(m.get(r, c), dense[r][c])
        for c in range(C):
            m.steps = 0
            col = m.column_of(c)
            self.assertEqual(col, [(r, dense[r][c]) for r in range(R) if dense[r][c]])
            self.assertEqual(m.steps, len(col))
        n = m.count
        self.assertEqual(m.clear(), n)                    # 只沿行链释放，每结点恰一次

    def test_scan(self):
        s = self.F["scan"]
        self.assertEqual((s["t"], s["steps"], [r for r, _ in s["col7"]]), (202, 3, [5, 7, 9]))

    @unittest.skipUnless(shutil.which("g++") and (SRC / "test.cpp").exists(), "无 g++ 或教材源码")
    def test_textbook_cpp(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / "t"
            subprocess.run(["g++", "-std=c++17", "-O1", "-o", str(exe), str(SRC / "test.cpp")], check=True)
            out = subprocess.run([str(exe)], capture_output=True, text=True, check=True).stdout
        self.assertIn("0 失败", out)

    def test_narration_numbers(self):
        for s in ("二乘三乘四", "跳四个", "跳十二个", "贡献十二", "贡献八", "二十三个元素", "九十二",
                  "一乘三加二得五", "五乘四加三得二十三", "一、二、六", "行优先是十二，列优先是一",
                  "第三行六到九", "前面六个", "落在七", "仍然读七", "百分之五", "非零元还是四个",
                  "非零元变成五个", "非零元回到四个", "两百零二个", "只走了三个结点"):
            self.assertIn(s, self.text)


if __name__ == "__main__":
    unittest.main()
