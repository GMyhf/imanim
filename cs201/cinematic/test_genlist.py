"""广义表片数字的独立对撞：教材 C++ demo（code/ch12/gen_list/demo.cpp）的输出原样抄在这里、本机有 g++ 和教材仓库时
再现场编译对一遍（顺带跑 gen_list、storage_recovery 的 test.cpp）；独立实现（Python 元组 + 字典计数）对撞头尾、长度、
深度、原子数与共享计数；标记–清除对撞 BFS 可达性；旁白稿里写死的数。

用法（cwd = cs201/cinematic）：PYTHONPATH=../../cs101/cinematic python -m unittest test_genlist
"""
import json
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import genlistdata as G

DEMO_OUT = """表      : (a,(b,c),d)
表头    : a
表尾    : ((b,c),d)
长度 3，深度 2，原子 4 个
共享后  : ((b,c),(b,c))，被引用 3 次"""
CH12 = Path.home() / "hongfei_1" / "dsa-modernization" / "code" / "ch12"


# ---------------------------------------------------------------- 独立实现：嵌套 tuple
def tparse(s):
    """'(a,(b,c),d)' → ('a', ('b','c'), 'd')，原子是单字符 str。"""
    s = s.replace(" ", "")
    pos = 0

    def elem():
        nonlocal pos
        if s[pos] != "(":
            pos += 1
            return s[pos - 1]
        pos += 1
        out = []
        while s[pos] != ")":
            out.append(elem())
            if s[pos] == ",":
                pos += 1
        pos += 1
        return tuple(out)
    return elem()


def tdepth(x):
    if isinstance(x, str):
        return 0
    return 1 + max((tdepth(e) for e in x), default=0)


def tatoms(x):
    return 1 if isinstance(x, str) else sum(tatoms(e) for e in x)


def tstr(x):
    return x if isinstance(x, str) else "(" + ",".join(tstr(e) for e in x) + ")"


def rand_list(rng, depth=0):
    n = rng.randint(0, 4)
    return tuple(rng.choice("abcdefg") if rng.random() < 0.6 or depth > 3 else rand_list(rng, depth + 1) for _ in range(n))


def reachable(edges, roots):
    seen, q = set(roots), list(roots)
    while q:
        u = q.pop(0)
        for v in edges.get(u, ()):
            if v not in seen:
                seen.add(v)
                q.append(v)
    return seen


class GenListTest(unittest.TestCase):
    def setUp(self):
        self.F = G.film()
        self.text = " ".join(b["narration"] for b in json.loads(
            (Path(__file__).parent / "genlist.json").read_text(encoding="utf-8"))["beats"])

    def test_demo_output(self):
        self.assertEqual(G.demo_lines(), DEMO_OUT)

    @unittest.skipUnless(shutil.which("g++") and (CH12 / "gen_list" / "demo.cpp").exists(), "没有 g++ 或教材仓库")
    def test_cpp_live(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / "demo"
            subprocess.run(["g++", "-std=c++17", "-o", str(exe), str(CH12 / "gen_list" / "demo.cpp")], check=True)
            out = subprocess.run([str(exe)], capture_output=True, text=True, check=True).stdout.strip()
            self.assertEqual(out, DEMO_OUT)
            for unit in ("gen_list", "storage_recovery"):     # 教材自带断言也跑一遍
                exe = Path(d) / unit
                subprocess.run(["g++", "-std=c++17", "-o", str(exe), str(CH12 / unit / "test.cpp")], check=True)
                subprocess.run([str(exe)], capture_output=True, check=True)

    def test_against_tuples(self):
        rng = random.Random(12)
        for _ in range(300):
            x = rand_list(rng)
            s = tstr(x)
            L = G.GenList.parse(s)
            self.assertEqual(L.to_string(), s)
            self.assertEqual(L.length(), len(x))
            self.assertEqual(L.depth(), tdepth(x))
            self.assertEqual(L.atom_count(), tatoms(x))
            if x:
                h, t = L.head(), L.tail()
                self.assertEqual(h.to_string(), tstr(x[0]))
                self.assertEqual(t.to_string(), tstr(x[1:]))
                h.drop(), t.drop()
            # 析构后所有结点都被删且只删一次（release 里重复删除会抛）
            G.Tracer.start()
            L.drop()
            _, deleted = G.Tracer.stop()
            self.assertEqual(len(deleted), len(set(deleted)))

    def test_film_numbers(self):
        F = self.F
        x = tparse("(a,(b,c),d)")
        self.assertEqual((F["head"], F["tail"]), (tstr(x[0]), tstr(x[1:])))
        self.assertEqual((F["sub_head"], F["sub_tail"]), ("b", "(c)"))
        self.assertEqual((F["length"], F["depth"], F["atoms"]), (len(x), tdepth(x), tatoms(x)))
        sh = F["share"]
        # 句柄 shared + 两个外层表结点 = 3 处引用
        self.assertEqual((sh["refs_after_inner"], sh["refs_after_host"]), (2, 3))
        self.assertEqual(sh["drop_shared"], [("dec", "S1", 2)])
        self.assertEqual(sh["del_shared"], [])
        decs = [e for e in sh["drop_host"] if e[1] == "S1" and e[0] == "dec"]
        self.assertEqual([e[2] for e in decs], [1, 0])
        self.assertEqual(sh["del_host"].count("S1"), 1)
        self.assertEqual(sorted(sh["del_host"]), sorted(["H1", "H2", "S1", "S2", "b", "c"]))
        self.assertEqual(F["naive_hits_shared"], 2)
        self.assertEqual(F["cycle"], (1, 1))

    def test_mark_sweep(self):
        ms = self.F["ms"]
        edges = {"A": ["B"], "C": ["D"], "D": ["C"]}
        live = reachable(edges, ["A"])
        self.assertEqual(ms["keep"], sorted(live))
        self.assertEqual(ms["swept"], sorted(set("ABCD") - live))
        self.assertEqual(ms["reclaimed"], 2)
        self.assertEqual([t[1] for t in ms["trace"]], [["A"], ["B"], []])
        self.assertEqual(self.F["popular"], {"refs": 3, "reclaimed": 4, "live": 1})
        # 随机对象图：回收数 = 不可达对象数
        rng = random.Random(7)
        for _ in range(200):
            n = rng.randint(1, 12)
            heap = G.MarkSweepHeap()
            nodes = [heap.allocate(i) for i in range(n)]
            e = {}
            for _ in range(rng.randint(0, 2 * n)):
                u, v = rng.randrange(n), rng.randrange(n)
                G.MarkSweepHeap.link(nodes[u], nodes[v])
                e.setdefault(u, []).append(v)
            roots = rng.sample(range(n), rng.randint(0, min(2, n)))
            self.assertEqual(heap.collect([nodes[r] for r in roots]), n - len(reachable(e, roots)))
            self.assertEqual(heap.collect([nodes[r] for r in roots]), 0)

    def test_narration_numbers(self):
        for s in ("长度三", "深度二", "原子四个", "计数是三", "从三降到二", "剩一", "降到零", "删两次", "计数永远是一",
                  "三万个元素"):
            self.assertIn(s, self.text)


if __name__ == "__main__":
    unittest.main()
