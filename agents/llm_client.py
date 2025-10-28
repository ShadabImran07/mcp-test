from typing import Dict, Any, List
import openai
from langfuse import Langfuse
from config.settings import settings
from datetime import datetime

class LLMClient:
    def __init__(self):
        # Use OpenAI API instead of Azure OpenAI
        self.client = openai.OpenAI(
            api_key=settings.openai_api_key
        )
        
        # Initialize Langfuse for token tracking
        self.langfuse = Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            host=settings.langfuse_host
        )
    
    async def generate_content(self, prompt: str, max_tokens: int = 2000, session_id: str = None) -> str:
        """Generate content using OpenAI with Langfuse tracking"""
        try:
            # Start Langfuse trace
            trace = self.langfuse.trace(
                name="content_generation",
                session_id=session_id,
                metadata={"prompt_length": len(prompt)}
            )
            
            generation = trace.generation(
                name="openai_chat_completion",
                model=settings.openai_model,
                input=prompt
            )
            
            response = self.client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": "You are an expert software engineer and technical writer."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=max_tokens,
                temperature=0.7
            )
            
            content = response.choices[0].message.content
            
            # End Langfuse generation
            generation.end(
                output=content,
                usage={
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                }
            )
            
            return content
            
        except Exception as e:
            return f"Error generating content: {str(e)}"
    
    async def generate_embedding(self, text: str, session_id: str = None) -> List[float]:
        """Generate embedding for semantic search with Langfuse tracking"""
        try:
            # Start Langfuse trace
            trace = self.langfuse.trace(
                name="embedding_generation",
                session_id=session_id,
                metadata={"text_length": len(text)}
            )
            
            generation = trace.generation(
                name="openai_embedding",
                model="text-embedding-ada-002",
                input=text
            )
            
            response = self.client.embeddings.create(
                model="text-embedding-ada-002",
                input=text
            )
            
            embedding = response.data[0].embedding
            
            # End Langfuse generation
            generation.end(
                output=embedding,
                usage={
                    "prompt_tokens": response.usage.prompt_tokens,
                    "total_tokens": response.usage.total_tokens
                }
            )
            
            return embedding
            
        except Exception as e:
            # Return zero vector if embedding fails
            return [0.0] * 1536  # Default embedding dimension
    
    async def analyze_code(self, code: str, analysis_type: str, session_id: str = None) -> Dict[str, Any]:
        """Analyze code for specific patterns or issues"""
        prompt = f"""
        Analyze the following code for {analysis_type}:
        
        {code}
        
        Provide:
        1. Key findings
        2. Potential issues
        3. Recommendations
        4. Best practices
        """
        
        content = await self.generate_content(prompt, session_id=session_id)
        
        return {
            "analysis_type": analysis_type,
            "content": content,
            "timestamp": datetime.utcnow().isoformat()
        }
