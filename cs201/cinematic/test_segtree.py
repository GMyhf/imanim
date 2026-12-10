"""线段树片的独立对撞：课件代码（插桩版）与暴力数组随机对拍（和、max、区间加）；课件演示输出
22、4、62、86；查询每层至多取两块；Lazy 只在完全覆盖的结点记账；旁白稿里写死的数。

用法（cwd = cs201/cinematic）：PYTHONPATH=../../cs101/cinematic python -m unittest test_segtree
"""
import json
import math
import random
import unittest
from pathlib import Path

import segtreedata as G

NARR = " ".join(b["narration"] for b in json.loads((Path(__file__).parent / "segtree.json").read_text())["beats"])


class SegTreeTest(unittest.TestCase):
    def test_courseware_outputs(self):
        st = G.SegmentTree([5, 1, 4, 2, 7, 3, 6, 8])
        self.assertEqual(st.query(2, 7), 22)
        self.assertEqual(G.SegmentTree([5, 1, 4, 2], max, float("-inf")).query(1, 4), 4)
        lz = G.LazySegTree([5, 1, 4, 2, 7, 3, 6, 8])
        lz.add(1, 5, 10)
        self.assertEqual(lz.query(2, 6), 62)
        self.assertEqual(lz.query(0, 7), 86)

    def test_random_iterative(self):
        rng = random.Random(1)
        for n in (1, 2, 3, 5, 8, 13, 16, 31):
            for func, default in ((lambda x, y: x + y, 0), (max, float("-inf")), (min, float("inf")), (math.gcd, 0)):
                a = [rng.randint(-50, 50) if func is not math.gcd else rng.randint(0, 60) for _ in range(n)]
                st = G.SegmentTree(a, func, default)
                for _ in range(200):
                    if rng.random() < 0.4:
                        p = rng.randrange(n)
                        a[p] = rng.randint(0, 60)
                        st.update(p, a[p])
                    else:
                        l_ = rng.randrange(n)
                        r = rng.randint(l_ + 1, n)
                        want = default
                        for v in a[l_:r]:
                            want = func(want, v)
                        self.assertEqual(st.query(l_, r), want)
                        takes = sum(e[0] == "take" for e in st.log)
                        levels = sum(e[0] == "level" for e in st.log)
                        self.assertLessEqual(takes, 2 * max(1, levels))

    def test_random_lazy(self):
        rng = random.Random(2)
        for n in (1, 2, 5, 8, 11, 20):
            a = [rng.randint(-9, 9) for _ in range(n)]
            lz = G.LazySegTree(a)
            for _ in range(300):
                l_ = rng.randrange(n)
                r = rng.randrange(l_, n)
                if rng.random() < 0.5:
                    v = rng.randint(-5, 5)
                    for i in range(l_, r + 1):
                        a[i] += v
                    lz.add(l_, r, v)
                else:
                    self.assertEqual(lz.query(l_, r), sum(a[l_:r + 1]))

    def test_film_numbers(self):
        F = G.film()
        self.assertEqual(F["prefix"], [0, 5, 6, 10, 12, 19, 22, 28, 36])
        self.assertEqual((F["prefix"][7], F["prefix"][2], F["prefix_q"]), (28, 6, 22))
        self.assertEqual(F["prefix_touched"], 6)
        self.assertEqual(F["tree0"][1:8], [36, 12, 24, 6, 6, 10, 14])
        takes = [(k, v) for kind, k, v in [e for e in F["q_log"] if e[0] == "take"]]
        self.assertEqual([k for k, _ in takes], [14, 5, 6])
        self.assertEqual([F["tree0"][k] for k, _ in takes], [6, 6, 10])
        self.assertEqual(F["q_log"][-1], ("stop", 3, 3))
        self.assertEqual([(e[1], e[2]) for e in F["u_log"][1:]], [(5, 11), (2, 17), (1, 41)])
        self.assertEqual(F["u_log"][1][3], 11)                        # 五号的兄弟是十一
        self.assertEqual(F["q_after"], 27)
        self.assertEqual(F["max_demo"], 4)
        self.assertEqual(F["ranges"][5], (2, 3))
        self.assertEqual(sorted(F["lz_tag1"]), [5, 6, 9])               # 只在三个结点记账
        self.assertEqual(F["lz_sum1"][1], 86)
        self.assertEqual(F["after_add"], [5, 11, 14, 12, 17, 13, 6, 8])
        self.assertEqual([e[-1] for e in F["q2_log"] if e[0] == "hit"], [26, 30, 6])
        self.assertFalse(any(e[0] == "push" for e in F["q2_log"]))
        self.assertEqual(F["q3_log"], [("hit", 1, 0, 7, 86)])
        self.assertEqual([e[1] for e in F["q4_log"] if e[0] == "push"], [5, 6])
        self.assertEqual([e[-1] for e in F["q4_log"] if e[0] == "hit"], [12, 17])
        self.assertEqual(F["q4"], 29)

    def test_narration(self):
        for s in ("五、一、四、二、七、三、六、八", "二十八减六，等于二十二", "后面六个前缀和", "七号是六加八，等于十四",
                  "三十六", "变成十到十五", "取十四，得六", "单独取五，又得六", "取六号，得十", "六加六加十，等于二十二",
                  "兄弟十一", "得十一", "二号得十七", "一号得四十一", "查到的是四", "三个结点上记了账",
                  "三十六加五十", "二十六加三十加六，等于六十二", "八十六", "十二加十七，等于二十九"):
            self.assertIn(s, NARR)


if __name__ == "__main__":
    unittest.main()
