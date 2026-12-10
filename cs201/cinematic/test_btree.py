"""B 树片数字的独立对撞：原书图 11.5 检索访外、图 11.6/11.7 插入 14、55、19 的树形与读写、图 11.8 删除 120、150；
访外公式 3h+1、4h−2 用逐项计数复核；随机插删对撞 sorted 集合与定义五条；旁白稿里写死的数。

用法（cwd = cs201/cinematic）：PYTHONPATH=../../cs101/cinematic python -m unittest test_btree
"""
import json
import random
import unittest
from pathlib import Path

import btreedata as B


class BTreeTest(unittest.TestCase):
    def setUp(self):
        self.F = B.film()
        self.text = " ".join(b["narration"] for b in json.loads(
            (Path(__file__).parent / "btree.json").read_text(encoding="utf-8"))["beats"])

    def test_search_fig115(self):
        self.assertEqual(self.F["search"][31], (True, ["a", "c", "i"], 4))
        self.assertEqual(self.F["search"][12], (True, ["a", "b"], 3))

    def test_insert_figs(self):
        a, b, c = self.F["ins"]
        self.assertEqual(a["str"], "[18,33] / [12] [23,30] [48] / [10] [14,15] [20,21] [24] [31] [45,47] [50,52]")
        self.assertEqual(b["str"], "[18,33] / [12] [23,30] [48,52] / [10] [14,15] [20,21] [24] [31] [45,47] [50] [55]")
        self.assertEqual(c["str"], "[23] / [18] [33] / [12] [20] [30] [48,52] / "
                                   "[10] [14,15] [19] [21] [24] [31] [45,47] [50] [55]")
        self.assertEqual(c["h_before"], 3)
        self.assertEqual(c["reads"] + c["writes"], B.insert_cost(3))
        self.assertEqual(B.insert_cost(3), 10)
        self.assertEqual([e[1]["sep"] for e in c["log"] if e[0] == "split"], [20, 23, 23])

    def test_delete_fig118(self):
        d1, d2 = self.F["del"]
        self.assertEqual(d1["str"], "[103] / [25,50] [118,150] / [11,15] [35,43] [81,95,100] [108,110,115] "
                                    "[134,146] [156,177]")
        self.assertEqual(d2["str"], "[25,50,103,118] / [11,15] [35,43] [81,95,100] [108,110,115] [134,146,156,177]")
        self.assertEqual([e[0] for e in d2["log"]].count("merge"), 2)

    def test_cost_formulas(self):
        for h in range(2, 8):
            self.assertEqual(B.insert_cost(h), 3 * h + 1)
            self.assertEqual(B.delete_cost(h), 4 * h - 2)
            self.assertEqual(B.delete_cost(h, both=False), 3 * h - 1)
        self.assertEqual((B.delete_cost(4), B.delete_cost(5)), (14, 18))

    def test_worst_insert_counts(self):
        """满的 3 阶 B 树（每个结点 2 个键）插入一个新键：一路裂到根，读写正好 3h+1。"""
        for h in (2, 3, 4):
            t = B.BTree(3)
            for k in range(3 ** h - 1):
                t.insert(2 * k)
            if t.height() != h or any(len(v) != 2 for v in t.snapshot()["nodes"].values()):
                continue
            t.reads = t.writes = 0
            t.insert(-1)
            self.assertEqual(t.reads + t.writes, 3 * h + 1)

    def test_random_against_set(self):
        rnd = random.Random(7)
        for m in (3, 4, 5, 6):
            t, ref = B.BTree(m), set()
            for _ in range(800):
                k = rnd.randrange(300)
                if rnd.random() < 0.6:
                    self.assertEqual(t.insert(k), k not in ref)
                    ref.add(k)
                else:
                    self.assertEqual(t.delete(k), k in ref)
                    ref.discard(k)
                self.assertTrue(t.validate(), (m, t.to_string()))
                self.assertEqual(t.keys(), sorted(ref))

    def test_narration_numbers(self):
        for s in ("四次访外", "三次访外", "三 h 加一", "十次", "四 h 减二", "十四", "十八", "一百一十八", "一百五十六"):
            self.assertIn(s, self.text)


if __name__ == "__main__":
    unittest.main()
