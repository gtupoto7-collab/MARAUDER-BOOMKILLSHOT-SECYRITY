import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", "1478"))

PROFILES = {
    "GENERAL": "Отговаряй ясно, практично и директно.",
    "DV_LAWS": "Фокус върху нови закони, промени и уредба (Държавен вестник): какво се променя, кого засяга, кога влиза в сила.",
    "3D_CODE": "Фокус върху 3D геометрия, сцени, шейдъри и код (Three.js / WebGL / OpenSCAD).",
}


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

        profile = str(payload.get("profile") or "GENERAL")
        prompt = str(payload.get("prompt") or "")
        file_name = payload.get("file_name")
        has_cam = bool(payload.get("has_cam"))
        three_d = bool(payload.get("three_d"))
        system_hint = PROFILES.get(profile, PROFILES["GENERAL"])

        reply_lines = [
            f"Profile: {profile}",
            f"System rule: {system_hint}",
            f"Inputs -> prompt='{prompt or '-'}' | file={file_name or 'none'} | cam_frame={'yes' if has_cam else 'no'}",
        ]

        if profile == "DV_LAWS":
            reply_lines.append(
                "DV Radar hint: Свържи тук реалния източник/парсер за нови броеве на Държавен вестник и подай текста на LLM API."
            )
        elif profile == "3D_CODE" or three_d:
            reply_lines.append(
                "3D Mode hint: Готово за връзване към LLM генератор на 3D сцени/код."
            )
        else:
            reply_lines.append(
                "Status: Опциите са получени коректно в бекенда. Свържи тук истинския LLM API ключ/клиент."
            )

        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(
            json.dumps({"reply": "\n".join(reply_lines)}, ensure_ascii=False).encode("utf-8")
        )


if __name__ == "__main__":
    print(f"MARAUDER I/O running on http://{HOST}:{PORT}")
    ThreadingHTTPServer((HOST, PORT), MarauderHandler).serve_forever()
