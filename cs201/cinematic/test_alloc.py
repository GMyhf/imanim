"""存储分配片数字的独立对撞：教材 C++ demo（code/ch12/optimal_bst/demo.cpp 的句柄池两行）原样抄在这里、本机有 g++ 和
教材仓库时现场编译对一遍（顺带跑 memory_allocator 的 test.cpp）；memory_allocator/test.cpp 的断言逐条
翻成 Python；独立实现（字节数组模拟内存 + 直接挑块）随机对撞三种策略与合并；旁白稿里写死的数。

用法（cwd = cs201/cinematic）：PYTHONPATH=../../cs101/cinematic python -m unittest test_alloc
"""
import json
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import allocdata as A

DEMO_OUT = """申请到槽 0 和 1，剩余 0
归还后再申请得到槽 0，值为 44"""
CH12 = Path.home() / "hongfei_1" / "dsa-modernization" / "code" / "ch12"


class Oracle:
    """独立实现：逐字节记录归属（None = 空闲），空闲块 = 极大连续空闲段——天然「已合并」。"""

    def __init__(self, n):
        self.mem = [None] * n
        self.next_id = 0

    def holes(self):
        out, i, n = [], 0, len(self.mem)
        while i < n:
            if self.mem[i] is None:
                j = i
                while j < n and self.mem[j] is None:
                    j += 1
                out.append((i, j - i))
                i = j
            else:
                i += 1
        return out

    def allocate(self, size, fit):
        ok = [h for h in self.holes() if h[1] >= size]
        if not ok:
            return None
        if fit == A.FIRST:
            off = ok[0][0]
        elif fit == A.BEST:
            off = min(ok, key=lambda h: (h[1], h[0]))[0]
        else:
            off = min(ok, key=lambda h: (-h[1], h[0]))[0]
        self.next_id += 1
        for i in range(off, off + size):
            self.mem[i] = (self.next_id, off)
        return off

    def release(self, off):
        if off >= len(self.mem) or self.mem[off] is None or self.mem[off][1] != off:
            return False
        tag = self.mem[off]
        for i in range(len(self.mem)):
            if self.mem[i] == tag:
                self.mem[i] = None
        return True


class AllocTest(unittest.TestCase):
    def setUp(self):
        self.F = A.film()
        self.text = " ".join(b["narration"] for b in json.loads(
            (Path(__file__).parent / "alloc.json").read_text(encoding="utf-8"))["beats"])

    def test_pool_demo(self):
        self.assertEqual(A.pool_demo_lines(), DEMO_OUT)

    @unittest.skipUnless(shutil.which("g++") and (CH12 / "optimal_bst" / "demo.cpp").exists(), "没有 g++ 或教材仓库")
    def test_cpp_live(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / "demo"
            subprocess.run(["g++", "-std=c++17", "-o", str(exe), str(CH12 / "optimal_bst" / "demo.cpp")], check=True)
            out = subprocess.run([str(exe)], capture_output=True, text=True, check=True).stdout.strip().splitlines()
            self.assertEqual("\n".join(out[:2]), DEMO_OUT)
            for unit in ("memory_allocator",):
                exe = Path(d) / unit
                subprocess.run(["g++", "-std=c++17", "-o", str(exe), str(CH12 / unit / "test.cpp")], check=True)
                subprocess.run([str(exe)], capture_output=True, check=True)

    def test_pool_story(self):
        p = self.F["pool"]
        self.assertEqual([s[1] for s in p["steps"]], [None, 0, 1, True, 0])
        self.assertEqual(p["steps"][0][2], [0, 1, 2])          # 栈顶是 0
        self.assertEqual(p["steps"][3][2], [0, 2])             # 归还 0 后压回栈顶
        self.assertEqual(p["steps"][4][3], ["C", "B", None])
        self.assertEqual(p["double_release"], (True, False))
        self.assertFalse(p["out_of_range"])
        pool = A.ReusableNodePool(1)
        self.assertEqual(pool.acquire(1), 0)
        self.assertIsNone(pool.acquire(2))                     # 耗尽返回空值

    def test_fit_from_textbook_tests(self):
        """memory_allocator/test.cpp 的断言。"""
        fs = self.F["fit"]
        self.assertEqual([(o, s) for o, s, f in fs["layout"] if f], [(100, 500), (650, 200), (900, 300), (1250, 600)])
        self.assertEqual((fs[A.FIRST]["offset"], fs[A.BEST]["offset"], fs[A.WORST]["offset"]), (100, 900, 1250))
        self.assertEqual((fs[A.FIRST]["hole"], fs[A.BEST]["hole"], fs[A.WORST]["hole"]), (500, 300, 600))
        self.assertEqual((fs[A.FIRST]["rest_offset"], fs[A.FIRST]["rest"]), (312, 288))
        self.assertEqual((fs[A.BEST]["rest_offset"], fs[A.BEST]["rest"]), (1112, 88))
        self.assertEqual((fs[A.WORST]["rest_offset"], fs[A.WORST]["rest"]), (1462, 388))
        self.assertEqual((fs[A.FIRST]["scanned"], fs[A.BEST]["scanned"], fs[A.WORST]["scanned"]), (2, 9, 9))
        sp = self.F["split"]
        self.assertEqual((sp["p"], sp["after_p"], sp["q"], sp["fail"]), (0, [(0, 30, False), (30, 70, True)], 30, None))
        cs = self.F["coalesce"]
        self.assertEqual(cs["holes"], {"free": 60, "largest": 30, "fit45": None})
        self.assertEqual((cs["after"], cs["merge"], cs["fit90"]), ([(0, 90)], ["right", "left"], 0))
        self.assertEqual(len(cs["left_first"]), 2)              # 先合左：漏掉右邻，剩两块
        c4 = self.F["cases"]
        self.assertEqual(c4["both_busy"]["free"], [(30, 30)])
        self.assertEqual(c4["left_free"]["free"], [(0, 60)])
        self.assertEqual(c4["right_free"]["free"], [(30, 60)])
        self.assertEqual(c4["both_free"]["free"], [(0, 90)])

    def test_against_oracle(self):
        rng = random.Random(122)
        for _ in range(150):
            n = rng.randint(20, 200)
            a, o = A.BoundaryAllocator(n), Oracle(n)
            live = []
            for _ in range(60):
                if live and rng.random() < 0.45:
                    off = live.pop(rng.randrange(len(live)))
                    self.assertTrue(a.release(off))
                    self.assertTrue(o.release(off))
                    self.assertFalse(a.release(off))           # 重复释放
                else:
                    fit = rng.choice([A.FIRST, A.BEST, A.WORST])
                    size = rng.randint(1, max(1, n // 3))
                    x, y = a.allocate(size, fit), o.allocate(size, fit)
                    self.assertEqual(x, y)
                    if x is not None:
                        live.append(x)
                self.assertEqual(a.free_blocks(), o.holes())   # 时时都已合并
                bl = a.snapshot()
                self.assertEqual(sum(s for _, s, _ in bl), n)
                self.assertTrue(all(bl[i][0] + bl[i][1] == bl[i + 1][0] for i in range(len(bl) - 1)))

    def test_narration_numbers(self):
        for s in ("五百、二百、三百、六百", "二百一十二", "二百八十八", "八十八", "三百八十八", "扫了两块", "扫完九块",
                  "九十字节", "各三十", "一共六十", "只有三十", "四十五", "三块合成九十", "容量三", "栈顶是零",
                  "拿到槽零", "拿到槽一", "剩下两块"):
            self.assertIn(s, self.text)


if __name__ == "__main__":
    unittest.main()
