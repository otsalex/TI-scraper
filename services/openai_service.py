"""OpenAI API service for question answering."""

import logging
from typing import List, Tuple
from openai import OpenAI
from models.schemas import AskResponse, Usage
from scraper.storage import storage

logger = logging.getLogger(__name__)

# Maximum characters to include in context (200,000)
MAX_CONTEXT_CHARS = 200_000

# Model to use
MODEL_NAME = "gpt-4o-mini"


class OpenAIService:
    """Service for interacting with OpenAI API."""
    
    def __init__(self, api_key: str):
        """Initialize OpenAI service.
        
        Args:
            api_key: OpenAI API key
        """
        self.client = OpenAI(api_key=api_key)
        self.model = MODEL_NAME
    
    def _prepare_context(self) -> Tuple[str, List[str]]:
        """Prepare context from stored content.
        
        Stops adding content if it would exceed MAX_CONTEXT_CHARS (200,000).
        
        Returns:
            Tuple of (combined_context, list_of_source_urls)
        """
        all_content = storage.get_all_content()
        source_urls = list(all_content.keys())
        
        # Combine all content with source markers
        context_parts = []
        total_chars = 0
        
        for url, content in all_content.items():
            source_marker = f"\n\n[Source: {url}]\n"
            content_with_marker = source_marker + content
            if total_chars + len(content_with_marker) > MAX_CONTEXT_CHARS:
                break
            context_parts.append(content_with_marker)
            total_chars += len(content_with_marker)
        
        return "".join(context_parts), source_urls
    
    def ask_question(self, question: str) -> AskResponse:
        """Answer a question using OpenAI API.
        
        Args:
            question: User's question
            
        Returns:
            AskResponse with answer, usage, and sources
        """
        try:
            # Get context from storage
            context, source_urls = self._prepare_context()
            
            if not context:
                logger.warning("No context available for answering question")
                return AskResponse(
                    user_question=question,
                    answer="No content has been crawled yet. Please ensure the application has finished crawling.",
                    usage=Usage(input_tokens=0, output_tokens=0),
                    sources="No sources available"
                )
            
            # Prepare prompt
            system_prompt = """You are a helpful assistant that answers questions based on the provided content from tehisintellekt.ee website.

Rules:
- Answer questions ONLY based on the provided content below
- If the answer is not in the provided content, say so clearly
- Be concise and accurate
- Cite sources when relevant
- Use the source markers [Source: URL] to reference where information came from
"""
            
            user_prompt = f"""Content from tehisintellekt.ee:

{context}

Question: {question}

Please answer the question based on the content above. If the answer is not found in the content, please state that clearly."""
            
            # Call OpenAI API with structured outputs
            logger.info(f"Asking question: {question}")
            
            response = self.client.beta.chat.completions.parse(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format=AskResponse,
                temperature=0.3
            )
            
            parsed_response: AskResponse = response.choices[0].message.parsed
            
            # Get usage information
            usage_info = response.usage
            if usage_info:
                parsed_response.usage.input_tokens = usage_info.prompt_tokens
                parsed_response.usage.output_tokens = usage_info.completion_tokens
            
            # Format sources
            sources_str = ", ".join(source_urls)
            parsed_response.sources = sources_str
            
            logger.info(
                f"Question answered. Tokens: {parsed_response.usage.input_tokens} input, "
                f"{parsed_response.usage.output_tokens} output"
            )
            
            return parsed_response
            
        except Exception as e:
            logger.error(f"Error calling OpenAI API: {e}")
            # Return error response
            return AskResponse(
                user_question=question,
                answer=f"Error answering question: {str(e)}",
                usage=Usage(input_tokens=0, output_tokens=0),
                sources="Error occurred"
            )


# Global service instance (initialized on startup)
openai_service: OpenAIService | None = None


def initialize_openai_service(api_key: str) -> None:
    """Initialize the global OpenAI service.
    
    Args:
        api_key: OpenAI API key
    """
    global openai_service
    openai_service = OpenAIService(api_key)
    logger.info("OpenAI service initialized")


def get_openai_service() -> OpenAIService:
    """Get the global OpenAI service instance.
    
    Returns:
        OpenAIService instance
        
    Raises:
        RuntimeError: If service is not initialized
    """
    if openai_service is None:
        raise RuntimeError("OpenAI service not initialized. Call initialize_openai_service() first.")
    return openai_service

