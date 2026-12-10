"""倒排索引片的数据：教材 dsa-modernization `code/ch11/inverted_index/modern.py` 原样搬来，intersect / difference
各加一份插桩版（记下双指针的每一步），短语查询另记每篇文档里各词的位置。

test_invidx.py 拿 C++ demo（inverted_index/demo.cpp）的输出逐行对拍、用 Python 集合运算与暴力子串匹配对撞，
并检查旁白稿里写死的数。
"""
from __future__ import annotations


# >>> inverted-intersect
def intersect(left, right):
    out = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] < right[j]:
            i += 1
        elif right[j] < left[i]:
            j += 1
        else:
            out.append(left[i])
            i += 1
            j += 1
    return out


def unite(left, right):
    out = []
    i = j = 0
    while i < len(left) or j < len(right):
        if j == len(right) or (i < len(left) and left[i] < right[j]):
            value = left[i]
            i += 1
        elif i == len(left) or right[j] < left[i]:
            value = right[j]
            j += 1
        else:
            value = left[i]
            i += 1
            j += 1
        if not out or out[-1] != value:
            out.append(value)
    return out


def difference(left, right):
    out = []
    j = 0
    for value in left:
        while j < len(right) and right[j] < value:
            j += 1
        if j == len(right) or right[j] != value:
            out.append(value)
    return out
# <<< inverted-intersect


class InvertedIndex:
    def __init__(self):
        self._terms = {}
        self._documents = []

    def add_document(self, doc_id, terms):
        if self._documents and doc_id <= self._documents[-1]:
            raise ValueError("document ids must strictly increase")
        self._documents.append(doc_id)
        for position, term in enumerate(terms):
            posting = self._terms.setdefault(term, [[], []])
            if not posting[0] or posting[0][-1] != doc_id:
                posting[0].append(doc_id)
                posting[1].append([])
            posting[1][-1].append(position)

    def postings(self, term):
        return list(self._terms.get(term, [[], []])[0])

    def and_query(self, terms):
        result = self.postings(terms[0]) if terms else []
        for term in terms[1:]:
            result = intersect(result, self.postings(term))
        return result

    def or_query(self, terms):
        result = []
        for term in terms:
            result = unite(result, self.postings(term))
        return result

    def not_query(self, term):
        return difference(self._documents, self.postings(term))

    def phrase_query(self, terms):
        result = []
        for doc in self.and_query(terms):
            starts = self._positions(terms[0], doc)
            if any(all(start + step in self._positions(term, doc) for step, term in enumerate(terms[1:], 1))
                   for start in starts):
                result.append(doc)
        return result

    def _positions(self, term, doc):
        posting = self._terms.get(term, [[], []])
        for i, value in enumerate(posting[0]):
            if value == doc:
                return posting[1][i]
        return []

    def document_count(self):
        return len(self._documents)

    def term_count(self):
        return len(self._terms)

    def postings_size(self):
        return sum(len(value[0]) for value in self._terms.values())

    # 插桩：正文倒排表（词 → [(文档, 次数, 位置)]）
    def table(self):
        return {t: [(d, len(p), list(p)) for d, p in zip(v[0], v[1])] for t, v in self._terms.items()}


# ---------------------------------------------------------------- 插桩版：记下双指针每一步
def intersect_steps(left, right):
    """返回 [(i, j, 动作)]，动作 ∈ {"out", "i", "j"}，以及结果。逐句对应 intersect。"""
    steps, out = [], []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] < right[j]:
            steps.append((i, j, "i"))
            i += 1
        elif right[j] < left[i]:
            steps.append((i, j, "j"))
            j += 1
        else:
            steps.append((i, j, "out"))
            out.append(left[i])
            i += 1
            j += 1
    steps.append((i, j, "end"))
    return steps, out


def nested_compares(left, right):
    """反面写法：对 left 的每个文档号都从头扫一遍 right。返回比较次数。"""
    return len(left) * len(right)


def difference_steps(left, right):
    steps, out, j = [], [], 0
    for value in left:
        while j < len(right) and right[j] < value:
            j += 1
        keep = j == len(right) or right[j] != value
        steps.append((value, j, keep))
        if keep:
            out.append(value)
    return steps, out


# ---------------------------------------------------------------- demo.cpp 的数据
def staff_index():
    idx = InvertedIndex()
    idx.add_document(310, ["计算机系", "英语专长"])
    idx.add_document(330, ["计算机系"])
    idx.add_document(341, ["计算机系"])
    idx.add_document(421, ["英语专长"])
    return idx


DOCS = {1: ["the", "quick", "brown", "fox"], 2: ["the", "brown", "quick", "fox"]}


def text_index():
    idx = InvertedIndex()
    for d, words in DOCS.items():
        idx.add_document(d, words)
    return idx


def film() -> dict:
    s = staff_index()
    cs, en = s.postings("计算机系"), s.postings("英语专长")
    steps, inter = intersect_steps(cs, en)
    dsteps, notres = difference_steps(s._documents, en)
    t = text_index()
    return {
        "cs": cs, "en": en, "and": s.and_query(["计算机系", "英语专长"]),
        "or": s.or_query(["计算机系", "英语专长"]), "not": s.not_query("英语专长"),
        "all": list(s._documents),
        "steps": steps, "inter": inter, "dsteps": dsteps,
        "text_table": t.table(), "text_and": t.and_query(["quick", "brown"]),
        "phrase": t.phrase_query(["quick", "brown"]),
        "lens": (10, 1000, 100000), "nested": nested_compares(cs, en),
    }


def demo_text() -> str:
    F = film()

    def show(label, docs):
        return f"{label}:" + "".join(f" {d:04d}" for d in docs)
    return "\n".join([
        show("计算机系          ", F["cs"]), show("英语专长          ", F["en"]),
        show("计算机系且擅长英语", F["and"]), show("计算机系或擅长英语", F["or"]),
        show("不擅长英语        ", F["not"]),
        show("含 quick 与 brown ", F["text_and"]), show("短语 quick brown  ", F["phrase"])])


if __name__ == "__main__":
    print(demo_text())
    F = film()
    print(F["steps"], F["dsteps"])
    print(F["text_table"])
