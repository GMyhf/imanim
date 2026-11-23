"""Tarjan 片数字的独立对撞：讲义 console 输出与逐步表、讲义原文代码、画面代码是原文片段、传递闭包暴力法、
Kosaraju、随机图、三弧反例的对错两种写法、逆拓扑序、旁白数字。

用法（cwd = cs201/cinematic）：PYTHONPATH=../../cs101/cinematic python -m unittest test_tarjan
"""
import json
from pathlib import Path
import random
import unittest

import sccdata as S
import tarjandata as D

HERE = Path(__file__).resolve().parent


def lecture_tarjan():
    ns = {}
    exec(D.TARJAN_CODE, ns)  # noqa: S102 讲义原文原样执行
    return ns["tarjan"]


def closure_sccs(adj):
    """独立 oracle：Warshall 传递闭包，i、j 互相可达即同块（返回排序后的集合族）。"""
    n = len(adj)
    r = [[i == j for j in range(n)] for i in range(n)]
    for u in range(n):
        for v in adj[u]:
            r[u][v] = True
    for k in range(n):
        for i in range(n):
            if r[i][k]:
                for j in range(n):
                    if r[k][j]:
                        r[i][j] = True
    return sorted({tuple(sorted(j for j in range(n) if r[i][j] and r[j][i])) for i in range(n)})


def norm(sccs):
    return sorted(tuple(sorted(c)) for c in sccs)


def random_adj(rng, n, p):
    return [[v for v in range(n) if v != u and rng.random() < p] for u in range(n)]


class TarjanTest(unittest.TestCase):
    def test_lecture_output(self):
        self.assertEqual(D.SCCS, [[4, 5], [7, 6], [3, 2, 1, 0]])        # 讲义 console
        self.assertEqual(lecture_tarjan()(D.N, D.ADJ), D.SCCS)
        self.assertEqual(D.visit_order(), [0, 1, 2, 3, 6, 7, 5, 4])     # 讲义：访问次序 0 1 2 3 6 7 5 4
        self.assertEqual(len(D.EDGES), 12)

    def test_lecture_table(self):
        # 讲义逐步表：回溯到 4 5 7 6 3 2 1 0 时的 dfn、low
        self.assertEqual([r[:3] for r in D.table()],
                         [(4, 7, 6), (5, 6, 6), (7, 5, 4), (6, 4, 4), (3, 3, 0), (2, 2, 0), (1, 1, 0), (0, 0, 0)])
        self.assertEqual([r[0] for r in D.table() if r[3]], [5, 6, 0])
        kinds = {(e[1], e[2]): e[3] for e in D.EV if e[0] == "edge"}
        self.assertEqual(kinds[(3, 0)], "onstk")
        self.assertEqual(kinds[(4, 5)], "onstk")
        self.assertEqual(kinds[(7, 6)], "onstk")
        self.assertEqual(kinds[(2, 5)], "done")
        self.assertEqual(kinds[(1, 4)], "done")
        self.assertEqual(len(kinds), 12)

    def test_shown_code_is_lecture(self):
        body = "\n".join("    " + s if s else s for s in D.CODE_SHOWN.splitlines())
        self.assertIn(body, D.TARJAN_CODE)
        self.assertTrue(D.CODE_SHOWN.startswith("def dfs(u):"))
        self.assertTrue(D.CODE_SHOWN.rstrip().endswith("sccs.append(comp)"))
        self.assertNotIn("\n\n", D.CODE_SHOWN)          # 空行会打乱 code_lines 下标

    def test_trap(self):
        self.assertEqual(D.TRAP_RIGHT, [[1], [2], [0]])
        self.assertEqual(D.TRAP_WRONG, [[1], [2, 0]])
        self.assertEqual(norm(D.TRAP_RIGHT), closure_sccs(D.TRAP_ADJ))
        self.assertEqual(lecture_tarjan()(3, D.TRAP_ADJ), D.TRAP_RIGHT)
        wrong = D.tarjan_trace(D.TRAP_ADJ, only_on_stack=False)
        self.assertEqual(wrong["low"][2], 1)            # 误用 dfn[1]：low[2] = 1 ≠ dfn[2] = 2

    def test_order(self):
        self.assertTrue(D.is_reverse_topo(D.ADJ, D.SCCS))
        self.assertFalse(D.is_reverse_topo(D.ADJ, D.KOSARAJU))
        self.assertEqual(D.KOSARAJU, [[0, 3, 2, 1], [6, 7], [5, 4]])
        self.assertEqual(norm(D.SCCS), norm(D.KOSARAJU))

    def test_random(self):
        rng = random.Random(2026)
        f = lecture_tarjan()
        for _ in range(400):
            n = rng.randint(1, 10)
            adj = random_adj(rng, n, rng.uniform(0.05, 0.45))
            got = D.tarjan(adj)
            self.assertEqual(got, f(n, adj))
            self.assertEqual(norm(got), closure_sccs(adj))
            self.assertEqual(norm(got), norm(S.sccs_bruteforce(adj)))
            self.assertTrue(D.is_reverse_topo(adj, got))
            self.assertEqual(sum(1 for e in D.tarjan_trace(adj)["events"] if e[0] == "edge"),
                             sum(map(len, adj)))

    def test_narration_numbers(self):
        s = json.loads((HERE / "tarjan.json").read_text(encoding="utf-8"))
        nar = {b["id"]: b["narration"] for b in s["beats"]}
        self.assertIn("八个点，十二条边，分成三块", nar["graph"])
        run = nar["run"]
        self.assertIn("编号零到三", run)
        self.assertIn("编号四到七", run)
        self.assertEqual([D.DFN[v] for v in (6, 7, 5, 4)], [4, 5, 6, 7])
        low_of = {e[1]: e[3] for e in D.EV if e[0] == "low" and e[4] == "dfn"}
        self.assertEqual(low_of, {3: 0, 4: 6, 7: 4})
        self.assertIn("三的 low 变成零", run)
        self.assertIn("四的 low 变成六", run)
        self.assertIn("七的 low 变成四", run)
        # 弹出次序与旁白一致
        zh = "零一二三四五六七"
        at = 0
        for comp in D.SCCS:
            key = "弹出" + ("和".join(zh[v] for v in comp) if len(comp) == 2 else "、".join(zh[v] for v in comp))
            k = run.find(key, at)
            self.assertGreaterEqual(k, 0, key)
            at = k
        self.assertIn("四五、六七、零一二三", nar["order"])
        self.assertIn("零一二三、六七、四五", nar["order"])
        self.assertIn("不等于二", nar["onstack"])


if __name__ == "__main__":
    unittest.main()
