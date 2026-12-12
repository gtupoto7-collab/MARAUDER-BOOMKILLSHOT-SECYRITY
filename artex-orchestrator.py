#!/usr/bin/env python3

import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
NUM_CTX = int(os.environ.get("OLLAMA_NUM_CTX", "2048"))
KEEP_ALIVE = os.environ.get("OLLAMA_KEEP_ALIVE", "2m")

BRAIN = "marauder-error:latest"

MODELS = {
    "recon": "recon-master:latest",
    "network": "net-shield:latest",
    "packet": "packet-eye:latest",
    "web": "web-warden:latest",
    "linux": "linux-fortress:latest",
    "logs": "log-hunter:latest",
    "malware": "malware-lab:latest",
    "reverse": "rev-eng:latest",
    "code": "code-auditor:latest",
    "docker": "docker-guard:latest",
    "wifi": "wifi-sentinel:latest",
    "crypto": "crypto-vault:latest",
    "forensics": "forensic-trace:latest",
    "ad": "ad-defender:latest",
    "api": "api-armor:latest",
    "database": "db-vault:latest",
    "yara": "yara-smith:latest",
    "incident": "ir-commander:latest",
    "automation": "sec-scripter:latest",
    "general": "marauder-error:latest",
    "code_writer": "code-forge:latest",
    "reviewer": "marauder-coder:latest",
    "report": "aku-v4.2:latest",
}


def ollama_chat(model, messages, temperature=0.2):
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
        f"{OLLAMA_URL}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            data = json.loads(response.read().decode("utf-8"))
            return data.get("message", {}).get("content", "")
    except Exception as exc:
        return f"[MODEL ERROR] {model}: {exc}"


def classify(text):
    t = text.lower()

    rules = [
        ("web", ["website", "http://", "https://", "web", "xss", "header", "cookie", "уеб"]),
        ("network", ["ip", "порт", "port", "network", "tcp", "udp", "dns", "subnet", "мреж"]),
        ("logs", ["log", "logs", "event", "syslog", "лог"]),
        ("malware", ["malware", "virus", "sample", "yara"]),
        ("docker", ["docker", "container", "image", "контейнер"]),
        ("code", ["code", "python", "javascript", "node", "bug", "function", "script", "код"]),
        ("wifi", ["wifi", "wireless", "802.11"]),
        ("database", ["database", "sql", "sqlite", "mysql", "postgres", "база"]),
        ("forensics", ["forensic", "disk image", "evidence"]),
    ]

    for domain, keywords in rules:
        if any(k in t for k in keywords):
            return domain

    return "general"


def brain_decision(user_prompt, domain):
    specialist = MODELS.get(domain, MODELS["general"])

    system = f"""Ти си MARAUDER-AI — главният оркестратор на ARTEX SECURITY.

Твоята задача е да управляваш специализирани локални LLM модели.
Никога не измисляй резултати от инструмент.
Не изпълнявай произволни shell команди.
Работи само с разрешени модели и разрешени инструменти.

Заявката е класифицирана като: {domain}
Предложен специалист: {specialist}

Отговори със следния план:
- задача
- специалист
- необходим анализ
- очакван резултат"""

    return ollama_chat(
        BRAIN,
        [
            {"role": "system", "content": system},
            {"role": "user", "content": user_prompt},
        ],
    )


def specialist_run(user_prompt, domain, brain_plan):
    model = MODELS.get(domain, MODELS["general"])

    system = f"""Ти си специализиран агент на ARTEX SECURITY.

Твоят модел: {model}
Твоята област: {domain}

Главният мозък MARAUDER-AI ти подава задача.
Извърши само анализа в твоята област.
Не твърди, че си изпълнил команда, ако не си я изпълнил.
Не измисляй сканирания, IP резултати, файлове или уязвимости.

Върни:
- findings
- evidence
- confidence
- recommendations"""

    return ollama_chat(
        model,
        [
            {"role": "system", "content": system},
            {
                "role": "user",
                "content": (
                    f"Потребителска заявка:\n{user_prompt}\n\n"
                    f"План от MARAUDER-AI:\n{brain_plan}"
                ),
            },
        ],
    )


def final_report(user_prompt, brain_plan, specialist_result):
    system = """Ти си финалният докладващ агент на ARTEX SECURITY.

Събери резултатите без да измисляш факти.

Раздели:
SUMMARY
FINDINGS
EVIDENCE
RISK
RECOMMENDATIONS

Ако няма реални доказателства, кажи ясно:
"Няма потвърдено доказателство.\""""

    return ollama_chat(
        MODELS["report"],
        [
            {"role": "system", "content": system},
            {
                "role": "user",
                "content": (
                    f"Заявка:\n{user_prompt}\n\n"
                    f"План:\n{brain_plan}\n\n"
                    f"Специализиран анализ:\n{specialist_result}"
                ),
            },
        ],
        temperature=0.1,
    )


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 artex-orchestrator.py '<request>'")
        sys.exit(1)

    prompt = " ".join(sys.argv[1:])
    domain = classify(prompt)

    print("\n=== MARAUDER-AI ===")
    print("Domain:", domain)
    print("Specialist:", MODELS.get(domain))

    print("\n[1/3] Brain planning...")
    brain = brain_decision(prompt, domain)
    print(brain)

    print("\n[2/3] Specialist analysis...")
    specialist = specialist_run(prompt, domain, brain)
    print(specialist)

    print("\n[3/3] Final report...")
    report = final_report(prompt, brain, specialist)

    print("\n========== ARTEX RESULT ==========\n")
    print(report)

    os.makedirs("memory", exist_ok=True)

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "prompt": prompt,
        "domain": domain,
        "brain": brain,
        "specialist": specialist,
        "report": report,
    }

    with open("memory/last-mission.json", "w", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
