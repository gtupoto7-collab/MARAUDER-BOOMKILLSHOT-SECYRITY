#!/usr/bin/env python3
"""
MARAUDER-BOOMKILLSHOT-AI ORCHESTRATOR (MARAUDER 29)
Централен мозък (marauder-boomkillshot-ai:latest), интелигентен рутер,
верижно предаване (chain_mission), правно-регулаторна роля (legal_compliance)
и самопроверка/верификация без излишно натоварване на 8 GB RAM.
"""

import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
MEMORY_DIR = BASE_DIR / "memory"
MISSIONS_FILE = MEMORY_DIR / "missions.jsonl"
FACTS_FILE = MEMORY_DIR / "facts.json"

OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
MASTER_BRAIN = "marauder-boomkillshot-ai:latest"

PREFERRED_BRAIN_CHAIN = [
    "marauder-boomkillshot-ai:latest",
    "marauder-error:latest",
    "cyber-core:latest",
    "marauder-llm:latest",
    "qwen2.5:7b",
    "llama3.2:latest",
]

AGENTS = {
    "cyber_core": {
        "model": "cyber-core:latest",
        "fallback": ["marauder-boomkillshot-ai:latest", "marauder-error:latest", "marauder-llm:latest", "qwen2.5:7b"],
        "description": "Общ технически и security анализ.",
        "role": "Анализирай техническия казус ясно и структурирано; отделяй факти от хипотези.",
    },
    "recon_master": {
        "model": "recon-master:latest",
        "fallback": ["cyber-core:latest", "marauder-boomkillshot-ai:latest", "qwen2.5:7b"],
        "description": "Разузнаване на разрешени цели.",
        "role": "Планирай пасивна и разрешена проверка/разузнаване без непотвърдени резултати от сканирания.",
    },
    "net_shield": {
        "model": "net-shield:latest",
        "fallback": ["cyber-core:latest", "marauder-boomkillshot-ai:latest", "qwen2.5:7b"],
        "description": "Мрежова защита и сегментация.",
        "role": "Предложи мерки за мрежова защита, firewall правила, сегментация и устойчивост.",
    },
    "packet_eye": {
        "model": "packet-eye:latest",
        "fallback": ["net-shield:latest", "cyber-core:latest", "qwen2.5:7b"],
        "description": "Анализ на пакети и трафик.",
        "role": "Анализирай мрежови потоци, протоколи и аномалии въз основа на подадените данни.",
    },
    "web_warden": {
        "model": "web-warden:latest",
        "fallback": ["cyber-core:latest", "marauder-boomkillshot-ai:latest", "qwen2.5:7b"],
        "description": "Уеб сигурност и приложения.",
        "role": "Оценявай уеб уязвимости, автентикация, сесии, хедъри и защита на уеб приложения.",
    },
    "linux_fortress": {
        "model": "linux-fortress:latest",
        "fallback": ["cyber-core:latest", "marauder-boomkillshot-ai:latest", "qwen2.5:7b"],
        "description": "Linux администрация и hardening.",
        "role": "Фокусирай се върху Linux права, услуги, systemd, логове и сигурно администриране.",
    },
    "log_hunter": {
        "model": "log-hunter:latest",
        "fallback": ["linux-fortress:latest", "cyber-core:latest", "qwen2.5:7b"],
        "description": "Анализ на логове и телеметрия.",
        "role": "Търси индикатори, корелации по време и аномалии в логовете без измислени събития.",
    },
    "malware_lab": {
        "model": "malware-lab:latest",
        "fallback": ["cyber-core:latest", "marauder-boomkillshot-ai:latest", "qwen2.5:7b"],
        "description": "Анализ на зловреден код в безопасна среда.",
        "role": "Описвай безопасни методи за анализ на подозрителни артефакти и индикатори без вреден код.",
    },
    "rev_eng": {
        "model": "rev-eng:latest",
        "fallback": ["malware-lab:latest", "cyber-core:latest", "qwen2.5:7b"],
        "description": "Reverse engineering и бинарни структури.",
        "role": "Обяснявай структури, потоци на изпълнение и безопасни техники за статичен/динамичен анализ.",
    },
    "code_auditor": {
        "model": "code-auditor:latest",
        "fallback": ["cyber-core:latest", "marauder-boomkillshot-ai:latest", "qwen2.5:7b"],
        "description": "Одит на изходен код за грешки и рискове.",
        "role": "Проверявай кода за логически грешки, валидация на вход, права и проблеми със сигурността.",
    },
    "docker_guard": {
        "model": "docker-guard:latest",
        "fallback": ["linux-fortress:latest", "cyber-core:latest", "qwen2.5:7b"],
        "description": "Docker и контейнерна сигурност.",
        "role": "Проверявай контейнери, образи, volumes, capabilities и изолация.",
    },
    "wifi_sentinel": {
        "model": "wifi-sentinel:latest",
        "fallback": ["net-shield:latest", "cyber-core:latest", "qwen2.5:7b"],
        "description": "Безжична/Wi-Fi сигурност.",
        "role": "Анализирай безжични конфигурации, протоколи и защити само в разрешена среда.",
    },
    "crypto_vault": {
        "model": "crypto-vault:latest",
        "fallback": ["cyber-core:latest", "marauder-boomkillshot-ai:latest", "qwen2.5:7b"],
        "description": "Криптография и управление на ключове.",
        "role": "Проверявай криптографски практики, съхранение на ключове/тайни и избягвай слаби алгоритми.",
    },
    "forensic_trace": {
        "model": "forensic-trace:latest",
        "fallback": ["log_hunter", "cyber-core:latest", "qwen2.5:7b"],
        "description": "Дигитална криминалистика и запазване на следи.",
        "role": "Описвай последователност за запазване на доказателства и артефакти без презаписване.",
    },
    "ad_defender": {
        "model": "ad-defender:latest",
        "fallback": ["cyber-core:latest", "marauder-boomkillshot-ai:latest", "qwen2.5:7b"],
        "description": "Active Directory и идентичности.",
        "role": "Анализирай привилегии, групи, политики за достъп и защита на директорийни услуги.",
    },
    "api_armor": {
        "model": "api-armor:latest",
        "fallback": ["web_warden", "code_auditor", "cyber-core:latest"],
        "description": "API сигурност, токени и rate limiting.",
        "role": "Проверявай API endpoints, автентикация/авторизация, валидация и защита от злоупотреба.",
    },
    "db_vault": {
        "model": "db-vault:latest",
        "fallback": ["cyber-core:latest", "marauder-boomkillshot-ai:latest", "qwen2.5:7b"],
        "description": "Сигурност на бази данни и бекъпи.",
        "role": "Проверявай права върху бази данни, заявки, криптиране, достъп и резервни копия.",
    },
    "yara_smith": {
        "model": "yara-smith:latest",
        "fallback": ["malware_lab", "cyber-core:latest", "qwen2.5:7b"],
        "description": "Правила за откриване и детекция.",
        "role": "Помагай при структуриране на детекционни правила и индикатори с нисък шум.",
    },
    "ir_commander": {
        "model": "ir-commander:latest",
        "fallback": ["forensic_trace", "log_hunter", "cyber-core:latest"],
        "description": "Incident response и овладяване на инциденти.",
        "role": "Подреждай стъпки за съдържане (containment), възстановяване и разследване на инциденти.",
    },
    "sec_scripter": {
        "model": "sec-scripter:latest",
        "fallback": ["code_auditor", "marauder-boomkillshot-ai:latest", "qwen2.5:7b"],
        "description": "Скриптове за автоматизация и проверки.",
        "role": "Пиши чисти, безопасни и проверяеми скриптове (Bash/Python) с ясна обработка на грешки.",
    },
    "code_forge": {
        "model": "code-forge:latest",
        "fallback": ["code_auditor", "marauder-boomkillshot-ai:latest", "qwen2.5:7b"],
        "description": "Генериране на код и архитектура.",
        "role": "Създавай ясен и поддържаем код, съобразен с нуждите и ограниченията на проекта.",
    },
    "marauder_coder": {
        "model": "marauder-coder:latest",
        "fallback": ["code_forge", "code_auditor", "marauder-boomkillshot-ai:latest"],
        "description": "Инженерно програмиране и интеграции.",
        "role": "Решавай програмни задачи, интеграции и рефакториране стъпка по стъпка.",
    },
    "legal_compliance": {
        "model": "aku-v4.2:latest",
        "fallback": ["marauder-boomkillshot-ai:latest", "marauder-error:latest", "qwen2.5:7b"],
        "description": "Български и EU правно-регулаторен контекст (GDPR/ZZLD, ZKS/NIS2, NK).",
        "role": "Разграничавай факти, нормативна база за проверка и препоръки; отбелязвай нужда от юрист/DPO без правна гаранция.",
    },
    "summarizer_agent": {
        "model": "aku-v4.2:latest",
        "fallback": ["marauder-boomkillshot-ai:latest", "qwen2.5:7b"],
        "description": "Кратко и ясно обобщение на резултатите.",
        "role": "Обобщавай ключовите находки, рискове и следващи действия стегнато и точно.",
    },
    "report_writer": {
        "model": "aku-v4.2:latest",
        "fallback": ["marauder-boomkillshot-ai:latest", "qwen2.5:7b"],
        "description": "Структурирани доклади и документация.",
        "role": "Оформяй подреден технически или оперативен доклад с ясни секции и доказателства/ограничения.",
    },
}

