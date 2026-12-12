import sys
import sqlite3
import os
import ollama
import time

RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
RESET = "\033[0m"

MODEL_NAME = "llama3.2"
DB_NAME = "megatron_offline_brain.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT,
            content TEXT
        )
    ''')
    conn.commit()
    conn.close()

def load_history():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT role, content FROM memory")
    rows = cursor.fetchall()
    conn.close()

    messages = [{"role": "system", "content": "Ти си MARAUDER-AI MEGATRON G55 – автономен офлайн асистент на admiralerror. Отговаряй винаги на кирилица, точно и на 'ти'."}]
    for r, c in rows:
        messages.append({"role": r, "content": c})
    return messages

def save_msg(role, content):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO memory (role, content) VALUES (?, ?)", (role, content))
    conn.commit()
    conn.close()

def main():
    init_db()
    messages = load_history()
    
    print(f"\n{RED}--- MARAUDER-AI MEGATRON G55 [OFFLINE LLAMA 3.2 NODE] ---{RESET}")
    print(f"{GREEN}Свързан с локалния модел {MODEL_NAME}. Работи напълно офлайн!{RESET}\n")

    while True:
        try:
            user_input = input(f"{CYAN}megatron-offline@terminal:~$ {RESET}").strip()
            if not user_input:
                continue
            if user_input.lower() in ["exit", "quit", "izhod"]:
                print(f"{RED}Довиждане, шефе!{RESET}")
                break

            messages.append({"role": "user", "content": user_input})
            save_msg("user", user_input)

            response = ollama.chat(model=MODEL_NAME, messages=messages, options={"stream": False})
            reply = response['message']['content']
            
            print(f"\n{GREEN}{reply}{RESET}\n")

            messages.append({"role": "assistant", "content": reply})
            save_msg("assistant", reply)
        except KeyboardInterrupt:
            print(f"\n{RED}Прекъснато от потребителя.{RESET}")
            break
        except Exception as e:
            print(f"\n{RED}[ГРЕШКА] Провери дали Ollama е стартирана офлайн: {e}{RESET}\n")

if __name__ == "__main__":
    main()
