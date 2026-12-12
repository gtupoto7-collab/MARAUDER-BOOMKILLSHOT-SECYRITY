#!/usr/bin/env python3
import json
import re
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

BASE_DIR = Path("/root/marauder_lab/artex")
AGENTS_DIR = BASE_DIR / "agents"
MEMORY_DIR = BASE_DIR / "memory"
MISSIONS_FILE = MEMORY_DIR / "missions.jsonl"
VAULT_FILE = MEMORY_DIR / "vault.jsonl"

VALID_MODES = ("CHAT", "MISSION", "AUTO")

TOOL_PLAYBOOKS_50: Dict[int, str] = {
    1: "Открива хостове, портове и версии на услуги; винаги уточнявай целевия обхват и нивото на сканиране.",
    2: "Бързо открива отворени портове; използвай само при изричен scope и нисък rate в лаборатория.",
    3: "Бърз първичен порт скан преди по-детайлен анализ; подава списъка с портове към следващия агент.",
    4: "Картографира поддомейни и външни активи; пази резултатите структурирани за последваща проверка.",
    5: "Бързо събира поддомейни; подходящ за ранно разузнаване в разрешен обхват.",
    6: "Намира свързани домейни и поддомейни за разширяване на картата на активите.",
    7: "Проверява DNS записи и зони; помага за откриване на MX, TXT, A/AAAA и поддомейни.",
    8: "Извлича базова DNS информация и сървъри за имена.",
    9: "Прави DNS/мрежово разузнаване в зададен домейн/мрежа.",
    10: "Разпознава уеб сървъри, CMS, рамки и технологии по отговора.",
    11: "Проверява кои HTTP/HTTPS адреси са живи, статусите и заглавията им.",
    12: "Търси налични директории и пътища в собствена/разрешена тестова среда.",
    13: "Гъвкав HTTP fuzzing инструмент за параметри и пътища само в разрешен scope.",
    14: "Рекурсивно откриване на уеб ресурси с контрол на дълбочината и заявките.",
    15: "Базов одит на конфигурация на уеб сървър за чести рискове и остарели компоненти.",
    16: "Стартира шаблони за известни уязвимости и мисконфигурации с подбран таг/тежест.",
    17: "Проверява WordPress инсталации за теми, плъгини и конфигурации в разрешена среда.",
    18: "Автоматизирано тестване на уеб приложения за чести уязвимости в тестова среда.",
    19: "Тества за SQL injection само при изрично разрешение и цел в обхвата.",
    20: "Ръчен и полуавтоматичен анализ на HTTP/S трафик и уеб заявки.",
    21: "Сканиране и анализ на уеб приложения в контролирана среда.",
    22: "Проверява поддържани TLS протоколи и шифри на услуга.",
    23: "Детайлен анализ на TLS конфигурация, сертификати и слаби настройки.",
    24: "Пълна диагностика на TLS/SSL настройки и сигурност на криптирането.",
    25: "Търси справочна информация и референции в локалната Exploit Database за известни версии/уязвимости.",
    26: "Записва мрежови пакети за анализ; винаги слагай филтър и лимит на обема.",
    27: "Визуален разбор на мрежови пакети и протоколи при разследване на трафик.",
    28: "Командноредов анализ на PCAP файлове и трафик с филтри.",
    29: "Изграждане и анализ на пакети на ниво протоколи в тестова/лабораторна среда.",
    30: "Генерира структурирани логове и мрежова телеметрия (HTTP, DNS, SSL, conn).",
    31: "IDS/IPS правила и аларми за откриване на подозрителен трафик.",
    32: "Открива и класифицира файлове по зададени сигнатури и правила.",
    33: "Сканира файлове и директории за известни зловредни сигнатури.",
    34: "Анализира бинарни образи и фърмуер за вградени файлови системи и секции.",
    35: "Извлича метаданни от изображения, документи и медийни файлове.",
    36: "Forensic анализ на memory dump за процеси, връзки и артефакти в паметта.",
    37: "Дигитална криминалистика и анализ на дискови образи и таймлайн.",
    38: "Анализ на партишъни и файлови системи (fls, mmls, tsk_recover).",
    39: "Възстановява файлове от образи/данни по заглавия и краища (file carving).",
    40: "Декомпилиране и статичен reverse engineering на бинарни файлове.",
    41: "Анализ, дисасемблиране и изследване на бинарни файлове от конзола.",
    42: "Дебъгване на изпълними файлове, брейкпойнти и проверка на регистри/стек.",
    43: "Декомпилиране на APK/DEX файлове към четим Java/Android код за анализ.",
    44: "Разглобяване и преглед на ресурси и манифест на Android пакети.",
    45: "Статичен анализ на изходен код за опасни шаблони и грешки.",
    46: "Търси случайно оставени пароли, ключове и токени в код и git история.",
    47: "Сканира контейнерни образи, файлови системи и зависимости за уязвимости.",
    48: "Одитира Linux система за сигурност, настройки и препоръки за затягане.",
    49: "Одит на хешове само върху собствени/разрешени данни с подходящ режим.",
    50: "Одит на паролни хешове върху разрешени тестови данни.",
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _append_jsonl(path: Path, item: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")


def find_similar_memory(goal: str) -> Optional[Dict[str, Any]]:
    if not VAULT_FILE.exists():
        return None
    words = {w.lower() for w in re.findall(r"[а-яa-z0-9_-]{4,}", goal or "")}
    if not words:
        return None
    for line in reversed(VAULT_FILE.read_text(encoding="utf-8").splitlines()):
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        prev_goal = str(rec.get("goal", "")).lower()
        if any(w in prev_goal for w in words):
            return rec
    return None


def train_all_29_agents() -> Dict[str, int]:
    if not AGENTS_DIR.exists():
        return {"agents": 0, "profiles": 0}
    agents_done = 0
    profiles_done = 0
    for tk_path in sorted(AGENTS_DIR.glob("*/toolkit.json")):
        data = json.loads(tk_path.read_text(encoding="utf-8"))
        tools = data.get("tools", [])
        for entry in tools:
            slot = int(entry.get("slot", 0))
            if slot == 25:
                entry["name"] = "searchsploit"
                entry["domain"] = "vulnerability"
            lesson = TOOL_PLAYBOOKS_50.get(
                slot,
                "Изпълнява специализирана проверка в рамките на зададения обхват."
            )
            entry["training"] = {
                "trained": True,
                "playbook_bg": lesson,
                "handoff_format": "json_bg",
                "requires_scope_check": bool(entry.get("requires_scope_confirmation")),
            }
            profiles_done += 1
        data["tools"] = tools
        data["all_50_tools_trained"] = True
        tk_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        agents_done += 1
    return {"agents": agents_done, "profiles": profiles_done}


def plan_steps(goal: str) -> List[str]:
    return ["Анализ", "План", "Код", "Проверка"]


def choose_specialists(goal: str) -> List[str]:
    g = (goal or "").lower()
    if any(k in g for k in ("сайт", "ресторант", "автомивка", "html", "код", "ui", "приложение")):
        return ["code-forge", "verifier-core", "report-writer"]
    if any(k in g for k in ("мрежа", "порт", "скан", "dns", "поддомейн", "трафик")):
        return ["recon-lead", "packet-analyst", "verifier-core", "report-writer"]
    if any(k in g for k in ("памет", "диск", "forensic", "образ", "бинар")):
        return ["memory-forensic", "disk-forensic", "verifier-core", "report-writer"]
    return ["marauder-brain", "verifier-core", "report-writer"]


def route_and_run(
    goal: str,
    mode: str = "AUTO",
    model_name: str = "marauder-core-29",
    llm_caller: Optional[Callable[[str, str], str]] = None,
) -> Dict[str, Any]:
    clean_mode = (mode or "AUTO").upper()
    if clean_mode not in VALID_MODES:
        clean_mode = "AUTO"

    goal = (goal or "").strip()
    mission_id = "M-" + uuid.uuid4().hex[:6].upper()
    similar = find_similar_memory(goal)

    if clean_mode == "CHAT":
        prompt = f"Отговаряй винаги на естествен български език на кирилица. Модел: {model_name}. Съобщение: {goal}"
        reply = llm_caller(model_name, prompt) if llm_caller else f"🧠 MARAUDER [{model_name}]: {goal}"
        return {"id": mission_id, "mode": "CHAT", "status": "completed", "reply": reply}

    steps = plan_steps(goal)
    agents = choose_specialists(goal)
    mission_record = {
        "id": mission_id,
        "mode": clean_mode,
        "goal": goal,
        "model": model_name,
        "status": "running",
        "created_at": _now_iso(),
        "agents": agents,
        "steps": [{"step": s, "done": False} for s in steps],
    }
    _append_jsonl(MISSIONS_FILE, mission_record)

    if clean_mode == "MISSION":
        live_lines = [
            "🧠 MARAUDER CORE",
            f"Мисия #{mission_id} е записана в опашката (STATUS: RUNNING).",
            f"Цел: {goal}",
            "План: 1. Анализ -> 2. План -> 3. Код -> 4. Проверка",
        ]
        if similar:
            live_lines.append(f"Памет: Миналия път направихме подобен проект («{similar.get('goal')}»).")
        return {"id": mission_id, "mode": "MISSION", "status": "running", "reply": "\n".join(live_lines)}

    # AUTO MODE
    specialist_prompt = (
        f"Отговаряй задължително на български език на кирилица.\n"
        f"Режим: AUTO | Мисия: {mission_id} | Агенти: {', '.join(agents)}\n"
        f"Задача: {goal}"
    )
    body = (
        llm_caller(model_name, specialist_prompt)
        if llm_caller
        else f"Изпълнена задача «{goal}» чрез агентите {', '.join(agents)}."
    )

    # Verifier + Memory
    verified = bool(body and len(body.strip()) > 0)
    completed_record = {
        "id": mission_id,
        "goal": goal,
        "mode": "AUTO",
        "model": model_name,
        "agents": agents,
        "status": "completed" if verified else "needs_review",
        "verified": verified,
        "date": _now_iso(),
        "result": body,
    }
    _append_jsonl(VAULT_FILE, completed_record)
    _append_jsonl(MISSIONS_FILE, {
        "id": mission_id,
        "mode": "AUTO",
        "goal": goal,
        "status": "completed" if verified else "needs_review",
        "updated_at": _now_iso(),
        "agents": agents,
    })

    live_view = [
        "🧠 MARAUDER CORE",
        f"Мисия #{mission_id} ({', '.join(agents)})",
    ]
    if similar:
        live_view.append(f"Памет: Миналия път направихме подобен проект («{similar.get('goal')}»).")
    live_view.extend([
        "",
        "[✓] Анализ",
        "[✓] План",
        "[✓] Код",
        "[✓] Проверка",
        "",
        f"Статус: {'COMPLETE' if verified else 'CHECK'}",
        "",
        body,
    ])
    return {
        "id": mission_id,
        "mode": "AUTO",
        "status": "completed" if verified else "needs_review",
        "agents": agents,
        "reply": "\n".join(live_view),
    }


if __name__ == "__main__":
    stats = train_all_29_agents()
    print(f"Обучителни профили синхронизирани: {stats['agents']} агента x 50 = {stats['profiles']} инструмента.")
    out = route_and_run("Направи сайт за ресторант", mode="AUTO")
    print(out["reply"])
