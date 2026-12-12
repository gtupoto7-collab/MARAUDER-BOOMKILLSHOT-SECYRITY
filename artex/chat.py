#!/usr/bin/env python3

import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, os.path.join(BASE, "agents"))
sys.path.insert(0, os.path.join(BASE, "memory"))

from mission import mission
from memory import remember, context


def header():
    print()
    print("================================================")
    print("              MARAUDER-AI CHAT")
    print("================================================")
    print("Brain: marauder-error:latest")
    print("Local models: 29")
    print()
    print("/facts       memory")
    print("/remember X  save memory")
    print("/status      model status")
    print("/clear       clear screen")
    print("/exit        exit")
    print("================================================")
    print()


def status():
    from ollama_gateway import models

    try:
        data = models()
        print()
        print("OLLAMA MODELS:", len(data))
        for model in data:
            print(" -", model.get("name", "unknown"))
        print()
    except Exception as exc:
        print("STATUS ERROR:", exc)


def command(text):
    if text in ("/exit", "/quit"):
        return False

    if text == "/clear":
        os.system("clear")
        header()
        return True

    if text == "/facts":
        print()
        print("=== MEMORY ===")
        print(context(50) or "Memory empty.")
        print()
        return True

    if text.startswith("/remember "):
        value = text[10:].strip()
        if value:
            remember("facts", value)
            print("MARAUDER > Запазих го.")
        else:
            print("MARAUDER > Липсва текст.")
        return True

    if text == "/status":
        status()
        return True

    return None


def main():
    header()

    while True:
        try:
            user = input("ТИ > ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nMARAUDER > До скоро.")
            break

        if not user:
            continue

        result = command(user)

        if result is False:
            print("MARAUDER > До скоро.")
            break

        if result is True:
            continue

        print()
        print("MARAUDER > Мисля...")
        print()

        try:
            result = mission(user, context=context(15))

            route = result.get("route", {})
            specialist = result.get("specialist", {})
            verification = result.get("verification", {})

            agent = route.get("agent", "general")

            print("AGENT:", agent)
            print()

            answer = specialist.get("content")
            if not answer:
                answer = specialist.get("error", "Няма отговор от специалиста.")

            print(answer)

            print()
            print("VERIFICATION:")
            print(
                verification.get(
                    "content",
                    verification.get("error", "Unavailable"),
                )
            )

            remember(
                "observations",
                json.dumps(
                    {
                        "user": user,
                        "agent": agent,
                        "answer": answer[:500],
                    },
                    ensure_ascii=False,
                ),
            )

            print()

        except Exception as exc:
            print()
            print("MARAUDER ERROR:")
            print(exc)
            print()


if __name__ == "__main__":
    main()
