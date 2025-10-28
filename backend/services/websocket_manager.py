from fastapi import WebSocket
from typing import Dict, List
import json
import asyncio

class WebSocketManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, session_uuid: str):
        """Accept WebSocket connection and store it"""
        await websocket.accept()
        self.active_connections[session_uuid] = websocket
    
    def disconnect(self, session_uuid: str):
        """Remove WebSocket connection"""
        if session_uuid in self.active_connections:
            del self.active_connections[session_uuid]
    
    async def send_to_session(self, session_uuid: str, data: dict):
        """Send data to specific session"""
        if session_uuid in self.active_connections:
            websocket = self.active_connections[session_uuid]
            try:
                await websocket.send_text(json.dumps(data))
            except Exception as e:
                # Remove connection if it's broken
                self.disconnect(session_uuid)
    
    async def broadcast(self, data: dict):
        """Broadcast data to all connected sessions"""
        disconnected = []
        
        for session_uuid, websocket in self.active_connections.items():
            try:
                await websocket.send_text(json.dumps(data))
            except Exception:
                disconnected.append(session_uuid)
        
        # Clean up disconnected connections
        for session_uuid in disconnected:
            self.disconnect(session_uuid)
    
    def get_connection_count(self) -> int:
        """Get number of active connections"""
        return len(self.active_connections)
    
    def get_active_sessions(self) -> List[str]:
        """Get list of active session UUIDs"""
        return list(self.active_connections.keys())
