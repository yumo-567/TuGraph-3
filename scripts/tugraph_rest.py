"""TuGraph REST 客户端:登录、建图、Cypher 执行。"""
import requests


class TuGraphError(Exception):
    pass


class TuGraphREST:
    def __init__(self, base_url: str, username: str, password: str):
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        self._token = ""

    def _headers(self):
        return {"Authorization": f"Bearer {self._token}",
                "Content-Type": "application/json",
                "Accept": "application/json"}

    def login(self) -> str:
        r = requests.post(f"{self.base_url}/login",
                          headers={"Content-Type": "application/json"},
                          json={"user": self.username, "password": self.password},
                          timeout=60)
        if r.status_code != 200:
            raise TuGraphError(f"login HTTP {r.status_code}: {r.text[:300]}")
        data = r.json()
        if isinstance(data, str):
            token = data
        elif isinstance(data, dict):
            token = data.get("jwt") or data.get("authorization") or data.get("token") or ""
        else:
            token = ""
        self._token = token
        return token

    def create_graph(self, name: str, description: str = "实验3-医疗知识图谱") -> None:
        """POST /db 创建子图;已存在则忽略。"""
        r = requests.post(f"{self.base_url}/db", headers=self._headers(),
                          json={"name": name,
                                "config": {"max_size_GB": 1024,
                                           "description": description}},
                          timeout=60)
        if r.status_code == 200:
            return
        text = r.text or ""
        if "exist" in text or "已存在" in text:
            return
        raise TuGraphError(f"create graph HTTP {r.status_code}: {text[:300]}")

    def cypher(self, graph: str, script: str, parameters: dict | None = None) -> list[dict]:
        """POST /cypher 执行语句,返回行字典列表(列名 → 值)。写操作返回 []。"""
        payload = {"graph": graph, "script": script}
        if parameters:
            payload["parameters"] = parameters
        r = requests.post(f"{self.base_url}/cypher", headers=self._headers(),
                          json=payload, timeout=300)
        if r.status_code != 200:
            raise TuGraphError(f"cypher HTTP {r.status_code}: {r.text[:300]}")
        data = r.json()
        if isinstance(data, list):
            parts = data
        elif isinstance(data, dict):
            # {"elapsed":..., "header":[...], "result":[[...]]} 形状
            header = data.get("header") or []
            result = data.get("result") or []
            names = [h.get("name") if isinstance(h, dict) else str(h) for h in header]
            if not names:
                return []
            return [dict(zip(names, row)) for row in result]
        else:
            parts = []
        rows = []
        for part in parts:
            if not isinstance(part, dict):
                continue
            header = part.get("header") or part.get("columns") or []
            names = [h.get("name") if isinstance(h, dict) else str(h) for h in header]
            for result_row in part.get("result") or part.get("rows") or []:
                if names and len(names) == len(result_row):
                    rows.append(dict(zip(names, result_row)))
                else:
                    rows.append({"value": result_row})
        return rows

    def list_graphs(self) -> list[str]:
        r = requests.get(f"{self.base_url}/db", headers=self._headers(), timeout=60)
        if r.status_code != 200:
            raise TuGraphError(f"list graphs HTTP {r.status_code}: {r.text[:300]}")
        data = r.json()
        if isinstance(data, dict):
            return list(data.keys())
        return []
