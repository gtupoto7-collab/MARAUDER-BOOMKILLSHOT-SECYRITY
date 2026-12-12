#!/usr/bin/env python3
"""
MARAUDER OFFLINE CHAT + SECURITY + LEGAL CONSOLE
Работи локално с Ollama (127.0.0.1:11434) без интернет трафик.
"""

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
MEMORY_DIR = BASE_DIR / "memory"
FACTS_FILE = MEMORY_DIR / "facts.json"
HISTORY_FILE = MEMORY_DIR / "chat_history.jsonl"

OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
PREFERRED_MODELS = [
    "marauder-boomkillshot-ai:latest",
    "marauder-error:latest",
    "cyber-core:latest",
    "marauder-llm:latest",
    "qwen2.5:7b",
    "llama3.2:latest",
]

MODE_PROMPTS = {
    "chat": (
        "Ти си офлайн асистент MARAUDER в режим свободен разговор (chat). "
        "Отговаряй ясно, естествено и на същия език, на който пише потребителят "
        "(български на кирилица, латиница или английски). Бъди прям, практичен и полезен."
    ),
    "security": (
        "Ти си офлайн специалист по информационна сигурност и технически анализ в MARAUDER (режим security). "
        "Отговаряй на същия език като потребителя. Разграничавай ясно потвърдени факти, "
        "хипотези и защитни стъпки. Работи само в разрешена среда, не измисляй резултати от сканирания "
        "или команди, които не са били изпълнени."
    ),
    "legal": (
        "Ти си правно-регулаторен анализатор за България и ЕС в MARAUDER (режим legal). "
        "Отговаряй на същия език като потребителя. Разграничавай ясно: (1) факти и контекст, "
        "(2) релевантна нормативна база за проверка (напр. GDPR/ZZLD, ZKS/NIS2, NK), "
        "(3) практически стъпки и (4) граници на отговорност. Не давай официална адвокатска "
        "консултация и не измисляй членове или алинеи."
    ),
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def ensure_storage() -> None:
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    if not FACTS_FILE.exists():
        FACTS_FILE.write_text(json.dumps({"facts": []}, ensure_ascii=False, indent=2), encoding="utf-8")
    if not HISTORY_FILE.exists():
        HISTORY_FILE.write_text("", encoding="utf-8")


def load_facts() -> list[dict]:
    ensure_storage()
    try:
        data = json.loads(FACTS_FILE.read_text(encoding="utf-8"))
        facts = data.get("facts", [])
        return facts if isinstance(facts, list) else []
    except Exception:
        return []


def save_fact(text: str) -> dict:
    facts = load_facts()
    entry = {"id": len(facts) + 1, "ts": now_iso(), "fact": text.strip()}
    facts.append(entry)
    FACTS_FILE.write_text(json.dumps({"facts": facts}, ensure_ascii=False, indent=2), encoding="utf-8")
    return entry


def append_history(record: dict) -> None:
    ensure_storage()
    with HISTORY_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def ollama_request(path: str, payload: dict | None = None, timeout: int = 120) -> dict:
    url = f"{OLLAMA_HOST}{path}"
    data = None
    headers = {}
    method = "GET"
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


def pick_default_model(installed: list[str]) -> str | None:
    for pref in PREFERRED_MODELS:
        if pref in installed:
            return pref
    return installed[0] if installed else None


def build_system_prompt(mode: str, facts: list[dict]) -> str:
    base = MODE_PROMPTS.get(mode, MODE_PROMPTS["chat"])
    if not facts:
        return base
    recent_facts = facts[-20:]
    facts_lines = "\n".join(f"- {item.get('fact', '').strip()}" for item in recent_facts if item.get("fact"))
    if not facts_lines:
        return base
    return f"{base}\n\nЗапазени факти от потребителя (използвай само когато са релевантни):\n{facts_lines}"


def call_ollama_chat(model: str, system_prompt: str, session_messages: list[dict]) -> str:
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": system_prompt}, *session_messages],
        "stream": False,
        "keep_alive": 0,
        "options": {
            "num_ctx": 4096,
            "temperature": 0.4,
        },
    }
    resp = ollama_request("/api/chat", payload=payload, timeout=180)
    msg = resp.get("message") or {}
    content = msg.get("content") or resp.get("response") or ""
    return content.strip()


