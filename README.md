# ARTEX SECURITY

Autonomous Defensive AI Security Core.

## Architecture

- 20 specialized AI agents
- Automatic model selection
- Sequential Ollama execution
- Automatic fallback
- Shared engineering memory
- Response verifier
- Local REST API
- Allowlisted security tools
- Offline-first architecture

## Requirements

- Node.js 18+
- Ollama
- Installed local models

## Start

npm start

## API

GET /health
GET /api/status
GET /api/tools
GET /api/memory

POST /api/chat
POST /api/tool

## Chat example

{
  "message": "Analyze my API security"
}

## Security tools

- git-status
- clamscan
- trivy-fs
- semgrep
- yara
- npm-audit

Tools are restricted to the configured workspace.
No arbitrary shell execution is exposed through the API.
