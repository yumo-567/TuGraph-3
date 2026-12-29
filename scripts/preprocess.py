"""预处理入口:清洗样本数据并输出 outputs/qa_clean.csv。"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from data_io import clean_qa, dedupe, load_qa_csv, write_csv  # noqa: E402

SRC = os.path.join(os.path.dirname(__file__), "..", "data", "qa_sample_1500.csv")
OUT = os.path.join(os.path.dirname(__file__), "..", "outputs", "qa_clean.csv")

if __name__ == "__main__":
    qas = load_qa_csv(SRC)
    cleaned = [q for q in (clean_qa(x) for x in qas) if q is not None]
    cleaned = dedupe(cleaned)
    rows = [[q["qa_id"], q["department"], q["title"], q["ask"], q["answer"]] for q in cleaned]
    write_csv(OUT, ["qa_id", "department", "title", "ask", "answer"], rows)
    print(f"输入 {len(qas)} 输出 {len(cleaned)}")