PROFILES = {
    "quick_audit": ["cyber_core", "legal_compliance", "summarizer_agent"],
    "code_api": ["api_armor", "code_auditor", "sec_scripter", "summarizer_agent"],
    "full_chain": ["recon_master", "web_warden", "ir_commander", "legal_compliance", "report_writer"],
}

KEYWORD_ROUTES = {
    "legal_compliance": ["gdpr", "ззлд", "зкс", "nis2", "закон", "правен", "правни", "данни", "договор", "наказателен", "кзд", "dpo", "регламент"],
    "api_armor": ["api", "endpoint", "jwt", "oauth", "token", "rate limit", "webhook", "rest", "graphql"],
    "code_auditor": ["код", "code", "bug", "грешка", "audit", "одит", "sql injection", "xss", "python", "node", "javascript"],
    "web_warden": ["web", "уеб", "сайт", "nginx", "apache", "http", "https", "cookie", "бисквитки", "cors"],
    "linux_fortress": ["linux", "ubuntu", "kali", "bash", "systemd", "chmod", "ssh", "root", "сървър"],
    "log_hunter": ["log", "логове", "syslog", "journalctl", "auth.log", "импортен лог", "индикатор"],
    "ir_commander": ["инцидент", "incident", "пробив", "breach", "компрометиран", "реакция", "възстановяване"],
    "net_shield": ["мрежа", "network", "firewall", "iptables", "nftables", "порт", "port", "vpn", "vlan"],
    "docker_guard": ["docker", "контейнер", "container", "dockerfile", "compose", "image"],
    "crypto_vault": ["крипто", "crypto", "hash", "aes", "rsa", "tls", "ssl", "ключ", "сертификат"],
    "db_vault": ["база данни", "database", "sql", "sqlite", "postgres", "mysql", "backup", "бекъп"],
    "recon_master": ["разузнаване", "recon", "сканиране", "scan", "nmap", "subdomain", "dns"],
    "sec_scripter": ["скрипт", "script", "автоматизация", "automat", "cron", "парсър"],
    "code_forge": ["напиши", "създай", "генерирай", "програма", "функция", "клас"],
    "report_writer": ["доклад", "report", "документация", "отчет", "summary"],
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def ensure_dirs() -> None:
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    if not FACTS_FILE.exists():
        FACTS_FILE.write_text(json.dumps({"facts": []}, ensure_ascii=False, indent=2), encoding="utf-8")
    if not MISSIONS_FILE.exists():
        MISSIONS_FILE.write_text("", encoding="utf-8")


def load_facts() -> list[str]:
    ensure_dirs()
    try:
        data = json.loads(FACTS_FILE.read_text(encoding="utf-8"))
        out = []
        for item in data.get("facts", []):
            if isinstance(item, dict) and item.get("fact"):
                out.append(str(item["fact"]).strip())
            elif isinstance(item, str) and item.strip():
                out.append(item.strip())
        return out
    except Exception:
        return []


def save_fact(fact_text: str) -> dict:
    ensure_dirs()
    try:
        data = json.loads(FACTS_FILE.read_text(encoding="utf-8"))
    except Exception:
        data = {"facts": []}
    facts = data.get("facts", [])
    if not isinstance(facts, list):
        facts = []
    entry = {"id": len(facts) + 1, "ts": now_iso(), "fact": fact_text.strip()}
    facts.append(entry)
    FACTS_FILE.write_text(json.dumps({"facts": facts}, ensure_ascii=False, indent=2), encoding="utf-8")
    return entry


def log_mission(record: dict) -> None:
    ensure_dirs()
    with MISSIONS_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def detect_language_style(text: str) -> str:
    """
    Определя стила/езика на потребителя:
    - cyrillic_bg: българска кирилица
    - latin_bg: латиница (често български на латиница)
    - english: английски
    """
    cyr_count = len(re.findall(r"[а-яА-Яъьющѝ]", text))
    lat_words = re.findall(r"[a-zA-Z]+", text.lower())
    if cyr_count >= 3:
        return "cyrillic_bg"
    bg_lat_markers = {
        "kak", "kakvo", "zashto", "koga", "kude", "koi", "koq", "koe", "koi",
        "moje", "mozhe", "da", "ne", "sum", "si", "e", "sa", "sme", "ste",
        "za", "na", "ot", "do", "v", "s", "iz", "pri", "bez", "samo",
        "mnogo", "malko", "dobur", "dobar", "nov", "star", "prav", "praven",
        "danni", "zakon", "sayt", "sait", "skan", "proveri", "napravi", "dai",
    }
    bg_hits = sum(1 for w in lat_words if w in bg_lat_markers)
    if bg_hits >= 2:
        return "latin_bg"
    if lat_words:
        return "english"
    return "cyrillic_bg"


def language_instruction(lang_style: str) -> str:
    if lang_style == "latin_bg":
        return "Пиши финалния отговор на български език на латиница, съобразен със стила на потребителя, като запазваш техническите термини ясни."
    if lang_style == "english":
        return "Write the final response in clear, accurate English."
    return "Пиши финалния отговор на ясен, точен български език на кирилица."


def ollama_request(path: str, payload: dict | None = None, timeout: int = 120) -> dict:
    url = f"{OLLAMA_HOST}{path}"
    method = "GET"
    data = None
    headers = {}
    if payload is not None:
        method = "POST"
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw.strip() else {}


def list_ollama_models() -> list[str]:
    try:
        data = ollama_request("/api/tags", timeout=10)
        models = []
        for item in data.get("models", []):
            name = item.get("name") or item.get("model")
            if name and name not in models:
                models.append(name)
        return models
    except Exception:
        return []


def resolve_model(candidate_list: list[str], installed: list[str]) -> str | None:
    if not installed:
        return candidate_list[0] if candidate_list else None
    for cand in candidate_list:
        if cand in installed:
            return cand
        # Поддръжка на име без :latest или обратното
        base_cand = cand.split(":")[0]
        for inst in installed:
            if inst == base_cand or inst.split(":")[0] == base_cand:
                return inst
    return installed[0]


def resolve_brain_model(installed: list[str]) -> str | None:
    return resolve_model([MASTER_BRAIN, *PREFERRED_BRAIN_CHAIN], installed)


def resolve_agent_model(agent_name: str, installed: list[str]) -> str | None:
    cfg = AGENTS.get(agent_name) or AGENTS["cyber_core"]
    chain = [cfg["model"], *cfg.get("fallback", []), *PREFERRED_BRAIN_CHAIN]
    return resolve_model(chain, installed)


def call_model(model: str, system_prompt: str, user_prompt: str, num_ctx: int = 3072, temperature: float = 0.3) -> str:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
        "keep_alive": 0,
        "options": {
            "num_ctx": num_ctx,
            "temperature": temperature,
        },
    }
    resp = ollama_request("/api/chat", payload=payload, timeout=180)
    msg = resp.get("message") or {}
    return (msg.get("content") or resp.get("response") or "").strip()


