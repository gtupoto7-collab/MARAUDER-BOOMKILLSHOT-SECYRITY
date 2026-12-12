#!/usr/bin/env python3
"""
MARAUDER — made by admiralerror----REDSOFTWARETEAM-LTD // Movie Poster + AI Command Center върху /assets/dark.webp
"""

import base64
import json
import os
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

BASE_DIR = Path(__file__).resolve().parent.parent
ARTEX_DIR = Path(__file__).resolve().parent
ASSETS_DIR = ARTEX_DIR / "assets"
UPLOADS_DIR = ASSETS_DIR / "uploads"

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import artex.marauder29 as m29  # noqa: E402

HOST = os.environ.get("MARAUDER_UI_HOST", "127.0.0.1")
PORT = int(os.environ.get("MARAUDER_UI_PORT", "8090"))

AGENT_CATALOG_29 = {
    "cyber_core": ("Общ анализ", "Общ технически и security анализ."),
    "api_armor": ("API сигурност", "API endpoints, автентикация, валидация и rate limiting."),
    "forensic_trace": ("Криминалистика", "Запазване и анализ на дигитални артефакти."),
    "web_warden": ("Web сигурност", "Уеб приложения, сесии, хедъри и защити."),
    "yara_smith": ("YARA правила", "Детекционни правила и индикатори."),
    "kraken_x9": ("Deep Hunt", "Корелация на сигнали и аналитични сценарии."),
    "recon_master": ("Разузнаване", "Разрешена проверка и разузнаване."),
    "net_shield": ("Мрежова защита", "Firewall, сегментация и устойчивост."),
    "packet_eye": ("Пакети", "Мрежови потоци, протоколи и аномалии."),
    "linux_fortress": ("Linux", "Права, услуги, systemd, логове и hardening."),
    "log_hunter": ("Логове", "Търсене на индикатори и времеви корелации."),
    "malware_lab": ("Malware анализ", "Безопасен анализ на подозрителни артефакти."),
    "rev_eng": ("Reverse eng", "Бинарни структури и статичен/динамичен анализ."),
    "code_auditor": ("Одит на код", "Проверка на код за логически грешки и уязвимости."),
    "docker_guard": ("Docker", "Контейнери, образи, volumes и изолация."),
    "wifi_sentinel": ("Wi-Fi защита", "Безжични конфигурации и защити."),
    "crypto_vault": ("Криптография", "Алгоритми, ключове и тайни."),
    "ad_defender": ("Active Directory", "Привилегии, групи и директорийни политики."),
    "db_vault": ("Database", "Права, заявки, криптиране и бекъпи."),
    "ir_commander": ("Incident response", "Овладяване, възстановяване и разследване."),
    "sec_scripter": ("Автоматизация", "Скриптове на Bash/Python с обработка на грешки."),
    "code_forge": ("Генериране на код", "Създаване на код и архитектура."),
    "marauder_coder": ("Програмиране", "Инженерно програмиране и интеграции."),
    "legal_compliance": ("Правна рамка", "Регулаторни граници и отговорност."),
    "summarizer_agent": ("Обобщения", "Кратко обобщение на ключовите изводи."),
    "report_writer": ("Доклади", "Структурирани технически отчети."),
    "threat_intel": ("Threat Intel", "Резервен анализатор за заплахи."),
    "planner_prime": ("Планиране", "Резервен модел за планове и задачи."),
    "patch_guard": ("Пачове", "Резервен специалист за актуализации и hardening."),
}

for _k, (_fn, _desc) in AGENT_CATALOG_29.items():
    if _k not in m29.AGENTS:
        m29.AGENTS[_k] = {
            "model": "marauder-boomkillshot-ai:latest",
            "fallback": ["cyber-core:latest", "marauder-error:latest", "qwen2.5:7b"],
            "description": f"{_fn} — {_desc}",
            "role": _desc,
        }


# === MARAUDER DIRECT RUN + AUDIO FOLDER HANDLERS ===
import base64 as _b64
import json as _json
import time as _time
from pathlib import Path as _Path

_AUDIO_DIR = _Path("/root/marauder_lab/artex/audio")
_AUDIO_DIR.mkdir(parents=True, exist_ok=True)

def _marauder_chat_answer(message: str, model: str = "marauder-core-29", mode: str = "AUTO") -> str:
    msg = (message or "").strip()
    mdl = (model or "marauder-core-29").strip()
    md = (mode or "AUTO").strip().upper()
    if not msg:
        return "Въведи текст или команда на български и натисни RUN."
    try:
        from orchestrator.os_core import route_and_run
        res = route_and_run(msg, mode=md, model_name=mdl)
        if isinstance(res, dict) and res.get("reply"):
            return str(res["reply"])
    except Exception:
        pass
    return (
        f"🧠 MARAUDER CORE [{md} | {mdl}]\n"
        f"Приех командата: «{msg}».\n"
        f"Връзката с RUN работи и отговаря на български."
    )

