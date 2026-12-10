"""线性索引片的数据：教材 dsa-modernization `code/ch11/linear_index/modern.py` 的 MultiLevelIndex 原样搬来，
只在 find 里加插桩（记下每一次读的是哪一层的哪一页）；批量装入按 `code/ch11/bplus_tree/modern.hpp` 的
bulk_load / page_sizes 逐句翻写，装树复用 bplusdata.BPlusTree.assemble（原书 11.4.2 最大码复写）。

test_linindex.py 拿 C++ demo（linear_index/demo.cpp）的输出逐行对拍、用独立的逐层页数公式与暴力查找对撞，
并检查旁白稿里写死的数。
"""
from __future__ import annotations

import bplusdata

DENSE = "dense"
SPARSE = "sparse"


class MultiLevelIndex:
    def __init__(self, kind, records_per_page, entries_per_page):
        if records_per_page < 1 or entries_per_page < 2:
            raise ValueError("page capacity too small")
        self.kind = kind
        self.rpp = records_per_page
        self.epp = entries_per_page
        self.records = []
        self._levels = []
        self._reads = 0
        self.trace = []                    # 插桩：("index", 层号, 该层的页号) / ("data", 数据页号)

    def load(self, records):
        self.records = list(records)
        self._levels = []
        if self.kind == SPARSE:
            if any(self.records[i - 1][0] >= self.records[i][0] for i in range(1, len(self.records))):
                raise ValueError("sparse index needs a sorted main file")
            bottom = [(self.records[i][0], i // self.rpp) for i in range(0, len(self.records), self.rpp)]
        else:
            bottom = [(key, i) for i, (key, _) in enumerate(self.records)]
            for end in range(len(bottom) - 1, 0, -1):
                for i in range(end):
                    if bottom[i][0] > bottom[i + 1][0]:
                        bottom[i], bottom[i + 1] = bottom[i + 1], bottom[i]
            if any(bottom[i - 1][0] == bottom[i][0] for i in range(1, len(bottom))):
                raise ValueError("duplicate key")
        if bottom:
            self._levels.append(bottom)
        while self._levels and len(self._levels[-1]) > self.epp:
            lower = self._levels[-1]
            self._levels.append([(lower[i][0], i // self.epp) for i in range(0, len(lower), self.epp)])

    # >>> index-find
    def find(self, key):
        self.trace = []
        if not self._levels:
            return None
        page = self._locate(self._levels[-1], 0, len(self._levels[-1]), key)
        for level in range(len(self._levels) - 1, 0, -1):
            page = self._levels[level][page][1]
            self._reads += 1
            self.trace.append(("index", level - 1, page))          # 读第 level−1 层的第 page 页
            first = page * self.epp
            last = min(first + self.epp, len(self._levels[level - 1]))
            page = self._locate(self._levels[level - 1], first, last, key)
        entry = self._levels[0][page]
        if self.kind == DENSE:
            if entry[0] != key:
                return None
            self._reads += 1
            self.trace.append(("data", entry[1] // self.rpp))
            return self.records[entry[1]][1]
        self._reads += 1
        self.trace.append(("data", entry[1]))
        for record_key, value in self.records[entry[1] * self.rpp:(entry[1] + 1) * self.rpp]:
            if record_key == key:
                return value
        return None
    # <<< index-find

    @staticmethod
    def _locate(level, first, last, key):
        slot = first
        for i in range(first, last):
            if level[i][0] <= key:
                slot = i
            else:
                break
        return slot

    def levels(self):
        return len(self._levels)

    def entries(self):
        return len(self._levels[0]) if self._levels else 0

    def data_pages(self):
        return (len(self.records) + self.rpp - 1) // self.rpp

    def page_reads(self):
        return self._reads

    def reset_counters(self):
        self._reads = 0

    # 插桩：每层的项数与页数（自底向上，0 是最底层索引）
    def level_entries(self):
        return [len(lv) for lv in self._levels]

    def level_pages(self):
        return [(len(lv) + self.epp - 1) // self.epp for lv in self._levels]


# ---------------------------------------------------------------- demo.cpp 的数据：1000 条变长记录
def demo_records():
    return [(i * 10, "x" * (i % 7 + 1)) for i in range(1000)]


# ---------------------------------------------------------------- 批量装入（bplus_tree/modern.hpp bulk_load）
def page_sizes(total, per_page, min_fill):
    sizes = [min(per_page, total - start) for start in range(0, total, per_page)]
    if len(sizes) >= 2 and sizes[-1] < min_fill:
        both = sizes[-2] + sizes[-1]
        if both >= 2 * min_fill:
            sizes[-1] = min_fill
            sizes[-2] = both - min_fill
        else:
            sizes[-2] = both
            sizes.pop()
    return sizes


def bulk_load(order, keys, per_leaf):
    min_fill = (order + 1) // 2
    if order < 3 or not (min_fill <= per_leaf <= order):
        raise ValueError("bad page size")
    if any(keys[i - 1] >= keys[i] for i in range(1, len(keys))):
        raise ValueError("bulk_load needs strictly increasing keys")
    leaves, start = [], 0
    for count in page_sizes(len(keys), per_leaf, min_fill):
        leaves.append(keys[start:start + count])
        start += count
    fanouts, nodes = [], len(leaves)
    while nodes > 1:
        fanouts.append(page_sizes(nodes, order, min_fill))
        nodes = len(fanouts[-1])
    names = [[f"L{i}" for i in range(len(leaves))]]          # 插桩：给结点起名，供画面快照用
    names += [[f"N{li}_{j}" for j in range(len(f))] for li, f in enumerate(fanouts)]
    return bplusdata.BPlusTree.assemble(order, leaves, fanouts, names)


# ---------------------------------------------------------------- 补充计算：两级索引的容量、扇出
def two_level_capacity(block=4096, record=68, entry=8):
    per_data = block // record                  # 每块 60 条记录
    per_index = block // entry                  # 每块 512 项
    data_blocks = per_index * per_index          # 二级 1 块 → 512 个线性索引块 → 512² 个数据块
    return {"per_data": per_data, "per_index": per_index, "index_blocks": per_index,
            "data_blocks": data_blocks, "index_bytes": per_index * block, "records": data_blocks * per_data}


def fanout(block=4096, entry=16, header_entries=6):
    raw = block // entry                         # 256 项
    return {"raw": raw, "usable": raw - header_entries, "fanout": raw - header_entries + 1}


def film() -> dict:
    recs = demo_records()
    out = {}
    s = MultiLevelIndex(SPARSE, 4, 4)
    s.load(recs)
    s.reset_counters()
    hit = s.find(5000) is not None
    out["sparse4"] = {"data_pages": s.data_pages(), "entries": s.entries(), "levels": s.levels(),
                      "reads": s.page_reads(), "hit": hit, "trace": list(s.trace),
                      "level_entries": s.level_entries(), "level_pages": s.level_pages()}
    f = MultiLevelIndex(SPARSE, 4, 64)
    f.load(recs)
    f.reset_counters()
    f.find(5000)
    out["sparse64"] = {"levels": f.levels(), "reads": f.page_reads(), "trace": list(f.trace),
                       "level_entries": f.level_entries(), "level_pages": f.level_pages()}
    d = MultiLevelIndex(DENSE, 4, 64)
    d.load(recs)
    d.reset_counters()
    d.find(5005)
    miss, miss_trace = d.page_reads(), list(d.trace)
    d.reset_counters()
    d.find(5000)
    out["dense"] = {"levels": d.levels(), "miss": miss, "hit": d.page_reads(), "miss_trace": miss_trace,
                    "hit_trace": list(d.trace), "level_entries": d.level_entries()}
    # 稀疏索引查一个不存在的 5005：也要读满 4 页才知道没有
    s.reset_counters()
    s.find(5005)
    out["sparse_miss"] = s.page_reads()
    out["two"] = two_level_capacity()
    out["fan"] = fanout()
    t = bulk_load(3, [10, 20, 30, 50, 70, 90], 2)
    out["bulk"] = {"str": t.to_string(), "snap": t.snapshot()}
    return out


def demo_text() -> str:
    """与 C++ demo.cpp 同格式的输出。"""
    F = film()
    a, b, c = F["sparse4"], F["sparse64"], F["dense"]
    return "\n".join([
        f"稀疏 · 每页 4 项 : {a['data_pages']} 个数据页，{a['entries']} 个索引项，{a['levels']} 层，"
        f"查一次读 {a['reads']} 页（命中 {int(a['hit'])}）",
        f"稀疏 · 每页 64 项: {b['levels']} 层，查一次读 {b['reads']} 页",
        f"稠密 · {c['levels']} 层      : 查不到读 {c['miss']} 页，命中读 {c['hit']} 页——"
        "多出来的那一页就是数据页，索引里没有就不必去读"])


if __name__ == "__main__":
    print(demo_text())
    F = film()
    print(F["sparse4"]["level_entries"], F["sparse4"]["level_pages"], F["sparse4"]["trace"])
    print(F["sparse64"]["level_pages"], F["sparse64"]["trace"])
    print(F["dense"])
    print(F["sparse_miss"], F["two"], F["fan"], F["bulk"]["str"])
