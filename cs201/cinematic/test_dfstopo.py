"""DFS 拓扑排序片数字的独立对撞：讲义 console 输出、讲义代码原样执行、穷举全排列、随机图判环、
显式栈改写、递归上限、旁白数字。

用法（cwd = cs201/cinematic）：PYTHONPATH=../../cs101/cinematic python -m unittest test_dfstopo
"""
import itertools
import json
from pathlib import Path
import random
import sys
import unittest

import dfstopodata as D

HERE = Path(__file__).resolve().parent


def is_topo(order, n, edges):
    if order is None or sorted(order) != list(range(n)):
        return False
    pos = {v: k for k, v in enumerate(order)}
    return all(pos[u] < pos[v] for u, v in edges)


def on_cycle(n, edges):
    """独立：传递闭包里能走回自己的点。"""
    r = [[False] * n for _ in range(n)]
    for u, v in edges:
        r[u][v] = True
    for k in range(n):
        for i in range(n):
            if r[i][k]:
                for j in range(n):
                    if r[k][j]:
                        r[i][j] = True
    return {i for i in range(n) if r[i][i]}


def has_cycle(n, edges):
    return bool(on_cycle(n, edges))


def random_graph(rng, n, p, dag=True):
    perm = list(range(n))
    rng.shuffle(perm)
    return [(a, b) for a in range(n) for b in range(n)
            if a != b and rng.random() < p and (not dag or perm[a] < perm[b])]


class DFSTopoTest(unittest.TestCase):
    def test_lecture_console(self):
        # 秋季讲义 4.5 节：图 7.17 上的 console 输出 [1, 4, 0, 7, 8, 2, 3, 6, 5]
        g = {0: [2, 7], 1: [2, 3, 4], 2: [3], 3: [5, 6], 4: [5], 5: [], 6: [], 7: [8], 8: [6]}
        self.assertEqual(D.lecture_fn()(g), [1, 4, 0, 7, 8, 2, 3, 6, 5])
        self.assertEqual(D.dfs_trace(g)["finish"], [5, 6, 3, 2, 8, 7, 0, 4, 1])

    def test_pancake(self):
        self.assertEqual(len(D.EDGES), 9)
        self.assertEqual(D.TOPO, D.lecture_fn()(D.graph_dict()))
        self.assertTrue(is_topo(D.TOPO, D.N, D.EDGES))
        self.assertEqual([D.NAMES[v] for v in D.TOPO][0], "热锅")
        self.assertEqual([D.NAMES[v] for v in D.TOPO][-1], "开吃")
        self.assertEqual(D.FINISH[0], D.NAMES.index("开吃"))
        self.assertEqual(D.F_TIME[8], 6)
        self.assertEqual(D.F_TIME[0], 12)
        self.assertEqual(D.F_TIME[3], 18)
        self.assertEqual(sorted(list(D.D_TIME.values()) + list(D.F_TIME.values())), list(range(1, 19)))
        # 开吃在第一棵树里被热糖浆当成黑点跳过
        self.assertIn(("skip", 6, 8), D.TR["events"])
        # 鸡蛋、油、热锅：外层循环起点，后继已黑
        for u, v in ((1, 4), (2, 4), (3, 5)):
            self.assertIn(("skip", u, v), D.TR["events"])
            self.assertEqual(D.F_TIME[u], D.D_TIME[u] + 1)

    def test_parenthesis_and_edges(self):
        # 区间嵌套：每条边 u→v 都有 f[v] < f[u]
        for u, v in D.EDGES:
            self.assertLess(D.F_TIME[v], D.F_TIME[u])

    def test_kahn_differs(self):
        self.assertTrue(is_topo(D.KAHN, D.N, D.EDGES))
        self.assertNotEqual(D.KAHN, D.TOPO)
        self.assertEqual([D.NAMES[v] for v in D.KAHN[:4]], ["牛奶", "鸡蛋", "油", "热锅"])
        good = [p for p in itertools.permutations(range(D.N)) if is_topo(list(p), D.N, D.EDGES)]
        self.assertIn(tuple(D.TOPO), good)
        self.assertIn(tuple(D.KAHN), good)

    def test_cycle(self):
        edges = D.EDGES + [D.CYCLE_EDGE]
        self.assertTrue(has_cycle(D.N, edges))
        self.assertIsNone(D.lecture_fn()(D.graph_dict(edges)))
        self.assertIsNone(D.CYC_TR["topo"])
        cyc = D.CYC_TR["cycle"]
        self.assertEqual([D.NAMES[v] for v in cyc], ["混合", "倒面糊", "翻面"])
        # 栈上 v..u 这段加上撞灰的那条边真的是一个环
        for a, b in zip(cyc, cyc[1:] + cyc[:1]):
            self.assertIn((a, b), edges)
        self.assertEqual(len(D.STUCK), 5)
        cyc_nodes = on_cycle(D.N, edges)
        self.assertEqual(cyc_nodes, set(cyc))
        self.assertNotIn(6, cyc_nodes)
        self.assertNotIn(8, cyc_nodes)
        self.assertIn(6, D.STUCK)
        self.assertIn(8, D.STUCK)

    def test_random(self):
        f = D.lecture_fn()
        rng = random.Random(2026)
        for _ in range(400):
            n = rng.randint(1, 9)
            edges = random_graph(rng, n, rng.uniform(0.1, 0.5), rng.random() < 0.6)
            g = D.graph_dict(edges, n)
            cyc = has_cycle(n, edges)
            res = f(g)
            tr = D.dfs_trace(g)
            self.assertEqual(res is None, cyc)
            self.assertEqual(tr["topo"], res)
            self.assertEqual(D.iterative_topo(g), res)
            if cyc:
                c = tr["cycle"]
                for a, b in zip(c, c[1:] + c[:1]):
                    self.assertIn((a, b), edges)
            else:
                self.assertTrue(is_topo(res, n, edges))

    def test_recursion_limit(self):
        self.assertEqual(D.DEFAULT_LIMIT, 1000)
        n = 1500
        g = {v: ([v + 1] if v + 1 < n else []) for v in range(n)}
        old = sys.getrecursionlimit()
        try:
            sys.setrecursionlimit(1000)
            with self.assertRaises(RecursionError):
                D.lecture_fn()(g)
        finally:
            sys.setrecursionlimit(old)
        self.assertEqual(D.iterative_topo(g), list(range(n)))

    def test_narration_numbers(self):
        s = json.loads((HERE / "dfstopo.json").read_text(encoding="utf-8"))
        nar = {b["id"]: b["narration"] for b in s["beats"]}
        self.assertIn("九个点，九条边", nar["graph"])
        self.assertIn("第六步结束", nar["run"])
        self.assertIn("结束时间是十二", nar["run"])
        self.assertIn("结束时间是十八", nar["run"])
        self.assertIn("剩下五个点", nar["cycle"])
        self.assertIn("一千层", nar["deep"])
        # run 段按发现次序念出第一棵树
        text, at = nar["run"], 0
        for v in [0, 4, 5, 7, 8]:
            k = text.find(D.NAMES[v], at)
            self.assertGreaterEqual(k, 0, D.NAMES[v])
            at = k
        self.assertIn("热锅排第一，开吃排最后", nar["reverse"])


if __name__ == "__main__":
    unittest.main()
