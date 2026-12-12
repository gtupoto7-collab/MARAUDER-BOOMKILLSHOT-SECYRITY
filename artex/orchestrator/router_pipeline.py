import json
import re
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

BASE_DIR = Path("/root/marauder_lab/artex")
AGENTS_DIR = BASE_DIR / "agents"
AUDIT_LOG = BASE_DIR / "tools" / "pipeline_audit.jsonl"


def _slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9_-]+", "-", name.lower()).strip("-")


def load_agent_profile(agent_name: str) -> Optional[Dict[str, Any]]:
    tk_path = AGENTS_DIR / _slugify(agent_name) / "toolkit.json"
    if not tk_path.exists():
        return None
    try:
        return json.loads(tk_path.read_text(encoding="utf-8"))
    except Exception:
        return None


def classify_task(goal: str) -> str:
    g = (goal or "").lower()
    if any(k in g for k in ("exploitdb", "cve", "уязвим", "версия", "searchsploit")):
        return "vuln_lookup"
    if any(k in g for k in ("памет", "memory", "dump", "диск", "forensic", "образ", "exif", "бинар")):
        return "forensics_analysis"
    if any(k in g for k in ("код", "secret", "токен", "парола", "контейнер", "docker", "linux", "одит")):
        return "code_and_system_audit"
    if any(k in g for k in ("web", "уеб", "http", "url", "директори", "tls", "ssl")):
        return "web_assessment"
    return "network_and_recon"


def select_agents(task_type: str, preferred_agent: Optional[str] = None) -> List[str]:
    mapping = {
        "vuln_lookup": ["web-auditor", "report-writer"],
        "forensics_analysis": ["memory-forensic", "disk-forensic", "report-writer"],
        "code_and_system_audit": ["code-forge", "secret-watcher", "container-shield", "linux-hardener", "report-writer"],
        "web_assessment": ["surface-prober", "web-auditor", "tls-inspector", "report-writer"],
        "network_and_recon": ["recon-lead", "subdomain-scout", "packet-analyst", "report-writer"],
    }
    chain = list(mapping.get(task_type, ["recon-lead", "report-writer"]))
    if preferred_agent and load_agent_profile(preferred_agent):
        if preferred_agent not in chain:
            chain.insert(0, preferred_agent)
    return chain


def select_tool_for_agent(agent_profile: Dict[str, Any], task_type: str, goal: str) -> Dict[str, Any]:
    tools = agent_profile.get("tools", [])
    g = (goal or "").lower()

    preferred_names_by_task = {
        "vuln_lookup": ["searchsploit", "nuclei", "nikto"],
        "forensics_analysis": ["volatility", "autopsy", "sleuthkit", "binwalk", "exiftool", "foremost", "ghidra"],
        "code_and_system_audit": ["semgrep", "gitleaks", "trivy", "lynis"],
        "web_assessment": ["httpx", "whatweb", "nikto", "testssl", "sslscan"],
        "network_and_recon": ["nmap", "subfinder", "amass", "tshark", "tcpdump", "zeek"],
    }

    for cand in preferred_names_by_task.get(task_type, []):
        if cand in g:
            for t in tools:
                if t.get("name") == cand:
                    return t

    for cand in preferred_names_by_task.get(task_type, []):
        for t in tools:
            if t.get("name") == cand and t.get("installed"):
                return t

    for cand in preferred_names_by_task.get(task_type, []):
        for t in tools:
            if t.get("name") == cand:
                return t

    return tools[0] if tools else {
        "slot": 0,
        "name": "none",
        "domain": "general",
        "role": "няма наличен инструмент",
        "installed": False,
        "requires_scope_confirmation": False,
        "training": {"playbook_bg": "Изпълнява анализ без външен инструмент."},
    }


def check_scope_and_safety(tool_entry: Dict[str, Any], scope: Optional[str], confirmed: bool) -> Dict[str, Any]:
    needs_conf = bool(tool_entry.get("requires_scope_confirmation"))
    if needs_conf and (not scope or not confirmed):
        return {
            "allowed": False,
            "mode": "blocked_needs_scope_or_confirmation",
            "reason": "Активен инструмент изисква зададен scope и изрично потвърждение (confirmed=True).",
        }
    return {
        "allowed": True,
        "mode": scope or "read-only-lab",
        "reason": "Проверката за безопасност и обхват е преминала.",
    }


