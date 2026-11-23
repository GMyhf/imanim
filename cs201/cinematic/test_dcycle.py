"""有向图判环片数字的独立对撞：讲义 console 输出、sy382 两个样例与题解、画面代码原样执行、传递闭包暴力判环、
随机图、Kahn 剩下的点 = 环上或环下游、旁白数字。

用法（cwd = cs201/cinematic）：PYTHONPATH=../../cs101/cinematic python -m unittest test_dcycle
"""
from collections import deque, defaultdict
import contextlib
import io
import sys
import json
from pathlib import Path
import random
import unittest

import dcycledata as D

HERE = Path(__file__).resolve().parent


def closure_cycle(n, edges):
    """独立判环：Floyd–Warshall 式传递闭包，看有没有点能走回自己。"""
    r = [[False] * n for _ in range(n)]
    for u, v in edges:
        r[u][v] = True
    for k in range(n):
        for i in range(n):
            if r[i][k]:
                for j in range(n):
                    if r[k][j]:
                        r[i][j] = True
    return r


def shown(code, name):
    ns = {"deque": deque, "defaultdict": defaultdict}
    exec(code, ns)  # noqa: S102 画面上展示的代码原样执行
    return ns[name]


def run_sy382(n, edges):
    text = f"{n} {len(edges)}\n" + "".join(f"{u} {v}\n" for u, v in edges)
    lines = iter(text.splitlines())
    out = io.StringIO()
    old = sys.getrecursionlimit()            # 题解原文会 setrecursionlimit(10000)，跑完恢复，免得影响同进程的别的测试
    try:
        with contextlib.redirect_stdout(out):
            exec(D.SY382_CODE, {"input": lambda: next(lines), "__name__": "__main__"})  # noqa: S102
    finally:
        sys.setrecursionlimit(old)
    return out.getvalue().strip()


def random_graph(rng, n, p):
    return [(a, b) for a in range(n) for b in range(n) if a != b and rng.random() < p]


class DCycleTest(unittest.TestCase):
    def test_lecture_prints(self):
        self.assertFalse(D.has_cycle_directed_trace(D.SEEN)[0])      # 讲义 print → False
        self.assertTrue(D.has_cycle_directed_trace(D.RING3)[0])      # 讲义 print → True
        f = shown(D.COLOR_CODE, "has_cycle_directed")
        self.assertFalse(f(D.SEEN))
        self.assertTrue(f(D.RING3))
        # 0→1→2 + 0→2：回到 0 再看 2 时 2 是黑
        ev = D.has_cycle_directed_trace(D.SEEN)[1]
        self.assertIn(("look", 0, 2, 2), ev)
        # parent 规则误用到有向图：0⇄1 漏判
        self.assertTrue(D.has_cycle_directed_trace(D.TWO)[0])
        self.assertFalse(D.has_cycle_parent_rule(D.TWO))

    def test_sy382(self):
        self.assertEqual(run_sy382(*D.SAMPLE1), "Yes")
        self.assertEqual(run_sy382(*D.SAMPLE2), "No")
        # 样例 1：Kahn 开局队列为空，四个点入度都是 1
        cyc, cnt, ev, _ = D.has_cycle_topo_trace(D.G1)
        self.assertTrue(cyc)
        self.assertEqual(cnt, 0)
        self.assertEqual(ev[0][1], {0: 1, 1: 1, 2: 1, 3: 1})
        self.assertEqual(ev[0][2], [])
        # 样例 2：出队顺序 2 1 0 3，四块全倒
        cyc, cnt, ev, _ = D.has_cycle_topo_trace(D.G2)
        self.assertFalse(cyc)
        self.assertEqual([e[1] for e in ev if e[0] == "pop"], [2, 1, 0, 3])
        self.assertEqual(ev[0][1][2], 0)
        # 三色：样例 2 始终没撞上灰点；被跳过的三次都是黑点 0、3、1
        has, ev = D.has_cycle_directed_trace(D.G2)
        self.assertFalse(has)
        self.assertEqual([e[2] for e in ev if e[0] == "look" and e[3] == 2], [0, 3, 1])
        self.assertFalse(any(e[0] == "look" and e[3] == 1 for e in ev))
        self.assertEqual([e[1] for e in ev if e[0] == "finish"], [3, 0, 1, 2])
        # 样例 1：0→3→2→1，1 看 0 是灰
        has, ev = D.has_cycle_directed_trace(D.G1)
        self.assertTrue(has)
        self.assertEqual([e[1] for e in ev if e[0] == "enter"], [0, 3, 2, 1])
        self.assertEqual(ev[-1], ("look", 1, 0, 1))

    def test_tail(self):
        cyc, cnt, ev, _ = D.has_cycle_topo_trace(D.TAIL)
        self.assertTrue(cyc)
        self.assertEqual([e[1] for e in ev if e[0] == "pop"], [0, 1])
        self.assertIn(("dec", 1, 2, 1), ev)
        self.assertEqual(ev[0][1][2], 2)
        left = D.kahn_left(D.TAIL)
        self.assertEqual(sorted(left), [2, 3, 4, 5])
        self.assertEqual(D.on_cycle(D.TAIL), {2, 3, 4})

    def test_random(self):
        fk = shown(D.KAHN_CODE, "has_cycle_topo_sort")
        fc = shown(D.COLOR_CODE, "has_cycle_directed")
        rng = random.Random(382)
        for _ in range(400):
            n = rng.randint(1, 8)
            edges = random_graph(rng, n, rng.uniform(0.05, 0.4))
            g = D.graph_of(n, edges)
            r = closure_cycle(n, edges)
            cyc = any(r[i][i] for i in range(n))
            self.assertEqual(D.has_cycle_topo_trace(g)[0], cyc)
            self.assertEqual(D.has_cycle_directed_trace(g)[0], cyc)
            self.assertEqual(fk(g), cyc)
            self.assertEqual(fc(g), cyc)
            self.assertEqual(run_sy382(n, edges), "Yes" if cyc else "No")
            # Kahn 剩下的点 = 在环上，或能从环上走到（环的下游）
            onc = {i for i in range(n) if r[i][i]}
            down = {j for i in onc for j in range(n) if r[i][j]}
            self.assertEqual(set(D.kahn_left(g)), onc | down)
            self.assertEqual(D.on_cycle(g), onc)

    def test_narration_numbers(self):
        s = json.loads((HERE / "dcycle.json").read_text(encoding="utf-8"))
        nar = {b["id"]: b["narration"] for b in s["beats"]}
        self.assertEqual(len(nar), 10)
        self.assertIn("每个点入度都是一", nar["kahn"])
        self.assertIn("二倒下，一跟着倒，接着是零，最后是三", nar["kahn"])
        self.assertIn("二的入度从二降到一", nar["tail"])
        self.assertIn("剩下四个点，二、三、四在环上，五不在", nar["tail"])
        self.assertIn("从零走到三、二、一，一再看零", nar["crun"])
        total = sum(len(b["narration"]) for b in s["beats"])
        self.assertLess(total, 950)


if __name__ == "__main__":
    unittest.main()
