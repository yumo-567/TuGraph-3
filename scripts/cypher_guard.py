"""只读 Cypher 守卫。"""
import re

BANNED = re.compile(
    r"\b(CREATE|DELETE|SET|REMOVE|MERGE|DROP|ALTER)([A-Za-z]|\b)"
    r"|(\b(ADD|REBUILD)INDEX\b)|(\bCHANGEPASSWORD\b)|(\bALTERLABEL\w*)",
    re.IGNORECASE)
MULTI = re.compile(r";\s*\S")  # 分号后仍有内容即多语句


def is_readonly(script: str) -> bool:
    """仅允许单条、无注释、无写关键词的查询语句。"""
    if not isinstance(script, str) or not script.strip():
        return True
    if "//" in script or "/*" in script or "*/" in script:
        return False
    if MULTI.search(script):
        return False
    if BANNED.search(script):
        return False
    return True
