from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from ai_logic.orchestrator import CourtOrchestrator
import json
import asyncio
import logging

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"status": "LMSCourt API is running"}

@app.websocket("/ws/trial")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    orchestrator = CourtOrchestrator()
    
    try:
        # 1. Wait for initiation
        data = await websocket.receive_text()
        request = json.loads(data)
        case_description = request.get("description", "Generic Dispute")

        async def callback(event):
            await websocket.send_text(json.dumps(event))

        # 2. Run the debate as a background task so we can listen for STOP
        debate_task = asyncio.create_task(orchestrator.run_debate(case_description, callback))

        # 3. Listen for the STOP command from frontend
        while not debate_task.done():
            try:
                # Use a small timeout to keep checking debate_task status
                raw_cmd = await asyncio.wait_for(websocket.receive_text(), timeout=1.0)
                cmd_data = json.loads(raw_cmd)
                if cmd_data.get("command") == "STOP_AND_DELIBERATE":
                    orchestrator.should_stop = True
                    print("GAVEL STRUCK: Stopping debate...")
            except asyncio.TimeoutError:
                continue
            except WebSocketDisconnect:
                debate_task.cancel()
                break

        await debate_task

    except WebSocketDisconnect:
        print("Frontend disconnected")
    except Exception as e:
        print(f"Error: {e}")
        await websocket.send_text(json.dumps({"type": "system", "agent": "System", "content": f"Connection Error: {str(e)}"}))
