from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from backend.core.dependencies import get_db
from backend.core.database import User, Project, Documentation
from backend.core.dependencies import get_current_user
from backend.schemas import DocumentationResponse
from backend.services.documentation_service import DocumentationService

router = APIRouter()

@router.get("/project/{project_uuid}", response_model=List[DocumentationResponse])
async def get_project_documentation(
    project_uuid: str,
    persona: Optional[str] = Query(None, description="Filter by persona: sde or pm"),
    doc_type: Optional[str] = Query(None, description="Filter by document type"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get documentation for a project"""
    documentation_service = DocumentationService(db)
    
    # Get project
    project = await documentation_service.get_project_by_uuid(project_uuid, current_user.id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Get documentation
    docs = await documentation_service.get_project_documentation(
        project.id,
        persona=persona,
        doc_type=doc_type
    )

    # Map DB models to plain dicts so we can control the `metadata` key
    # (the SQLAlchemy model attribute was renamed to `metadata_` to avoid
    # a reserved-name collision). Returning dicts that match the
    # `DocumentationResponse` schema keeps the API stable.
    result = []
    for doc in docs:
        result.append({
            "id": doc.id,
            "project_id": doc.project_id,
            "persona": doc.persona,
            "doc_type": doc.doc_type,
            "title": doc.title,
            "content": doc.content,
            "format": doc.format,
            "metadata": getattr(doc, "metadata_", None),
            "created_at": doc.created_at,
            "updated_at": doc.updated_at,
        })

    return result

@router.get("/project/{project_uuid}/personas")
async def get_available_personas(
    project_uuid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get available personas for a project"""
    documentation_service = DocumentationService(db)
    
    project = await documentation_service.get_project_by_uuid(project_uuid, current_user.id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    personas = await documentation_service.get_available_personas(project.id)
    return {"personas": personas}

@router.get("/project/{project_uuid}/types")
async def get_available_doc_types(
    project_uuid: str,
    persona: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get available document types for a project"""
    documentation_service = DocumentationService(db)
    
    project = await documentation_service.get_project_by_uuid(project_uuid, current_user.id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    doc_types = await documentation_service.get_available_doc_types(project.id, persona)
    return {"doc_types": doc_types}

@router.get("/project/{project_uuid}/export")
async def export_documentation(
    project_uuid: str,
    persona: Optional[str] = Query(None),
    format: str = Query("markdown", description="Export format: markdown, html, json"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Export documentation in various formats"""
    documentation_service = DocumentationService(db)
    
    project = await documentation_service.get_project_by_uuid(project_uuid, current_user.id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    export_data = await documentation_service.export_documentation(
        project.id, 
        persona=persona, 
        format=format
    )
    
    return export_data

@router.post("/project/{project_uuid}/search")
async def search_documentation(
    project_uuid: str,
    query: str,
    persona: Optional[str] = Query(None),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Search documentation using semantic search"""
    documentation_service = DocumentationService(db)
    
    project = await documentation_service.get_project_by_uuid(project_uuid, current_user.id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    results = await documentation_service.search_documentation(
        project.id, 
        query, 
        persona=persona, 
        limit=limit
    )
    
    return {"results": results, "query": query}
