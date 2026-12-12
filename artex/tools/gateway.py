import json
import time
from pathlib import Path
from typing import Dict, List, Optional

REGISTRY_PATH = Path("/root/marauder_lab/artex/tools/registry.json")
AUDIT_PATH = Path("/root/marauder_lab/artex/tools/audit.jsonl")

# Описание за опцията в чата: име + какво прави (камери, RF/Flipper лаборатория, форензика)
CHAT_TOOL_GUIDE: Dict[str, List[tuple[str, str]]] = {
    "camera_audit": [
        ("ONVIF Device Manager / Explorer", "Откриване и диагностика на собствени ONVIF камери/устройства в локалната мрежа."),
        ("FFmpeg / FFprobe", "Обработка на видео потоци и проверка на метаданни/кодеци върху собствени камери."),
        ("VLC / GStreamer", "Преглед и диагностика на локални RTSP/видео потоци."),
        ("OpenCV", "Анализ на видео кадри и компютърно зрение в защитена среда."),
        ("Frigate / Shinobi / ZoneMinder / Motion", "Локални платформи за видеонаблюдение и детекция."),
    ],
    "rf_flipper_lab": [
        ("Flipper Zero (лабораторни модули)", "Работа със собствено хардуерно устройство за радио/сигнални тестове в лаборатория."),
        ("RTL-SDR / rtl_433", "Приемане и анализ на радиочестотни сигнали (напр. ISM/433MHz) в собствена лаборатория."),
        ("HackRF", "Софтуерно дефинирано радио (SDR) за експерименти и анализ на сигнали в изолирана среда."),
        ("Ubertooth", "Анализ на Bluetooth/2.4GHz трафик в собствена тестова среда."),
    ],
    "forensics": [
        ("Autopsy", "Дигитална криминалистика и анализ на дискови образи в лаборатория."),
        ("Volatility / Volatility 3", "Forensic анализ на memory dump и активни структури в паметта."),
        ("The Sleuth Kit (fls / mmls / tsk_recover)", "Изследване на файлови системи, партишъни и изтрити записи."),
        ("Foremost / Scalpel / bulk_extractor", "Извличане на файлове и артефакти от образи и дампове."),
        ("Binwalk / ExifTool", "Анализ на фърмуер/вградени файлове и метаданни."),
        ("Ghidra / radare2 / GDB / strings", "Статичен и динамичен анализ на бинарни файлове в изолирана среда."),
    ],
}


def load_registry() -> List[dict]:
    if not REGISTRY_PATH.exists():
        return []
    try:
        data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        return data.get("tools", [])
    except Exception:
        return []


def write_audit(entry: dict) -> None:
    AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
    entry["ts"] = int(time.time())
    with AUDIT_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def format_chat_option_guide() -> str:
    parts = ["=== КАТАЛОГ В ЧАТА: КАМЕРИ, RF/FLIPPER ЛАБОРАТОРИЯ И ФОРЕНЗИКА ===\n"]
    sections = [
        ("camera_audit", "1. Камери и видеонаблюдение (собствени устройства и лаборатория)"),
        ("rf_flipper_lab", "2. RF / Flipper лаборатория (сигнали и хардуер в собствена среда)"),
        ("forensics", "3. Forensic инструменти (анализ на образи, памет и бинарни файлове)"),
    ]
    for key, title in sections:
        parts.append(title)
        for name, desc in CHAT_TOOL_GUIDE[key]:
            parts.append(f"  • {name} — {desc}")
        parts.append("")
    return "\n".join(parts).strip()


def handle_tool_command(cmd_text: str, confirmed: bool = False, scope: Optional[str] = None) -> str:
    txt = (cmd_text or "").strip()
    tools = load_registry()

    if txt in ("/tools", "/tools guide", "/tools камери rf foren"):
        lines = [f"Налични инструменти в registry ({len(tools)}):"]
        for t in tools:
            lines.append(f"  • {t['name']} [{t['category']}] — {t['purpose']}")
        lines.append("")
        lines.append(format_chat_option_guide())
        return "\n".join(lines)

    if txt.startswith("/tools "):
        cat = txt.split(" ", 1)[1].strip().lower()
        if cat in ("guide", "справка", "описание"):
            return format_chat_option_guide()
        matched = [t for t in tools if t["category"].lower() == cat]
        if not matched:
            return f"Няма намерени инсталирани инструменти за категория «{cat}»."
        return "\n".join([f"Категория {cat} ({len(matched)}):"] + [f"  • {t['name']} — {t['purpose']}" for t in matched])

    if txt.startswith("/tool "):
        name = txt.split(" ", 1)[1].strip().lower()
        found = next((t for t in tools if t["name"].lower() == name), None)
        if not found:
            write_audit({"cmd": txt, "status": "not_found"})
            return f"Инструментът «{name}» не е открит в наличния registry (registry.json)."

        if found.get("requires_confirmation_for_active") and (not confirmed or not scope):
            write_audit({"cmd": txt, "tool": found["name"], "status": "confirmation_required", "scope": scope})
            return (
                f"Инструмент: {found['name']} ({found['purpose']}).\n"
                f"По подразбиране се изпълняват само безопасни/read-only проверки. "
                f"За активно действие е нужен изричен scope и потвърждение (confirmed=True)."
            )

        write_audit({"cmd": txt, "tool": found["name"], "status": "approved_safe_plan", "scope": scope or "read-only"})
        return (
            f"Инструмент: {found['name']} [{found['category']}]\n"
            f"Предназначение: {found['purpose']}\n"
            f"Път: {found['path']}\n"
            f"Статус: Подготвен безопасен план в scope={scope or 'read-only'} (записано в audit.jsonl)."
        )

    return "Използвай /tools, /tools <category> или /tool <name>."
