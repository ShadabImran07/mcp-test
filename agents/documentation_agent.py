from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
import json
from datetime import datetime

from backend.core.database import AnalysisSession, CodeChunk, Documentation, Project
from agents.llm_client import LLMClient

class DocumentationAgent:
    def __init__(self, db: Session):
        self.db = db
        self.llm_client = LLMClient()
    
    async def generate_documentation(self, session_id: int, target_personas: List[str]) -> Dict[str, Any]:
        """Generate documentation for specified personas"""
        try:
            # Get analysis session and project
            session = self.db.query(AnalysisSession).filter(AnalysisSession.id == session_id).first()
            if not session:
                return {"success": False, "error": "Analysis session not found"}
            
            project = self.db.query(Project).filter(Project.id == session.project_id).first()
            if not project:
                return {"success": False, "error": "Project not found"}
            
            # Get code chunks
            code_chunks = self.db.query(CodeChunk).filter(
                CodeChunk.analysis_session_id == session_id
            ).all()
            
            if not code_chunks:
                return {"success": False, "error": "No code chunks found"}
            
            generated_docs = []
            
            # Generate documentation for each persona
            for persona in target_personas:
                if persona == "sde":
                    sde_docs = await self._generate_sde_documentation(project, code_chunks, session)
                    generated_docs.extend(sde_docs)
                elif persona == "pm":
                    pm_docs = await self._generate_pm_documentation(project, code_chunks, session)
                    generated_docs.extend(pm_docs)
            
            # Save documentation to database
            for doc in generated_docs:
                documentation = Documentation(
                    project_id=project.id,
                    persona=doc["persona"],
                    doc_type=doc["doc_type"],
                    title=doc["title"],
                    content=doc["content"],
                    format=doc["format"],
                    metadata=doc.get("metadata", {})
                )
                self.db.add(documentation)
            
            self.db.commit()
            
            return {
                "success": True,
                "generated_docs": len(generated_docs),
                "personas": target_personas
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _generate_sde_documentation(self, project: Project, code_chunks: List[CodeChunk], session: AnalysisSession) -> List[Dict[str, Any]]:
        """Generate documentation for Software Engineers"""
        docs = []
        
        # 1. Technical Architecture Overview
        architecture_doc = await self._generate_architecture_overview(project, code_chunks, session)
        docs.append(architecture_doc)
        
        # 2. API Documentation
        api_doc = await self._generate_api_documentation(project, code_chunks, session)
        docs.append(api_doc)
        
        # 3. Database Schema
        db_doc = await self._generate_database_schema(project, code_chunks, session)
        docs.append(db_doc)
        
        # 4. Code Structure
        structure_doc = await self._generate_code_structure(project, code_chunks, session)
        docs.append(structure_doc)
        
        # 5. Setup Instructions
        setup_doc = await self._generate_setup_instructions(project, code_chunks, session)
        docs.append(setup_doc)
        
        # 6. Error Handling Patterns
        error_doc = await self._generate_error_handling(project, code_chunks, session)
        docs.append(error_doc)
        
        # 7. Performance Considerations
        performance_doc = await self._generate_performance_guide(project, code_chunks, session)
        docs.append(performance_doc)
        
        # 8. Security Implementation
        security_doc = await self._generate_security_guide(project, code_chunks, session)
        docs.append(security_doc)
        
        return docs
    
    async def _generate_pm_documentation(self, project: Project, code_chunks: List[CodeChunk], session: AnalysisSession) -> List[Dict[str, Any]]:
        """Generate documentation for Product Managers"""
        docs = []
        
        # 1. Product Feature Inventory
        features_doc = await self._generate_feature_inventory(project, code_chunks, session)
        docs.append(features_doc)
        
        # 2. User Journey Flows
        journey_doc = await self._generate_user_journeys(project, code_chunks, session)
        docs.append(journey_doc)
        
        # 3. Feature Dependencies
        dependencies_doc = await self._generate_feature_dependencies(project, code_chunks, session)
        docs.append(dependencies_doc)
        
        # 4. Integration Points
        integration_doc = await self._generate_integration_points(project, code_chunks, session)
        docs.append(integration_doc)
        
        # 5. Business Rules
        business_doc = await self._generate_business_rules(project, code_chunks, session)
        docs.append(business_doc)
        
        # 6. Data Insights
        data_doc = await self._generate_data_insights(project, code_chunks, session)
        docs.append(data_doc)
        
        # 7. Limitations and Constraints
        limitations_doc = await self._generate_limitations(project, code_chunks, session)
        docs.append(limitations_doc)
        
        # 8. Roadmap Implications
        roadmap_doc = await self._generate_roadmap_implications(project, code_chunks, session)
        docs.append(roadmap_doc)
        
        return docs
    
    async def _generate_architecture_overview(self, project: Project, code_chunks: List[CodeChunk], session: AnalysisSession) -> Dict[str, Any]:
        """Generate technical architecture overview"""
        # Use LLM to generate architecture overview
        prompt = f"""
        Analyze the following codebase and generate a technical architecture overview for software engineers.
        
        Project: {project.name}
    Repository Info: {json.dumps((session.session_metadata or {}).get('repository_info', {}), indent=2)}
    Structure Analysis: {json.dumps((session.session_metadata or {}).get('structure_analysis', {}), indent=2)}
        
        Generate a comprehensive architecture overview including:
        1. System components and their relationships
        2. Technology stack details
        3. Architecture patterns used
        4. Data flow diagrams
        5. Component interactions
        """
        
        content = await self.llm_client.generate_content(prompt)
        
        return {
            "persona": "sde",
            "doc_type": "architecture",
            "title": "Technical Architecture Overview",
            "content": content,
            "format": "markdown",
            "metadata": {
                "generated_at": datetime.utcnow().isoformat(),
                "source": "llm_analysis"
            }
        }
    
    async def _generate_api_documentation(self, project: Project, code_chunks: List[CodeChunk], session: AnalysisSession) -> Dict[str, Any]:
        """Generate API documentation"""
        # Extract API-related code chunks
        api_chunks = [chunk for chunk in code_chunks if "api" in chunk.file_path.lower() or "route" in chunk.file_path.lower()]
        
        prompt = f"""
        Generate comprehensive API documentation for software engineers.
        
        Project: {project.name}
        API Code Chunks: {len(api_chunks)} files found
        
        Include:
        1. API endpoints and methods
        2. Request/response schemas
        3. Authentication requirements
        4. Error codes and responses
        5. Rate limiting information
        6. Example requests and responses
        """
        
        content = await self.llm_client.generate_content(prompt)
        
        return {
            "persona": "sde",
            "doc_type": "api",
            "title": "API Documentation",
            "content": content,
            "format": "markdown",
            "metadata": {
                "api_files": len(api_chunks),
                "generated_at": datetime.utcnow().isoformat()
            }
        }
    
    async def _generate_feature_inventory(self, project: Project, code_chunks: List[CodeChunk], session: AnalysisSession) -> Dict[str, Any]:
        """Generate product feature inventory for PMs"""
        prompt = f"""
        Analyze the codebase and generate a high-level product feature inventory for product managers.
        
        Project: {project.name}
    Code Structure: {json.dumps((session.session_metadata or {}).get('structure_analysis', {}), indent=2)}
        
        Include:
        1. Core features and capabilities
        2. User-facing functionality
        3. Administrative features
        4. Integration capabilities
        5. Feature categories and groupings
        """
        
        content = await self.llm_client.generate_content(prompt)
        
        return {
            "persona": "pm",
            "doc_type": "features",
            "title": "Product Feature Inventory",
            "content": content,
            "format": "markdown",
            "metadata": {
                "generated_at": datetime.utcnow().isoformat()
            }
        }
    
    # Placeholder methods for other documentation types
    async def _generate_database_schema(self, project: Project, code_chunks: List[CodeChunk], session: AnalysisSession) -> Dict[str, Any]:
        return {
            "persona": "sde",
            "doc_type": "database",
            "title": "Database Schema and Data Flow",
            "content": "# Database Schema\n\nDatabase schema documentation will be generated here.",
            "format": "markdown",
            "metadata": {"generated_at": datetime.utcnow().isoformat()}
        }
    
    async def _generate_code_structure(self, project: Project, code_chunks: List[CodeChunk], session: AnalysisSession) -> Dict[str, Any]:
        return {
            "persona": "sde",
            "doc_type": "structure",
            "title": "Code Structure and Module Dependencies",
            "content": "# Code Structure\n\nCode structure documentation will be generated here.",
            "format": "markdown",
            "metadata": {"generated_at": datetime.utcnow().isoformat()}
        }
    
    async def _generate_setup_instructions(self, project: Project, code_chunks: List[CodeChunk], session: AnalysisSession) -> Dict[str, Any]:
        return {
            "persona": "sde",
            "doc_type": "setup",
            "title": "Setup and Deployment Instructions",
            "content": "# Setup Instructions\n\nSetup and deployment instructions will be generated here.",
            "format": "markdown",
            "metadata": {"generated_at": datetime.utcnow().isoformat()}
        }
    
    async def _generate_error_handling(self, project: Project, code_chunks: List[CodeChunk], session: AnalysisSession) -> Dict[str, Any]:
        return {
            "persona": "sde",
            "doc_type": "error_handling",
            "title": "Error Handling Patterns and Logging Strategies",
            "content": "# Error Handling\n\nError handling documentation will be generated here.",
            "format": "markdown",
            "metadata": {"generated_at": datetime.utcnow().isoformat()}
        }
    
    async def _generate_performance_guide(self, project: Project, code_chunks: List[CodeChunk], session: AnalysisSession) -> Dict[str, Any]:
        return {
            "persona": "sde",
            "doc_type": "performance",
            "title": "Performance Considerations and Optimization Opportunities",
            "content": "# Performance Guide\n\nPerformance documentation will be generated here.",
            "format": "markdown",
            "metadata": {"generated_at": datetime.utcnow().isoformat()}
        }
    
    async def _generate_security_guide(self, project: Project, code_chunks: List[CodeChunk], session: AnalysisSession) -> Dict[str, Any]:
        return {
            "persona": "sde",
            "doc_type": "security",
            "title": "Security Implementations and Authentication Flows",
            "content": "# Security Guide\n\nSecurity documentation will be generated here.",
            "format": "markdown",
            "metadata": {"generated_at": datetime.utcnow().isoformat()}
        }
    
    async def _generate_user_journeys(self, project: Project, code_chunks: List[CodeChunk], session: AnalysisSession) -> Dict[str, Any]:
        return {
            "persona": "pm",
            "doc_type": "user_journeys",
            "title": "User Journey Flows and Business Processes",
            "content": "# User Journeys\n\nUser journey documentation will be generated here.",
            "format": "markdown",
            "metadata": {"generated_at": datetime.utcnow().isoformat()}
        }
    
    async def _generate_feature_dependencies(self, project: Project, code_chunks: List[CodeChunk], session: AnalysisSession) -> Dict[str, Any]:
        return {
            "persona": "pm",
            "doc_type": "dependencies",
            "title": "Feature Dependencies and Priority Indicators",
            "content": "# Feature Dependencies\n\nFeature dependencies documentation will be generated here.",
            "format": "markdown",
            "metadata": {"generated_at": datetime.utcnow().isoformat()}
        }
    
    async def _generate_integration_points(self, project: Project, code_chunks: List[CodeChunk], session: AnalysisSession) -> Dict[str, Any]:
        return {
            "persona": "pm",
            "doc_type": "integrations",
            "title": "Integration Points with External Services",
            "content": "# Integration Points\n\nIntegration points documentation will be generated here.",
            "format": "markdown",
            "metadata": {"generated_at": datetime.utcnow().isoformat()}
        }
    
    async def _generate_business_rules(self, project: Project, code_chunks: List[CodeChunk], session: AnalysisSession) -> Dict[str, Any]:
        return {
            "persona": "pm",
            "doc_type": "business_rules",
            "title": "Business Rule Documentation",
            "content": "# Business Rules\n\nBusiness rules documentation will be generated here.",
            "format": "markdown",
            "metadata": {"generated_at": datetime.utcnow().isoformat()}
        }
    
    async def _generate_data_insights(self, project: Project, code_chunks: List[CodeChunk], session: AnalysisSession) -> Dict[str, Any]:
        return {
            "persona": "pm",
            "doc_type": "data_insights",
            "title": "Data Insights and Analytics Capabilities",
            "content": "# Data Insights\n\nData insights documentation will be generated here.",
            "format": "markdown",
            "metadata": {"generated_at": datetime.utcnow().isoformat()}
        }
    
    async def _generate_limitations(self, project: Project, code_chunks: List[CodeChunk], session: AnalysisSession) -> Dict[str, Any]:
        return {
            "persona": "pm",
            "doc_type": "limitations",
            "title": "Limitations and Technical Constraints",
            "content": "# Limitations\n\nLimitations documentation will be generated here.",
            "format": "markdown",
            "metadata": {"generated_at": datetime.utcnow().isoformat()}
        }
    
    async def _generate_roadmap_implications(self, project: Project, code_chunks: List[CodeChunk], session: AnalysisSession) -> Dict[str, Any]:
        return {
            "persona": "pm",
            "doc_type": "roadmap",
            "title": "Roadmap Implications Based on Current Architecture",
            "content": "# Roadmap Implications\n\nRoadmap implications documentation will be generated here.",
            "format": "markdown",
            "metadata": {"generated_at": datetime.utcnow().isoformat()}
        }
