"""位图索引片的数据：教材 dsa-modernization `code/ch11/bitmap_index/modern.hpp`（BitmapIndex、run_length_encode、
SignatureFile）逐函数翻成 Python 并插桩。画面与旁白里的每个数字都从这里来；test_bitmap.py 拿 C++ demo 的输出
逐行对拍、用 Python 集合独立重算与或非、检查签名无假阴性。

注意：同目录的 modern.py 里签名散列与 C++ 不同（按 Unicode 码点、位号取 (h + 17i) mod 64）；C++ 版按 UTF-8 字节做
FNV，位号取 h mod 64 再 h /= 64。demo 的输出出自 C++，这里照 C++ 写。
"""
from __future__ import annotations

W = 64
MASK = (1 << W) - 1


class BitmapIndex:
    def __init__(self):
        self.maps: dict[str, list[int]] = {}
        self.count = 0
        self.ops = 0

    def words_per_map(self) -> int:
        return (self.count + W - 1) // W

    def add_record(self, value: str):
        word, bit = divmod(self.count, W)
        for bits in self.maps.values():
            while len(bits) <= word:
                bits.append(0)
        bits = self.maps.setdefault(value, [0] * (word + 1))
        while len(bits) <= word:
            bits.append(0)
        bits[word] |= 1 << bit
        self.count += 1

    def bitmap(self, value: str) -> list[int]:
        return list(self.maps.get(value, [0] * self.words_per_map()))

    def select(self, value):
        return self.records(self.bitmap(value))

    # >>> bitmap-ops：与、或是逐字运算；非要逐字取反后掩掉尾部
    def select_and(self, a, b):
        return self.combine(a, b, lambda x, y: x & y)

    def select_or(self, a, b):
        return self.combine(a, b, lambda x, y: x | y)

    def select_not(self, value, mask=True):
        bits = []
        for w in self.bitmap(value):
            bits.append(~w & MASK)
            self.ops += 1
        if mask:
            self.mask_tail(bits)
        return self.records(bits)

    def combine(self, a, b, op):
        left, right = self.bitmap(a), self.bitmap(b)
        out = []
        for x, y in zip(left, right):
            out.append(op(x, y))
            self.ops += 1
        return self.records(out)

    def mask_tail(self, bits):
        """最后一个字里超出记录数的那些位必须清掉。"""
        used = self.count % W
        if bits and used:
            bits[-1] &= (1 << used) - 1

    @staticmethod
    def records(bits):
        return [w * W + b for w, v in enumerate(bits) for b in range(W) if v >> b & 1]

    def distinct_values(self):
        return len(self.maps)

    def words(self):
        return len(self.maps) * self.words_per_map()


def run_length_encode(bits: list[int]) -> list[int]:
    """字级游程：每段输出（重复次数, 字值）两个字。"""
    out, i = [], 0
    while i < len(bits):
        run = 1
        while i + run < len(bits) and bits[i + run] == bits[i]:
            run += 1
        out += [run, bits[i]]
        i += run
    return out


def run_length_decode(enc: list[int]) -> list[int]:
    if len(enc) % 2:
        raise ValueError("encoded stream must be pairs")
    out = []
    for i in range(0, len(enc), 2):
        out += [enc[i + 1]] * enc[i]
    return out


class SignatureFile:
    def __init__(self, bits_per_term=2):
        if not 1 <= bits_per_term <= 8:
            raise ValueError("bits_per_term out of range")
        self.k = bits_per_term
        self.docs: list[int] = []
        self.sigs: list[int] = []

    def term_bits(self, term: str) -> int:
        h = 1469598103934665603
        for c in term.encode("utf-8"):           # C++ 按字节散列
            h ^= c
            h = (h * 1099511628211) & MASK
        bits = 0
        for _ in range(self.k):
            bits |= 1 << (h % 64)
            h //= 64
        return bits

    def signature_of(self, terms) -> int:
        s = 0
        for t in terms:
            s |= self.term_bits(t)
        return s

    def add(self, doc, terms):
        self.docs.append(doc)
        self.sigs.append(self.signature_of(terms))

    def candidates(self, terms):
        wanted = self.signature_of(terms)
        return [d for d, s in zip(self.docs, self.sigs) if s & wanted == wanted]


