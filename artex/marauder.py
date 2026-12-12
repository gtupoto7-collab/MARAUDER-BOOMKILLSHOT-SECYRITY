#!/usr/bin/env python3

import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, "agents"))
sys.path.insert(0, os.path.join(BASE, "memory"))

from mission import mission
from memory import remember, context


def run(request):
    previous = context(10)
    result = mission(request, context=previous)

    verification = result.get("verification", {})
    if verification.get("ok"):
        status = verification.get("content", "")
    else:
        status = "Verification unavailable."

    remember(
        "observations",
        f"Request: {request} | Agent: {result['route']['agent']} | Verification: {status}",
    )

    return result


def main():
    if len(sys.argv) < 2:
        print("MARAUDER usage:")
        print("python3 artex/marauder.py 'your request'")
        return

    request = " ".join(sys.argv[1:]).strip()

    print("====================================")
    print("        MARAUDER-AI CORE")
    print("====================================\n")

    result = run(request)

    print("ROUTER:")
    print(json.dumps(result["route"], ensure_ascii=False, indent=2))

    print("\nSPECIALIST:\n")
    print(result["specialist"].get("content", result["specialist"].get("error", "")))

    print("\nVERIFICATION:\n")
    print(result["verification"].get("content", result["verification"].get("error", "")))


if __name__ == "__main__":
    main()
