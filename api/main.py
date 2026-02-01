import sys
import os
# Add project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import asyncio
import json
import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from ai_logic.orchestrator import CourtOrchestrator

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

orchestrator = CourtOrchestrator()

@app.get("/")
async def root():
    return {"message": "LMSCourt API is running"}

@app.on_event("shutdown")
async def shutdown_event():
    from ai_logic.ollama_client import client
    await client.close()

@app.websocket("/ws/trial")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    logger.info("WebSocket connection accepted")
    try:
        data = await websocket.receive_text()
        case_data = json.loads(data)
        case_description = case_data.get("description", "A mysterious case.")
        logger.info(f"Received case: {case_description[:50]}...")

        async def send_to_client(event):
            await websocket.send_json(event)

        await orchestrator.run_debate(case_description, event_callback=send_to_client)

    except WebSocketDisconnect:
        logger.info("Client disconnected from WebSocket")
    except Exception as e:
        logger.error(f"WebSocket error: {e}", exc_info=True)
        await websocket.send_json({"type": "error", "content": str(e)})
    finally:
        try:
            await websocket.close()
        except:
            pass

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