def route_task(task: str, installed: list[str], explicit_agent: str | None = None) -> tuple[list[str], str]:
    if explicit_agent and explicit_agent in AGENTS:
        return [explicit_agent], f"Изрично избран специалист: {explicit_agent}"

    brain = resolve_brain_model(installed)
    valid_agents = list(AGENTS.keys())

    if brain and installed:
        router_sys = (
            "Ти си интелигентният рутер на MARAUDER-BOOMKILLSHOT-AI. "
            "Избери до 3 най-подходящи специалиста за задачата от списъка: "
            + ", ".join(valid_agents)
            + ". Върни само валиден JSON обект от вида: "
            '{"agents":["agent1"],"reason":"кратка причина"}'
        )
        try:
            raw = call_model(brain, router_sys, f"Задача: {task}", num_ctx=2048, temperature=0.1)
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            if match:
                parsed = json.loads(match.group(0))
                chosen = [a for a in parsed.get("agents", []) if a in AGENTS]
                if chosen:
                    reason = str(parsed.get("reason") or "Избор от Master Brain").strip()
                    return chosen[:3], f"Master Brain ({brain}): {reason}"
        except Exception:
            pass

    lower_task = task.lower()
    matched = []
    for agent_name, kws in KEYWORD_ROUTES.items():
        if any(kw in lower_task for kw in kws) and agent_name not in matched:
            matched.append(agent_name)
        if len(matched) >= 2:
            break

    if not matched:
        matched = ["cyber_core"]
    return matched, "Резервен рутер по ключови думи"


