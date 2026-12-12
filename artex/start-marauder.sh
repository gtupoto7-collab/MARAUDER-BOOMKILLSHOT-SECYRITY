#!/bin/sh

set -eu

cd "$(dirname "$0")/.."

echo "=========================================="
echo "        MARAUDER-AI / ARTEX"
echo "=========================================="

echo
echo "[1] Python"
python3 --version

echo
echo "[2] Ollama"
if command -v ollama >/dev/null 2>&1; then
    ollama --version || true
else
    echo "ollama CLI not available inside container"
fi

echo
echo "[3] Ollama API"
python3 - <<'PY'
import json
import os
import urllib.request

url = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")

try:
    with urllib.request.urlopen(url + "/api/tags", timeout=10) as r:
        body = json.loads(r.read().decode("utf-8"))
        models = [m.get("name", "") for m in body.get("models", [])]
        print("Ollama API: ONLINE")
        print("URL:", url)
        print("HTTP:", r.status)
        print("Models count:", len(models))
except Exception as e:
    print("Ollama API: OFFLINE")
    print("URL:", url)
    print(e)
PY

echo
echo "[4] Installed ARTEX agents"
python3 - <<'PY'
import json

with open("artex/config/agents.json", encoding="utf-8") as f:
    data = json.load(f)

print(f"brain                  -> {data.get('brain')}")
for name, model in data.get("agents", {}).items():
    print(f"{name:22} -> {model}")
PY

echo
echo "=========================================="
echo "MARAUDER READY"
echo "=========================================="
