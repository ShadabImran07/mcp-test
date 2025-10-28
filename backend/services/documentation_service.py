from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import List, Optional, Dict, Any
import json

from backend.core.database import Project, Documentation
from datetime import datetime

class DocumentationService:
    def __init__(self, db: Session):
        self.db = db
    
    async def get_project_by_uuid(self, project_uuid: str, user_id: int) -> Optional[Project]:
        """Get project by UUID for a specific user"""
        return self.db.query(Project).filter(
            and_(Project.uuid == project_uuid, Project.owner_id == user_id)
        ).first()
    
    async def get_project_documentation(
        self, 
        project_id: int, 
        persona: Optional[str] = None, 
        doc_type: Optional[str] = None
    ) -> List[Documentation]:
        """Get documentation for a project with optional filters"""
        query = self.db.query(Documentation).filter(Documentation.project_id == project_id)
        
        if persona:
            query = query.filter(Documentation.persona == persona)
        
        if doc_type:
            query = query.filter(Documentation.doc_type == doc_type)
        
        return query.order_by(Documentation.created_at.desc()).all()
    
    async def get_available_personas(self, project_id: int) -> List[str]:
        """Get available personas for a project"""
        personas = self.db.query(Documentation.persona).filter(
            Documentation.project_id == project_id
        ).distinct().all()
        
        return [persona[0] for persona in personas]
    
    async def get_available_doc_types(self, project_id: int, persona: Optional[str] = None) -> List[str]:
        """Get available document types for a project"""
        query = self.db.query(Documentation.doc_type).filter(Documentation.project_id == project_id)
        
        if persona:
            query = query.filter(Documentation.persona == persona)
        
        doc_types = query.distinct().all()
        return [doc_type[0] for doc_type in doc_types]
    
    async def export_documentation(
        self, 
        project_id: int, 
        persona: Optional[str] = None, 
        format: str = "markdown"
    ) -> Dict[str, Any]:
        """Export documentation in various formats"""
        docs = await self.get_project_documentation(project_id, persona)
        
        if format == "markdown":
            return self._export_markdown(docs)
        elif format == "html":
            return self._export_html(docs)
        elif format == "json":
            return self._export_json(docs)
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    def _export_markdown(self, docs: List[Documentation]) -> Dict[str, Any]:
        """Export documentation as markdown"""
        content = "# Documentation Export\n\n"
        
        # Group by persona
        personas = {}
        for doc in docs:
            if doc.persona not in personas:
                personas[doc.persona] = []
            personas[doc.persona].append(doc)
        
        for persona, persona_docs in personas.items():
            content += f"## {persona.upper()} Documentation\n\n"
            
            for doc in persona_docs:
                content += f"### {doc.title}\n\n"
                content += doc.content + "\n\n"
        
        return {
            "format": "markdown",
            "content": content,
            "total_docs": len(docs)
        }
    
    def _export_html(self, docs: List[Documentation]) -> Dict[str, Any]:
        """Export documentation as HTML"""
        html_content = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Documentation Export</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 40px; }
                h1 { color: #333; }
                h2 { color: #666; border-bottom: 1px solid #ccc; }
                h3 { color: #888; }
                pre { background: #f5f5f5; padding: 10px; border-radius: 5px; }
            </style>
        </head>
        <body>
            <h1>Documentation Export</h1>
        """
        
        # Group by persona
        personas = {}
        for doc in docs:
            if doc.persona not in personas:
                personas[doc.persona] = []
            personas[doc.persona].append(doc)
        
        for persona, persona_docs in personas.items():
            html_content += f"<h2>{persona.upper()} Documentation</h2>"
            
            for doc in persona_docs:
                html_content += f"<h3>{doc.title}</h3>"
                html_content += f"<div>{doc.content}</div>"
        
        html_content += "</body></html>"
        
        return {
            "format": "html",
            "content": html_content,
            "total_docs": len(docs)
        }
    
    def _export_json(self, docs: List[Documentation]) -> Dict[str, Any]:
        """Export documentation as JSON"""
        export_data = {
            "exported_at": datetime.utcnow().isoformat(),
            "total_docs": len(docs),
            "documentation": []
        }
        
        for doc in docs:
            export_data["documentation"].append({
                "id": doc.id,
                "persona": doc.persona,
                "doc_type": doc.doc_type,
                "title": doc.title,
                "content": doc.content,
                "format": doc.format,
                # model attribute renamed to `metadata_` to avoid SQLAlchemy reserved name
                "metadata": getattr(doc, "metadata_", None),
                "created_at": doc.created_at.isoformat(),
                "updated_at": doc.updated_at.isoformat() if doc.updated_at else None
            })
        
        return export_data
    
    async def search_documentation(
        self, 
        project_id: int, 
        query: str, 
        persona: Optional[str] = None, 
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Search documentation using semantic search"""
        # For now, implement simple text search
        # In production, this would use vector embeddings for semantic search
        
        search_query = self.db.query(Documentation).filter(
            Documentation.project_id == project_id
        )
        
        if persona:
            search_query = search_query.filter(Documentation.persona == persona)
        
        # Simple text search
        docs = search_query.filter(
            Documentation.content.ilike(f"%{query}%")
        ).limit(limit).all()
        
        results = []
        for doc in docs:
            results.append({
                "id": doc.id,
                "title": doc.title,
                "persona": doc.persona,
                "doc_type": doc.doc_type,
                "content_preview": doc.content[:200] + "..." if len(doc.content) > 200 else doc.content,
                "relevance_score": 0.8,  # Placeholder score
                "created_at": doc.created_at.isoformat()
            })
        
        return results
