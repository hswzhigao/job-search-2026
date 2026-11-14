import json
import os


class Settings:
    """从环境变量读配置；测试可在 import 前注入 env。"""

    def __init__(self, env=None):
        env = env if env is not None else os.environ
        self.database_url = env.get("DATABASE_URL", "sqlite:///./selftest.db")
        self.app_token = env.get("APP_TOKEN", "test-token")
        self.sync_dir = env.get("SYNC_DIR", "")
        self.llm_providers = self._parse_providers(env.get("LLM_PROVIDERS", "[]"))

    @staticmethod
    def _parse_providers(raw: str) -> list[dict]:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            raise RuntimeError("LLM_PROVIDERS 不是合法 JSON") from e
        out = []
        for p in data:
            for field in ("name", "base_url", "model"):
                if not p.get(field):
                    raise RuntimeError(f"LLM provider 缺少字段 {field}: {p!r}")
            out.append(p)
        return out

    def provider(self, name: str) -> dict:
        for p in self.llm_providers:
            if p["name"] == name:
                return p
        raise ValueError(f"未配置的模型 provider: {name}")


settings = Settings()
