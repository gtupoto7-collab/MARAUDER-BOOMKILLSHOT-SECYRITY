#!/usr/bin/env python3

import json
import os
from datetime import datetime, timezone

BASE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(BASE, "memory.json")


def empty_store():
    return {
        "facts": [],
        "decisions": [],
        "observations": [],
        "errors": [],
        "successfulRepairs": [],
    }


def load():
    if not os.path.exists(FILE):
        return empty_store()
    try:
        with open(FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            base = empty_store()
            if isinstance(data, dict):
                base.update(data)
            return base
    except Exception:
        return empty_store()


def save(data):
    os.makedirs(BASE, exist_ok=True)
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def remember(category, text):
    data = load()
    if category not in data or not isinstance(data[category], list):
        data[category] = []
    data[category].append({
        "text": text,
        "time": datetime.now(timezone.utc).isoformat(),
    })
    data[category] = data[category][-200:]
    save(data)


def context(limit=20):
    data = load()
    result = []
    for category, items in data.items():
        if isinstance(items, list):
            for item in items[-limit:]:
                if isinstance(item, dict):
                    result.append(f"[{category}] {item.get('text', '')}")
    return "\n".join(result)


if __name__ == "__main__":
    print(context())
