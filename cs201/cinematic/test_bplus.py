"""B+ 树片数字的独立对撞：教材 C++ demo（code/ch11/bplus_tree/demo.cpp）的输出原样抄在这里、本机有 g++ 和教材仓库时
再现场编译对一遍；原书图 11.9→11.10/11.11 的树形与读写盘数；随机插删对撞 sorted 集合与结构不变量；旁白稿里写死的数。

用法（cwd = cs201/cinematic）：PYTHONPATH=../../cs101/cinematic python -m unittest test_bplus
"""
import json
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import bplusdata as P

DEMO_OUT = """图 11.9  : [40,70,90] / [20,30,40] [50,60,70] [80,90] / [5,10,20] [25,30] [35,40] [45,48,50] [55,60] [65,70] [75,80] [85,90]
查找 48  : 记录48，读了 3 页
范围 33..62 : 35 40 45 48 50 55 60，读了 6 页
插入 15  : [40,90] / [20,40] [70,90] / [10,20] [30,40] [50,60,70] [80,90] / [5,10] [15,20] [25,30] [35,40] [45,48,50] [55,60] [65,70] [75,80] [85,90]（读 3 写 7）
删除 75  : [40,60,90] / [20,30,40] [50,60] [70,90] / [5,10,20] [25,30] [35,40] [45,48,50] [55,60] [65,70] [80,85,90]（读 5 写 4）"""
SRC = Path.home() / "hongfei_1" / "dsa-modernization" / "code" / "ch11" / "bplus_tree"


def py_demo() -> str:
    t = P.fig_11_9()
    lines = [f"图 11.9  : {t.to_string()}"]
    t.reset_counters()
    v, _ = t.find(48)
    lines.append(f"查找 48  : {v}，读了 {t.reads} 页")
    t.reset_counters()
    rows, _ = t.range(33, 62)
    lines.append("范围 33..62 : " + " ".join(str(k) for k, _ in rows) + f"，读了 {t.reads} 页")
    t.reset_counters()
    t.insert(15)
    lines.append(f"插入 15  : {t.to_string()}（读 {t.reads} 写 {t.writes}）")
    u = P.fig_11_9()
    u.reset_counters()
    u.erase(75)
    lines.append(f"删除 75  : {u.to_string()}（读 {u.reads} 写 {u.writes}）")
    return "\n".join(lines)


class BPlusTest(unittest.TestCase):
    def setUp(self):
        self.F = P.film()
        self.text = " ".join(b["narration"] for b in json.loads(
            (Path(__file__).parent / "bplus.json").read_text(encoding="utf-8"))["beats"])

    def test_demo_output(self):
        self.assertEqual(py_demo(), DEMO_OUT)

    @unittest.skipUnless(shutil.which("g++") and (SRC / "demo.cpp").exists(), "没有 g++ 或教材仓库")
    def test_cpp_demo_live(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / "demo"
            subprocess.run(["g++", "-std=c++17", "-o", str(exe), str(SRC / "demo.cpp")], check=True)
            out = subprocess.run([str(exe)], capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual(out, DEMO_OUT)

    def test_insert_47_exercise5(self):
        """教材习题 5：图 11.10 之后再插入 47，叶 h 与 c 分裂，没有裂到根；读 4 写 5。"""
        t = P.fig_11_9()
        t.insert(15)
        t.reset_counters()
        t.insert(47)
        self.assertEqual(t.to_string(), "[40,90] / [20,40] [50,70,90] / [10,20] [30,40] [47,50] [60,70] [80,90] / "
                         "[5,10] [15,20] [25,30] [35,40] [45,47] [48,50] [55,60] [65,70] [75,80] [85,90]")
        self.assertEqual((t.reads, t.writes), (4, 5))

    def test_random_against_set(self):
        rnd = random.Random(11)
        for order in (3, 4, 5):
            t, ref = P.BPlusTree(order), set()
            for _ in range(600):
                k = rnd.randrange(200)
                if rnd.random() < 0.6:
                    self.assertEqual(t.insert(k), k not in ref)
                    ref.add(k)
                else:
                    self.assertEqual(t.erase(k), k in ref)
                    ref.discard(k)
                self.assertTrue(t.validate(), (order, t.to_string()))
            lo, hi = 40, 120
            self.assertEqual([k for k, _ in t.range(lo, hi)[0]], sorted(x for x in ref if lo <= x <= hi))

    def test_snapshots_follow_book(self):
        ins = self.F["ins15"]
        kinds = [e[0] for e in ins["log"] if e[0] != "read"]
        self.assertEqual(kinds, ["leaf_insert", "split", "adopt", "split", "adopt", "split", "new_root"])
        self.assertEqual([e[1]["node"] for e in ins["log"] if e[0] == "read"], ["a", "b", "e"])
        self.assertEqual(ins["height"], 4)
        dl = [e[0] for e in self.F["del75"]["log"] if e[0] != "read"]
        self.assertEqual(dl, ["leaf_erase", "underflow", "look", "merge", "underflow", "look", "borrow"])

    def test_capacity(self):
        c = self.F["cap"]
        self.assertEqual((c["max_keys"], c["max_kids"], c["avg"]), (340, 341, 255))
        self.assertLessEqual(340 * 4 + 341 * 8, 4096)
        self.assertGreater(341 * 4 + 342 * 8, 4096)
        self.assertEqual(c["leaves3"], 65025)
        self.assertEqual(round(c["records3"] / 1e4), 1658)

    def test_narration_numbers(self):
        for s in ("读三页", "读了六页", "读三页、写七页", "读五页、写四页", "三百四十", "三百四十一", "二百五十五",
                  "六万五千零二十五", "一千六百五十八万"):
            self.assertIn(s, self.text)


if __name__ == "__main__":
    unittest.main()
