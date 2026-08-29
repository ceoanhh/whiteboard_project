import json
import asyncio
from typing import Dict, List, Optional
from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, Dict[WebSocket, str]] = {} # room_id -> {ws: user_id}
        self.active_votes: Dict[str, dict] = {} # room_id -> vote_state

    async def connect(self, room_id: str, user_id: str, websocket: WebSocket):
        await websocket.accept()
        if room_id not in self.active_connections:
            self.active_connections[room_id] = {}
        self.active_connections[room_id][websocket] = user_id

    def disconnect(self, room_id: str, websocket: WebSocket):
        if room_id in self.active_connections:
            if websocket in self.active_connections[room_id]:
                del self.active_connections[room_id][websocket]
            if not self.active_connections[room_id]:
                del self.active_connections[room_id]

    def get_room_user_count(self, room_id: str) -> int:
        return len(self.active_connections.get(room_id, {}))

    async def broadcast_to_room(self, room_id: str, message: dict, exclude: Optional[WebSocket] = None):
        if room_id not in self.active_connections:
            return
        
        dead_connections = []
        payload = json.dumps(message)
        for connection in list(self.active_connections[room_id].keys()):
            if connection != exclude:
                try:
                    await connection.send_text(payload)
                except Exception:
                    dead_connections.append(connection)

        for dead in dead_connections:
            self.disconnect(room_id, dead)