#!/usr/bin/env python3
import json
import os
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

OUT_FILE = Path("/root/marauder_lab/artex/tools/registry.json")

TOOL_CATALOG = {
    # Camera auditing / defensive surveillance & video diagnostics
    "onvif-util": ("camera_audit", "Диагностика и проверка на собствени ONVIF устройства в лаборатория", False),
    "ffmpeg": ("camera_audit", "Обработка и проверка на локални видео/RTSP потоци", False),
    "ffprobe": ("camera_audit", "Анализ на метаданни и параметри на видео потоци", False),
    "vlc": ("camera_audit", "Възпроизвеждане и диагностика на локални потоци", False),
    "opencv": ("camera_audit", "Компютърно зрение и анализ на видео кадри", False),
    "frigate": ("camera_audit", "Локална система за видеонаблюдение и детекция", False),
    "motion": ("camera_audit", "Локална детекция на движение върху камери", False),

    # RF / Flipper lab (local/lab hardware diagnostics & signal inspection)
    "flipper": ("rf_flipper_lab", "Взаимодействие с Flipper Zero устройство в собствена лаборатория", True),
    "rtl_sdr": ("rf_flipper_lab", "Приемане и анализ на радиочестотни сигнали с SDR в лаборатория", False),
    "rtl_433": ("rf_flipper_lab", "Декодиране на ISM/433MHz сигнали от собствени сензори в лаборатория", False),
    "hackrf_info": ("rf_flipper_lab", "Диагностика на HackRF хардуер за лабораторни RF тестове", False),
    "ubertooth-util": ("rf_flipper_lab", "Диагностика на Bluetooth/2.4GHz хардуер в собствена среда", False),

    # Forensics & analysis
    "autopsy": ("forensics", "Дигитална криминалистика и анализ на дискови образи", False),
    "volatility": ("forensics", "Forensic анализ на memory dump и системни артефакти", False),
    "vol": ("forensics", "Volatility CLI за анализ на памет в лаборатория", False),
    "sleuthkit": ("forensics", "Анализ на файлови системи и дискови структури", False),
    "fls": ("forensics", "Изброяване на файлове и записи във файлова система", False),
    "mmls": ("forensics", "Показване на партишън таблици в дискови образи", False),
    "tsk_recover": ("forensics", "Възстановяване на файлове от дискови образи", False),
    "foremost": ("forensics", "Carving и възстановяване на файлове по сигнатури", False),
    "scalpel": ("forensics", "Извличане на файлове от образи по дефинирани правила", False),
    "binwalk": ("forensics", "Анализ и извличане на вградени файлове/фърмуер", False),
    "bulk_extractor": ("forensics", "Извличане на артефакти и низове от образи/дампове", False),
    "exiftool": ("forensics", "Четене и анализ на метаданни във файлове", False),
    "ghidra": ("forensics", "Reverse engineering и статичен анализ на бинарни файлове", False),
    "radare2": ("forensics", "Анализ и дисасемблиране на бинарни файлове", False),
    "r2": ("forensics", "CLI интерфейс на radare2 за анализ на бинарни файлове", False),
    "gdb": ("forensics", "Дебъгване и анализ на изпълнение на програми", False),
    "objdump": ("forensics", "Преглед на секции и дисасемблиране на обектни файлове", False),
    "strings": ("forensics", "Извличане на текстови низове от бинарни файлове", False),
    "readelf": ("forensics", "Анализ на ELF структури и заглавия", False),
    "strace": ("forensics", "Проследяване на системни извиквания на процес", False),
    "ltrace": ("forensics", "Проследяване на библиотечни извиквания на процес", False),

    # Network / Web / Code / Containers / System
    "nmap": ("network", "Откриване на хостове, портове и услуги в разрешена мрежа", True),
    "masscan": ("network", "Бързо откриване на портове в разрешена среда", True),
    "rustscan": ("network", "Бързо сканиране на портове в разрешена среда", True),
    "wireshark": ("network", "Графичен анализ на мрежов трафик и пакети", False),
    "tshark": ("network", "CLI анализ на мрежов трафик и пакети", False),
    "tcpdump": ("network", "Заснемане на мрежови пакети в собствена мрежа", True),
    "zeek": ("network", "Мрежова телеметрия и логове за анализ на трафик", False),
    "suricata": ("network", "IDS/IPS правила и аларми за мрежова защита", False),
    "nikto": ("web", "Базов одит на конфигурация на уеб сървър", True),
    "gobuster": ("web", "Откриване на налични уеб ресурси в собствена среда", True),
    "ffuf": ("web", "HTTP тестване на ресурси в разрешена тестова среда", True),
    "whatweb": ("web", "Идентификация на уеб технологии в разрешена среда", True),
    "lynis": ("system", "Одит на сигурността и конфигурацията на Linux система", False),
    "osquery": ("system", "Системна инвентаризация и телеметрия чрез SQL заявки", False),
    "trivy": ("containers", "Сканиране на контейнерни образи и зависимости за уязвимости", False),
    "grype": ("containers", "Проверка на образи и файлови системи за известни CVE", False),
    "syft": ("containers", "Генериране на списък с компоненти (SBOM)", False),
    "semgrep": ("code", "Статичен анализ на изходен код", False),
    "bandit": ("code", "Статичен анализ на сигурността на Python код", False),
    "gitleaks": ("code", "Откриване на случайно оставени секрети/токени в код", False),
    "yara": ("malware", "Откриване и класификация на файлове по правила", False),
    "clamscan": ("malware", "Сканиране на файлове за известни зловредни сигнатури", False),
}


def get_version(binary: str) -> str:
    for args in ([binary, "--version"], [binary, "-V"], [binary, "version"]):
        try:
            proc = subprocess.run(args, capture_output=True, text=True, timeout=2)
            out = (proc.stdout or proc.stderr or "").strip()
            if out:
                return out.splitlines()[0][:200]
        except Exception:
            continue
    return ""


def main() -> None:
    installed = []
    for name, (category, purpose, active_default) in sorted(TOOL_CATALOG.items()):
        path = shutil.which(name)
        if path:
            installed.append({
                "name": name,
                "path": path,
                "category": category,
                "purpose": purpose,
                "requires_confirmation_for_active": active_default,
                "version": get_version(name),
            })

    path_bins = set()
    for d in os.environ.get("PATH", "").split(":"):
        if not d or not os.path.isdir(d):
            continue
        try:
            for item in os.listdir(d):
                fp = os.path.join(d, item)
                if os.path.isfile(fp) and os.access(fp, os.X_OK):
                    path_bins.add(item)
        except OSError:
            pass

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "installed_count": len(installed),
        "path_executables_count": len(path_bins),
        "tools": installed,
    }

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Registry записан в {OUT_FILE} — реално налични инструменти: {len(installed)}")
    for t in installed:
        print(f"  - {t['name']:16} [{t['category']:14}] {t['purpose']}")


if __name__ == "__main__":
    main()
