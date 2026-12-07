import json
import re

import httpx

from . import prompts


class LLMError(RuntimeError):
    pass


def chat(provider: dict, system: str, user: str, timeout: float = 60.0) -> str:
    url = provider["base_url"].rstrip("/") + "/chat/completions"
    payload = {
        "model": provider["model"],
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0.2,
        "stream": False,
    }
    headers = {"Authorization": f"Bearer {provider['api_key']}"}
    last_err: Exception | None = None
    transport = provider.get("transport")
    for _ in range(2):
        try:
            if transport is None:
                resp = httpx.post(url, json=payload, headers=headers, timeout=timeout)
            else:
                resp = transport(url, payload, headers, timeout)
            resp.raise_for_status()
            text = resp.json()["choices"][0]["message"]["content"]
            if not isinstance(text, str):
                raise LLMError("模型未返回文本。")
            return text
        except (httpx.HTTPError, LLMError, ValueError, KeyError, IndexError, TypeError) as e:
            last_err = e
    raise LLMError(f"llm call failed after retry: {last_err}")


def extract_json(text: str) -> dict:
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise LLMError(f"llm returned non-JSON: {text[:200]}") from e


def review_answer(provider: dict, title: str, points_md: str, answer_text: str) -> dict:
    user = prompts.review_user(title, points_md, answer_text)
    for _ in range(2):
        try:
            data = extract_json(chat(provider, prompts.REVIEW_SYSTEM, user))
            score = int(data["score"])
            if not 1 <= score <= 5:
                raise ValueError("score out of range")
            return {
                "score": score,
                "missed": [str(x) for x in data.get("missed", [])],
                "suggestions": str(data.get("suggestions", "")),
            }
        except (LLMError, KeyError, ValueError, TypeError):
            user = prompts.review_user(title, points_md, answer_text) + "\n\n注意：请严格只输出 JSON。"
    raise LLMError("review: 模型两次未返回合法 JSON")


def summarize_round(provider: dict, rows: list[dict], prev: str | None) -> dict:
    user = prompts.summary_user(rows, prev)
    for _ in range(2):
        try:
            data = extract_json(chat(provider, prompts.SUMMARY_SYSTEM, user))
            return {k: str(data.get(k, "")) for k in ("weak_points", "focus_next", "compare_prev")}
        except (LLMError, KeyError, ValueError, TypeError):
            user = prompts.summary_user(rows, prev) + "\n\n注意：请严格只输出 JSON。"
    raise LLMError("summary: 模型两次未返回合法 JSON")
