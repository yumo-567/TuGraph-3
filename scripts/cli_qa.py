"""交互式问答 CLI。"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from cypher_guard import is_readonly  # noqa: E402
from dictionary import load_dicts  # noqa: E402
from llm_client import make_client_from_env  # noqa: E402
from llm_t2c import generate_cypher_llm  # noqa: E402
from nl_gen import results_to_nl  # noqa: E402
from prompt_builder import NODE_LABELS, REL_LABELS, build_schema_text  # noqa: E402
from rule_cypher import generate_cypher  # noqa: E402
from tugraph_rest import TuGraphREST  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
GRAPH = "medical_2026"


def ask_once(question, r, client, dicts, schema_text):
    cypher = generate_cypher(question, dicts)
    method = "规则"
    if not cypher:
        cypher = generate_cypher_llm(question, schema_text, client)
        method = "LLM"
        cypher = cypher.strip().strip("`").replace("```", "")
    if not cypher or not is_readonly(cypher):
        print("当前图谱无法回答:未生成可执行的只读查询。")
        return
    try:
        rows = r.cypher(GRAPH, cypher)
    except Exception as e:
        print(f"当前图谱无法回答(执行失败): {e}")
        return
    print(f"[{method}] Cypher: {cypher}")
    if not rows:
        print("查询到 0 条记录。")
    else:
        print(f"查询到 {len(rows)} 条记录:")
        for i, row in enumerate(rows[:10], 1):
            print(f"  {i}. " + "  ".join(f"{k}={v}" for k, v in row.items()))
    answer = results_to_nl(question, cypher, rows, client)
    print(f"回答: {answer}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--question", default="", help="非交互模式:处理单个问题后退出")
    args = ap.parse_args()

    from llm_client import load_env
    env = load_env(os.path.join(ROOT, ".env"))
    client = make_client_from_env(os.path.join(ROOT, ".env"))
    dicts = load_dicts(os.path.join(ROOT, "data", "dicts"))
    schema_text = build_schema_text(NODE_LABELS, REL_LABELS)

    r = TuGraphREST(env.get("TUGRAPH_BASE_URL", "http://127.0.0.1:7070"),
                    env.get("TUGRAPH_USER", "admin"),
                    env.get("TUGRAPH_PASSWORD", ""))
    r.login()

    if args.question:
        print("===== 医学知识图谱问答系统 =====")
        print("请输入问题(输入 exit 退出)")
        print(f"问题> {args.question}")
        ask_once(args.question, r, client, dicts, schema_text)
        return

    print("===== 医学知识图谱问答系统 =====")
    print("请输入问题(输入 exit 退出)")
    while True:
        try:
            question = input("问题> ").strip()
        except EOFError:
            break
        if question in ("exit", "quit", ""):
            print("问答结束。")
            break
        ask_once(question, r, client, dicts, schema_text)


if __name__ == "__main__":
    main()
