"""最小斯坦纳树片数字的独立对撞：讲义 P6192 样例输出、枚举边子集暴力法、随机小图、回溯出的树、旁白数字。

用法（cwd = cs201/cinematic）：PYTHONPATH=../../cs101/cinematic python -m unittest test_steiner
"""
import io
import json
from pathlib import Path
import random
import re
import sys
import unittest
from contextlib import redirect_stdout

import steinerdata as D

HERE = Path(__file__).resolve().parent
LECTURE = Path("/data/ubuntu/hongfei_1/2026fall-cs201/2026spring-cs201/202604_DSA_W09-12_Graph.md")


def brute(n, edges, terminals):
    """独立 oracle：枚举边子集，取能让全部关键点连通的最小权和（并查集判连通）。"""
    best = float("inf")
    m = len(edges)
    for s in range(1 << m):
        parent = list(range(n + 1))

        def find(x):
            while parent[x] != x:
                x = parent[x]
            return x
        tot = 0
        for b in range(m):
            if s >> b & 1:
                u, v, w = edges[b]
                tot += w
                parent[find(u)] = find(v)
        if tot < best and len({find(t) for t in terminals}) == 1:
            best = tot
    return best


def connected(n, edges):
    parent = list(range(n + 1))

    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    for u, v, _ in edges:
        parent[find(u)] = find(v)
    return len({find(x) for x in range(1, n + 1)}) == 1


def lecture_solve_source():
    """从讲义里取出 P6192 的 solve() 原文（第一段含 def solve 的 python 代码块）。"""
    text = LECTURE.read_text(encoding="utf-8")
    blocks = re.findall(r"```python\n(.*?)```", text, re.S)
    return next(b for b in blocks if "def solve" in b and "terminals" in b)


class SteinerTest(unittest.TestCase):
    def test_lecture_sample(self):
        self.assertEqual(D.ANS, 11)
        self.assertEqual(brute(D.N, D.EDGES, D.TERMINALS), 11)
        self.assertEqual(sum(w for *_, w in D.TREE), 11)
        self.assertEqual(sorted(w for *_, w in D.TREE), [2, 2, 3, 4])

    @unittest.skipUnless(LECTURE.exists(), "讲义仓库不在本机")
    def test_lecture_code_verbatim(self):
        # 讲义 solve() 原文喂样例，输出 11；插桩版与原文核心语句一致
        src = lecture_solve_source()
        ns = {"__name__": "lecture"}
        exec(src, ns)  # noqa: S102
        old = sys.stdin
        try:
            sys.stdin = io.StringIO(D.SAMPLE)
            buf = io.StringIO()
            with redirect_stdout(buf):
                ns["solve"]()
        finally:
            sys.stdin = old
        self.assertEqual(buf.getvalue().strip(), "11")
        body = Path(D.__file__).read_text(encoding="utf-8")
        for line in ("dp[mask][i] = min(dp[mask][i], dp[sub][i] + dp[mask ^ sub][i])",
                     "sub = (sub - 1) & mask", "if d > dp[mask][u]:", "dp[mask][v] = dp[mask][u] + w",
                     "ans = min(dp[(1 << k) - 1][1:])"):
            self.assertIn(line, src)
            self.assertIn(line, body)
            self.assertIn(line, D.CODE_SHOWN)

    def test_tree_is_valid(self):
        nodes = {x for u, v, _ in D.TREE for x in (u, v)}
        self.assertTrue(set(D.TERMINALS) <= nodes)
        self.assertEqual(len(D.TREE), len(nodes) - 1)          # 树：边数 = 点数 − 1
        es = {(min(u, v), max(u, v), w) for u, v, w in D.EDGES}
        self.assertTrue(set(D.TREE) <= es)
        self.assertNotIn(1, nodes)
        self.assertNotIn(3, nodes)

    def test_comparisons(self):
        self.assertEqual(D.FULL_MST, 16)
        self.assertEqual(D.CLOSURE_MST, 13)
        self.assertEqual(D.SHARED, [(2, 6)])
        self.assertEqual(sum(w for *_, w in D.CHOSEN), 13)
        # 全图 MST 去掉的是唯一环 2-3-4-5-6 上最重的 3–4
        self.assertEqual(sum(w for *_, w in D.EDGES) - 9, 16)

    def test_shown_rows(self):
        tr = D.TR
        self.assertEqual(tr["after"][D.M2][6], 2)
        self.assertEqual(tr["after"][D.M2][5], 4)
        row = tr["merged"][D.M25]
        self.assertEqual([i for i in range(1, 8) if row[i] == 4], [2, 5, 6])
        m7, m5, m75 = D.mask_of([7]), D.mask_of([5]), D.mask_of([7, 5])
        self.assertEqual((tr["after"][m7][6], tr["after"][m5][6]), (4, 2))
        self.assertEqual(tr["merged"][m75][6], 6)
        self.assertEqual(tr["merged"][D.M257][6], 8)
        self.assertEqual(tr["src"][D.M257][6], ("merge", m75))
        self.assertEqual(min(tr["after"][D.FULL][1:]), 11)

    def test_random_graphs(self):
        rng = random.Random(201)
        done = 0
        while done < 200:
            n = rng.randint(2, 7)
            m = rng.randint(n - 1, min(10, n * (n - 1) // 2 + 2))
            edges = [(rng.randint(1, n), rng.randint(1, n), rng.randint(1, 9)) for _ in range(m)]   # 允许重边、自环
            if not connected(n, edges):
                continue
            k = rng.randint(1, min(4, n))
            terms = rng.sample(range(1, n + 1), k)
            tr = D.steiner_trace(n, edges, terms)
            self.assertEqual(tr["ans"], brute(n, edges, terms), (n, edges, terms))
            full = (1 << k) - 1
            root = min(range(1, n + 1), key=lambda i: tr["dp"][full][i])
            self.assertEqual(sum(w for *_, w in D.tree_edges(tr, full, root)), tr["ans"])
            done += 1

    def test_submask_count(self):
        for k in range(1, 8):
            self.assertEqual(D.submask_count(k), 3 ** k - 2 ** (k + 1) + 1)
            self.assertLess(D.submask_count(k), 3 ** k)

    def test_narration_numbers(self):
        s = json.loads((HERE / "steiner.json").read_text(encoding="utf-8"))
        nar = {b["id"]: b["narration"] for b in s["beats"]}
        cn = "零一二三四五六七八九十"
        self.assertIn("七个点，七条带权边", nar["problem"])
        self.assertIn("二、四、七、五", nar["problem"])
        self.assertIn(f"总权是十{cn[D.FULL_MST - 10]}", nar["problem"])
        self.assertIn(f"最少是十{cn[D.ANS - 10]}", nar["problem"])
        self.assertIn(f"得到十{cn[D.CLOSURE_MST - 10]}", nar["problem"])
        self.assertIn("到六是二，到五是四", nar["run"])
        self.assertIn("四加二得六", nar["run"])
        self.assertIn("加二得八", nar["run"])
        self.assertIn("二加二加四加三，正好十一", nar["run"])
        self.assertIn("四个关键点", nar["state"])
        self.assertEqual(len(D.TERMINALS), 4)


if __name__ == "__main__":
    unittest.main()
