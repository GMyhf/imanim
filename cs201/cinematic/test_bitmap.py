"""位图索引片数字的独立对撞：教材 demo.cpp 的四行输出（抄录 + 现场编译对拍）、原书销售记录的与/或、
随机记录集上与或非对撞 Python 集合（含尾部掩码边界）、游程编解码往返、签名无假阴性与饱和后的假阳性；
旁白稿里写死的数。

用法（cwd = cs201/cinematic）：PYTHONPATH=../../cs101/cinematic python -m unittest test_bitmap
"""
import json
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import bitmapdata as B

SRC = Path.home() / "hongfei_1/dsa-modernization/code/ch11/bitmap_index"
DEMO_OUT = """200 条记录，2 个取值，位图共 8 个机器字
及格 67 条，不及格 133 条；取反只做了 4 次字运算
稀疏位图 16 个字 → 游程压缩后 4 个字
签名粗筛「数据」的候选文档数：1（仍需回原文确认）"""


class BitmapTest(unittest.TestCase):
    def setUp(self):
        self.F = B.film()
        self.text = " ".join(b["narration"] for b in json.loads(
            (Path(__file__).parent / "bitmap.json").read_text(encoding="utf-8"))["beats"])

    def test_demo_text(self):
        self.assertEqual(B.demo_text(self.F), DEMO_OUT)

    @unittest.skipUnless(shutil.which("g++") and (SRC / "demo.cpp").exists(), "无 g++ 或教材源码")
    def test_demo_compiled(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / "demo"
            subprocess.run(["g++", "-std=c++17", "-O1", "-o", str(exe), str(SRC / "demo.cpp")], check=True)
            out = subprocess.run([str(exe)], capture_output=True, text=True, check=True).stdout
        self.assertEqual(out.strip(), DEMO_OUT)

    def test_sales_records(self):
        F = self.F
        self.assertEqual(F["state_vecs"]["NY"], [1, 0, 1, 0, 1, 0])
        self.assertEqual(F["class_vecs"]["A"], [1, 1, 0, 1, 1, 0])
        self.assertEqual(F["class_vecs"]["B"], [0, 0, 1, 0, 0, 1])
        for r in range(6):                                   # 每行恰一个 1
            self.assertEqual(sum(F["state_vecs"][v][r] for v in F["state_vals"]), 1)
        rows = range(6)
        self.assertEqual(F["ny_and_a"], [r for r in rows if B.STATE[r] == "NY" and B.CLASS[r] == "A"])
        self.assertEqual(F["ny_or_a"], [r for r in rows if B.STATE[r] == "NY" or B.CLASS[r] == "A"])
        self.assertEqual(F["ny_and_a"], [0, 4])
        self.assertEqual(F["ny_or_a"], [0, 1, 2, 3, 4])

    def test_pass_fail(self):
        p = self.F["pass"]
        self.assertEqual((p["per_map"], p["words"], p["passed"], p["failed"], p["ops"]), (4, 8, 67, 133, 4))
        self.assertEqual(p["passed"], len(range(0, 200, 3)))
        self.assertEqual((p["tail_used"], p["phantom"], p["unmasked_failed"]), (8, 56, 189))

    def test_random_vs_sets(self):
        rnd = random.Random(11)
        for n in (1, 5, 63, 64, 65, 128, 200, 333):
            vals = [rnd.choice("xyz") for _ in range(n)]
            idx = B.BitmapIndex()
            for v in vals:
                idx.add_record(v)
            S = {c: {i for i, v in enumerate(vals) if v == c} for c in "xyz"}
            self.assertEqual(set(idx.select_and("x", "y")), S["x"] & S["y"])
            self.assertEqual(set(idx.select_or("x", "z")), S["x"] | S["z"])
            self.assertEqual(set(idx.select_not("x")), set(range(n)) - S["x"])
            if n % 64:                                       # 不掩尾部就会冒出不存在的记录
                self.assertGreater(len(idx.select_not("x", mask=False)), n - len(S["x"]))
            self.assertEqual(idx.words(), idx.distinct_values() * ((n + 63) // 64))

    def test_rle(self):
        r = self.F["rle"]
        self.assertEqual((r["words"], r["encoded"], r["pairs"]), (16, 4, [(1, 7), (15, 0)]))
        self.assertEqual((self.F["rle_alt"]["words"], self.F["rle_alt"]["encoded"]), (16, 32))
        rnd = random.Random(3)
        for _ in range(200):
            bits = [rnd.choice([0, 0, 0, 7, 2 ** 63]) for _ in range(rnd.randint(0, 30))]
            self.assertEqual(B.run_length_decode(B.run_length_encode(bits)), bits)
        with self.assertRaises(ValueError):
            B.run_length_decode([3])

    def test_signature(self):
        self.assertEqual(self.F["sig_demo"]["cands"], [1])
        for bits in self.F["sig_demo"]["bits"].values():
            self.assertTrue(1 <= len(bits) <= 2)
        s = self.F["sat"]
        self.assertEqual((s["truth"], s["cands"], s["fp"], s["fn"], s["density"]), (66, 133, 67, 0, 31.7))
        rnd = random.Random(5)
        for _ in range(20):                                  # 随机语料：候选 ⊇ 真结果
            sf, corpus = B.SignatureFile(rnd.randint(1, 4)), []
            for d in range(60):
                terms = [f"t{rnd.randrange(80)}" for _ in range(rnd.randint(1, 15))]
                corpus.append(terms)
                sf.add(d, terms)
            q = f"t{rnd.randrange(80)}"
            truth = {d for d in range(60) if q in corpus[d]}
            self.assertLessEqual(truth, set(sf.candidates([q])))

    def test_narration_numbers(self):
        for s in ("六十四条记录", "一零一零一零", "一一零一一零", "一零零零一零", "第一条和第五条", "前五条",
                  "四个机器字", "共八个字", "共六十七条", "一百三十三条", "四次字运算", "低八位",
                  "五十六条", "一百八十九条", "十六个字", "十五个零", "共四个字", "三十二个字",
                  "只置两个位", "候选只有文档一", "三十一点七", "六十六篇", "一百三十三篇", "六十七篇",
                  "十二万五千字节"):
            self.assertIn(s, self.text)
        self.assertEqual(self.F["space_kib"] * 1024, 125000)


if __name__ == "__main__":
    unittest.main()
