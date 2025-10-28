from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import List, Optional
import os
import zipfile
import tempfile
import shutil
from datetime import datetime

from backend.core.dependencies import get_db
from backend.core.database import User, Project
from backend.core.dependencies import get_current_user
from backend.schemas import ProjectCreate, ProjectResponse, ProjectList
from backend.services.project_service import ProjectService
from config.settings import settings

router = APIRouter()
security = HTTPBearer()

@router.post("/", response_model=ProjectResponse)
async def create_project(
    name: str = Form(...),
    description: Optional[str] = Form(None),
    target_personas: str = Form(...),  # JSON string
    source_type: str = Form(...),  # "zip" or "github"
    file_upload: Optional[UploadFile] = File(None),  # for zip
    file_url: Optional[str] = Form(None),           # for zip (remote)
    source_url: Optional[str] = Form(None),         # for github
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new project"""
    
    # Validate personas. Accept either a JSON array string (e.g. ["sde","pm"]),
    # a comma-separated list (e.g. sde,pm) or a single token (e.g. sde).
    try:
        import json
        personas = None
        if isinstance(target_personas, str):
            s = target_personas.strip()
            # First try to parse JSON array
            try:
                parsed = json.loads(s)
                if isinstance(parsed, list):
                    personas = parsed
            except Exception:
                # Fallback: accept comma-separated or single token
                if s == "":
                    personas = []
                else:
                    personas = [p.strip() for p in s.split(",") if p.strip()]

        if not isinstance(personas, list) or not all(p in ["sde", "pm"] for p in personas):
            raise ValueError("Invalid personas")
    except (ValueError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid target_personas format. Must be JSON array, comma-separated list, or single value with 'sde' and/or 'pm'"
        )
    
    # Validate source type and file/URL
    if source_type == "zip":
        if not file_upload and not file_url:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You must provide either a ZIP file upload or a file_url for source_type 'zip'."
            )
        if file_upload and file_url:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provide only one of file_upload or file_url, not both."
            )
        if file_url:
            if not file_url.lower().startswith(("http://", "https://")):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="file_url must be an HTTP/HTTPS URL"
                )
            if not file_url.lower().endswith('.zip'):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="file_url must point to a .zip file"
                )
        if file_upload:
            if not getattr(file_upload, 'filename', '').endswith('.zip'):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Only ZIP files are allowed"
                )
            content = await file_upload.read()
            file_size = len(content)
            if file_size > settings.max_file_size_mb * 1024 * 1024:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"File too large. Maximum size is {settings.max_file_size_mb}MB"
                )
            await file_upload.seek(0)
    elif source_type == "github":
        if not source_url:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="GitHub URL is required for source_type 'github'."
            )
        if not source_url.startswith(("https://github.com/", "http://github.com/")):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid GitHub URL format"
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid source_type. Must be 'zip' or 'github'"
        )
    
    # Create project
    project_service = ProjectService(db)
    project = await project_service.create_project(
        name=name,
        description=description,
        owner_id=current_user.id,
        source_type=source_type,
        source_url=source_url if source_type == "github" else None,
        target_personas=personas,
        file=file_upload if source_type == "zip" and file_upload else None,
        file_url=file_url if source_type == "zip" and file_url else None,
    )
    return ProjectResponse.from_orm(project)

@router.get("/", response_model=List[ProjectList])
async def list_projects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List user's projects"""
    project_service = ProjectService(db)
    projects = await project_service.get_user_projects(current_user.id)
    return [ProjectList.from_orm(project) for project in projects]

@router.get("/{project_uuid}", response_model=ProjectResponse)
async def get_project(
    project_uuid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get project details"""
    project_service = ProjectService(db)
    project = await project_service.get_project_by_uuid(project_uuid, current_user.id)
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    return ProjectResponse.from_orm(project)

@router.delete("/{project_uuid}")
async def delete_project(
    project_uuid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a project"""
    project_service = ProjectService(db)
    success = await project_service.delete_project(project_uuid, current_user.id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    return {"message": "Project deleted successfully"}
