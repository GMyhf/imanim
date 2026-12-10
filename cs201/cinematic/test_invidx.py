"""倒排索引片数字的独立对撞：教材 C++ demo（code/ch11/inverted_index/demo.cpp）输出原样抄在这里、本机有 g++ 和
教材仓库时再现场编译对一遍；随机有序表上交、并、差对撞 Python 集合；短语查询对撞暴力的相邻子序列匹配；
双指针步数不超过 n+m；旁白稿里写死的数。

用法（cwd = cs201/cinematic）：PYTHONPATH=../../cs101/cinematic python -m unittest test_invidx
"""
import json
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import invidxdata as V

DEMO_OUT = """计算机系          : 0310 0330 0341
英语专长          : 0310 0421
计算机系且擅长英语: 0310
计算机系或擅长英语: 0310 0330 0341 0421
不擅长英语        : 0330 0341
含 quick 与 brown : 0001 0002
短语 quick brown  : 0001"""
SRC = Path.home() / "hongfei_1" / "dsa-modernization" / "code" / "ch11" / "inverted_index"


class InvIdxTest(unittest.TestCase):
    def setUp(self):
        self.F = V.film()
        self.text = " ".join(b["narration"] for b in json.loads(
            (Path(__file__).parent / "invidx.json").read_text(encoding="utf-8"))["beats"])

    def test_demo_output(self):
        self.assertEqual(V.demo_text(), DEMO_OUT)

    @unittest.skipUnless(shutil.which("g++") and (SRC / "demo.cpp").exists(), "没有 g++ 或教材仓库")
    def test_cpp_demo_live(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / "demo"
            subprocess.run(["g++", "-std=c++17", "-o", str(exe), str(SRC / "demo.cpp")], check=True)
            out = subprocess.run([str(exe)], capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual(out, DEMO_OUT)

    def test_set_ops_random(self):
        rnd = random.Random(9)
        for _ in range(300):
            a = sorted(rnd.sample(range(60), rnd.randrange(0, 25)))
            b = sorted(rnd.sample(range(60), rnd.randrange(0, 25)))
            self.assertEqual(V.intersect(a, b), sorted(set(a) & set(b)))
            self.assertEqual(V.unite(a, b), sorted(set(a) | set(b)))
            self.assertEqual(V.difference(a, b), sorted(set(a) - set(b)))
            steps, out = V.intersect_steps(a, b)
            self.assertEqual(out, V.intersect(a, b))
            self.assertLessEqual(len(steps) - 1, len(a) + len(b))

    def test_phrase_random(self):
        rnd = random.Random(4)
        words = ["a", "b", "c"]
        idx, docs = V.InvertedIndex(), {}
        for d in range(1, 80):
            docs[d] = [rnd.choice(words) for _ in range(rnd.randrange(1, 7))]
            idx.add_document(d, docs[d])
        for ph in (["a", "b"], ["b", "a"], ["a", "b", "c"], ["c", "c"]):
            want = [d for d, w in docs.items() if any(w[i:i + len(ph)] == ph for i in range(len(w)))]
            self.assertEqual(idx.phrase_query(ph), want)

    def test_film_numbers(self):
        self.assertEqual(self.F["steps"], [(0, 0, "out"), (1, 1, "i"), (2, 1, "i"), (3, 1, "end")])
        self.assertEqual(self.F["inter"], [310])
        self.assertEqual(self.F["not"], [330, 341])
        tb = self.F["text_table"]
        self.assertEqual((tb["quick"][0][2], tb["brown"][0][2]), ([1], [2]))
        self.assertEqual((tb["quick"][1][2], tb["brown"][1][2]), ([2], [1]))

    def test_narration_numbers(self):
        for s in ("零三一零、零三三零、零三四一", "零三一零、零四二一", "结果是零三一零", "n 加 m", "n 乘 m",
                  "十、一千、十万", "结果是零三三零和零三四一", "quick 在一，brown 在二", "只有一号"):
            self.assertIn(s, self.text)


if __name__ == "__main__":
    unittest.main()
