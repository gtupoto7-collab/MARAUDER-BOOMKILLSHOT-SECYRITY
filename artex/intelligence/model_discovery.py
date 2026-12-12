import json
import urllib.request
from pathlib import Path
from datetime import datetime

URL = "http://127.0.0.1:11434"

def api(endpoint, payload=None):
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        URL + endpoint,
        data=data,
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))

print("=" * 60)
print(" MARAUDER SUPER BRAIN - MODEL DISCOVERY")
print("=" * 60)

inventory = api("/api/tags")
models = inventory.get("models", [])
results = []

for item in models:
    name = item["name"]
    print("\nANALYZING:", name)
    record = {
        "name": name,
        "size": item.get("size"),
        "modified": item.get("modified_at")
    }
    try:
        info = api("/api/show", {"name": name})
        details = info.get("details", {})
        record.update({
            "family": details.get("family"),
            "families": details.get("families"),
            "parameter_size": details.get("parameter_size"),
            "quantization": details.get("quantization_level"),
            "format": details.get("format"),
            "capabilities": info.get("capabilities", [])
        })
        print(" FAMILY:", record["family"])
        print(" PARAMETERS:", record["parameter_size"])
        print(" QUANTIZATION:", record["quantization"])
    except Exception as e:
        record["error"] = str(e)
        print(" ERROR:", e)
    results.append(record)

output = Path("artex/intelligence")
output.mkdir(parents=True, exist_ok=True)

with open(output / "model-inventory.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)

with open(output / "MODEL-INVENTORY.md", "w", encoding="utf-8") as f:
    f.write("# MARAUDER MODEL INTELLIGENCE INVENTORY\n\n")
    f.write("Generated: " + datetime.now().isoformat() + "\n\n")
    f.write("| Model | Family | Parameters | Quantization |\n")
    f.write("|---|---|---|---|\n")
    for m in results:
        f.write(
            f"| {m['name']} "
            f"| {m.get('family')} "
            f"| {m.get('parameter_size')} "
            f"| {m.get('quantization')} |\n"
        )

print("\n" + "=" * 60)
print("DISCOVERY COMPLETED")
print("Models discovered:", len(results))
print("Reports saved in artex/intelligence/")
print("=" * 60)
