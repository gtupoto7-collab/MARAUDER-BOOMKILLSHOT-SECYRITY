#!/usr/bin/env python3

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "agents"))

from ollama_gateway import chat

with open(os.path.join(ROOT, "config", "agents.json"), encoding="utf-8") as f:
    CONFIG = json.load(f)

BRAIN = CONFIG["brain"]
AGENTS = CONFIG["agents"]


def extract_json(raw_text):
    text = (raw_text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE).strip()
    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    return json.loads(match.group(0) if match else text)


def choose_agent(request):
    prompt = f"""You are MARAUDER-AI, the central router.

Available specialists:
{json.dumps(AGENTS, indent=2)}

User request:
{request}

Choose the SINGLE most appropriate specialist.
Return ONLY JSON:
{{
  "agent": "name",
  "reason": "short reason"
}}
Never invent an agent name."""

    result = chat(BRAIN, [{"role": "user", "content": prompt}], temperature=0)

    if not result["ok"]:
        return {"agent": "general", "reason": f"brain unavailable: {result.get('error', '')}"}

    try:
        data = extract_json(result["content"])
        if isinstance(data, dict) and data.get("agent") in AGENTS:
            return {
                "agent": data["agent"],
                "reason": str(data.get("reason", "")),
            }
    except Exception:
        pass

    return {"agent": "general", "reason": "invalid router response"}


if __name__ == "__main__":
    req = " ".join(sys.argv[1:]).strip() or "General security analysis"
    print(json.dumps(choose_agent(req), ensure_ascii=False, indent=2))
