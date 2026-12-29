"""Text2Cypher 闭环验证。"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from cypher_guard import is_readonly  # noqa: E402
from llm_client import make_client_from_env  # noqa: E402
from llm_t2c import generate_cypher_llm  # noqa: E402
from prompt_builder import NODE_LABELS, REL_LABELS, build_schema_text  # noqa: E402
from tugraph_rest import TuGraphREST  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--question", default="癫痫可以做哪些检查?")
    args = ap.parse_args()

    from llm_client import load_env
    env = load_env(os.path.join(ROOT, ".env"))
    client = make_client_from_env(os.path.join(ROOT, ".env"))
    schema_text = build_schema_text(NODE_LABELS, REL_LABELS)

    cypher = ""
    for attempt in (1, 2):
        try:
            cypher = generate_cypher_llm(args.question, schema_text, client)
            cypher = cypher.strip().strip("`")
            if cypher.startswith("cypher"):
                cypher = cypher[len("cypher"):].strip()
            print(f"[尝试{attempt}] 生成的 Cypher: {cypher}")
            if cypher and is_readonly(cypher):
                break
            print("  守卫未通过,重试")
        except Exception as e:
            print(f"  调用失败: {e},重试")
    assert cypher and is_readonly(cypher), "生成失败或非只读"

    r = TuGraphREST(env.get("TUGRAPH_BASE_URL", "http://127.0.0.1:7070"),
                    env.get("TUGRAPH_USER", "admin"),
                    env.get("TUGRAPH_PASSWORD", ""))
    r.login()
    rows = r.cypher("medical_2026", cypher)
    print(f"执行结果({len(rows)} 行):")
    for row in rows[:5]:
        print(" ", row)
    print("SMOKE T2C OK")


if __name__ == "__main__":
    main()
