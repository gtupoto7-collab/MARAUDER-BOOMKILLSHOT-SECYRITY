import json
import os
import sqlite3
import urllib.request
from dataclasses import dataclass, asdict
from typing import Dict, Any


@dataclass
class ArchSlot:
    architecture: str
    role: str
    model_name: str
    backend: str
    local_path: str | None = None


REGISTRY: Dict[str, ArchSlot] = {
    "reasoning": ArchSlot(
        architecture="Reasoning / Thinking (LRM)",
        role="Razsujdavane, proverka i planirane predi finalen otgovor",
        model_name="deepseek-r1",
        backend="ollama_or_api",
    ),
    "agents": ArchSlot(
        architecture="AI Agents & Multi-Agent",
        role="KIKDAWN-AI glaven komandir i razpredelenie na zadachi",
        model_name="kikdawn-agent-commander",
        backend="local_orchestrator",
    ),
    "moe": ArchSlot(
        architecture="Mixture of Experts (MoE)",
        role="Ekspertni chasti spored temata i profila",
        model_name="mixtral",
        backend="ollama_or_api",
    ),
    "multimodal": ArchSlot(
        architecture="Multimodal (VLM / Audio / Omni)",
        role="Obrabotka na vhodove za FILE, CAM i MIC",
        model_name="llava",
        backend="ollama_or_api",
    ),
    "diffusion_3d": ArchSlot(
        architecture="Diffusion / Flow-Matching (3D & Visual)",
        role="3D_CODE / 3D MOD sceni, obekti i vizualni zadachi",
        model_name="hunyuan3d",
        backend="local_or_api",
    ),
    "ssm_hybrid": ArchSlot(
        architecture="SSM / Hybrid (Mamba / Linear Attention)",
        role="Dulug kontekst i burzi potoci",
        model_name="mamba",
        backend="local_or_api",
    ),
    "rl_policy": ArchSlot(
        architecture="RL / Policy / Environment",
        role="Otsenka na deistviq i pravila/politiki",
        model_name="kikdawn-rl-policy",
        backend="local_policy_engine",
    ),
    "neuro_symbolic": ArchSlot(
        architecture="Neuro-Symbolic / RAG + DB",
        role="DV_LAWS i proverka sreshtu lokalna baza danni",
        model_name="megatron-offline-brain",
        backend="sqlite_db",
        local_path="megatron_offline_brain.db",
    ),
}


def check_ollama_models(host: str) -> set[str]:
    url = host.rstrip("/") + "/api/tags"
    try:
        with urllib.request.urlopen(url, timeout=1.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            names = set()
            for item in data.get("models", []):
                n = item.get("name", "")
                if n:
                    names.add(n)
                    names.add(n.split(":")[0])
            return names
    except Exception:
        return set()


def check_sqlite_db(path: str) -> bool:
    if not path or not os.path.exists(path):
        return False
    try:
        conn = sqlite3.connect(path)
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' LIMIT 1;")
        cur.fetchone()
        conn.close()
        return True
    except Exception:
        return False


def audit_all_8_architectures(ollama_host: str | None = None) -> Dict[str, Any]:
    host = ollama_host or os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
    ollama_models = check_ollama_models(host)
    status_report: Dict[str, Any] = {
        "boss": "KIKDAWN-AI",
        "ollama_host": host,
        "slots": {},
    }

    for key, slot in REGISTRY.items():
        slot_dict = asdict(slot)
        if slot.backend == "sqlite_db":
            available = check_sqlite_db(slot.local_path or "")
            slot_dict["available"] = available
            slot_dict["reason"] = "SQLite DB found in workspace" if available else "SQLite DB missing"
        elif slot.backend in ("local_orchestrator", "local_policy_engine"):
            slot_dict["available"] = True
            slot_dict["reason"] = "Built-in local KIKDAWN-AI module"
        else:
            available = slot.model_name in ollama_models
            slot_dict["available"] = available
            slot_dict["reason"] = (
                "Found in Ollama tags"
                if available
                else "Not pulled in current environment (needs pull/API)"
            )
        status_report["slots"][key] = slot_dict

    return status_report


def kikdawn_command(prompt: str, profile: str = "GENERAL", has_file: bool = False, has_cam: bool = False, three_d: bool = False) -> Dict[str, Any]:
    audit = audit_all_8_architectures()
    selected_keys = ["agents", "rl_policy"]

    if has_file or has_cam:
        selected_keys.append("multimodal")
    if three_d or profile == "3D_CODE":
        selected_keys.append("diffusion_3d")
    if profile == "DV_LAWS":
        selected_keys.extend(["neuro_symbolic", "reasoning"])
    else:
        selected_keys.extend(["reasoning", "moe", "ssm_hybrid"])

    # Premahni povtoreniqta pri zapazvane na reda
    ordered_unique = list(dict.fromkeys(selected_keys))
    active_chain = [audit["slots"][k] for k in ordered_unique if k in audit["slots"]]

    return {
        "boss": "KIKDAWN-AI",
        "profile": profile,
        "prompt": prompt,
        "assigned_subordinates": active_chain,
        "summary": (
            f"KIKDAWN-AI priema zadachata za profil {profile} i razpredelya "
            f"{len(active_chain)} podchineni arhitekturni slota."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(kikdawn_command("Proveri statusa na 8-te arhitekturi", profile="GENERAL"), indent=2, ensure_ascii=False))
