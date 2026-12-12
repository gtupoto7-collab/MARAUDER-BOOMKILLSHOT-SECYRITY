from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

app = FastAPI()

class RunRequest(BaseModel):
    prompt: str = ""
    fileName: str | None = None
    threeDMod: bool = False

@app.get("/")
def home():
    return FileResponse("index.html")

@app.post("/api/run")
def run_endpoint(req: RunRequest):
    cmd = req.prompt.strip()
    if "закон" in cmd.lower() or "дв" in cmd.lower() or "държавен вестник" in cmd.lower():
        reply = (
            f"[MARAUDER DV-RADAR] Проверка за заявка: '{cmd}' "
            f"(3D MOD: {'ON' if req.threeDMod else 'OFF'}). "
            "Свържи тук реалния scraper/източник за Държавен вестник."
        )
    else:
        reply = (
            f"[MARAUDER OK] Получих: '{cmd}' | "
            f"Файл: {req.fileName or 'няма'} | "
            f"3D MOD: {'ON' if req.threeDMod else 'OFF'}"
        )
    return {"reply": reply}
