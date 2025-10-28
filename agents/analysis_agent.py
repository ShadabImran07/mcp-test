from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
import json
from datetime import datetime

from backend.core.database import AnalysisSession, CodeChunk, Documentation
from agents.llm_client import LLMClient

class AnalysisAgent:
    def __init__(self, db: Session):
        self.db = db
        self.llm_client = LLMClient()
    
    async def analyze_code(self, session_id: int, target_personas: List[str]) -> Dict[str, Any]:
        """Analyze code and generate insights"""
        try:
            # Get code chunks
            code_chunks = self.db.query(CodeChunk).filter(
                CodeChunk.analysis_session_id == session_id
            ).all()
            
            if not code_chunks:
                return {"success": False, "error": "No code chunks found"}
            
            # Analyze code structure
            structure_analysis = await self._analyze_code_structure(code_chunks)
            
            # Analyze dependencies
            dependency_analysis = await self._analyze_dependencies(code_chunks)
            
            # Analyze patterns
            pattern_analysis = await self._analyze_patterns(code_chunks)
            
            # Generate embeddings for semantic search
            await self._generate_embeddings(code_chunks)
            
            # Update session metadata
            session = self.db.query(AnalysisSession).filter(AnalysisSession.id == session_id).first()
            if session:
                if not session.session_metadata:
                    session.session_metadata = {}
                session.session_metadata.update({
                    "structure_analysis": structure_analysis,
                    "dependency_analysis": dependency_analysis,
                    "pattern_analysis": pattern_analysis,
                    "analyzed_at": datetime.utcnow().isoformat()
                })
                self.db.commit()
            
            return {
                "success": True,
                "structure_analysis": structure_analysis,
                "dependency_analysis": dependency_analysis,
                "pattern_analysis": pattern_analysis
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _analyze_code_structure(self, code_chunks: List[CodeChunk]) -> Dict[str, Any]:
        """Analyze code structure and architecture"""
        structure_info = {
            "total_files": len(code_chunks),
            "languages": {},
            "file_types": {},
            "architecture_patterns": []
        }
        
        # Count languages and file types
        for chunk in code_chunks:
            # Use chunk.metadata_ if available, else chunk.metadata (for legacy)
            meta = getattr(chunk, "metadata_", None) or getattr(chunk, "metadata", None) or {}
            language = meta.get("language", "unknown")
            structure_info["languages"][language] = structure_info["languages"].get(language, 0) + 1
            # Determine file type
            file_type = self._determine_file_type(chunk.file_path, chunk.content)
            structure_info["file_types"][file_type] = structure_info["file_types"].get(file_type, 0) + 1
        
        # Detect architecture patterns
        structure_info["architecture_patterns"] = await self._detect_architecture_patterns(code_chunks)
        
        return structure_info
    
    async def _analyze_dependencies(self, code_chunks: List[CodeChunk]) -> Dict[str, Any]:
        """Analyze dependencies and imports"""
        dependencies = {
            "external_packages": set(),
            "internal_modules": set(),
            "dependency_graph": {}
        }
        
        for chunk in code_chunks:
            meta = getattr(chunk, "metadata_", None) or getattr(chunk, "metadata", None) or {}
            if meta.get("language") == "python":
                imports = self._extract_python_imports(chunk.content)
                dependencies["external_packages"].update(imports["external"])
                dependencies["internal_modules"].update(imports["internal"])
            elif meta.get("language") in ["javascript", "typescript"]:
                imports = self._extract_js_imports(chunk.content)
                dependencies["external_packages"].update(imports["external"])
                dependencies["internal_modules"].update(imports["internal"])
        
        # Convert sets to lists for JSON serialization
        dependencies["external_packages"] = list(dependencies["external_packages"])
        dependencies["internal_modules"] = list(dependencies["internal_modules"])
        
        return dependencies
    
    async def _analyze_patterns(self, code_chunks: List[CodeChunk]) -> Dict[str, Any]:
        """Analyze code patterns and best practices"""
        patterns = {
            "design_patterns": [],
            "anti_patterns": [],
            "security_issues": [],
            "performance_concerns": []
        }
        
        # Analyze each chunk for patterns
        for chunk in code_chunks:
            chunk_patterns = await self._analyze_chunk_patterns(chunk)
            
            patterns["design_patterns"].extend(chunk_patterns.get("design_patterns", []))
            patterns["anti_patterns"].extend(chunk_patterns.get("anti_patterns", []))
            patterns["security_issues"].extend(chunk_patterns.get("security_issues", []))
            patterns["performance_concerns"].extend(chunk_patterns.get("performance_concerns", []))
        
        return patterns
    
    async def _generate_embeddings(self, code_chunks: List[CodeChunk]):
        """Generate embeddings for semantic search"""
        for chunk in code_chunks:
            try:
                # Generate embedding using LLM
                embedding = await self.llm_client.generate_embedding(chunk.content)
                chunk.embedding = json.dumps(embedding)
                self.db.commit()
            except Exception as e:
                # Skip chunks that fail embedding generation
                continue
    
    def _determine_file_type(self, file_path: str, content: str) -> str:
        """Determine file type based on path and content"""
        if "test" in file_path.lower():
            return "test"
        elif "config" in file_path.lower() or file_path.endswith(('.json', '.yaml', '.yml', '.toml')):
            return "config"
        elif "api" in file_path.lower() or "route" in file_path.lower():
            return "api"
        elif "model" in file_path.lower() or "schema" in file_path.lower():
            return "model"
        elif "util" in file_path.lower() or "helper" in file_path.lower():
            return "utility"
        else:
            return "source"
    
    def _extract_python_imports(self, content: str) -> Dict[str, List[str]]:
        """Extract Python imports"""
        import re
        
        external_imports = []
        internal_imports = []
        
        # Match import statements
        import_pattern = r'^(?:from\s+(\S+)\s+)?import\s+(\S+)'
        
        for line in content.split('\n'):
            match = re.match(import_pattern, line.strip())
            if match:
                module = match.group(1) or match.group(2)
                if '.' in module and not module.startswith('.'):
                    external_imports.append(module.split('.')[0])
                else:
                    internal_imports.append(module)
        
        return {
            "external": external_imports,
            "internal": internal_imports
        }
    
    def _extract_js_imports(self, content: str) -> Dict[str, List[str]]:
        """Extract JavaScript/TypeScript imports"""
        import re
        
        external_imports = []
        internal_imports = []
        
        # Match import statements
        import_pattern = r'import\s+(?:.*\s+from\s+)?[\'"]([^\'"]+)[\'"]'
        
        for line in content.split('\n'):
            match = re.search(import_pattern, line)
            if match:
                module = match.group(1)
                if not module.startswith('.'):
                    external_imports.append(module.split('/')[0])
                else:
                    internal_imports.append(module)
        
        return {
            "external": external_imports,
            "internal": internal_imports
        }
    
    async def _detect_architecture_patterns(self, code_chunks: List[CodeChunk]) -> List[str]:
        """Detect common architecture patterns"""
        patterns = []
        
        # Simple pattern detection based on file structure
        file_paths = [chunk.file_path for chunk in code_chunks]
        
        if any("controller" in path.lower() for path in file_paths):
            patterns.append("MVC")
        
        if any("service" in path.lower() for path in file_paths):
            patterns.append("Service Layer")
        
        if any("repository" in path.lower() for path in file_paths):
            patterns.append("Repository Pattern")
        
        if any("middleware" in path.lower() for path in file_paths):
            patterns.append("Middleware Pattern")
        
        return patterns
    
    async def _analyze_chunk_patterns(self, chunk: CodeChunk) -> Dict[str, List[str]]:
        """Analyze individual chunk for patterns"""
        patterns = {
            "design_patterns": [],
            "anti_patterns": [],
            "security_issues": [],
            "performance_concerns": []
        }
        
        # Simple pattern detection
        content = chunk.content.lower()
        
        # Security issues
        if "password" in content and "=" in content:
            patterns["security_issues"].append("Potential hardcoded password")
        
        if "eval(" in content:
            patterns["security_issues"].append("Use of eval() function")
        
        # Performance concerns
        if "for" in content and "for" in content[content.find("for")+3:]:
            patterns["performance_concerns"].append("Nested loops detected")
        
        return patterns
