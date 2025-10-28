from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import List, Optional
import httpx
from datetime import datetime
import uuid
import os
import shutil
import zipfile
import tempfile
from fastapi import UploadFile

from backend.core.database import User, Project, AnalysisSession
from backend.schemas import UserCreate
from config.settings import settings

class ProjectService:
    def __init__(self, db: Session):
        self.db = db
    
    async def create_project(
        self, 
        name: str, 
        description: Optional[str], 
        owner_id: int, 
        source_type: str, 
        source_url: Optional[str], 
        target_personas: List[str],
        file: Optional[UploadFile] = None,
        file_url: Optional[str] = None,
    ) -> Project:
        """Create a new project"""
        
        # Create project record
        project = Project(
            name=name,
            description=description,
            owner_id=owner_id,
            source_type=source_type,
            source_url=source_url,
            target_personas=target_personas,
            status="created"
        )
        
        self.db.add(project)
        self.db.commit()
        self.db.refresh(project)
        
        # Handle file upload or URL if it's a ZIP file
        if source_type == "zip":
            if file:
                await self._handle_zip_upload(project, file)
            elif file_url:
                await self._handle_zip_from_url(project, file_url)
        
        return project
    
    async def _handle_zip_upload(self, project: Project, file: UploadFile):
        """Handle ZIP file upload and validation"""
        try:
            # Create project directory
            project_dir = os.path.join(settings.upload_dir, project.uuid)
            os.makedirs(project_dir, exist_ok=True)
            
            # Save uploaded file
            file_path = os.path.join(project_dir, file.filename)
            with open(file_path, "wb") as buffer:
                content = await file.read()
                buffer.write(content)
            
            # Validate ZIP file
            try:
                with zipfile.ZipFile(file_path, 'r') as zip_ref:
                    # Check if ZIP is valid
                    zip_ref.testzip()
                    
                    # Extract to temp directory for validation
                    temp_dir = tempfile.mkdtemp()
                    zip_ref.extractall(temp_dir)
                    
                    # Check if there's any code files
                    code_extensions = {'.py', '.js', '.ts', '.java', '.cpp', '.c', '.cs', '.go', '.rs', '.php', '.rb', '.swift', '.kt'}
                    has_code = False
                    
                    for root, dirs, files in os.walk(temp_dir):
                        for file_name in files:
                            if any(file_name.endswith(ext) for ext in code_extensions):
                                has_code = True
                                break
                        if has_code:
                            break
                    
                    if not has_code:
                        raise ValueError("No code files found in the repository")
                    
                    # Clean up temp directory
                    shutil.rmtree(temp_dir)
                    
            except zipfile.BadZipFile:
                raise ValueError("Invalid or corrupted ZIP file")
            
            # Update project with file path
            project.source_url = file_path
            self.db.commit()
            
        except Exception as e:
            # Clean up on error
            if 'project_dir' in locals() and os.path.exists(project_dir):
                shutil.rmtree(project_dir)
            
            # Update project status
            project.status = "failed"
            self.db.commit()
            
            raise ValueError(f"Failed to process ZIP file: {str(e)}")

    async def _handle_zip_from_url(self, project: Project, file_url: str):
        """Download a ZIP from a URL and validate it similarly to uploads."""
        try:
            project_dir = os.path.join(settings.upload_dir, project.uuid)
            os.makedirs(project_dir, exist_ok=True)

            # Download file asynchronously
            async with httpx.AsyncClient() as client:
                resp = await client.get(file_url)
                resp.raise_for_status()
                content = resp.content

            file_name = os.path.basename(file_url.split('?')[0]) or f"{project.uuid}.zip"
            if not file_name.lower().endswith('.zip'):
                raise ValueError("Downloaded file is not a ZIP archive")

            file_path = os.path.join(project_dir, file_name)
            with open(file_path, 'wb') as f:
                f.write(content)

            # Validate ZIP file using same logic as upload
            try:
                with zipfile.ZipFile(file_path, 'r') as zip_ref:
                    zip_ref.testzip()
                    temp_dir = tempfile.mkdtemp()
                    zip_ref.extractall(temp_dir)

                    code_extensions = {'.py', '.js', '.ts', '.java', '.cpp', '.c', '.cs', '.go', '.rs', '.php', '.rb', '.swift', '.kt'}
                    has_code = False
                    for root, dirs, files in os.walk(temp_dir):
                        for file_name in files:
                            if any(file_name.endswith(ext) for ext in code_extensions):
                                has_code = True
                                break
                        if has_code:
                            break

                    if not has_code:
                        raise ValueError("No code files found in the repository")

                    shutil.rmtree(temp_dir)
            except zipfile.BadZipFile:
                raise ValueError("Invalid or corrupted ZIP file")

            project.source_url = file_path
            self.db.commit()

        except Exception as e:
            if 'project_dir' in locals() and os.path.exists(project_dir):
                shutil.rmtree(project_dir)
            project.status = "failed"
            self.db.commit()
            raise ValueError(f"Failed to download/process ZIP file: {str(e)}")
    
    async def get_user_projects(self, user_id: int) -> List[Project]:
        """Get all projects for a user"""
        return self.db.query(Project).filter(Project.owner_id == user_id).order_by(Project.created_at.desc()).all()
    
    async def get_project_by_uuid(self, project_uuid: str, user_id: int) -> Optional[Project]:
        """Get project by UUID for a specific user"""
        return self.db.query(Project).filter(
            and_(Project.uuid == project_uuid, Project.owner_id == user_id)
        ).first()
    
    async def delete_project(self, project_uuid: str, user_id: int) -> bool:
        """Delete a project"""
        project = await self.get_project_by_uuid(project_uuid, user_id)
        if not project:
            return False
        
        # Delete associated files
        if project.source_type == "zip" and project.source_url:
            project_dir = os.path.join(settings.upload_dir, project.uuid)
            if os.path.exists(project_dir):
                shutil.rmtree(project_dir)
        
        # Delete from database
        self.db.delete(project)
        self.db.commit()
        return True
