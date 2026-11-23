"""无向图判环片数字的独立对撞：讲义原文 exec 与 print 输出、插桩与原文一致、穷举/随机图上的独立 oracle、旁白数字。

用法（cwd = cs201/cinematic）：PYTHONPATH=../../cs101/cinematic python -m unittest test_ucycle
"""
import contextlib
import io
import itertools
import json
from pathlib import Path
import random
import unittest

import ucycledata as D

HERE = Path(__file__).resolve().parent


def lecture():
    ns = {}
    exec(D.UF_CODE, ns)   # noqa: S102 讲义原文原样执行
    exec(D.DFS_CODE, ns)  # noqa: S102
    return ns


def oracle(n, edges):
    """独立判环：简单图（无重边、无自环）有环 ⇔ 边数 > 点数 − 连通块数；重边、自环直接算环。"""
    seen = set()
    for u, v in edges:
        if u == v or (min(u, v), max(u, v)) in seen:
            return True
        seen.add((min(u, v), max(u, v)))
    return len(edges) > n - D.components(n, edges)


def brute_cycle(n, edges):
    """更笨的 oracle：枚举边子集，看有没有子集使每个点度数都是偶数且非空（含环 ⇔ 存在非空偶子图）。"""
    m = len(edges)
    for mask in range(1, 1 << m):
        deg = [0] * n
        for i in range(m):
            if mask >> i & 1:
                u, v = edges[i]
                deg[u] += 1
                deg[v] += 1
        if all(d % 2 == 0 for d in deg):
            return True
    return False


def random_edges(rng, n, m, simple=True):
    out = set() if simple else []
    tries = 0
    while len(out) < m and tries < 500:
        tries += 1
        u, v = rng.randrange(n), rng.randrange(n)
        if simple:
            if u != v and (u, v) not in out and (v, u) not in out:
                out.add((u, v))
        else:
            out.append((u, v))
    return list(out)


