import asyncio
import json

from fastapi import WebSocket

from .exposure import strip_media


class Hub:
    """Keeps every open dashboard socket and pushes events to all of them.
    Sockets from the public link get the same events without camera-image links."""

    def __init__(self):
        self.clients: dict[WebSocket, bool] = {}   # socket -> came through the public link
        self.loop: asyncio.AbstractEventLoop | None = None

    async def connect(self, ws: WebSocket, public: bool = False):
        await ws.accept()
        self.clients[ws] = public

    def disconnect(self, ws: WebSocket):
        self.clients.pop(ws, None)

    async def broadcast(self, event: str, data: dict):
        encode = lambda d: json.dumps({"event": event, "data": d}, ensure_ascii=False, default=str)  # noqa: E731
        full, stripped = encode(data), None
        dead = []
        for ws, public in list(self.clients.items()):
            if public and stripped is None:
                stripped = encode(strip_media(data))
            try:
                await ws.send_text(stripped if public else full)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


hub = Hub()
