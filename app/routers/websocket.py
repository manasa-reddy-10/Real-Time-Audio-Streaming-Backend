from fastapi import APIRouter, WebSocket, WebSocketDisconnect


router = APIRouter()


@router.websocket("/live/echo")
async def live_echo(websocket: WebSocket) -> None:
    await websocket.accept()
    await websocket.send_json(
        {"type": "connection", "status": "connected", "endpoint": "/live/echo"}
    )

    try:
        while True:
            message = await websocket.receive()
            if message.get("type") == "websocket.disconnect":
                break
            if message.get("text") is not None:
                await websocket.send_json({"type": "text", "message": message["text"]})
            elif message.get("bytes") is not None:
                await websocket.send_json({"type": "binary", "byte_count": len(message["bytes"])})
    except WebSocketDisconnect:
        pass


