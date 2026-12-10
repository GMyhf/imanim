"""线性索引片数字的独立对撞：教材 C++ demo（code/ch11/linear_index/demo.cpp）输出原样抄在这里、本机有 g++ 和
教材仓库时再现场编译对一遍；逐层页数用独立的向上取整公式重算；随机数据上稠密/稀疏查找对撞字典；
两级索引容量与批量装入的树形；旁白稿里写死的数。

用法（cwd = cs201/cinematic）：PYTHONPATH=../../cs101/cinematic python -m unittest test_linindex
"""
import json
import math
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import linindexdata as L

DEMO_OUT = """稀疏 · 每页 4 项 : 250 个数据页，250 个索引项，4 层，查一次读 4 页（命中 1）
稀疏 · 每页 64 项: 2 层，查一次读 2 页
稠密 · 2 层      : 查不到读 1 页，命中读 2 页——多出来的那一页就是数据页，索引里没有就不必去读"""
SRC = Path.home() / "hongfei_1" / "dsa-modernization" / "code" / "ch11" / "linear_index"


def pages_per_level(entries, per_page):
    """独立重算：每层页数 = ⌈项数 / 每页项数⌉，上一层的项数 = 下一层的页数，直到只剩一页。"""
    out = []
    while True:
        p = math.ceil(entries / per_page)
        out.append(p)
        if p == 1:
            return out
        entries = p


class LinIndexTest(unittest.TestCase):
    def setUp(self):
        self.F = L.film()
        self.text = " ".join(b["narration"] for b in json.loads(
            (Path(__file__).parent / "linindex.json").read_text(encoding="utf-8"))["beats"])

    def test_demo_output(self):
        self.assertEqual(L.demo_text(), DEMO_OUT)

    @unittest.skipUnless(shutil.which("g++") and (SRC / "demo.cpp").exists(), "没有 g++ 或教材仓库")
    def test_cpp_demo_live(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / "demo"
            subprocess.run(["g++", "-std=c++17", "-o", str(exe), str(SRC / "demo.cpp")], check=True)
            out = subprocess.run([str(exe)], capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual(out, DEMO_OUT)

    def test_levels(self):
        self.assertEqual(pages_per_level(250, 4), [63, 16, 4, 1])
        self.assertEqual(self.F["sparse4"]["level_pages"], [63, 16, 4, 1])
        self.assertEqual(self.F["sparse4"]["level_entries"], [250, 63, 16, 4])
        self.assertEqual(pages_per_level(250, 64), [4, 1])
        # 查一次读的页 = 顶层以下的索引层数 + 1 个数据页
        self.assertEqual(self.F["sparse4"]["reads"], len(pages_per_level(250, 4)) - 1 + 1)
        tr = self.F["sparse4"]["trace"]
        self.assertEqual([t[0] for t in tr], ["index"] * 3 + ["data"])
        self.assertEqual(tr[-1], ("data", 5000 // 10 // 4))
        self.assertEqual((self.F["dense"]["miss"], self.F["dense"]["hit"]), (1, 2))
        self.assertEqual(self.F["sparse_miss"], 4)

    def test_random_against_dict(self):
        rnd = random.Random(5)
        for kind in (L.DENSE, L.SPARSE):
            for rpp, epp in ((1, 2), (3, 4), (4, 7)):
                keys = rnd.sample(range(2000), 300)
                recs = [(k, f"v{k}") for k in (sorted(keys) if kind == L.SPARSE else keys)]
                idx = L.MultiLevelIndex(kind, rpp, epp)
                idx.load(recs)
                ref = dict(recs)
                for q in rnd.sample(range(2000), 200):
                    self.assertEqual(idx.find(q), ref.get(q))
                self.assertLessEqual(idx.level_entries()[-1], epp)

    def test_two_level_and_fanout(self):
        t = self.F["two"]
        self.assertEqual((t["per_data"], t["per_index"]), (4096 // 68, 512))
        self.assertEqual(t["data_blocks"], 256 * 1024)
        self.assertEqual(t["index_bytes"], 2 * 1024 * 1024)
        self.assertEqual(t["records"], 15 * 1024 * 1024)
        self.assertEqual(self.F["fan"], {"raw": 256, "usable": 250, "fanout": 251})

    def test_bulk_load(self):
        self.assertEqual(self.F["bulk"]["str"], "[20,50,90] / [10,20] [30,50] [70,90]")

    def test_narration_numbers(self):
        for s in ("二百五十个数据页", "六十三页", "十六页", "一共读四页", "六十四项", "读两页", "只读一页",
                  "一块放六十条", "五百一十二", "二百五十六 K", "十五 M", "二百五十一", "二十、五十、九十"):
            self.assertIn(s, self.text)


if __name__ == "__main__":
    unittest.main()
