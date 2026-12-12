#!/usr/bin/env python3

import os
import re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KNOWLEDGE_DIR = os.path.join(BASE, "knowledge")


def search_knowledge(query, max_chunks=4, chunk_size=700):
    if not os.path.isdir(KNOWLEDGE_DIR):
        return ""

    words = [w.lower() for w in re.findall(r"\w+", query) if len(w) >= 3]
    chunks = []

    for root, _, files in os.walk(KNOWLEDGE_DIR):
        for fname in files:
            if fname.lower().endswith((".md", ".txt", ".json", ".csv")):
                fpath = os.path.join(root, fname)
                try:
                    with open(fpath, "r", encoding="utf-8", errors="replace") as f:
                        text = f.read()
                except Exception:
                    continue

                paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
                for p in paragraphs:
                    snippet = p[:chunk_size]
                    low = snippet.lower()
                    score = sum(1 for w in words if w in low) if words else 1
                    if score > 0:
                        chunks.append((score, fname, snippet))

    chunks.sort(key=lambda x: x[0], reverse=True)
    selected = chunks[:max_chunks]
    if not selected:
        return ""

    return "\n\n".join(f"[Източник: {fn}]\n{txt}" for _, fn, txt in selected)


if __name__ == "__main__":
    print(search_knowledge("работно време дейност"))