class UCycleTest(unittest.TestCase):
    def test_lecture_prints(self):
        ns = lecture()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            print(ns["has_cycle_union_find"](3, [(0, 1), (1, 2), (2, 0)]))
            print(ns["has_cycle_undirected"]({0: [1, 2], 1: [0, 2], 2: [0, 1]}))
            print(ns["has_cycle_undirected"](D.FOREST))
        self.assertEqual(buf.getvalue().split(), ["True", "True", "False"])
        self.assertFalse(D.dfs_trace(D.FOREST)[0])

    def test_example_graph(self):
        self.assertEqual((D.N, len(D.EDGES)), (6, 7))
        self.assertTrue(D.UF_HAS)
        self.assertEqual(D.CYCLE_EDGE_K, 5)
        self.assertEqual(D.EDGES[D.CYCLE_EDGE_K], (0, 4))
        # 前四条边各自合并：0→1、1→2、3→4、5→4
        self.assertEqual([(e["ra"], e["rb"]) for e in D.UF_EV[:4]], [(0, 1), (1, 2), (3, 4), (5, 4)])
        self.assertEqual(D.UF_EV[4]["e"], (2, 4))
        last = D.UF_EV[5]
        self.assertEqual(last["halve"], [(0, 1, 2)])        # 0 跳过 1，直接指向 2
        self.assertEqual(last["path_a"], [0, 2, 4])
        self.assertEqual((last["ra"], last["rb"]), (4, 4))
        # 处理第六条边前，0 的父指针链是 0 1 2 4
        p = D.UF_EV[4]["parent"]
        chain = [0]
        while p[chain[-1]] != chain[-1]:
            chain.append(p[chain[-1]])
        self.assertEqual(chain, [0, 1, 2, 4])

    def test_instrumented_matches_lecture(self):
        ns = lecture()
        rng = random.Random(201)
        for _ in range(400):
            n = rng.randint(1, 8)
            edges = random_edges(rng, n, rng.randint(0, 10), simple=rng.random() < 0.7)
            self.assertEqual(D.uf_trace(n, edges)[0], ns["has_cycle_union_find"](n, edges))
            g = D.graph_of(edges, n)
            self.assertEqual(D.dfs_trace(g)[0], ns["has_cycle_undirected"](g))

    def test_dfs_trace(self):
        self.assertTrue(D.DFS_HAS)
        enters = [e[1] for e in D.DFS_EV if e[0] == "enter"]
        self.assertEqual(enters, [0, 1, 2, 4, 3, 5])
        self.assertEqual(D.DFS_EV[-1], ("look", 5, 4, "cycle"))
        self.assertEqual(D.DFS_CYCLE, [5, 3, 4])
        cyc = D.DFS_CYCLE
        ring = {frozenset((cyc[i], cyc[(i + 1) % len(cyc)])) for i in range(len(cyc))}
        self.assertTrue(ring <= {frozenset(e) for e in D.EDGES})
        # 和并查集找到的环 0–1–2–4 不是同一个
        self.assertNotEqual(set(cyc), {0, 1, 2, 4})

    def test_simple_graphs_exhaustive(self):
        # 5 个点的所有简单图（2^10 张）：两种讲义方法都与两个 oracle 一致
        ns = lecture()
        pairs = list(itertools.combinations(range(5), 2))
        for mask in range(1 << len(pairs)):
            edges = [pairs[i] for i in range(len(pairs)) if mask >> i & 1]
            want = oracle(5, edges)
            self.assertEqual(want, brute_cycle(5, edges))
            self.assertEqual(ns["has_cycle_union_find"](5, edges), want)
            self.assertEqual(ns["has_cycle_undirected"](D.graph_of(edges, 5)), want)
            self.assertEqual(D.has_cycle_edge_id(5, edges), want)

    def test_forest_formula(self):
        self.assertEqual(D.components(4, [(0, 1), (1, 2)]), 2)
        self.assertEqual(2, 4 - 2)
        self.assertEqual(D.extra_edges(), 2)
        self.assertEqual(D.components(D.N, D.EDGES), 1)

    def test_multi_edge_and_self_loop(self):
        ns = lecture()
        multi = [(0, 1), (0, 1)]
        g = D.graph_of(multi, 2)
        self.assertEqual(g, {0: [1, 1], 1: [0, 0]})
        self.assertTrue(ns["has_cycle_undirected"](g))                        # parent 写法其实判得出
        _, ev, _ = D.dfs_trace(g)
        self.assertEqual([e for e in ev if e[0] == "look"],                   # 1 两次放过，回到 0 看到第二份 1
                         [("look", 0, 1, "tree"), ("look", 1, 0, "parent"), ("look", 1, 0, "parent"),
                          ("look", 0, 1, "cycle")])
        self.assertFalse(ns["has_cycle_undirected"](D.matrix_graph(multi, 2)))  # 邻接矩阵把重边合并 → 漏判
        self.assertTrue(ns["has_cycle_union_find"](2, multi))                 # 并查集判对
        self.assertTrue(D.has_cycle_edge_id(2, multi))                        # 记边编号的修法
        self.assertTrue(brute_cycle(2, multi))
        self.assertTrue(ns["has_cycle_undirected"]({0: [0]}))                 # 自环判对
        self.assertTrue(ns["has_cycle_union_find"](1, [(0, 0)]))
        self.assertFalse(ns["has_cycle_undirected"]({0: [1], 1: [0]}))        # 单条边不是环

    def test_random_multigraphs(self):
        ns = lecture()
        rng = random.Random(7)
        for _ in range(400):
            n = rng.randint(1, 7)
            edges = random_edges(rng, n, rng.randint(0, 9), simple=False)
            want = brute_cycle(n, edges)
            self.assertEqual(ns["has_cycle_union_find"](n, edges), want)
            self.assertEqual(D.has_cycle_edge_id(n, edges), want)
            self.assertEqual(ns["has_cycle_undirected"](D.graph_of(edges, n)), want)

    def test_narration_numbers(self):
        s = json.loads((HERE / "ucycle.json").read_text(encoding="utf-8"))
        nar = {b["id"]: b["narration"] for b in s["beats"]}
        total = sum(len(t) for t in nar.values())
        self.assertLess(total, 960)
        self.assertIn("六个点、七条边", nar["uf_run"])
        self.assertIn("零并到一，一并到二，三并到四，五并到四", nar["uf_run"])
        self.assertIn("第五条边二四", nar["uf_run"])
        self.assertIn("第六条边零四", nar["uf_run"])
        self.assertIn("零、一、二、四", nar["uf_run"])
        self.assertIn("五、三、四", nar["dfs_run"])
        self.assertIn("两条边，四个点，两块", nar["forest"])
        self.assertIn("多出两条", nar["forest"])


if __name__ == "__main__":
    unittest.main()