def print_help() -> None:
    print(
        "\nКоманди:\n"
        "  /mode chat|security|legal   Смяна на активния режим\n"
        "  /remember <текст>           Записва факт в локалната памет (memory/facts.json)\n"
        "  /facts                      Показва запазените факти\n"
        "  /models                     Показва наличните модели в локалния Ollama\n"
        "  /model <име>                Сменя активния модел\n"
        "  /clear                      Изчиства историята на текущата сесия\n"
        "  /help                       Показва тази помощ\n"
        "  /exit                       Изход\n"
    )


def main() -> None:
    ensure_storage()
    installed = list_ollama_models()
    active_model = pick_default_model(installed)
    active_mode = "chat"
    session_messages: list[dict] = []

    print("==========================================")
    print(" MARAUDER OFFLINE CHAT & SPECIALIST")
    print("==========================================")
    print(f"Ollama endpoint : {OLLAMA_HOST}")
    print(f"Active model    : {active_model or 'NONE (провери ollama serve / ollama list)'}")
    print(f"Active mode     : {active_mode}")
    print(f"Saved facts     : {len(load_facts())}")
    print("Въведи /help за списък с команди или пиши директно.")

    while True:
        try:
            prompt_label = f"[{active_mode}:{active_model or 'no-model'}] > "
            user_input = input(prompt_label).strip()
        except (EOFError, KeyboardInterrupt):
            print("\nИзход.")
            break

        if not user_input:
            continue

        if user_input.startswith("/"):
            parts = user_input.split(maxsplit=1)
            cmd = parts[0].lower()
            arg = parts[1].strip() if len(parts) > 1 else ""

            if cmd in ("/exit", "/quit"):
                print("Изход.")
                break

            if cmd == "/help":
                print_help()
                continue

            if cmd == "/clear":
                session_messages.clear()
                print("Историята на текущата сесия е изчистена.")
                continue

            if cmd == "/mode":
                mode_name = arg.lower()
                if mode_name in MODE_PROMPTS:
                    active_mode = mode_name
                    print(f"Режимът е сменен на: {active_mode}")
                else:
                    print("Невалиден режим. Използвай: /mode chat | /mode security | /mode legal")
                continue

            if cmd == "/remember":
                if not arg:
                    print("Употреба: /remember <факт>")
                    continue
                saved = save_fact(arg)
                print(f"Записан факт #{saved['id']}: {saved['fact']}")
                continue

            if cmd == "/facts":
                facts = load_facts()
                if not facts:
                    print("Няма запазени факти.")
                else:
                    print("\nЗапазени факти:")
                    for f in facts:
                        print(f"  #{f.get('id')}: {f.get('fact')}")
                    print()
                continue

            if cmd == "/models":
                installed = list_ollama_models()
                if not installed:
                    print("Не са открити модели в Ollama.")
                else:
                    print("\nНалични модели в Ollama:")
                    for m in installed:
                        marker = " (активен)" if m == active_model else ""
                        print(f"  - {m}{marker}")
                    print()
                continue

            if cmd == "/model":
                if not arg:
                    print("Употреба: /model <име_на_модел>")
                    continue
                installed = list_ollama_models()
                if installed and arg not in installed:
                    print(f"Внимание: '{arg}' не е в списъка от Ollama ({', '.join(installed)}). Задавам го въпреки това.")
                active_model = arg
                print(f"Активен модел: {active_model}")
                continue

            print("Непозната команда. Напиши /help.")
            continue

        if not active_model:
            installed = list_ollama_models()
            active_model = pick_default_model(installed)
            if not active_model:
                print("Няма наличен модел в Ollama. Провери дали Ollama работи и има инсталирани модели.")
                continue

        session_messages.append({"role": "user", "content": user_input})
        # Пазим последните 12 реплики в контекста за стабилна RAM на 8 GB машина
        trimmed_history = session_messages[-12:]
        facts = load_facts()
        sys_prompt = build_system_prompt(active_mode, facts)

        try:
            answer = call_ollama_chat(active_model, sys_prompt, trimmed_history)
        except urllib.error.URLError as exc:
            session_messages.pop()
            print(f"[ГРЕШКА ПРИ ВРЪЗКА С OLLAMA] {exc}")
            continue
        except Exception as exc:
            session_messages.pop()
            print(f"[ГРЕШКА] {exc}")
            continue

        session_messages.append({"role": "assistant", "content": answer})
        append_history(
            {
                "ts": now_iso(),
                "mode": active_mode,
                "model": active_model,
                "user": user_input,
                "assistant": answer,
            }
        )
        print(f"\n{answer}\n")


if __name__ == "__main__":
    main()
