#!/usr/bin/env python3
"""A minimal LLM agent: answers new WeChat messages with a chat model.

Works with any OpenAI-compatible chat completions API (OpenAI, DeepSeek,
通义千问兼容模式, 本地 Ollama 等). Configure with environment variables:

    export LLM_API_KEY=sk-...                       # 必填
    export LLM_BASE_URL=https://api.deepseek.com    # 默认 OpenAI
    export LLM_MODEL=deepseek-chat                  # 默认 gpt-4o-mini

Run the bridge daemon first, then:

    bridge/.venv/bin/python examples/llm_agent.py
    bridge/.venv/bin/python examples/llm_agent.py --dry-run

This is a teaching example: single-turn, no memory, no tools. A real
assistant (like Muse) replaces make_reply() with its own agent loop —
the bridge side stays exactly the same.
"""
import json
import os
import sys
import urllib.request

from agent_common import run_loop

API_KEY = os.environ.get("LLM_API_KEY", "")
BASE_URL = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
MODEL = os.environ.get("LLM_MODEL", "gpt-4o-mini")
SYSTEM_PROMPT = os.environ.get(
    "LLM_SYSTEM_PROMPT", "你是一个友好的助手，在微信里和用户聊天。回答简短、口语化。"
)


def chat(user_text):
    body = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_text},
        ],
    }
    req = urllib.request.Request(
        f"{BASE_URL}/chat/completions",
        data=json.dumps(body).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.load(resp)
    return data["choices"][0]["message"]["content"].strip()


def make_reply(record):
    if not API_KEY:
        print("LLM_API_KEY is not set; skipping")
        return None
    try:
        return chat(record["text"])
    except Exception as e:
        print("LLM call failed:", e)
        return None


if __name__ == "__main__":
    sys.exit(run_loop(make_reply, dry_run="--dry-run" in sys.argv))
