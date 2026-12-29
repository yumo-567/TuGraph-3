"""P/R/F1 计算。"""


def compute_prf(pred, gold, match) -> dict:
    """pred/gold 为可迭代的元素序列(如 (normalized, type) 元组);match(a, b) -> bool。"""
    pred, gold = list(pred), list(gold)
    tp = 0
    matched = set()
    for p in pred:
        for j, g in enumerate(gold):
            if j not in matched and match(p, g):
                tp += 1
                matched.add(j)
                break
    fp = len(pred) - tp
    fn = len(gold) - tp
    p_score = tp / len(pred) if pred else 0.0
    r_score = tp / len(gold) if gold else 0.0
    f1 = 2 * p_score * r_score / (p_score + r_score) if (p_score + r_score) else 0.0
    return {"P": round(p_score, 4), "R": round(r_score, 4), "F1": round(f1, 4),
            "TP": tp, "FP": fp, "FN": fn}
