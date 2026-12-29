"""Task 16:对比实验(批量 T2C 生成,≤45 次 LLM 调用)。"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from dictionary import load_dicts  # noqa: E402
from eval_t2c import evaluate  # noqa: E402
from json_utils import robust_parse  # noqa: E402
from llm_client import make_client_from_env  # noqa: E402
from prompt_builder import NODE_LABELS, REL_LABELS, build_schema_text  # noqa: E402
from rule_cypher import generate_cypher  # noqa: E402
from tugraph_rest import TuGraphREST  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
GRAPH = "medical_2026"

T2C_BATCH_SYSTEM = """你是 Text2Cypher 生成助手。对每条编号问题分别生成一条 Cypher 查询语句。
规则:只输出一条 Cypher,不加解释;只能用只读子句(MATCH/RETURN/WHERE/LIMIT/ORDER BY);实体用 name 属性精确匹配;无法回答时输出 NOT_ANSWERABLE。
输出 JSON 对象:{"results": ["cypher1", "cypher2", ...]},results 与输入编号一一对应。"""


def gen_llm_batch(questions: list[str], schema_text: str, client, n_per_call: int = 10) -> dict[str, str]:
    """批量生成 Cypher,返回 {question: cypher}。"""
    out = {}
    for i in range(0, len(questions), n_per_call):
        chunk = questions[i:i + n_per_call]
        body = "\n\n".join(f"[{j + 1}] {q}" for j, q in enumerate(chunk))
        sys_prompt = T2C_BATCH_SYSTEM + (f"\n图数据库 Schema:\n{schema_text}" if schema_text else "")
        raw = client.chat([
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": body},
        ], json_mode=True)
        obj = robust_parse(raw)
        if not isinstance(obj, dict) or not isinstance(obj.get("results"), list):
            # 解析失败,重试一次
            raw = client.chat([
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": body + "\n\n注意:只输出 JSON 对象,不要任何其他文字。"},
            ], json_mode=True)
            obj = robust_parse(raw)
        if not isinstance(obj, dict) or not isinstance(obj.get("results"), list):
            continue
        for j, c in enumerate(obj["results"]):
            if j < len(chunk) and isinstance(c, str):
                out[chunk[j]] = c.strip().strip("`")
    return out


def load_testset(path: str) -> list[dict]:
    import csv
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [dict(question=r["question"].strip(), golden_cypher=r["golden_cypher"].strip(),
                     category=(r.get("category") or "").strip())
                for r in csv.DictReader(f)]


def main():
    from llm_client import load_env
    env = load_env(os.path.join(ROOT, ".env"))
    client = make_client_from_env(os.path.join(ROOT, ".env"))
    dicts = load_dicts(os.path.join(ROOT, "data", "dicts"))
    schema_text = build_schema_text(NODE_LABELS, REL_LABELS)

    r = TuGraphREST(env.get("TUGRAPH_BASE_URL"), env.get("TUGRAPH_USER"), env.get("TUGRAPH_PASSWORD"))
    r.login()

    testset = load_testset(os.path.join(ROOT, "outputs", "testset_150_final.csv"))
    questions = [t["question"] for t in testset]
    print(f"测试集 {len(testset)} 条", flush=True)

    # ①规则
    result_rule = evaluate(lambda q: generate_cypher(q, dicts), testset, r, GRAPH)
    print(f"规则模板: 可执行率 {result_rule['executable_rate']:.2%} "
          f"正确率 {result_rule['correct_rate']:.2%}", flush=True)

    # ②LLM+Schema(批量)
    pre_schema = gen_llm_batch(questions, schema_text, client)
    result_llm = evaluate(lambda q: pre_schema.get(q), testset, r, GRAPH)
    print(f"LLM+Schema: 可执行率 {result_llm['executable_rate']:.2%} "
          f"正确率 {result_llm['correct_rate']:.2%}", flush=True)

    # ③LLM-Schema(消融,批量)
    pre_noschema = gen_llm_batch(questions, "", client)
    result_noschema = evaluate(lambda q: pre_noschema.get(q), testset, r, GRAPH)
    print(f"LLM-Schema(消融): 可执行率 {result_noschema['executable_rate']:.2%} "
          f"正确率 {result_noschema['correct_rate']:.2%}", flush=True)

    # ④LLM+Schema 复现(批量)
    pre_repro = gen_llm_batch(questions, schema_text, client)
    result_repro = evaluate(lambda q: pre_repro.get(q), testset, r, GRAPH)
    print(f"LLM+Schema(复现): 可执行率 {result_repro['executable_rate']:.2%} "
          f"正确率 {result_repro['correct_rate']:.2%}", flush=True)

    lines = [f"Text2Cypher 对比实验(测试集 {len(testset)} 条)\n",
             f"规则模板: 可执行率 {result_rule['executable_rate']:.2%} 正确率 {result_rule['correct_rate']:.2%}",
             f"LLM+Schema: 可执行率 {result_llm['executable_rate']:.2%} 正确率 {result_llm['correct_rate']:.2%}",
             f"LLM-Schema(消融): 可执行率 {result_noschema['executable_rate']:.2%} 正确率 {result_noschema['correct_rate']:.2%}",
             f"LLM+Schema(复现): 可执行率 {result_repro['executable_rate']:.2%} 正确率 {result_repro['correct_rate']:.2%}"]
    out = os.path.join(ROOT, "outputs", "experiment_results.txt")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"-> {out}")


if __name__ == "__main__":
    main()
