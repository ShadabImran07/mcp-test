from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import List, Optional, Dict, Any
import json
import os
import zipfile
import tempfile
import shutil
from pathlib import Path

from backend.core.database import Project, AnalysisSession, CodeChunk
from agents.llm_client import LLMClient
from config.settings import settings
from datetime import datetime

class PreprocessingAgent:
    def __init__(self, db: Session):
        self.db = db
        self.llm_client = LLMClient()
    
    async def process_repository(self, project: Project, session_id: int) -> Dict[str, Any]:
        """Process repository and extract code chunks"""
        try:
            # Get project directory
            project_dir = os.path.join(settings.upload_dir, project.uuid)
            
            if not os.path.exists(project_dir):
                return {"success": False, "error": "Project directory not found"}
            
            # Extract repository if it's a ZIP file
            if project.source_type == "zip":
                extracted_dir = await self._extract_zip(project_dir, project.source_url)
            else:
                # For GitHub, we would clone the repository here
                # For now, assume it's already extracted
                extracted_dir = project_dir
            
            # Analyze repository structure
            repo_info = await self._analyze_repository_structure(extracted_dir)
            
            # Extract code chunks
            code_chunks = await self._extract_code_chunks(extracted_dir, session_id)
            
            # Update session metadata
            session = self.db.query(AnalysisSession).filter(AnalysisSession.id == session_id).first()
            if session:
                session.session_metadata = {
                    "repository_info": repo_info,
                    "total_chunks": len(code_chunks),
                    "extracted_at": datetime.utcnow().isoformat()
                }
                self.db.commit()
            
            return {
                "success": True,
                "repository_info": repo_info,
                "code_chunks": len(code_chunks)
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _extract_zip(self, project_dir: str, zip_path: str) -> str:
        """Extract ZIP file to temporary directory"""
        extracted_dir = os.path.join(project_dir, "extracted")
        
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(extracted_dir)
        
        return extracted_dir
    
    async def _analyze_repository_structure(self, repo_path: str) -> Dict[str, Any]:
        """Analyze repository structure and detect technology stack"""
        repo_info = {
            "type": "unknown",
            "framework": "unknown",
            "language": "unknown",
            "entry_points": [],
            "config_files": [],
            "dependencies": []
        }
        
        # Detect language and framework
        for root, dirs, files in os.walk(repo_path):
            for file in files:
                file_path = os.path.join(root, file)
                relative_path = os.path.relpath(file_path, repo_path)
                
                # Detect entry points
                if file in ["main.py", "app.py", "index.js", "main.js", "app.js", "index.ts", "main.ts"]:
                    repo_info["entry_points"].append(relative_path)
                
                # Detect config files
                if file in ["package.json", "requirements.txt", "pom.xml", "build.gradle", "Cargo.toml", "go.mod"]:
                    repo_info["config_files"].append(relative_path)
                
                # Detect language
                if file.endswith('.py'):
                    repo_info["language"] = "python"
                    if "requirements.txt" in files:
                        repo_info["framework"] = "flask"  # or detect from imports
                elif file.endswith(('.js', '.ts')):
                    repo_info["language"] = "javascript" if file.endswith('.js') else "typescript"
                    if "package.json" in files:
                        repo_info["framework"] = "node"  # detect from package.json
                elif file.endswith('.java'):
                    repo_info["language"] = "java"
                elif file.endswith('.go'):
                    repo_info["language"] = "go"
                elif file.endswith('.rs'):
                    repo_info["language"] = "rust"
        
        return repo_info
    
    async def _extract_code_chunks(self, repo_path: str, session_id: int) -> List[CodeChunk]:
        """Extract code chunks from repository"""
        code_chunks = []
        
        # File extensions to process
        code_extensions = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.java': 'java',
            '.cpp': 'cpp',
            '.c': 'c',
            '.cs': 'csharp',
            '.go': 'go',
            '.rs': 'rust',
            '.php': 'php',
            '.rb': 'ruby',
            '.swift': 'swift',
            '.kt': 'kotlin'
        }
        
        # Skip patterns
        skip_patterns = {
            'node_modules', '.git', '__pycache__', '.pytest_cache',
            'venv', 'env', '.env', 'dist', 'build', 'target',
            '.vscode', '.idea', '*.log', '*.tmp'
        }
        
        for root, dirs, files in os.walk(repo_path):
            # Skip directories matching skip patterns
            dirs[:] = [d for d in dirs if not any(pattern in d for pattern in skip_patterns)]
            
            for file in files:
                file_path = os.path.join(root, file)
                relative_path = os.path.relpath(file_path, repo_path)
                
                # Skip files matching skip patterns
                if any(pattern in relative_path for pattern in skip_patterns):
                    continue
                
                # Check if file has code extension
                file_ext = Path(file).suffix.lower()
                if file_ext not in code_extensions:
                    continue
                
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    # Create code chunk
                    chunk = CodeChunk(
                        analysis_session_id=session_id,
                        file_path=relative_path,
                        chunk_type="file",
                        content=content,
                        start_line=1,
                        end_line=len(content.splitlines()),
                        metadata={
                            "language": code_extensions[file_ext],
                            "file_size": len(content),
                            "line_count": len(content.splitlines())
                        }
                    )
                    
                    code_chunks.append(chunk)
                    
                except Exception as e:
                    # Skip files that can't be read
                    continue
        
        # Save chunks to database
        for chunk in code_chunks:
            self.db.add(chunk)
        
        self.db.commit()
        return code_chunks
