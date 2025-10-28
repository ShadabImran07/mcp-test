from fastapi import APIRouter, Depends, HTTPException, status, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from typing import List, Optional
import json
import asyncio

from backend.core.dependencies import get_db
from backend.core.database import User, Project, AnalysisSession
from backend.core.dependencies import get_current_user
from backend.schemas import AnalysisSessionResponse, AnalysisProgress
from backend.services.analysis_service import AnalysisService
from backend.services.websocket_manager import WebSocketManager

router = APIRouter()
websocket_manager = WebSocketManager()

@router.post("/start/{project_uuid}", response_model=AnalysisSessionResponse)
async def start_analysis(
    project_uuid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Start analysis for a project"""
    analysis_service = AnalysisService(db)
    
    # Get project
    project = await analysis_service.get_project_by_uuid(project_uuid, current_user.id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Check if analysis is already running
    existing_session = await analysis_service.get_active_session(project.id)
    if existing_session and existing_session.status in ["initializing", "preprocessing", "analyzing"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Analysis already in progress"
        )
    
    # Create new analysis session
    session = await analysis_service.create_analysis_session(project.id)
    
    # Start analysis in background
    asyncio.create_task(analysis_service.run_analysis(session.id, websocket_manager))
    
    # Map session_metadata to metadata for Pydantic
    data = session.__dict__.copy()
    data["metadata"] = session.session_metadata or {}
    return AnalysisSessionResponse(**data)

@router.post("/pause/{session_uuid}")
async def pause_analysis(
    session_uuid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Pause analysis session"""
    analysis_service = AnalysisService(db)
    
    session = await analysis_service.get_session_by_uuid(session_uuid, current_user.id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis session not found"
        )
    
    if session.status not in ["preprocessing", "analyzing"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Analysis is not running"
        )
    
    await analysis_service.pause_session(session.id)
    return {"message": "Analysis paused"}

@router.post("/resume/{session_uuid}")
async def resume_analysis(
    session_uuid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Resume analysis session"""
    analysis_service = AnalysisService(db)
    
    session = await analysis_service.get_session_by_uuid(session_uuid, current_user.id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis session not found"
        )
    
    if session.status != "paused":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Analysis is not paused"
        )
    
    await analysis_service.resume_session(session.id)
    
    # Resume analysis in background
    asyncio.create_task(analysis_service.run_analysis(session.id, websocket_manager))
    
    return {"message": "Analysis resumed"}

@router.get("/session/{session_uuid}", response_model=AnalysisSessionResponse)
async def get_analysis_session(
    session_uuid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get analysis session details"""
    analysis_service = AnalysisService(db)
    
    session = await analysis_service.get_session_by_uuid(session_uuid, current_user.id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis session not found"
        )
    
    data = session.__dict__.copy()
    data["metadata"] = session.session_metadata or {}
    return AnalysisSessionResponse(**data)

@router.get("/project/{project_uuid}/sessions", response_model=List[AnalysisSessionResponse])
async def get_project_sessions(
    project_uuid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all analysis sessions for a project"""
    analysis_service = AnalysisService(db)
    
    project = await analysis_service.get_project_by_uuid(project_uuid, current_user.id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    sessions = await analysis_service.get_project_sessions(project.id)
    result = []
    for session in sessions:
        data = session.__dict__.copy()
        data["metadata"] = session.session_metadata or {}
        result.append(AnalysisSessionResponse(**data))
    return result

@router.websocket("/ws/{session_uuid}")
async def websocket_endpoint(
    websocket: WebSocket,
    session_uuid: str,
    db: Session = Depends(get_db)
):
    """WebSocket endpoint for real-time analysis updates"""
    await websocket_manager.connect(websocket, session_uuid)
    
    try:
        while True:
            # Keep connection alive and handle any incoming messages
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # Handle client messages (e.g., questions, commands)
            if message.get("type") == "question":
                # Process question and send response
                response = {
                    "type": "answer",
                    "question": message.get("question"),
                    "answer": "Processing your question..."
                }
                await websocket_manager.send_to_session(session_uuid, response)
                
    except WebSocketDisconnect:
        websocket_manager.disconnect(session_uuid)
