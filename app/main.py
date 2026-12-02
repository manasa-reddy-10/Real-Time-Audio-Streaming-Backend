from fastapi import FastAPI

from app.routers.websocket import router as websocket_router
from app.routers.live import router as live_router


app = FastAPI(title="LT-05 Live WebSocket Practice")

app.include_router(websocket_router)
app.include_router(live_router)