def run_specialist(agent_name: str, task: str, prior_bus: list[str], facts: list[str], installed: list[str]) -> dict:
    cfg = AGENTS.get(agent_name) or AGENTS["cyber_core"]
    model = resolve_agent_model(agent_name, installed)
    facts_block = "\n".join(f"- {f}" for f in facts[-15:]) if facts else "Няма записани факти."
    bus_block = "\n".join(prior_bus[-6:]) if prior_bus else "Няма предходни находки."

    sys_prompt = (
        f"Ти си специалист '{agent_name}' в MARAUDER-BOOMKILLSHOT-AI. "
        f"{cfg['role']} "
        "Използвай вътрешен протокол с маркери [FINDING], [RISK], [ACTION] където е уместно. "
        "Не измисляй изпълнени сканирания, команди или законови членове."
    )
    user_prompt = (
        f"Запазени факти:\n{facts_block}\n\n"
        f"Предходен контекст по мисията:\n{bus_block}\n\n"
        f"Текуща задача:\n{task}"
    )

    if not model:
        output = f"[FINDING] Няма наличен модел в Ollama за специалист '{agent_name}'."
    else:
        try:
            output = call_model(model, sys_prompt, user_prompt, num_ctx=3072, temperature=0.3)
        except Exception as exc:
            output = f"[RISK] Грешка при изпълнение на '{agent_name}' ({model}): {exc}"

    bus_line = f"[{agent_name} -> {model or 'none'}]: {output[:700]}"
    return {
        "agent": agent_name,
        "model": model,
        "output": output,
        "bus_entry": bus_line,
    }


