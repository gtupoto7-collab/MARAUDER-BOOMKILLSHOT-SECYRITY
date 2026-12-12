#!/usr/bin/env python3

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "agents"))

from ollama_gateway import chat

with open(os.path.join(ROOT, "config", "agents.json"), encoding="utf-8") as f:
    CONFIG = json.load(f)

AGENTS = CONFIG["agents"]
FALLBACK_MODELS = [
    "marauder-coder:latest",
    "marauder-llm:latest",
    "marauder-error:latest",
    "qwen2.5:7b",
]


def run_specialist(agent_name, task_prompt, extra_context=""):
    chosen_role = agent_name if agent_name in AGENTS else "general"
    primary_model = AGENTS[chosen_role]

    candidates = []
    for m in [primary_model] + FALLBACK_MODELS:
        if m and m not in candidates:
            candidates.append(m)

    system_msg = (
        f"Ти си специализиран агент '{chosen_role}' в ARTEX. "
        f"Анализирай само подадената задача и контекст, без да измисляш реални сканирания, "
        f"изпълнени команди или непотвърдени факти."
    )
    user_content = task_prompt if not extra_context else f"{task_prompt}\n\nКонтекст:\n{extra_context}"

    last_err = ""
    for model in candidates:
        res = chat(
            model,
            [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_content},
            ],
            temperature=0.2,
        )
        if res.get("ok") and res.get("content", "").strip():
            return {
                "ok": True,
                "requested_agent": chosen_role,
                "model_used": model,
                "fallback": model != primary_model,
                "content": res["content"],
            }
        last_err = res.get("error", "empty response")

    return {
        "ok": False,
        "requested_agent": chosen_role,
        "model_used": primary_model,
        "fallback": False,
        "error": last_err,
        "content": "",
    }


if __name__ == "__main__":
    role = sys.argv[1] if len(sys.argv) > 1 else "api"
    prompt = " ".join(sys.argv[2:]).strip() if len(sys.argv) > 2 else "Провери базовите рискове на REST API."
    print(json.dumps(run_specialist(role, prompt), ensure_ascii=False, indent=2))
