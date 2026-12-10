"""Patricia 片数字的独立对撞：C++ 演示程序输出（抄下逐行对拍，有 g++ 时现场编译再对一遍）；
Patricia 对固定键集是唯一的——按「最早的不全相同的位」递归劈分独立建一棵，和教材插入算法建出的树逐结点相同；
随机插入对撞 set；内部结点数 = 键数 − 1；路径上位号递增；二叉 Trie 的路径 = 二进制前缀；旁白稿里写死的数。

用法（cwd = cs201/cinematic）：PYTHONPATH=../../cs101/cinematic python -m unittest test_patricia
"""
import json
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import patriciadata as D

DEMO_OUT = """Trie     : 4 个词，7 个结点（字符总数 11）
Patricia : 4 个词，3 个内部结点
前缀 ca 下有 3 个词：can car cat 
最长前缀匹配 dozen -> do（走不动就回退到最近词尾）"""
SRC = Path.home() / "hongfei_1" / "dsa-modernization" / "code" / "ch12" / "trie"


def py_demo():
    t = D.PatriciaTree()
    for w in D.WORDS:
        t.insert(w)
    pre = [w for w in sorted(D.WORDS) if w.startswith("ca")]
    best = max((w for w in D.WORDS if "dozen".startswith(w)), key=len)
    return "\n".join([
        f"Trie     : {len(D.WORDS)} 个词，{D.trie_nodes(D.WORDS)} 个结点（字符总数 {sum(map(len, D.WORDS))}）",
        f"Patricia : {t.size()} 个词，{t.internal_count()} 个内部结点",
        f"前缀 ca 下有 {len(pre)} 个词：" + "".join(w + " " for w in pre),
        f"最长前缀匹配 dozen -> {best}（走不动就回退到最近词尾）"])


def bits(s, n):
    """独立的位串：字节拼成整数再补零到 n 位（越过键长读 0）。"""
    v = int.from_bytes(s.encode("latin1"), "big") if s else 0
    return format(v, f"0{8 * len(s)}b").ljust(n, "0") if s else "0" * n


def canon(keys, n):
    """Patricia 的唯一性：在键集最早的「不全相同」位上劈开。返回嵌套元组 (位, 左, 右) 或叶键。"""
    if len(keys) == 1:
        return keys[0]
    bs = {k: bits(k, n) for k in keys}
    i = next(i for i in range(n) if len({b[i] for b in bs.values()}) > 1)
    return (i, canon([k for k in keys if bs[k][i] == "0"], n), canon([k for k in keys if bs[k][i] == "1"], n))


def nested(shape, k):
    l, r = shape[k]
    if l is None:
        return k
    return (int(D.label(k)), nested(shape, l), nested(shape, r))


class PatriciaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.F = D.film()
        cls.text = " ".join(b["narration"] for b in json.loads(
            (Path(__file__).parent / "patricia.json").read_text(encoding="utf-8"))["beats"])

    def test_demo_output(self):
        self.assertEqual(py_demo(), DEMO_OUT)

    @unittest.skipUnless(shutil.which("g++") and (SRC / "demo.cpp").exists(), "没有 g++ 或教材仓库")
    def test_cpp_demo_live(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / "demo"
            subprocess.run(["g++", "-std=c++17", "-o", str(exe), str(SRC / "demo.cpp")], check=True)
            out = subprocess.run([str(exe)], capture_output=True, text=True, check=True).stdout.rstrip("\n")
        self.assertEqual(out, DEMO_OUT)

    def test_bits(self):
        self.assertEqual(D.char_bits("a"), "01100001")
        self.assertEqual(D.char_bits("c"), "01100011")
        for a, b in [("a", "c"), ("can", "car"), ("car", "cat"), ("can", "do"), ("a", "ab"), ("ab", "abc")]:
            n = (max(len(a), len(b)) + 1) * 8
            x, y = bits(a, n), bits(b, n)
            self.assertEqual(D._first_differing_bit(a, b), next(i for i in range(n) if x[i] != y[i]))
        self.assertEqual(self.F["ac"], 6)
        self.assertEqual(self.F["a_ab"], 9)
        self.assertEqual([e.get("diff") for e in self.F["log"]], [None, 19, 21, 5])

    def test_canonical_shape(self):
        self.assertEqual(nested(self.F["shape"], self.F["shape"][None]), canon(D.WORDS, 32))
        self.assertEqual(self.F["internal"], 3)
        self.assertEqual(self.F["trie_nodes"], 7)

    def test_random_against_set(self):
        rng = random.Random(12)
        for _ in range(60):
            t, s = D.PatriciaTree(), set()
            for _ in range(rng.randint(1, 40)):
                w = "".join(rng.choice("abcd") for _ in range(rng.randint(1, 5)))
                self.assertEqual(t.insert(w), w not in s)
                s.add(w)
            self.assertEqual(t.size(), len(s))
            self.assertEqual(t.internal_count(), len(s) - 1)
            for _ in range(30):
                w = "".join(rng.choice("abcde") for _ in range(rng.randint(1, 6)))
                self.assertEqual(t.contains(w), w in s)
            sh = t.shape()
            self.assertEqual(nested(sh, sh[None]), canon(sorted(s), 7 * 8))

            def incr(k, lo):            # 路径上位号严格递增
                l, r = sh[k]
                if l is None:
                    return
                b = int(D.label(k))
                self.assertGreater(b, lo)
                incr(l, b)
                incr(r, b)
            incr(sh[None], -1)

    def test_numbers_trie(self):
        shape, single = D.binary_trie(D.NUMS)
        self.assertEqual(single, ["32-48"])
        for v in D.NUMS:
            self.assertTrue(D.code(v).startswith(self.F["bt_paths"][v]))
        self.assertEqual(self.F["bt_paths"][17], "01")
        self.assertEqual(self.F["bt_paths"][63], "11")
        self.assertEqual((D.code(41), D.code(45)), ("101001", "101101"))
        # 6 位整数的 Patricia 与按位劈分的唯一形状相同，内部结点 7 − 1 = 6
        def canon_int(keys):
            if len(keys) == 1:
                return keys[0]
            i = next(i for i in range(6) if len({D.code(k)[i] for k in keys}) > 1)
            return (i, canon_int([k for k in keys if D.code(k)[i] == "0"]),
                    canon_int([k for k in keys if D.code(k)[i] == "1"]))
        np_ = self.F["num_pat"]
        self.assertEqual(nested(np_, np_[None]), canon_int(D.NUMS))
        self.assertEqual(self.F["num_internal"], 6)
        comp, bitno = self.F["bt_comp"], self.F["bt_bit"]          # 画面上「压掉单孩子」的结果 = Patricia
        relab = lambda k: k if comp[k] == (None, None) else (bitno[k], relab(comp[k][0]), relab(comp[k][1]))
        self.assertEqual(relab(comp[None]), canon_int(D.NUMS))
        internal_trie = sum(1 for k, v in shape.items() if k is not None and v != (None, None))
        self.assertEqual(internal_trie - len(single), self.F["num_internal"])

    def test_lookups(self):
        self.assertEqual(self.F["car"], (True, [5, 19, 21], "car"))
        self.assertEqual(self.F["ca"], (False, [5, 19], "can"))

    def test_narration_numbers(self):
        for s in ("二、五、九、十七、四十一、四十五、六十三", "六十四", "三十二", "零一", "一一", "六位",
                  "一零一零零一", "一零一一零一", "三十二到四十八", "第六位", "零一一零零零零一", "零一一零零零一一",
                  "第十九位", "第二十一位", "第五位", "三个内部结点", "七个结点", "六个内部结点", "七层"):
            self.assertIn(s, self.text)


if __name__ == "__main__":
    unittest.main()
