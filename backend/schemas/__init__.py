from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime

# Auth Schemas
class UserCreate(BaseModel):
    email: EmailStr
    username: str
    password: str
    role: str = "user"

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class UserResponse(BaseModel):
    id: int
    email: str
    username: str
    role: str
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

# Project Schemas
class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None
    source_type: str  # "zip" or "github"
    source_url: Optional[str] = None
    target_personas: List[str]  # ["sde", "pm"]

class ProjectResponse(BaseModel):
    id: int
    uuid: str
    name: str
    description: Optional[str]
    owner_id: int
    source_type: str
    source_url: Optional[str]
    target_personas: List[str]
    status: str
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

class ProjectList(BaseModel):
    id: int
    uuid: str
    name: str
    description: Optional[str]
    source_type: str
    target_personas: List[str]
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True

# Analysis Schemas
class AnalysisSessionResponse(BaseModel):
    id: int
    session_uuid: str
    project_id: int
    status: str
    progress: int
    current_step: Optional[str]
    error_message: Optional[str]
    metadata: Optional[dict]
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

class AnalysisProgress(BaseModel):
    session_uuid: str
    status: str
    progress: int
    current_step: Optional[str]
    message: Optional[str]

# Documentation Schemas
class DocumentationResponse(BaseModel):
    id: int
    project_id: int
    persona: str
    doc_type: str
    title: str
    content: str
    format: str
    metadata: Optional[dict]
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True