def verify_and_synthesize(task: str, specialist_results: list[dict], lang_style: str, installed: list[str]) -> str:
    brain = resolve_brain_model(installed)
    lang_rule = language_instruction(lang_style)

    combined = "\n\n".join(
        f"=== Специалист: {r['agent']} (модел: {r['model']}) ===\n{r['output']}"
        for r in specialist_results
    )

    if not brain:
        return f"{lang_rule}\n\n{combined}"

    sys_prompt = (
        "Ти си Master Brain (marauder-boomkillshot-ai:latest) и верификатор на MARAUDER. "
        "Провери резултатите от специалистите за непотвърдени твърдения, измислени сканирания "
        "или правни/технически неточности, и състави ясен, проверен финален отговор. "
        f"{lang_rule}"
    )
    user_prompt = (
        f"Оригинална заявка на потребителя:\n{task}\n\n"
        f"Резултати от специалистите:\n{combined}\n\n"
        "Изведи подреден финален отговор с разделение между потвърдени факти/ограничения и препоръки."
    )

    try:
        return call_model(brain, sys_prompt, user_prompt, num_ctx=4096, temperature=0.25)
    except Exception as exc:
        return f"{combined}\n\n[VERIFICATION WARNING] Неуспешна самопроверка от Master Brain: {exc}"


