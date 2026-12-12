#!/usr/bin/env python3

import json
import os
import re
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
CONFIG_FILE = BASE / "config" / "agents.json"
OUTPUT_DIR = BASE / "output"

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
KEEP_ALIVE = os.getenv("ARTEX_KEEP_ALIVE", "0")


def load_config():
    if not CONFIG_FILE.exists():
        raise RuntimeError(f"Missing configuration: {CONFIG_FILE}")
    with open(CONFIG_FILE, encoding="utf-8") as f:
        return json.load(f)


CONFIG = load_config()
AGENTS = CONFIG.get("agents", CONFIG)


def model(role, default=None):
    aliases = {
        "brain": ["brain"],
        "code_writer": ["code_writer"],
        "code_reviewer": ["code_reviewer"],
        "api": ["api"],
        "logs": ["logs", "log_hunter"],
        "network": ["network"],
        "linux": ["linux"],
        "docker": ["docker"],
        "forensics": ["forensics", "forensic"],
        "incident_response": ["incident_response", "ir"],
        "web": ["web"],
        "general": ["general", "general_chat"],
    }
    for key in aliases.get(role, [role]):
        value = AGENTS.get(key)
        if isinstance(value, str):
            return value
    return default


BRAIN = CONFIG.get("brain", "marauder-error:latest")
CODE_WRITER = model("code_writer", "code-forge:latest")
CODE_REVIEWER = model("code_reviewer", "marauder-coder:latest")


def ollama_chat(selected_model, system, prompt):
    payload = {
        "model": selected_model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "keep_alive": KEEP_ALIVE,
        "options": {"temperature": 0.2},
    }
    request = urllib.request.Request(
        OLLAMA_URL + "/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=600) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data["message"]["content"]


def available_models():
    request = urllib.request.Request(OLLAMA_URL + "/api/tags")
    with urllib.request.urlopen(request, timeout=15) as response:
        data = json.loads(response.read().decode("utf-8"))
    return [item["name"] for item in data.get("models", [])]


OPS_AGENTS = [
    "api",
    "logs",
    "network",
    "linux",
    "docker",
    "forensics",
    "incident_response",
    "web",
]

ALL_AGENTS = OPS_AGENTS + ["code_writer"]


def planner(task, mode):
    allowed = (
        ["code_writer"]
        if mode == "code"
        else OPS_AGENTS
        if mode == "ops"
        else ALL_AGENTS
    )

    prompt = f"""You are MARAUDER, the ARTEX chief planner.

Analyze this user request:

{task}

Available specialists:
{json.dumps(allowed)}

Choose exactly ONE specialist.
Create a short execution plan.

Return JSON only:

{{
  "agent": "specialist_name",
  "plan": "execution plan",
  "reason": "why this specialist"
}}

Never invent a specialist."""

    try:
        answer = ollama_chat(
            BRAIN,
            "You are the MARAUDER routing and planning brain.",
            prompt,
        )
        match = re.search(r"\{.*\}", answer, re.DOTALL)
        if match:
            result = json.loads(match.group())
            if result.get("agent") in allowed:
                return result
    except Exception as error:
        print("Planner fallback:", error)

    if mode == "code":
        selected = "code_writer"
    elif mode == "ops":
        selected = "linux"
    else:
        selected = "api"

    return {
        "agent": selected,
        "plan": "Automatic fallback routing.",
        "reason": "Planner fallback",
    }


def execute(task, plan):
    agent = plan["agent"]

    if agent == "code_writer":
        selected_model = CODE_WRITER
        system = """You are ARTEX CODE ENGINE.

Write clean, working and maintainable code.
Respect the existing project architecture.
Explain dependencies and file locations.
Do not claim code was tested unless it was."""
    else:
        selected_model = model(agent, model("general", BRAIN))
        system = """You are an ARTEX SECURITY specialist.

Focus on defensive security, authorized systems,
diagnostics, analysis and remediation.
Never assume authorization for external targets.
Do not claim tools were executed when they were not."""

    prompt = f"""ORIGINAL REQUEST:

{task}

PLAN FROM MARAUDER:

{plan.get("plan")}

YOUR ASSIGNMENT:

Complete your specialist task.
Provide a detailed result.
Identify assumptions and limitations."""

    return ollama_chat(selected_model, system, prompt)


def verify(task, plan, result):
    reviewer = CODE_REVIEWER if plan["agent"] == "code_writer" else BRAIN
    prompt = f"""You are the independent ARTEX verification engine.

ORIGINAL REQUEST:
{task}

SPECIALIST:
{plan["agent"]}

SPECIALIST RESULT:
{result}

Check:
- Correctness
- Relevance
- Missing information
- Unsupported claims
- Security problems
- Improvements needed

Return:
STATUS: PASS or STATUS: REVIEW

Then explain your findings."""

    return ollama_chat(reviewer, "You are an independent technical verifier.", prompt)


def save_result(task, plan, result, verification):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    timestamp = now.strftime("%Y%m%d-%H%M%S")
    path = OUTPUT_DIR / f"mission-{timestamp}.md"

    content = f"""# ARTEX MISSION REPORT

Date: {now.isoformat()}

## USER REQUEST

{task}

## SELECTED SPECIALIST

{plan["agent"]}

## EXECUTION PLAN

{plan.get("plan", "")}

## SPECIALIST RESULT

{result}

## VERIFICATION

{verification}
"""
    path.write_text(content, encoding="utf-8")
    return path


def council(task, mode="council"):
    print("\n===================================")
    print("       MARAUDER / ARTEX COUNCIL")
    print("===================================")

    print("\n[1] PLANNING...")
    plan = planner(task, mode)
    print("Selected:", plan["agent"])
    print("Reason:", plan.get("reason", ""))

    print("\n[2] SPECIALIST EXECUTION...")
    result = execute(task, plan)

    print("\n[3] INDEPENDENT VERIFICATION...")
    try:
        verification = verify(task, plan, result)
    except Exception as error:
        verification = "VERIFICATION UNAVAILABLE: " + str(error)

    print("\n===================================")
    print("SPECIALIST RESULT")
    print("===================================")
    print(result)

    print("\n===================================")
    print("VERIFICATION")
    print("===================================")
    print(verification)

    path = save_result(task, plan, result, verification)
    print("\nREPORT SAVED:", path)
    print("===================================\n")


def main():
    if len(sys.argv) < 2:
        print("""ARTEX COUNCIL

Usage:
  python3 artex/council.py @status
  python3 artex/council.py @code "Write Python code"
  python3 artex/council.py @ops "Analyze my server logs"
  python3 artex/council.py @council "Analyze my Web API"
""")
        return

    mode = sys.argv[1].lower()

    if mode == "@status":
        print("BRAIN:", BRAIN)
        print("CODE WRITER:", CODE_WRITER)
        print("CODE REVIEWER:", CODE_REVIEWER)
        print("\nOLLAMA MODELS:")
        for item in available_models():
            print("-", item)
        return

    if len(sys.argv) < 3:
        print("Missing task prompt.")
        return

    modes = {
        "@code": "code",
        "@ops": "ops",
        "@council": "council",
        "@all": "council",
    }

    if mode not in modes:
        print("Unknown mode:", mode)
        return

    task = " ".join(sys.argv[2:])
    council(task, modes[mode])


if __name__ == "__main__":
    main()
