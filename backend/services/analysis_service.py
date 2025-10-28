from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import List, Optional, Dict, Any
import uuid
import asyncio
import os
import json
from datetime import datetime

from backend.core.database import Project, AnalysisSession, CodeChunk, Documentation
from backend.services.websocket_manager import WebSocketManager
from agents.preprocessing_agent import PreprocessingAgent
from agents.analysis_agent import AnalysisAgent
from agents.documentation_agent import DocumentationAgent

class AnalysisService:
    def __init__(self, db: Session):
        self.db = db
    
    async def create_analysis_session(self, project_id: int) -> AnalysisSession:
        """Create a new analysis session"""
        session = AnalysisSession(
            project_id=project_id,
            status="initializing",
            progress=0,
            current_step="Creating analysis session"
        )
        
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session
    
    async def get_project_by_uuid(self, project_uuid: str, user_id: int) -> Optional[Project]:
        """Get project by UUID for a specific user"""
        return self.db.query(Project).filter(
            and_(Project.uuid == project_uuid, Project.owner_id == user_id)
        ).first()
    
    async def get_session_by_uuid(self, session_uuid: str, user_id: int) -> Optional[AnalysisSession]:
        """Get analysis session by UUID"""
        return self.db.query(AnalysisSession).join(Project).filter(
            and_(
                AnalysisSession.session_uuid == session_uuid,
                Project.owner_id == user_id
            )
        ).first()
    
    async def get_active_session(self, project_id: int) -> Optional[AnalysisSession]:
        """Get active analysis session for a project"""
        return self.db.query(AnalysisSession).filter(
            and_(
                AnalysisSession.project_id == project_id,
                AnalysisSession.status.in_(["initializing", "preprocessing", "analyzing"])
            )
        ).first()
    
    async def get_project_sessions(self, project_id: int) -> List[AnalysisSession]:
        """Get all analysis sessions for a project"""
        return self.db.query(AnalysisSession).filter(
            AnalysisSession.project_id == project_id
        ).order_by(AnalysisSession.created_at.desc()).all()
    
    async def update_session_progress(
        self, 
        session_id: int, 
        status: str, 
        progress: int, 
        current_step: str,
        websocket_manager: WebSocketManager
    ):
        """Update session progress and notify via WebSocket"""
        session = self.db.query(AnalysisSession).filter(AnalysisSession.id == session_id).first()
        if session:
            session.status = status
            session.progress = progress
            session.current_step = current_step
            session.updated_at = datetime.utcnow()
            
            self.db.commit()
            
            # Send progress update via WebSocket
            progress_data = {
                "type": "progress",
                "session_uuid": session.session_uuid,
                "status": status,
                "progress": progress,
                "current_step": current_step,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            await websocket_manager.send_to_session(session.session_uuid, progress_data)
    
    async def pause_session(self, session_id: int):
        """Pause analysis session"""
        session = self.db.query(AnalysisSession).filter(AnalysisSession.id == session_id).first()
        if session:
            session.status = "paused"
            session.updated_at = datetime.utcnow()
            self.db.commit()
    
    async def resume_session(self, session_id: int):
        """Resume analysis session"""
        session = self.db.query(AnalysisSession).filter(AnalysisSession.id == session_id).first()
        if session:
            session.status = "analyzing"
            session.updated_at = datetime.utcnow()
            self.db.commit()
    
    async def run_analysis(self, session_id: int, websocket_manager: WebSocketManager):
        """Run the complete analysis pipeline"""
        try:
            # Get session and project
            session = self.db.query(AnalysisSession).filter(AnalysisSession.id == session_id).first()
            if not session:
                return
            
            project = self.db.query(Project).filter(Project.id == session.project_id).first()
            if not project:
                return
            
            # Phase 1: Preprocessing
            await self.update_session_progress(
                session_id, "preprocessing", 10, "Analyzing repository structure", websocket_manager
            )
            
            preprocessing_agent = PreprocessingAgent(self.db)
            preprocessing_result = await preprocessing_agent.process_repository(project, session_id)
            
            if not preprocessing_result["success"]:
                await self.update_session_progress(
                    session_id, "failed", 0, f"Preprocessing failed: {preprocessing_result['error']}", websocket_manager
                )
                return
            
            # Phase 2: Code Analysis
            await self.update_session_progress(
                session_id, "analyzing", 50, "Analyzing code structure and dependencies", websocket_manager
            )
            
            analysis_agent = AnalysisAgent(self.db)
            analysis_result = await analysis_agent.analyze_code(session_id, project.target_personas)
            
            if not analysis_result["success"]:
                await self.update_session_progress(
                    session_id, "failed", 50, f"Analysis failed: {analysis_result['error']}", websocket_manager
                )
                return
            
            # Phase 3: Documentation Generation
            await self.update_session_progress(
                session_id, "analyzing", 80, "Generating documentation", websocket_manager
            )
            
            documentation_agent = DocumentationAgent(self.db)
            doc_result = await documentation_agent.generate_documentation(session_id, project.target_personas)
            
            if not doc_result["success"]:
                await self.update_session_progress(
                    session_id, "failed", 80, f"Documentation generation failed: {doc_result['error']}", websocket_manager
                )
                return
            
            # Complete
            await self.update_session_progress(
                session_id, "completed", 100, "Analysis completed successfully", websocket_manager
            )
            
            # Update project status
            project.status = "completed"
            self.db.commit()
            
        except Exception as e:
            await self.update_session_progress(
                session_id, "failed", 0, f"Analysis failed: {str(e)}", websocket_manager
            )