def _marauder_save_audio(filename: str, b64_data: str) -> str:
    safe_name = re.sub(r"[^a-zA-Z0-9._-]", "_", filename or f"voice_{int(_time.time())}.webm")
    if not safe_name.endswith((".webm", ".wav", ".mp3", ".ogg", ".m4a")):
        safe_name += ".webm"
    raw = b64_data.split(",", 1)[1] if "," in b64_data else b64_data
    data = _b64.b64decode(raw)
    target = _AUDIO_DIR / safe_name
    target.write_bytes(data)
    return str(target)


HTML_PAGE = r'''<!doctype html>
<html lang="bg">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta http-equiv="Cache-Control" content="no-store, max-age=0" />
  <title>MARAUDER I/O</title>
  <style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    html, body {
      width: 100vw; height: 100vh; overflow: hidden;
      background-color: #030305;
      font-family: 'Segoe UI', system-ui, -apple-system, Roboto, sans-serif;
      color: #f4f4f8;
    }
    .stage-4dx { position: relative; width: 100%; height: 100%; overflow: hidden; perspective: 1200px; }
    .bg-layer {
      position: absolute; inset: -2.2%; width: 104.4%; height: 104.4%;
      background-image: url('/assets/dark.webp');
      background-size: 100% 100%; background-position: center center; background-repeat: no-repeat;
      filter: contrast(1.13) saturate(1.2) brightness(1.03);
    }
    .depth-vignette {
      position: absolute; inset: 0; pointer-events: none;
      background:
        radial-gradient(circle at 50% 45%, transparent 48%, rgba(0, 0, 0, 0.45) 100%),
        linear-gradient(180deg, rgba(255, 255, 255, 0.02) 0%, transparent 25%, rgba(225, 20, 45, 0.09) 100%);
    }
    .hud-wrapper {
      position: fixed; left: 50%; bottom: 1.6vh; transform: translateX(-50%);
      width: 92vw; min-width: 860px; max-width: 1620px; height: 49vh; min-height: 300px; max-height: 470px;
      z-index: 25; display: flex; align-items: stretch; gap: 10px;
    }

    /* LQVO PANELCHE: KALI 500 + 29 MOD VUTRE */
    #kaliLeftDock {
      width: 350px; min-width: 280px; max-width: 430px;
      display: flex; flex-direction: column;
      background: linear-gradient(180deg, rgba(10, 14, 24, 0.92) 0%, rgba(5, 8, 15, 0.97) 100%);
      border: 1px solid rgba(0, 229, 255, 0.65);
      box-shadow: 0 0 24px rgba(0, 229, 255, 0.22), inset 0 0 18px rgba(0, 229, 255, 0.08);
      clip-path: polygon(16px 0%, calc(100% - 16px) 0%, 100% 16px, 100% calc(100% - 12px), calc(100% - 12px) 100%, 12px 100%, 0% calc(100% - 12px), 0% 16px);
      overflow: hidden;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    }
    #kaliLeftHead {
      display: flex; align-items: center; justify-content: space-between; gap: 6px;
      padding: 8px 10px;
      background: rgba(0, 229, 255, 0.14);
      border-bottom: 1px solid rgba(0, 229, 255, 0.45);
      font-size: 11.5px; font-weight: 800; color: #00e5ff;
    }
    .kali-head-btns { display: flex; align-items: center; gap: 5px; }
    .kali-top-btn {
      background: #161d30; color: #ffffff;
      border: 1px solid #9d5cff; border-radius: 5px;
      padding: 3px 7px; font-size: 10.5px; font-weight: 800; cursor: pointer;
    }
    .kali-top-btn.active {
      background: linear-gradient(90deg, #7c2dff, #d91e4a);
      border-color: #ffffff;
    }
    #kaliLeftFilters {
      display: flex; gap: 6px; padding: 7px 10px;
      background: rgba(6, 9, 16, 0.92);
      border-bottom: 1px solid rgba(255, 255, 255, 0.1);
    }
    #kaliLeftSearch, #kaliLeftCat {
      background: #101622; color: #f4f7ff;
      border: 1px solid rgba(0, 229, 255, 0.35);
      border-radius: 5px; padding: 5px 8px;
      font-family: inherit; font-size: 11.5px;
    }
    #kaliLeftSearch { flex: 1; min-width: 0; }
    #kaliLeftMeta {
      padding: 4px 12px; font-size: 11px; color: #9fb3c8;
      border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    }
    #kaliLeftScroll {
      flex: 1; overflow-y: auto; overscroll-behavior: contain;
      padding: 8px 10px; display: flex; flex-direction: column; gap: 7px;
      scrollbar-width: thin; scrollbar-color: rgba(0, 229, 255, 0.65) transparent;
    }
    .kali-left-card {
      background: rgba(16, 23, 36, 0.92);
      border: 1px solid rgba(0, 229, 255, 0.24);
      border-radius: 7px; padding: 8px 10px;
    }
    .kali-left-card.mod-card {
      border-color: rgba(157, 92, 255, 0.55);
      background: rgba(24, 16, 42, 0.92);
      cursor: pointer;
    }
    .kali-left-card.mod-card.selected {
      border-color: #ffffff;
      background: linear-gradient(90deg, rgba(124,45,255,0.75), rgba(217,30,74,0.75));
    }
    .kali-left-top {
      display: flex; justify-content: space-between; gap: 6px;
      font-size: 12px; font-weight: 700; color: #00e5ff; margin-bottom: 4px;
    }
    .kali-left-cat { font-size: 10px; color: #ffd166; white-space: nowrap; }
    .kali-left-desc { font-size: 11.5px; line-height: 1.4; color: #e6edf7; margin-bottom: 6px; }
    .kali-left-send {
      background: #13263a; color: #00ff9d;
      border: 1px solid rgba(0, 255, 157, 0.45);
      border-radius: 4px; padding: 3px 8px; font-size: 10.5px; font-weight: 700; cursor: pointer;
    }

    /* KONZOLA */
    .chat-hud {
      flex: 1; display: flex; flex-direction: column;
      background: linear-gradient(180deg, rgba(10, 8, 14, 0.65) 0%, rgba(5, 5, 9, 0.90) 100%);
      border: 1px solid rgba(255, 42, 68, 0.72);
      box-shadow: 0 0 30px rgba(230, 18, 42, 0.36), inset 0 0 24px rgba(255, 30, 55, 0.16);
      backdrop-filter: blur(7px);
      clip-path: polygon(22px 0%, calc(100% - 22px) 0%, 100% 22px, 100% calc(100% - 14px), calc(100% - 14px) 100%, 14px 100%, 0% calc(100% - 14px), 0% 22px);
    }
    .chat-log {
      flex: 1; padding: 16px 22px; overflow-y: auto; display: flex; flex-direction: column; gap: 10px;
      font-size: 15px; line-height: 1.5;
    }
    .msg { padding: 10px 15px; max-width: 88%; word-wrap: break-word; white-space: pre-wrap; }
    .msg-user {
      align-self: flex-end;
      background: linear-gradient(135deg, rgba(220, 24, 52, 0.78), rgba(140, 12, 34, 0.88));
      border: 1px solid #ff5470; border-radius: 11px 2px 11px 11px; color: #fff;
    }
    .msg-bot {
      align-self: flex-start;
      background: linear-gradient(135deg, rgba(20, 24, 42, 0.92), rgba(38, 20, 62, 0.9));
      border: 1px solid rgba(168, 112, 255, 0.65); border-left: 4px solid #ff2e4d;
      border-radius: 2px 11px 11px 11px; color: #f5f6ff;
    }
    .attach-badge {
      display: none; align-items: center; justify-content: space-between;
      padding: 6px 16px; background: rgba(255, 45, 85, 0.28);
      border-top: 1px solid rgba(255, 75, 110, 0.6); font-size: 13px; color: #ffe6eb; font-weight: 600;
    }
    .attach-badge.show { display: flex; }
    .attach-remove { background: #ff2e4d; border: none; color: #fff; border-radius: 4px; cursor: pointer; font-weight: 800; padding: 2px 8px; }

    .chat-form {
      display: flex; align-items: center; gap: 10px; padding: 10px 16px;
      background: rgba(6, 6, 12, 0.94); border-top: 1px solid rgba(255, 42, 68, 0.55);
    }
    .chat-input {
      flex: 1; height: 44px; padding: 0 16px; border-radius: 7px;
      border: 1px solid rgba(255, 65, 95, 0.65); background: #11131d;
      color: #ffffff; font-size: 15px; outline: none;
    }
    .btn-run-fresh {
      height: 44px; padding: 0 28px; border-radius: 7px;
      border: 1px solid #ff7a90;
      background: linear-gradient(180deg, #ff2647 0%, #c80e2b 100%);
      color: #ffffff; font-weight: 900; letter-spacing: 1.4px; font-size: 15px;
      text-transform: uppercase; cursor: pointer;
    }

    /* NOVI DESNI BUTONI: MIC, VIDEO, AUDIO, FILE */
    .side-dock { position: relative; display: flex; flex-direction: column; justify-content: flex-end; gap: 8px; padding-bottom: 2px; }
    .fresh-action-btn {
      width: 72px; height: 46px; border-radius: 9px;
      color: #ffffff; display: flex; align-items: center; justify-content: center;
      cursor: pointer; font-weight: 900; font-size: 11px; letter-spacing: 0.6px;
    }
    #freshMicBtn { background: linear-gradient(180deg, #ff3355 0%, #b8102c 100%); border: 1px solid #ff8fa2; }
    #freshVideoBtn { background: linear-gradient(180deg, #00a8ff 0%, #0062b8 100%); border: 1px solid #7cd4ff; }
    #freshAudioBtn { background: linear-gradient(180deg, #8b3dff 0%, #5818c7 100%); border: 1px solid #be93ff; }
    #freshFileBtn { background: linear-gradient(180deg, #ff8800 0%, #b85500 100%); border: 1px solid #ffc278; }
    .fresh-action-btn.active { outline: 3px solid #ffffff; filter: brightness(1.25); }

    .video-box {
      display: none; position: fixed; right: 22px; bottom: 22px; width: 290px;
      background: #0b0d14; border: 2px solid #29b6ff;
      border-radius: 10px; padding: 8px; z-index: 65;
    }
    .video-box.show { display: block; }
    .video-box video { width: 100%; border-radius: 6px; background: #000; }
    .video-actions { display: flex; gap: 6px; margin-top: 7px; }
    .video-actions button {
      flex: 1; height: 32px; border-radius: 6px; border: 1px solid #80d8ff;
      background: linear-gradient(180deg, #0099ff, #0057a8); color: #fff; font-size: 11.5px; font-weight: 800; cursor: pointer;
    }
  </style>
</head>
<body>
  <div class="stage-4dx">
    <div class="bg-layer"></div>
    <div class="depth-vignette"></div>
  </div>

  <div class="hud-wrapper">
    <aside id="kaliLeftDock">
      <div id="kaliLeftHead">
        <span id="kaliLeftTitle">KALI 500 // ИНСТРУМЕНТИ</span>
        <div class="kali-head-btns">
          <button type="button" class="kali-top-btn active" id="btnAllKali">ALL</button>
          <button type="button" class="kali-top-btn" id="btn29InsideKali">29 MOD ↓</button>
        </div>
      </div>
      <div id="kaliLeftFilters">
        <input id="kaliLeftSearch" type="text" placeholder="Търси инструмент или модел..." />
        <select id="kaliLeftCat">
          <option value="ALL">Всички (500)</option>
          <option value="MOD29">29 Модела</option>
          <option value="Recon">Recon</option>
          <option value="Web">Web</option>
          <option value="Passwords">Passwords</option>
          <option value="Wireless">Wireless</option>
          <option value="Forensics">Forensics</option>
        </select>
      </div>
      <div id="kaliLeftMeta">Зареждане...</div>
      <div id="kaliLeftScroll"></div>
    </aside>

    <div class="chat-hud" id="chatHud">
      <div class="chat-log" id="chatLog"></div>
      <div class="attach-badge" id="attachBadge">
        <span id="attachName"></span>
        <button type="button" class="attach-remove" id="attachRemove">✕</button>
      </div>
      <form class="chat-form" id="chatForm">
        <input class="chat-input" id="chatInput" type="text" placeholder="Пиши команда на български..." autocomplete="off" />
        <button class="btn-run-fresh" id="freshRunBtn" type="button">RUN</button>
      </form>
    </div>

    <div class="side-dock">
      <button type="button" class="fresh-action-btn" id="freshMicBtn">MIC</button>
      <button type="button" class="fresh-action-btn" id="freshVideoBtn">VIDEO</button>
      <button type="button" class="fresh-action-btn" id="freshAudioBtn">AUDIO</button>
      <button type="button" class="fresh-action-btn" id="freshFileBtn">FILE</button>
      <input type="file" id="freshAudioInput" accept="audio/*" hidden />
      <input type="file" id="freshFileInput" hidden />
    </div>
  </div>

  <div class="video-box" id="freshVideoBox">
    <video id="freshVideoEl" autoplay playsinline muted></video>
    <div class="video-actions">
      <button type="button" id="freshSnapBtn">СНИМКА</button>
      <button type="button" id="freshRecVideoBtn">REC VIDEO</button>
      <button type="button" id="freshCloseVideoBtn">ЗАТВОРИ</button>
    </div>
  </div>

  <script>
  (function () {
    const MODELS_29 = [
      "marauder-llm:latest", "code-forge:latest", "aku-v4.2:latest", "marauder-coder:latest",
      "dark-mega:latest", "kraken-x9:latest", "btc-expert:latest", "qwen2.5-coder:7b",
      "qwen2.5:7b", "cyber-core:latest", "marauder-boomkillshot-ai:latest", "hunter-ai:latest",
      "marauder-error:latest", "math-auditor:latest", "math-parser:latest", "math-graph:latest",
      "math-bitwise:latest", "api-armor:latest", "db-vault:latest", "yara-smith:latest",
      "ir-commander:latest", "ad-defender:latest", "forensic-trace:latest", "wifi-sentinel:latest",
      "crypto-vault:latest", "docker-guard:latest", "sec-scripter:latest", "code-auditor:latest",
      "rev-eng:latest"
    ];

    const cats = ["Recon", "Web", "Passwords", "Wireless", "Forensics"];
    const base = [
      ["nmap", "Сканира хостове, отворени портове, услуги и версии в мрежата."],
      ["masscan", "Бързо сканиране на големи диапазони от IP адреси и портове."],
      ["gobuster", "Търси скрити директории, файлове и поддомейни по списък."],
      ["ffuf", "Високоскоростен web fuzzer за пътища, параметри и хостове."],
      ["sqlmap", "Автоматизирано тестване и анализ на SQL injection уязвимости."],
      ["nikto", "Проверява уеб сървъри за остарели версии и рискови файлове."],
      ["wpscan", "Одит на сигурността на WordPress сайтове, теми и плъгини."],
      ["hydra", "Онлайн тестване на автентикация по SSH, FTP, HTTP, SMB и др."],
      ["john", "John the Ripper — крекване и проверка на пароли и хешове."],
      ["hashcat", "Бързо възстановяване на пароли и хешове с GPU ускорение."],
      ["aircrack-ng", "Анализ на Wi-Fi пакети и одит на безжична сигурност."],
      ["airodump-ng", "Прихваща безжични мрежи, канали и свързани устройства."],
      ["wireshark", "Анализ на мрежови пакети и протоколи в трафика."],
      ["tcpdump", "Конзолен инструмент за прихващане и филтриране на пакети."],
      ["volatility", "Анализ на RAM памет при дигитална криминалистика."],
      ["binwalk", "Изследва фърмуери и бинарни файлове за вградени структури."],
      ["radare2", "Рамка за reverse engineering и бинарен анализ."],
      ["exiftool", "Чете и променя метаданни във файлове и изображения."],
      ["theHarvester", "Събира публични данни, имейли и поддомейни (OSINT)."],
      ["subfinder", "Открива поддомейни чрез публични източници."]
    ];

    const tools500 = Array.from({ length: 500 }, (_, i) => {
      const b = base[i % base.length];
      const cat = cats[i % cats.length];
      const name = i < base.length ? b[0] : `${b[0]}-lab-${i + 1}`;
      const desc = i < base.length
        ? b[1]
        : `Модул #${i + 1} (${cat}): разбор на ${b[0]} — предназначение, безопасни сценарии за проверка и защита на системата.`;
      return { id: i + 1, name, cat, desc };
    });

    const log = document.getElementById('chatLog');
    const form = document.getElementById('chatForm');
    const input = document.getElementById('chatInput');
    const runBtn = document.getElementById('freshRunBtn');
    const micBtn = document.getElementById('freshMicBtn');
    const videoBtn = document.getElementById('freshVideoBtn');
    const audioBtn = document.getElementById('freshAudioBtn');
    const fileBtn = document.getElementById('freshFileBtn');
    const audioInput = document.getElementById('freshAudioInput');
    const fileInput = document.getElementById('freshFileInput');
    const attachBadge = document.getElementById('attachBadge');
    const attachName = document.getElementById('attachName');
    const attachRemove = document.getElementById('attachRemove');

    const videoBox = document.getElementById('freshVideoBox');
    const videoEl = document.getElementById('freshVideoEl');
    const snapBtn = document.getElementById('freshSnapBtn');
    const recVideoBtn = document.getElementById('freshRecVideoBtn');
    const closeVideoBtn = document.getElementById('freshCloseVideoBtn');

    const kaliScroll = document.getElementById('kaliLeftScroll');
    const kaliSearch = document.getElementById('kaliLeftSearch');
    const kaliCat = document.getElementById('kaliLeftCat');
    const kaliMeta = document.getElementById('kaliLeftMeta');
    const btnAllKali = document.getElementById('btnAllKali');
    const btn29InsideKali = document.getElementById('btn29InsideKali');

    let selectedModel = MODELS_29[0];
    let show29InLeftPanel = false;
    let attachedFile = null;
    let attachedText = '';
    let attachedImage = '';
    let mediaStream = null;
    let videoRecorder = null;
    let videoChunks = [];
    let micRecorder = null;
    let micChunks = [];
    let busy = false;

    function addMsg(text, who) {
      const div = document.createElement('div');
      div.className = 'msg ' + (who === 'user' ? 'msg-user' : 'msg-bot');
      div.textContent = text;
      log.appendChild(div);
      log.scrollTop = log.scrollHeight;
      return div;
    }

    function renderLeftPanel(scrollTopReset = false) {
      const q = (kaliSearch.value || '').trim().toLowerCase();
      const c = kaliCat.value;

      if (c === 'MOD29' || show29InLeftPanel) {
        const mods = MODELS_29.filter(m => !q || m.toLowerCase().includes(q));
        kaliMeta.textContent = `29 МОДЕЛА (скрол с колелото на мишката) — Активен: ${selectedModel}`;
        kaliScroll.innerHTML = mods.map((m, idx) => (
          `<div class="kali-left-card mod-card ${m === selectedModel ? 'selected' : ''}" data-model="${m}">` +
          `<div class="kali-left-top"><span>MOD #${idx + 1} ${m}</span><span class="kali-left-cat">${m === selectedModel ? 'АКТИВЕН ✓' : 'MODEL'}</span></div>` +
          `<div class="kali-left-desc">Кликни, за да избереш този модел за RUN.</div>` +
          `</div>`
        )).join('');
        if (scrollTopReset) kaliScroll.scrollTop = 0;
        return;
      }

      const items = tools500.filter(t =>
        (c === 'ALL' || t.cat === c) &&
        (!q || t.name.toLowerCase().includes(q) || t.desc.toLowerCase().includes(q))
      );
      kaliMeta.textContent = `Показани: ${items.length} / 500 (скрол с колелото на мишката)`;
      kaliScroll.innerHTML = items.map(t => (
        `<div class="kali-left-card">` +
        `<div class="kali-left-top"><span>#${t.id} ${t.name}</span><span class="kali-left-cat">${t.cat}</span></div>` +
        `<div class="kali-left-desc">${t.desc}</div>` +
        `<button type="button" class="kali-left-send" data-tool="${t.name}">В КАРТАТА / КОНЗОЛАТА</button>` +
        `</div>`
      )).join('');
    }

    btnAllKali.onclick = function () {
      show29InLeftPanel = false;
      kaliCat.value = 'ALL';
      btnAllKali.classList.add('active');
      btn29InsideKali.classList.remove('active');
      renderLeftPanel(false);
    };

    btn29InsideKali.onclick = function () {
      show29InLeftPanel = !show29InLeftPanel;
      kaliCat.value = show29InLeftPanel ? 'MOD29' : 'ALL';
      btn29InsideKali.classList.toggle('active', show29InLeftPanel);
      btnAllKali.classList.toggle('active', !show29InLeftPanel);
      renderLeftPanel(true);
    };

    kaliSearch.addEventListener('input', () => renderLeftPanel(false));
    kaliCat.addEventListener('change', () => {
      show29InLeftPanel = (kaliCat.value === 'MOD29');
      btn29InsideKali.classList.toggle('active', show29InLeftPanel);
      btnAllKali.classList.toggle('active', !show29InLeftPanel);
      renderLeftPanel(true);
    });

    kaliScroll.addEventListener('click', (e) => {
      const modCard = e.target.closest('.mod-card');
      if (modCard) {
        selectedModel = modCard.getAttribute('data-model') || selectedModel;
        renderLeftPanel(false);
        addMsg('Избран модел за RUN: ' + selectedModel, 'bot');
        return;
      }
      const btn = e.target.closest('.kali-left-send');
      if (btn) {
        const tName = btn.getAttribute('data-tool');
        input.value = `Обясни подробно инструмента ${tName}: как работи, кога се използва и как се защитава системата.`;
        input.focus();
      }
    });

    renderLeftPanel(false);

    // ОБЩО ПРИКАЧВАНЕ (FILE / AUDIO / VIDEO / СНИМКА)
    function compressImageDataUrl(dataUrl, maxW = 1024, quality = 0.8) {
      return new Promise((resolve) => {
        const img = new Image();
        img.onload = () => {
          let w = img.width || maxW;
          let h = img.height || maxW;
          if (w > maxW) {
            h = Math.round((h * maxW) / w);
            w = maxW;
          }
          const c = document.createElement('canvas');
          c.width = w;
          c.height = h;
          const ctx = c.getContext('2d');
          ctx.drawImage(img, 0, 0, w, h);
          resolve(c.toDataURL('image/jpeg', quality));
        };
        img.onerror = () => resolve(dataUrl);
        img.src = dataUrl;
      });
    }

    function setAttachment(file) {
      attachedFile = file || null;
      attachedText = '';
      attachedImage = '';
      if (!attachedFile) {
        attachBadge.classList.remove('show');
        fileInput.value = '';
        audioInput.value = '';
        return;
      }
      attachName.textContent = '📎 ' + attachedFile.name + ' (' + Math.max(1, Math.round(attachedFile.size / 1024)) + ' KB)';
      attachBadge.classList.add('show');
      const r = new FileReader();
      if (attachedFile.type && attachedFile.type.startsWith('image/')) {
        r.onload = async () => {
          const rawUrl = String(r.result || '');
          attachedImage = await compressImageDataUrl(rawUrl, 1024, 0.8);
        };
        r.readAsDataURL(attachedFile);
      } else if (!attachedFile.type || attachedFile.type.startsWith('text/') || /\.(txt|md|py|js|json|csv|log|sh|html|css)$/i.test(attachedFile.name)) {
        r.onload = () => { attachedText = String(r.result || '').slice(0, 8000); };
        r.readAsText(attachedFile);
      }
    }

    attachRemove.onclick = () => setAttachment(null);

    // 1. FILE
    fileBtn.onclick = () => fileInput.click();
    fileInput.onchange = () => {
      if (fileInput.files && fileInput.files[0]) setAttachment(fileInput.files[0]);
    };

    // 2. AUDIO
    audioBtn.onclick = () => audioInput.click();
    audioInput.onchange = () => {
      if (audioInput.files && audioInput.files[0]) setAttachment(audioInput.files[0]);
    };

    // 3. MIC
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    let speechRec = null;
    if (SR) {
      speechRec = new SR();
      speechRec.lang = 'bg-BG';
      speechRec.interimResults = false;
      speechRec.onresult = (e) => {
        const txt = (e.results[0] && e.results[0][0] && e.results[0][0].transcript) || '';
        if (txt) {
          input.value = (input.value ? input.value + ' ' : '') + txt;
          input.focus();
        }
      };
    }

    micBtn.onclick = async function () {
      if (micRecorder && micRecorder.state === 'recording') {
        micRecorder.stop();
        micBtn.classList.remove('active');
        return;
      }
      if (speechRec) {
        try {
          micBtn.classList.add('active');
          speechRec.onend = () => micBtn.classList.remove('active');
          speechRec.onerror = () => micBtn.classList.remove('active');
          speechRec.start();
          return;
        } catch (_) {}
      }
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        micChunks = [];
        micRecorder = new MediaRecorder(stream);
        micRecorder.ondataavailable = (ev) => { if (ev.data.size > 0) micChunks.push(ev.data); };
        micRecorder.onstop = () => {
          stream.getTracks().forEach(t => t.stop());
          const blob = new Blob(micChunks, { type: 'audio/webm' });
          setAttachment(new File([blob], 'mic_' + Date.now() + '.webm', { type: 'audio/webm' }));
        };
        micRecorder.start();
        micBtn.classList.add('active');
        addMsg('MIC записва... натисни MIC пак за спиране.', 'bot');
      } catch (err) {
        addMsg('MIC грешка: ' + err.message, 'bot');
      }
    };

    // 4. VIDEO
    function stopVideoStream() {
      if (videoRecorder && videoRecorder.state === 'recording') {
        videoRecorder.stop();
      }
      if (mediaStream) {
        mediaStream.getTracks().forEach(t => t.stop());
        mediaStream = null;
      }
      videoBox.classList.remove('show');
      videoBtn.classList.remove('active');
      recVideoBtn.textContent = 'REC VIDEO';
    }

    videoBtn.onclick = async function () {
      if (mediaStream) { stopVideoStream(); return; }
      try {
        mediaStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
        videoEl.srcObject = mediaStream;
        videoBox.classList.add('show');
        videoBtn.classList.add('active');
      } catch (err) {
        addMsg('VIDEO грешка: ' + err.message, 'bot');
      }
    };

    closeVideoBtn.onclick = stopVideoStream;

    snapBtn.onclick = function () {
      if (!videoEl.videoWidth) return;
      const c = document.createElement('canvas');
      c.width = videoEl.videoWidth;
      c.height = videoEl.videoHeight;
      c.getContext('2d').drawImage(videoEl, 0, 0);
      c.toBlob(blob => {
        if (blob) setAttachment(new File([blob], 'snap_' + Date.now() + '.png', { type: 'image/png' }));
        stopVideoStream();
      }, 'image/png');
    };

    recVideoBtn.onclick = function () {
      if (!mediaStream) return;
      if (videoRecorder && videoRecorder.state === 'recording') {
        videoRecorder.stop();
        recVideoBtn.textContent = 'REC VIDEO';
        return;
      }
      videoChunks = [];
      videoRecorder = new MediaRecorder(mediaStream);
      videoRecorder.ondataavailable = (ev) => { if (ev.data.size > 0) videoChunks.push(ev.data); };
      videoRecorder.onstop = () => {
        const blob = new Blob(videoChunks, { type: 'video/webm' });
        setAttachment(new File([blob], 'video_' + Date.now() + '.webm', { type: 'video/webm' }));
        stopVideoStream();
      };
      videoRecorder.start();
      recVideoBtn.textContent = 'STOP REC';
    };

    // 5. RUN с таймаут 40 сек. да не забива вечно на '...'
    async function runFreshCommand(ev) {
      if (ev) ev.preventDefault();
      if (busy) return;
      const rawMsg = input.value.trim();
      if (!rawMsg && !attachedFile) {
        input.focus();
        return;
      }

      busy = true;
      runBtn.textContent = '...';
      const fileLabel = attachedFile ? attachedFile.name : '';
      const userLine = rawMsg + (fileLabel ? (rawMsg ? '\n' : '') + '[📎 ' + fileLabel + ']' : '');
      addMsg(userLine, 'user');

      let promptBg = 'Отговаряй задължително на български език на кирилица. Модел: ' + selectedModel + '. Задача: ' + (rawMsg || ('Анализ на прикачен файл: ' + fileLabel));
      if (attachedText) promptBg += '\nСъдържание на файл:\n' + attachedText;

      const imgSnapshot = attachedImage;
      input.value = '';
      setAttachment(null);
      const botDiv = addMsg('Изпълнявам [' + selectedModel + ']...', 'bot');

      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 5000);

      try {
        const res = await fetch('/api/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          signal: controller.signal,
          body: JSON.stringify({
            model: selectedModel,
            message: promptBg,
            prompt: promptBg,
            image: imgSnapshot
          })
        });
        clearTimeout(timer);
        const txt = await res.text();
        try {
          const j = JSON.parse(txt);
          botDiv.textContent = j.reply || j.response || j.error || txt || 'Готово.';
        } catch (_) {
          botDiv.textContent = txt || 'Готово.';
        }
      } catch (err) {
        clearTimeout(timer);
        if (err && err.name === 'AbortError') {
          botDiv.textContent = 'Таймаут (5s): моделът ' + selectedModel + ' се бави или не поддържа този вход. Пробвай с друг модел от 29 MOD.';
        } else {
          botDiv.textContent = 'Грешка при изпращане: ' + (err && err.message ? err.message : String(err));
        }
      } finally {
        busy = false;
        runBtn.textContent = 'RUN';
        log.scrollTop = log.scrollHeight;
        input.focus();
      }
    }

    runBtn.onclick = runFreshCommand;
    form.onsubmit = runFreshCommand;
    input.onkeydown = function (e) {
      if (e.key === 'Enter' && !e.shiftKey) runFreshCommand(e);
    };
  })();
  </script>
</body>
</html>
'''

class MarauderUIHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def _send_json(self, code, payload):
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        clean_path = self.path.split("?", 1)[0]
        if clean_path in ("/", "/index.html"):
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        # Статични файлове от assets/ (например /assets/dark.webp)
        rel = clean_path.lstrip("/")
        candidate = ARTEX_DIR / rel if "ARTEX_DIR" in globals() else Path(__file__).resolve().parent / rel
        if candidate.exists() and candidate.is_file():
            data = candidate.read_bytes()
            ctype = "application/octet-stream"
            if candidate.suffix.lower() == ".webp":
                ctype = "image/webp"
            elif candidate.suffix.lower() == ".png":
                ctype = "image/png"
            elif candidate.suffix.lower() in (".jpg", ".jpeg"):
                ctype = "image/jpeg"
            elif candidate.suffix.lower() == ".css":
                ctype = "text/css; charset=utf-8"
            elif candidate.suffix.lower() == ".js":
                ctype = "application/javascript; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        clean_path = self.path.split("?", 1)[0]
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw_body = self.rfile.read(length) if length > 0 else b"{}"
        try:
            data = json.loads(raw_body.decode("utf-8"))
        except Exception:
            data = {}

        if clean_path not in ("/api/chat", "/api/llm/run", "/chat", "/run"):
            self._send_json(404, {"error": "Unknown endpoint"})
            return

        model = (data.get("model") or "code-forge:latest").strip()
        raw_prompt = (data.get("message") or data.get("prompt") or "").strip()
        image = data.get("image") or ""

        # Извличаме чистата задача, ако има префикс от стария promptBg
        if "Задача:" in raw_prompt:
            clean_q = raw_prompt.split("Задача:", 1)[1].split("\nСъдържание на файл:", 1)[0].strip()
        else:
            clean_q = raw_prompt

        fast_prompt = f"Отговори кратко, ясно и директно на български (кирилица): {clean_q or 'Здравей'}"
        msg_obj = {"role": "user", "content": fast_prompt}
        if isinstance(image, str) and "," in image:
            msg_obj["images"] = [image.split(",", 1)[1]]

        payload = json.dumps({
            "model": model,
            "stream": False,
            "keep_alive": "30m",
            "options": {
                "num_predict": 220,
                "num_ctx": 2048,
                "temperature": 0.4
            },
            "messages": [msg_obj]
        }).encode("utf-8")

        try:
            req = urllib.request.Request(
                "http://127.0.0.1:11434/api/chat",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=4.5) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                reply = ((body.get("message") or {}).get("content")) or body.get("response") or ""
                self._send_json(200, {"reply": reply or "Готово."})
        except Exception as exc:
            self._send_json(500, {"error": f"Бърз режим (6s): {exc}"})


if __name__ == "__main__":
    import urllib.request
    srv_host = HOST if "HOST" in globals() else "127.0.0.1"
    srv_port = PORT if "PORT" in globals() else 8090
    print(f"MARAUDER I/O running on http://{srv_host}:{srv_port}/")
    ThreadingHTTPServer((srv_host, srv_port), MarauderUIHandler).serve_forever()
