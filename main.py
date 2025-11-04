"""FastAPI application for web crawler AI API."""

import os
import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from dotenv import load_dotenv

from scraper.crawler import WebCrawler
from scraper.storage import storage
from services.openai_service import initialize_openai_service, get_openai_service
from models.schemas import QuestionRequest, AskResponse, SourceInfoResponse

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup
    logger.info("Starting application...")
    
    # Initialize OpenAI service
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        logger.error("OPENAI_API_KEY not found in environment variables")
        raise RuntimeError("OPENAI_API_KEY environment variable is required")
    
    initialize_openai_service(api_key)
    
    # Start crawling
    logger.info("Starting web crawler...")
    crawler = WebCrawler(base_url="https://tehisintellekt.ee")
    try:
        await crawler.crawl()
        logger.info(f"Crawling completed. Stored {len(storage.get_all_content())} pages.")
    except Exception as e:
        logger.error(f"Error during crawling: {e}")
    
    logger.info("Application startup complete")
    
    yield
    
    # Shutdown
    logger.info("Shutting down application...")


app = FastAPI(
    title="Py Scraper API",
    version="1.0.0",
    description="Web crawler AI API for tehisintellekt.ee",
    lifespan=lifespan
)


@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "Welcome to Py Scraper API"}


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/source_info", response_model=SourceInfoResponse)
async def get_source_info():
    """Get all crawled and extracted content.
    
    Returns:
        Dictionary mapping URLs to extracted content
    """
    try:
        content = storage.get_all_content()
        return SourceInfoResponse(content=content)
    except Exception as e:
        logger.error(f"Error getting source info: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ask", response_model=AskResponse)
async def ask_question(request: QuestionRequest):
    """Answer a question based on crawled content.
    
    Args:
        request: QuestionRequest with the user's question
        
    Returns:
        AskResponse with answer, usage, and sources
    """
    try:
        if not request.question or not request.question.strip():
            raise HTTPException(status_code=400, detail="Question cannot be empty")
        
        # Get OpenAI service
        openai_service = get_openai_service()
        
        # Ask question (async, but OpenAI client is sync)
        # Run it in a thread pool to avoid blocking
        response = await asyncio.to_thread(
            openai_service.ask_question,
            request.question
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Error answering question: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
