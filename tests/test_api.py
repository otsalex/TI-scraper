"""Integration tests for API endpoints."""

import pytest
import httpx
from unittest.mock import patch, AsyncMock
import os

# Set test API key
os.environ["OPENAI_API_KEY"] = "test-key"


@pytest.fixture
async def client():
    """Create test client."""
    # Mock the startup crawling
    with patch("main.WebCrawler") as mock_crawler:
        mock_crawler_instance = AsyncMock()
        mock_crawler_instance.crawl = AsyncMock()
        mock_crawler_instance.close = AsyncMock()
        mock_crawler.return_value = mock_crawler_instance
        
        from main import app
        
        # Initialize OpenAI service for tests
        from services.openai_service import initialize_openai_service
        initialize_openai_service("test-key")
        
        async with httpx.AsyncClient(app=app, base_url="http://test") as test_client:
            yield test_client


@pytest.fixture
def mock_storage():
    """Mock storage with test data."""
    with patch("scraper.storage.storage") as mock_storage:
        mock_storage.get_all_content.return_value = {
            "https://tehisintellekt.ee": "Test content from main page",
            "https://tehisintellekt.ee/about": "About page content"
        }
        yield mock_storage


@pytest.fixture
def mock_openai_service():
    """Mock OpenAI service."""
    from models.schemas import AskResponse, Usage
    
    with patch("services.openai_service.get_openai_service") as mock_service:
        mock_instance = mock_service.return_value
        
        # Mock ask_question response
        mock_response = AskResponse(
            user_question="What is AI?",
            answer="AI is artificial intelligence.",
            usage=Usage(input_tokens=10, output_tokens=5),
            sources="https://tehisintellekt.ee"
        )
        mock_instance.ask_question.return_value = mock_response
        
        yield mock_instance


@pytest.mark.asyncio
async def test_root_endpoint(client):
    """Test root endpoint."""
    response = await client.get("/")
    assert response.status_code == 200
    assert "message" in response.json()


@pytest.mark.asyncio
async def test_health_endpoint(client):
    """Test health endpoint."""
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_source_info_endpoint(client, mock_storage):
    """Test GET /source_info endpoint."""
    response = await client.get("/source_info")
    
    assert response.status_code == 200
    data = response.json()
    assert "content" in data
    assert isinstance(data["content"], dict)


@pytest.mark.asyncio
async def test_ask_endpoint(client, mock_openai_service, mock_storage):
    """Test POST /ask endpoint."""
    request_data = {"question": "What is AI?"}
    
    response = await client.post("/ask", json=request_data)
    
    assert response.status_code == 200
    data = response.json()
    assert "user_question" in data
    assert data["user_question"] == "What is AI?"
    assert "answer" in data
    assert "usage" in data
    assert "sources" in data


@pytest.mark.asyncio
async def test_ask_endpoint_empty_question(client):
    """Test POST /ask with empty question."""
    request_data = {"question": ""}
    
    response = await client.post("/ask", json=request_data)
    
    assert response.status_code == 400 or response.status_code == 422


@pytest.mark.asyncio
async def test_ask_endpoint_missing_question(client):
    """Test POST /ask with missing question field."""
    response = await client.post("/ask", json={})
    
    assert response.status_code == 422

