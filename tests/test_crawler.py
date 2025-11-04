"""Unit tests for web crawler."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from scraper.crawler import WebCrawler


@pytest.mark.asyncio
async def test_crawler_initialization():
    """Test crawler initialization."""
    crawler = WebCrawler(base_url="https://example.com")
    
    assert crawler.base_url == "https://example.com"
    assert crawler.visited_urls == set()
    assert crawler.client is None


@pytest.mark.asyncio
async def test_fetch_url_success():
    """Test successful URL fetch."""
    crawler = WebCrawler()
    
    mock_response = MagicMock()
    mock_response.text = "<html><body>Test</body></html>"
    mock_response.headers = {"content-type": "text/html"}
    mock_response.raise_for_status = MagicMock()
    
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_client_class.return_value.__aenter__.return_value = mock_client
        mock_client_class.return_value.__aexit__.return_value = None
        
        crawler.client = mock_client
        result = await crawler._fetch_url("https://example.com")
        
        assert result == "<html><body>Test</body></html>"


@pytest.mark.asyncio
async def test_fetch_url_failure():
    """Test failed URL fetch."""
    crawler = WebCrawler()
    
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(side_effect=Exception("Connection error"))
        mock_client_class.return_value.__aenter__.return_value = mock_client
        mock_client_class.return_value.__aexit__.return_value = None
        
        crawler.client = mock_client
        result = await crawler._fetch_url("https://example.com")
        
        assert result is None


@pytest.mark.asyncio
async def test_crawl_skips_visited_urls():
    """Test that crawler skips already visited URLs."""
    crawler = WebCrawler(base_url="https://example.com")
    crawler.visited_urls.add("https://example.com")
    
    fetch_called = False
    
    async def mock_fetch(url):
        nonlocal fetch_called
        fetch_called = True
        return None
    
    crawler._fetch_url = mock_fetch
    
    await crawler._crawl_recursive("https://example.com", depth=0)
    
    # Should not fetch since URL is already visited
    assert not fetch_called


@pytest.mark.asyncio
async def test_crawl_respects_depth_limit():
    """Test that crawler respects depth limit."""
    crawler = WebCrawler()
    
    fetch_count = 0
    
    async def mock_fetch(url):
        nonlocal fetch_count
        fetch_count += 1
        return "<html><body>Test</body></html>"
    
    crawler._fetch_url = mock_fetch
    
    # Mock extract_links to return empty list
    with patch("scraper.crawler.extract_links", return_value=[]):
        await crawler._crawl_recursive("https://example.com", depth=4)  # Exceeds MAX_CRAWL_DEPTH (3)
    
    # Should not fetch since depth exceeds limit
    assert fetch_count == 0

