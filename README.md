# MARAUDER-BOOMKILLSHOT-AI

Command deck and Python web service (MARAUDER I/O) for profiles (GENERAL, DV_LAWS, 3D_CODE), local execution on port 1478, and cloud deployment on Render.

## Quick Start (Local)
Run: python3 server_8050.py
Open: http://127.0.0.1:1478

## Deployment (Render)
Configured via render.yaml (0.0.0.0 binding with dynamic PORT environment variable and POST /api/llm/run endpoint).
