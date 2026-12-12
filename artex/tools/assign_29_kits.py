#!/usr/bin/env python3
import json
import re
import shutil
from pathlib import Path

BASE_DIR = Path("/root/marauder_lab/artex")
AGENTS_DIR = BASE_DIR / "agents"
OUT_ALL = BASE_DIR / "tools" / "agents_29_toolkits.json"

PIPELINE_50 = [
    (1, "nmap", "network", "мрежово/service discovery", True),
    (2, "masscan", "network", "бързо откриване на портове", True),
    (3, "rustscan", "network", "бърз порт scan преди Nmap", True),
    (4, "amass", "recon", "asset/subdomain discovery", False),
    (5, "subfinder", "recon", "subdomain enumeration", False),
    (6, "assetfinder", "recon", "откриване на assets", False),
    (7, "dnsrecon", "recon", "DNS enumeration", False),
    (8, "dnsenum", "recon", "DNS информация", False),
    (9, "fierce", "recon", "DNS/network reconnaissance", False),
    (10, "whatweb", "web", "web technology fingerprinting", False),
    (11, "httpx", "web", "HTTP endpoint probing", False),
    (12, "gobuster", "web", "content/directory discovery", True),
    (13, "ffuf", "web", "web fuzzing", True),
    (14, "feroxbuster", "web", "content discovery", True),
    (15, "nikto", "web", "web-server assessment", True),
    (16, "nuclei", "web", "template-based vulnerability checks", True),
    (17, "wpscan", "web", "WordPress assessment", True),
    (18, "wapiti", "web", "web vulnerability testing", True),
    (19, "sqlmap", "web", "SQL injection assessment", True),
    (20, "burpsuite", "web", "web application testing", False),
    (21, "zaproxy", "web", "web security testing", False),
    (22, "sslscan", "web", "TLS configuration inspection", False),
    (23, "sslyze", "web", "TLS analysis", False),
    (24, "testssl", "web", "TLS/security configuration testing", False),
    (25, "searchsploit", "vulnerability", "локално търсене в Exploit Database за справки", False),
    (26, "tcpdump", "network", "packet capture", True),
    (27, "wireshark", "network", "packet analysis", False),
    (28, "tshark", "network", "CLI packet analysis", False),
    (29, "scapy", "network", "packet construction/analysis", False),
    (30, "zeek", "network", "network telemetry/analysis", False),
    (31, "suricata", "network", "network IDS/IPS", False),
    (32, "yara", "malware", "malware/file pattern detection", False),
    (33, "clamav", "malware", "malware scanning", False),
    (34, "binwalk", "forensics", "firmware/file analysis", False),
    (35, "exiftool", "forensics", "metadata extraction", False),
    (36, "volatility", "forensics", "memory forensics", False),
    (37, "autopsy", "forensics", "digital forensics", False),
    (38, "sleuthkit", "forensics", "filesystem forensics", False),
    (39, "foremost", "forensics", "file carving", False),
    (40, "ghidra", "reverse", "reverse engineering", False),
    (41, "radare2", "reverse", "binary analysis", False),
    (42, "gdb", "reverse", "debugging", False),
    (43, "jadx", "reverse", "Android reverse engineering", False),
    (44, "apktool", "reverse", "Android package analysis", False),
    (45, "semgrep", "code", "source-code security analysis", False),
    (46, "gitleaks", "code", "secret detection", False),
    (47, "trivy", "containers", "container/dependency scanning", False),
    (48, "lynis", "system", "Linux security auditing", False),
    (49, "hashcat", "audit", "authorized password/hash auditing", True),
    (50, "john", "audit", "authorized password/hash auditing", True),
]

AGENTS_29 = [
    "recon-lead", "subdomain-scout", "dns-mapper", "surface-prober", "web-auditor",
    "fuzz-specialist", "tls-inspector", "cms-checker", "api-guard", "packet-analyst",
    "telemetry-watcher", "ids-sentinel", "malware-scanner", "yara-hunter", "memory-forensic",
    "disk-forensic", "carving-unit", "firmware-analyst", "reverse-engineer", "mobile-reverser",
    "debugger-core", "code-forge", "secret-watcher", "container-shield", "linux-hardener",
    "auth-auditor", "verifier-core", "report-writer", "marauder-brain",
]


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9_-]+", "-", name.lower()).strip("-")


def main() -> None:
    resolved_paths = {}
    for _, bin_name, _, _, _ in PIPELINE_50:
        if bin_name not in resolved_paths:
            resolved_paths[bin_name] = shutil.which(bin_name)

    AGENTS_DIR.mkdir(parents=True, exist_ok=True)
    summary = {}

    for idx, agent_name in enumerate(AGENTS_29, start=1):
        kit = []
        for slot, bin_name, domain, role_bg, active_flag in PIPELINE_50:
            bin_path = resolved_paths.get(bin_name)
            kit.append({
                "slot": slot,
                "name": bin_name,
                "domain": domain,
                "role": role_bg,
                "installed": bool(bin_path),
                "path": bin_path or "",
                "requires_scope_confirmation": active_flag,
            })

        agent_profile = {
            "id": idx,
            "agent": agent_name,
            "language": "bg",
            "toolkit_size": len(kit),
            "installed_in_kit": sum(1 for item in kit if item["installed"]),
            "tools": kit,
            "verifier": "enabled",
            "memory_namespace": f"agent_{slugify(agent_name)}",
        }

        agent_dir = AGENTS_DIR / slugify(agent_name)
        agent_dir.mkdir(parents=True, exist_ok=True)
        (agent_dir / "toolkit.json").write_text(
            json.dumps(agent_profile, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        summary[agent_name] = {
            "id": idx,
            "path": str(agent_dir / "toolkit.json"),
            "toolkit_size": len(kit),
            "installed_in_kit": agent_profile["installed_in_kit"],
        }

    OUT_ALL.write_text(
        json.dumps({"total_agents": len(AGENTS_29), "pipeline_size": 50, "agents": summary}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Готово: създадени са {len(AGENTS_29)} комплекта по 50 инструмента в {AGENTS_DIR}")


if __name__ == "__main__":
    main()
