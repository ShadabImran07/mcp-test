from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import uuid

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), default="user")  # user, admin
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    projects = relationship("Project", back_populates="owner")

class Project(Base):
    __tablename__ = "projects"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    description = Column(Text)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    source_type = Column(String(20), nullable=False)  # zip, github
    source_url = Column(String(500))  # GitHub URL or file path
    target_personas = Column(JSON)  # ["sde", "pm"] or ["sde"] or ["pm"]
    status = Column(String(20), default="created")  # created, processing, completed, failed, paused
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    owner = relationship("User", back_populates="projects")
    analysis_sessions = relationship("AnalysisSession", back_populates="project")
    documentation = relationship("Documentation", back_populates="project")

class AnalysisSession(Base):
    __tablename__ = "analysis_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    session_uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    status = Column(String(20), default="initializing")  # initializing, preprocessing, analyzing, completed, failed, paused
    progress = Column(Integer, default=0)  # 0-100
    current_step = Column(String(100))
    error_message = Column(Text)
    session_metadata = Column(JSON)  # Store analysis metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    project = relationship("Project", back_populates="analysis_sessions")
    code_chunks = relationship("CodeChunk", back_populates="analysis_session")

class CodeChunk(Base):
    __tablename__ = "code_chunks"
    
    id = Column(Integer, primary_key=True, index=True)
    analysis_session_id = Column(Integer, ForeignKey("analysis_sessions.id"), nullable=False)
    file_path = Column(String(500), nullable=False)
    chunk_type = Column(String(50))  # function, class, module, config, etc.
    content = Column(Text, nullable=False)
    start_line = Column(Integer)
    end_line = Column(Integer)
    # `metadata` is a reserved attribute name on declarative classes
    # (SQLAlchemy uses `.metadata` on the Base). Use `metadata_` as the
    # Python attribute while keeping the DB column name as `metadata`.
    metadata_ = Column("metadata", JSON)  # Additional metadata
    embedding = Column(Text)  # Vector embedding for semantic search
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    analysis_session = relationship("AnalysisSession", back_populates="code_chunks")

class Documentation(Base):
    __tablename__ = "documentation"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    persona = Column(String(20), nullable=False)  # sde, pm
    doc_type = Column(String(50), nullable=False)  # architecture, api, database, etc.
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    format = Column(String(20), default="markdown")  # markdown, html, json
    # Avoid using the reserved attribute name `metadata` on the class
    metadata_ = Column("metadata", JSON)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    project = relationship("Project", back_populates="documentation")
