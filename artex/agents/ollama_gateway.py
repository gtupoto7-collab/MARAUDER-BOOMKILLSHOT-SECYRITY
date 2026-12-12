#!/usr/bin/env python3

import json
import os
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYS_CFG_PATH = os.path.join(ROOT, "config", "system.json")


def load_sys_config():
    try:
        with open(SYS_CFG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


SYS_CFG = load_sys_config()
URL = os.environ.get("OLLAMA_URL", SYS_CFG.get("ollama_url", "http://127.0.0.1:11434")).rstrip("/")
KEEP_ALIVE = os.environ.get("OLLAMA_KEEP_ALIVE", SYS_CFG.get("keep_alive", "2m"))
NUM_CTX = int(os.environ.get("OLLAMA_NUM_CTX", str(SYS_CFG.get("num_ctx", 2048))))
TIMEOUT = int(os.environ.get("OLLAMA_TIMEOUT", "180"))


def chat(model, messages, temperature=0.2):
    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "keep_alive": KEEP_ALIVE,
        "options": {
            "temperature": temperature,
            "num_ctx": NUM_CTX,
        },
    }

    request = urllib.request.Request(
        f"{URL}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            data = json.loads(response.read().decode("utf-8"))

        return {
            "ok": True,
            "model": model,
            "content": data.get("message", {}).get("content", ""),
        }
    except Exception as exc:
        return {
            "ok": False,
            "model": model,
            "content": "",
            "error": str(exc),
        }


def models():
    try:
        with urllib.request.urlopen(f"{URL}/api/tags", timeout=30) as response:
            return json.loads(response.read().decode("utf-8")).get("models", [])
    except Exception:
        return []


if __name__ == "__main__":
    print(json.dumps(models(), indent=2, ensure_ascii=False))
