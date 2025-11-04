"""Pydantic models for API requests and responses."""

from typing import Dict
from pydantic import BaseModel, Field


class QuestionRequest(BaseModel):
    """Request model for POST /ask endpoint."""
    question: str = Field(..., description="User question to be answered")


class Usage(BaseModel):
    """Token usage information."""
    input_tokens: int = Field(..., description="Number of input tokens used")
    output_tokens: int = Field(..., description="Number of output tokens used")


class AskResponse(BaseModel):
    """Response model for POST /ask endpoint."""
    user_question: str = Field(..., description="The original user question")
    answer: str = Field(..., description="LLM generated answer")
    usage: Usage = Field(..., description="Token usage information")
    sources: str = Field(..., description="URLs of web pages used for composing the answer")


class SourceInfoResponse(BaseModel):
    """Response model for GET /source_info endpoint."""
    content: Dict[str, str] = Field(..., description="Dictionary mapping URLs to extracted content")

