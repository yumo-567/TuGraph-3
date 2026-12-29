"""Text2Cypher 评价:evaluate(generator, testset, tugraph)。"""
from cypher_guard import is_readonly


def normalize_rows(rows: list[dict], question: str = "") -> list[dict]:
    """丢弃"查询主体列":所有行值相同、且该值出现在问题文本中的列。"""
    if not rows:
        return rows
    out = rows
    for k in list(rows[0].keys()):
        vals = {str(row.get(k)) for row in rows}
        if len(vals) == 1:
            v = vals.pop()
            if v and v in question:
                out = [{kk: vv for kk, vv in row.items() if kk != k} for row in out]
    return out


def result_key(rows: list[dict], question: str = "") -> tuple:
    """结果集 → 可哈希键:忽略列名与查询主体列,每行值排序后比较。"""
    rows = normalize_rows(rows, question)
    return tuple(sorted(tuple(sorted(str(v) for v in row.values())) for row in rows))


def evaluate(generator, testset: list[dict], tugraph, graph: str = "medical_2026") -> dict:
    """generator(question) -> str|None。返回 {executable_rate, correct_rate, per_question}。"""
    per = []
    n_exec, n_correct = 0, 0
    for item in testset:
        question = item["question"]
        golden = item["golden_cypher"]
        row = {"question": question, "executable": False, "correct": False,
               "generated": None, "error": ""}
        cypher = None
        try:
            cypher = generator(question)
        except Exception as e:
            row["error"] = f"生成失败: {e}"
        row["generated"] = cypher
        if not cypher or not is_readonly(cypher):
            per.append(row)
            continue
        try:
            gen_rows = tugraph.cypher(graph, cypher)
            gold_rows = tugraph.cypher(graph, golden)
            row["executable"] = True
            n_exec += 1
            if result_key(gen_rows, question) == result_key(gold_rows, question):
                row["correct"] = True
                n_correct += 1
        except Exception as e:
            row["error"] = f"执行失败: {e}"
        per.append(row)
    total = len(testset)
    return {
        "executable_rate": round(n_exec / total, 4) if total else 0.0,
        "correct_rate": round(n_correct / total, 4) if total else 0.0,
        "per_question": per,
    }
