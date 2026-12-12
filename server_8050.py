import json
import os
import sqlite3
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

try:
    from kikdawn_bosso import kikdawn_command
except Exception:
    kikdawn_command = None

HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", "1478"))

PROFILES = {
    "GENERAL": "Отговаряй ясно, практично и директно.",
    "DV_LAWS": "Фокус върху нови закони, промени и уредба (Държавен вестник): какво се променя, кого засяга, кога влиза в сила.",
    "3D_CODE": "Фокус върху 3D геометрия, сцени, шейдъри и код (Three.js / WebGL / OpenSCAD).",
}


def query_local_db(prompt: str) -> list[str]:
    db_path = "megatron_offline_brain.db"
    if not os.path.exists(db_path) or not prompt.strip():
        return []
    hits: list[str] = []
    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table';").fetchall()]
        keyword = prompt.strip().split()[0]
        for tbl in tables[:5]:
            cols = [c[1] for c in cur.execute(f"PRAGMA table_info('{tbl}')").fetchall()]
            text_cols = [c for c in cols if c]
            if not text_cols:
                continue
            where_clause = " OR ".join([f"CAST({c} AS TEXT) LIKE ?" for c in text_cols[:3]])
            params = [f"%{keyword}%"] * min(3, len(text_cols))
            rows = cur.execute(f"SELECT * FROM '{tbl}' WHERE {where_clause} LIMIT 2", params).fetchall()
            for r in rows:
                hits.append(f"[{tbl}] " + " | ".join(str(x)[:120] for x in r if x is not None))
        conn.close()
    except Exception:
        pass
    return hits


def try_ollama_reply(prompt: str, system_hint: str, model_choice: str) -> str | None:
    host = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    try:
        with urllib.request.urlopen(host + "/api/tags", timeout=1.2) as resp:
            tags = json.loads(resp.read().decode("utf-8")).get("models", [])
    except Exception:
        return None

    available = [m.get("name") for m in tags if m.get("name")]
    if not available:
        return None

    chosen_model = available[0]
    if model_choice == "reasoning":
        for m in available:
            if "deepseek-r1" in m or "r1" in m:
                chosen_model = m
                break

    body = json.dumps({
        "model": chosen_model,
        "prompt": f"{system_hint}\n\nПотребител: {prompt}",
        "stream": False,
    }).encode("utf-8")
    req = urllib.request.Request(
        host + "/api/generate",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            out = json.loads(resp.read().decode("utf-8"))
            text = (out.get("response") or "").strip()
            return f"[{chosen_model}] {text}" if text else None
    except Exception:
        return None


class MarauderHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self):
        if self.path != "/api/llm/run":
            self.send_response(404)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps({"error": "Not found"}).encode("utf-8"))
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(content_length) if content_length > 0 else b"{}"

        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except Exception:
            payload = {}

        opts = payload.get("llmOptions") if isinstance(payload.get("llmOptions"), dict) else {}
        profile = str(opts.get("profile") or payload.get("profile") or "GENERAL")
        model_choice = str(opts.get("model") or "default")
        prompt = str(payload.get("prompt") or "")
        file_obj = payload.get("file")
        has_file = bool(file_obj or payload.get("file_name"))
        has_cam = bool(payload.get("cameraFrame") or payload.get("has_cam"))
        three_d = bool(opts.get("threeDMod") or payload.get("three_d") or profile == "3D_CODE")
        system_hint = PROFILES.get(profile, PROFILES["GENERAL"])

        boss_plan = None
        if kikdawn_command is not None:
            boss_plan = kikdawn_command(
                prompt=prompt,
                profile=profile,
                has_file=has_file,
                has_cam=has_cam,
                three_d=three_d,
            )

        ollama_text = try_ollama_reply(prompt, system_hint, model_choice) if prompt else None
        db_hits = query_local_db(prompt)

        if ollama_text:
            reply_text = f"[KIKDAWN-AI BOSS -> {profile}] {ollama_text}"
        else:
            active_names = [s["model_name"] for s in (boss_plan or {}).get("assigned_subordinates", [])]
            lines = [
                f"[KIKDAWN-AI BOSS // OFFLINE MODE | PROFILE: {profile}]",
                f"Активни слотове: {', '.join(active_names) if active_names else 'kikdawn-agent-commander'}",
                f"Директива: {system_hint}",
            ]
            if db_hits:
                lines.append("Намерено в локалната база (megatron_offline_brain.db):")
                lines.extend(f"  • {h}" for h in db_hits)
            else:
                lines.append(f"Приета команда: {prompt or '(медия/файл)'}")
            reply_text = "\n".join(lines)

        response_data = {
            "ok": True,
            "boss": "KIKDAWN-AI",
            "profile": profile,
            "reply": reply_text,
            "orchestration": boss_plan,
        }

        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps(response_data, ensure_ascii=False).encode("utf-8"))


if __name__ == "__main__":
    print(f"[MARAUDER I/O // KIKDAWN-AI] Listening on http://{HOST}:{PORT}")
    server = ThreadingHTTPServer((HOST, PORT), MarauderHandler)
    server.serve_forever()
