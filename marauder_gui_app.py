import flet as ft
import sqlite3
import ollama

DB_NAME = "megatron_offline_brain.db"
MODEL_NAME = "llama3.2"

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

def main(page: ft.Page):
    page.title = "MARAUDER-AI MEGATRON G55 [GUI APP]"
    page.vertical_alignment = "end"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#030303"
    page.window_width = 450
    page.window_height = 700

    init_db()

    chat_history = ft.ListView(expand=True, spacing=10, auto_scroll=True)
    user_input = ft.TextField(
        hint_text="Vvedi zapoved ili code opisanie...",
        border_color="#ff0033",
        focused_border_color="#00ffff",
        text_style=ft.TextStyle(color="#00ff66", font_family="monospace"),
        expand=True
    )

    def send_click(e):
        if not user_input.value.strip():
            return
        
        query = user_input.value
        chat_history.controls.append(ft.Text(f"shef@operator:~$ {query}", color="#00ffff", font_family="monospace"))
        user_input.value = ""
        page.update()

        try:
            # Zaqvka kum lokalen Ollama LLM
            response = ollama.chat(model=MODEL_NAME, messages=[{"role": "user", "content": query}], options={"stream": False})
            reply = response['message']['content']
            chat_history.controls.append(ft.Text(f"MEGATRON G55:\n{reply}", color="#00ff66", font_family="monospace"))
        except Exception as err:
            chat_history.controls.append(ft.Text(f"[GRESHKA] Ollama ne otgovarya: {err}", color="#ff0033", font_family="monospace"))
        
        page.update()

    send_button = ft.IconButton(
        icon=ft.icons.SEND_ROUNDED,
        icon_color="#ff0033",
        on_click=send_click
    )

    input_row = ft.Row([user_input, send_button])

    page.add(
        ft.Text("--- MARAUDER-AI MEGATRON G55 GUI ---", color="#ff0033", weight=ft.FontWeight.BOLD),
        chat_history,
        input_row
    )

if __name__ == "__main__":
    ft.app(target=main)
