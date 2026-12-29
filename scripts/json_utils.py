import json
import re


def robust_parse(text):
    """从任意文本中提取首个平衡的 JSON 对象或数组并解析;失败返回 None。"""
    if not isinstance(text, str) or not text.strip():
        return None
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*", "", t)
    t = re.sub(r"\s*```$", "", t)
    # 按最先出现的括号决定先解析哪种
    pairs = []
    first_brace, first_bracket = t.find("{"), t.find("[")
    if first_bracket != -1 and (first_brace == -1 or first_bracket < first_brace):
        pairs.append(("[", "]"))
        if first_brace != -1:
            pairs.append(("{", "}"))
    else:
        pairs.append(("{", "}"))
        if first_bracket != -1:
            pairs.append(("[", "]"))
    for open_c, close_c in pairs:
        start = t.find(open_c)
        if start == -1:
            continue
        depth = 0
        in_str = False
        esc = False
        for i in range(start, len(t)):
            c = t[i]
            if in_str:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    in_str = False
                continue
            if c == '"':
                in_str = True
            elif c == open_c:
                depth += 1
            elif c == close_c:
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(t[start:i + 1])
                    except json.JSONDecodeError:
                        return None
        return None
    return None