# ---------------------------------------------------------------- 原书销售记录（课件 P56–P58）
STATE = ["NY", "AL", "NY", "AK", "NY", "AK"]
CLASS = ["A", "A", "B", "A", "A", "B"]


def vec(col, v):
    return [1 if x == v else 0 for x in col]


def film() -> dict:
    out = {}
    # 销售记录：一个数据域 = 一组位向量
    out["state_vals"] = sorted(set(STATE))
    out["state_vecs"] = {v: vec(STATE, v) for v in out["state_vals"]}
    out["class_vecs"] = {v: vec(CLASS, v) for v in ("A", "B")}
    st = BitmapIndex()
    cl = BitmapIndex()
    for s, c in zip(STATE, CLASS):
        st.add_record(s)
        cl.add_record(c)
    ny, a = st.bitmap("NY")[0], cl.bitmap("A")[0]
    out["ny_and_a"] = [r for r in range(6) if (ny & a) >> r & 1]        # 0 起算
    out["ny_or_a"] = [r for r in range(6) if (ny | a) >> r & 1]
    out["not_nomask_extra"] = 64 - 6
    # 200 条记录的是否及格（demo 第一段）
    idx = BitmapIndex()
    for i in range(200):
        idx.add_record("及格" if i % 3 == 0 else "不及格")
    idx.ops = 0
    passed = idx.select("及格")
    failed = idx.select_not("及格")
    raw = idx.records([~w & MASK for w in idx.bitmap("及格")])
    out["pass"] = {"distinct": idx.distinct_values(), "words": idx.words(), "per_map": idx.words_per_map(),
                   "passed": len(passed), "failed": len(failed), "ops": idx.ops, "tail_used": idx.count % W,
                   "unmasked_failed": len(raw), "phantom": len(raw) - len(failed)}
    # 稀疏位图与游程（demo 第二段）
    sp = BitmapIndex()
    for i in range(1000):
        sp.add_record("命中" if i < 3 else "其他")
    bits = sp.bitmap("命中")
    enc = run_length_encode(bits)
    out["rle"] = {"words": len(bits), "encoded": len(enc), "pairs": [(enc[i], enc[i + 1]) for i in range(0, len(enc), 2)]}
    alt = [0xAAAAAAAAAAAAAAAA if i % 2 == 0 else 0x5555555555555555 for i in range(16)]
    out["rle_alt"] = {"words": len(alt), "encoded": len(run_length_encode(alt))}
    # 签名（demo 第三段）
    sig = SignatureFile(2)
    sig.add(1, ["数据", "结构"])
    sig.add(2, ["算法", "分析"])
    out["sig_demo"] = {"cands": sig.candidates(["数据"]),
                       "bits": {t: [b for b in range(64) if sig.term_bits(t) >> b & 1]
                                for t in ("数据", "结构", "算法", "分析")}}
    # 签名饱和：200 篇、每篇 20 个词（教材 test.cpp 的语料）
    sat = SignatureFile(2)
    corpus = []
    for d in range(200):
        terms = [f"w{(d * 11 + t * 3) % 60}" for t in range(20)]
        corpus.append(terms)
        sat.add(d, terms)
    cands = sat.candidates(["w7"])
    truth = [d for d in range(200) if "w7" in corpus[d]]
    out["sat"] = {"cands": len(cands), "truth": len(truth), "fp": len(set(cands) - set(truth)),
                  "fn": len(set(truth) - set(cands)),
                  "density": round(sum(bin(s).count("1") for s in sat.sigs) / len(sat.sigs), 1)}
    out["space_kib"] = 1_000_000 / 8 / 1024
    return out


DEMO = """200 条记录，{distinct} 个取值，位图共 {words} 个机器字
及格 {passed} 条，不及格 {failed} 条；取反只做了 {ops} 次字运算
稀疏位图 {rw} 个字 → 游程压缩后 {re} 个字
签名粗筛「数据」的候选文档数：{sc}（仍需回原文确认）"""


def demo_text(F=None) -> str:
    F = F or film()
    p = F["pass"]
    return DEMO.format(distinct=p["distinct"], words=p["words"], passed=p["passed"], failed=p["failed"],
                       ops=p["ops"], rw=F["rle"]["words"], re=F["rle"]["encoded"], sc=len(F["sig_demo"]["cands"]))


if __name__ == "__main__":
    F = film()
    print(demo_text(F))
    for k, v in F.items():
        print(k, v)