def execute_mission(task: str, explicit_agent: str | None = None, profile: str | None = None) -> dict:
    installed = list_ollama_models()
    facts = load_facts()
    lang_style = detect_language_style(task)

    if profile and profile in PROFILES:
        selected_agents = PROFILES[profile]
        route_reason = f"Избран профил '{profile}'"
    else:
        selected_agents, route_reason = route_task(task, installed, explicit_agent=explicit_agent)

    bus: list[str] = []
    steps: list[dict] = []

    for agent_name in selected_agents:
        step = run_specialist(agent_name, task, bus, facts, installed)
        steps.append(step)
        bus.append(step["bus_entry"])

    final_answer = verify_and_synthesize(task, steps, lang_style, installed)
    brain_used = resolve_brain_model(installed)

    record = {
        "ts": now_iso(),
        "master_brain": MASTER_BRAIN,
        "resolved_brain": brain_used,
        "language": lang_style,
        "route_reason": route_reason,
        "agents": [s["agent"] for s in steps],
        "task": task,
        "final_answer": final_answer,
    }
    log_mission(record)

    return {
        "master_brain": MASTER_BRAIN,
        "resolved_brain": brain_used,
        "language": lang_style,
        "route_reason": route_reason,
        "steps": steps,
        "final_answer": final_answer,
    }


def print_status() -> None:
    installed = list_ollama_models()
    brain = resolve_brain_model(installed)
    facts = load_facts()
    print(f"Ollama host     : {OLLAMA_HOST}")
    print(f"Master Brain    : {MASTER_BRAIN} (resolved: {brain or 'NONE'})")
    print(f"Installed models: {len(installed)} -> {', '.join(installed) if installed else 'none'}")
    print(f"Agents count    : {len(AGENTS)}")
    print(f"Profiles        : {', '.join(PROFILES.keys())}")
    print(f"Saved facts     : {len(facts)}")


def repl() -> None:
    print("MARAUDER-BOOMKILLSHOT-AI (MARAUDER 29) — /status, /models, /agents, /profiles, /fact <текст>, /exit")
    current_profile: str | None = None
    while True:
        try:
            line = input("marauder29> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nИзход.")
            break
        if not line:
            continue
        if line == "/exit":
            break
        if line == "/status":
            print_status()
            continue
        if line == "/models":
            print("\n".join(list_ollama_models()) or "Няма модели.")
            continue
        if line == "/agents":
            for k, v in AGENTS.items():
                print(f"  - {k}: {v['description']} (model: {v['model']})")
            continue
        if line == "/profiles":
            for k, v in PROFILES.items():
                print(f"  - {k}: {' -> '.join(v)}")
            continue
        if line.startswith("/profile "):
            p = line.split(maxsplit=1)[1].strip()
            if p == "none":
                current_profile = None
                print("Профилът е изчистен (автоматичен рутер).")
            elif p in PROFILES:
                current_profile = p
                print(f"Активен профил: {current_profile}")
            else:
                print(f"Непознат профил '{p}'. Налични: {', '.join(PROFILES.keys())}, none")
            continue
        if line.startswith("/fact "):
            txt = line.split(maxsplit=1)[1].strip()
            if txt:
                saved = save_fact(txt)
                print(f"Записан факт #{saved['id']}: {saved['fact']}")
            continue

        result = execute_mission(line, profile=current_profile)
        print(f"\n[{result['route_reason']} | agents: {', '.join(s['agent'] for s in result['steps'])}]\n")
        print(result["final_answer"])
        print()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--status":
        print_status()
    else:
        repl()
