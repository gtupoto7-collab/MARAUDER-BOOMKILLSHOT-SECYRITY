#!/usr/bin/env python3

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "agents"))

from router import choose_agent
from executor import run
from ollama_gateway import chat

with open(os.path.join(ROOT, "config", "agents.json"), encoding="utf-8") as f:
    CONFIG = json.load(f)


def mission(request, context=""):
    route = choose_agent(request)
    specialist = run(route["agent"], request, context=context)

    verification_prompt = f"""You are MARAUDER verification.

Original request:
{request}

Selected specialist:
{route["agent"]}

Specialist result:
{specialist.get("content", "")}

Check the result for:
1. unsupported claims
2. missing evidence
3. contradictions
4. incomplete requirements

Return:
PASS or REVIEW
followed by a concise explanation."""

    verification = chat(
        CONFIG["brain"],
        [{"role": "user", "content": verification_prompt}],
        temperature=0,
    )

    return {
        "route": route,
        "specialist": specialist,
        "verification": verification,
    }
