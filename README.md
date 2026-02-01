# LMSCourt - Multi-Agent AI Virtual Court System

LMSCourt is an open-source virtual court system where LLM agents act as prosecutors, defenders, and judges to debate and adjudicate cases in real-time.

## Features
- **Parallel Multi-Agent Orchestration**: 8 agents (2 Prosecution, 2 Defense, 4 Judges) run asynchronously.
- **Local-First LLM**: Powered by Ollama (`gpt-oss-20b-cloud`).
- **Real-Time Streaming**: Live visualization via WebSockets.
- **Tool-Use Capabilities**: Agents can query Wikipedia and DuckDuckGo for evidence.
- **Premium UI**: Modern dark-themed React interface.

## Prerequisites
1. [Ollama](https://ollama.ai/) installed.
2. Pull the model: `ollama pull gpt-oss:120b-cloud`.
3. Node.js and Python 3.10+ installed.

## Installation
1. Clone the repository.
2. Install Python dependencies:
   ```bash
   pip install -r api/requirements.txt
   ```
3. Install frontend dependencies:
   ```bash
   cd webapp && npm install && cd ..
   ```

## Running the App
Execute the unified runner:
```bash
python run.py
```

## Directory Structure
- `/ai_logic`: AI orchestration and agent definitions.
- `/api`: FastAPI backend and WebSocket management.
- `/webapp`: React frontend interface.
