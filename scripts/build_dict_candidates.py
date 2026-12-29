"""统计 n-gram 频率,辅助构建词典。"""
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(__file__))
from data_io import load_qa_csv  # noqa: E402

SRC = os.path.join(os.path.dirname(__file__), "..", "outputs", "qa_clean.csv")
OUT = os.path.join(os.path.dirname(__file__), "..", "outputs", "dict_candidates.txt")

# 种子词表,用于占位替换
SEEDS = {
    "Disease": ["高血压", "糖尿病", "冠心病", "乙肝", "脂肪肝", "胃溃疡", "癫痫", "肝硬化", "脑梗", "心梗", "肺炎", "哮喘"],
    "Symptom": ["头晕", "头痛", "发热", "咳嗽", "乏力", "恶心", "呕吐", "失眠", "多饮", "多尿", "腹痛", "胸闷"],
    "Drug": ["阿司匹林", "二甲双胍", "胰岛素", "青霉素", "降压药", "抗生素", "奥美拉唑", "硝苯地平"],
    "Exam": ["血常规", "CT", "核磁共振", "B超", "胃镜", "心电图", "肝功能", "血糖", "血压测定"],
}

RE_HAN = re.compile(r"[\u4e00-\u9fa5A-Za-z0-9]{2,4}")


def main():
    qas = load_qa_csv(SRC)
    texts = []
    for qa in qas:
        # 种子词替换为 §,过滤已覆盖片段
        t = qa["ask"] + qa["answer"] + qa["title"]
        for seed in sum(SEEDS.values(), []):
            t = t.replace(seed, "§")
        texts.append(t)

    c = Counter()
    for t in texts:
        for m in RE_HAN.findall(t):
            if "§" not in m:
                c[m] += 1

    with open(OUT, "w", encoding="utf-8") as f:
        for gram, n in c.most_common(400):
            f.write(f"{gram}\t{n}\n")
    print(f"候选 {len(c)} 个 -> {OUT}")


if __name__ == "__main__":
    main()