def _append_audit(record: Dict[str, Any]) -> None:
    AUDIT_LOG.parent.mkdir(parents=True, exist_ok=True)
    record["ts"] = int(time.time())
    with AUDIT_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def execute_pipeline(
    user_goal: str,
    preferred_agent: Optional[str] = None,
    scope: Optional[str] = None,
    confirmed: bool = False,
    llm_synthesize: Optional[Callable[[str], str]] = None,
) -> Dict[str, Any]:
    task_type = classify_task(user_goal)
    agent_chain = select_agents(task_type, preferred_agent=preferred_agent)
    stage_results: List[Dict[str, Any]] = []
    previous_json: Optional[Dict[str, Any]] = None

    for idx, agent_name in enumerate(agent_chain):
        profile = load_agent_profile(agent_name) or {
            "agent": agent_name,
            "memory_namespace": f"agent_{_slugify(agent_name)}",
            "tools": [],
        }
        chosen_tool = select_tool_for_agent(profile, task_type, user_goal)
        safety = check_scope_and_safety(chosen_tool, scope=scope, confirmed=confirmed)
        lesson = (chosen_tool.get("training") or {}).get("playbook_bg", "")

        if not safety["allowed"]:
            step_json = {
                "step": idx + 1,
                "agent": agent_name,
                "tool": chosen_tool.get("name"),
                "installed": bool(chosen_tool.get("installed")),
                "status": "gated",
                "safety": safety,
                "playbook_bg": lesson,
                "input_from_previous": previous_json,
                "summary_bg": f"Агент {agent_name}: спряно на Scope/Safety за {chosen_tool.get('name')} — {safety['reason']}",
            }
        else:
            status_label = "ready_installed" if chosen_tool.get("installed") else "profile_ready_not_in_path"
            step_json = {
                "step": idx + 1,
                "agent": agent_name,
                "tool": chosen_tool.get("name"),
                "installed": bool(chosen_tool.get("installed")),
                "status": status_label,
                "safety": safety,
                "playbook_bg": lesson,
                "input_from_previous": previous_json,
                "summary_bg": (
                    f"Агент {agent_name} избра {chosen_tool.get('name')} ({chosen_tool.get('role')}) "
                    f"[{status_label}] — {lesson}"
                ),
            }

        stage_results.append(step_json)
        previous_json = step_json

    # VERIFIER етап
    verified_ok = len(stage_results) > 0 and all(
        isinstance(r.get("agent"), str) and isinstance(r.get("tool"), str) for r in stage_results
    )
    verifier_report = {
        "verified": verified_ok,
        "steps_count": len(stage_results),
        "notes_bg": "Всички стъпки в JSON веригата са валидирани." if verified_ok else "Открита е липсваща стъпка в проверката.",
    }

    # BRAIN синтез на финален отговор
    default_answer = (
        f"🧠 MARAUDER BRAIN — Завършен pipeline ({task_type})\n"
        f"Цел: {user_goal}\n"
        f"Верига от агенти: {' -> '.join(agent_chain)}\n"
        + "\n".join(f"• {s['summary_bg']}" for s in stage_results)
        + f"\nVerifier: {verifier_report['notes_bg']}"
    )
    final_answer = llm_synthesize(default_answer) if llm_synthesize else default_answer

    output = {
        "goal": user_goal,
        "task_type": task_type,
        "agent_chain": agent_chain,
        "json_results": stage_results,
        "verifier": verifier_report,
        "final_answer": final_answer,
    }
    _append_audit({"goal": user_goal, "task_type": task_type, "agent_chain": agent_chain, "verified": verified_ok})
    return output


if __name__ == "__main__":
    sample = execute_pipeline("Провери уязвимости и референции по версия с searchsploit", scope="lab-127.0.0.1", confirmed=True)
    print(sample["final_answer"])
