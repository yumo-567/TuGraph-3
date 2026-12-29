ENTITY_TYPES = ["Disease", "Symptom", "Drug", "Exam"]

NER_SYSTEM = """你是医学实体抽取助手。任务:从给定的医患问答文本中识别四类医学实体。
实体类型仅限:Disease(疾病)、Symptom(症状)、Drug(药物)、Exam(检查)。
硬性规则:
1. 仅抽取原文明确提及的实体,不得根据医学常识补充;
2. 原文没有实体时返回空数组;
3. normalized 优先取医学同义规范名(如"测量血压"→"血压测定"),无规范名时与 text 相同。
输出格式以用户消息中的具体要求为准(单条输入输出 {"entities":[...]},批量输入输出 {"results":[[...],...]})。"""

RE_SYSTEM = """你是医学关系抽取助手。任务:判断给定的医患问答文本中,已识别实体之间是否存在明确关系。
允许的关系类型仅限:HAS_SYMPTOM(疾病有症状)、USES_DRUG(疾病用药物)、RECOMMENDS_EXAM(建议检查,情境性)、BELONGS_TO(疾病属科室)、COMPLICATES(疾病并发/伴随另一疾病)。
硬性规则:
1. 只输出原文明确支持的关系,禁止仅凭共现或医学常识建立关系;
2. 输出 JSON 对象,格式 {"relations": [{"head": 头实体规范名, "head_type": 类型, "rel": 关系, "tail": 尾实体规范名, "tail_type": 类型, "evidence": 支持该关系的原句, "scope": "case_specific"}, ...]};
3. "建议做检查"这类情境性表达一律标注 scope=case_specific,不得视为普遍医学事实;
4. 没有明确关系时返回 {"relations": []}。"""


def build_ner_batch_user(texts: list[str]) -> str:
    body = "\n\n".join(f"[{i + 1}] {t}" for i, t in enumerate(texts))
    return (f"请对下面每条编号的问答文本分别抽取实体,输出 JSON 对象,"
            f'格式 {{"results": [[{{"text","type","normalized"}},...], ...]}},'
            f"results 数组与输入编号一一对应:\n\n{body}")


def build_re_batch_user(items: list[str]) -> str:
    body = "\n\n".join(f"[{i + 1}] {t}" for i, t in enumerate(items))
    return (f"请对下面每条编号的内容分别抽取关系,输出 JSON 对象,"
            f'格式 {{"results": [[{{"head","head_type","rel","tail","tail_type","evidence","scope"}},...], ...]}},'
            f"results 数组与输入编号一一对应:\n\n{body}")
