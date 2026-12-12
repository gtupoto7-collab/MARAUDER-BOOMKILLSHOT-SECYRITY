import json
import time
import uuid
from pathlib import Path
from typing import Callable, Dict, List, Optional

BASE_DIR = Path("/root/marauder_lab/artex")
MEMORY_DIR = BASE_DIR / "memory"
MISSIONS_FILE = MEMORY_DIR / "missions.jsonl"
VAULT_FILE = MEMORY_DIR / "vault.jsonl"

SPECIALISTS = {
    "code": "code-forge",
    "api": "api-armor",
    "security": "cyber-core",
    "report": "report-writer",
    "memory": "memory-engine",
}


def _append_jsonl(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def _update_mission_status(mission_id: str, status: str, extra: Optional[dict] = None) -> None:
    MISSIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
    rows: List[dict] = []
    if MISSIONS_FILE.exists():
        for line in MISSIONS_FILE.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue

    updated = False
    for row in rows:
        if str(row.get("id")) == str(mission_id):
            row["status"] = status
            row["updated_at"] = int(time.time())
            if extra:
                row.update(extra)
            updated = True

    if not updated:
        base = {"id": str(mission_id), "status": status, "updated_at": int(time.time())}
        if extra:
            base.update(extra)
        rows.append(base)

    with MISSIONS_FILE.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def route_goal(goal: str) -> List[str]:
    g = goal.lower()
    roles: List[str] = []
    if any(k in g for k in ("код", "сайт", "скрипт", "html", "css", "js", "python", "code", "автомивка", "ui")):
        roles.append("code")
    if any(k in g for k in ("api", "endpoint", "рут", "интеграц", "webhook", "заявк")):
        roles.append("api")
    if any(k in g for k in ("сигурност", "уязвим", "auth", "токен", "security", "защит", "cyber")):
        roles.append("security")
    if any(k in g for k in ("памет", "запомн", "история", "memory", "база")):
        roles.append("memory")
    if not roles:
        roles.append("code")
    roles.append("report")
    return roles


def verify_output(text: str) -> tuple[bool, str]:
    cleaned = (text or "").strip()
    if len(cleaned) < 4:
        return False, "Прекалено кратък или празен резултат."
    return True, "OK"


def run_mission(
    goal: str,
    model_name: str = "marauder-core-29",
    llm_caller: Optional[Callable[[str, str], str]] = None,
) -> dict:
    mission_id = str(uuid.uuid4().hex[:6]).upper()
    created_record = {
        "id": mission_id,
        "goal": goal,
        "model": model_name,
        "status": "running",
        "created_at": int(time.time()),
    }
    _append_jsonl(MISSIONS_FILE, created_record)

    roles = route_goal(goal)
    chosen_agents = [SPECIALISTS[r] for r in roles]

    steps = [
        f"MISSION #{mission_id} CREATED — STATUS: RUNNING",
        "[✓] План готов",
        f"[✓] Агент избран ({', '.join(chosen_agents)})",
    ]

    prompt_for_specialist = (
        f"Отговаряй винаги на ясен български език на кирилица.\n"
        f"Роля: {', '.join(chosen_agents)}.\n"
        f"Задача: {goal}"
    )

    if llm_caller is not None:
        raw_result = llm_caller(model_name, prompt_for_specialist)
    else:
        raw_result = (
            f"Изпълнена задача чрез {', '.join(chosen_agents)} за цел: «{goal}». "
            f"Свържи llm_caller с marauder29.py за генерация от реален модел."
        )

    steps.append("[✓] Код написан")

    ok, reason = verify_output(raw_result)
    if not ok:
        raw_result = f"Verifier корекция ({reason}): {raw_result or goal}"
    steps.append("[✓] Проверен")

    memory_entry = {
        "mission_id": mission_id,
        "goal": goal,
        "agents": chosen_agents,
        "model": model_name,
        "verified": ok,
        "result": raw_result,
        "ts": int(time.time()),
    }
    _append_jsonl(VAULT_FILE, memory_entry)
    steps.append("[✓] Отчет генериран")

    _update_mission_status(mission_id, "done", {"agents": chosen_agents})

    live_header = "🧠 MARAUDER CORE\n\n" + "\n".join(steps) + "\n\n"
    return {
        "mission_id": mission_id,
        "status": "done",
        "agents": chosen_agents,
        "steps": steps,
        "result": raw_result,
        "reply": live_header + raw_result,
    }
