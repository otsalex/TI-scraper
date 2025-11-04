"""Web crawler module for crawling tehisintellekt.ee."""

import httpx
import asyncio
import logging
from typing import Set, Optional
from urllib.parse import urlparse
from scraper.cleaner import clean_html_content, extract_links
from scraper.storage import storage

logger = logging.getLogger(__name__)

# Maximum depth for crawling (0 = only base URL, 1 = base + direct links, etc.)
MAX_CRAWL_DEPTH = 3

# Timeout for HTTP requests (seconds)
REQUEST_TIMEOUT = 10.0

# Maximum number of pages to crawl
MAX_PAGES = 50


class WebCrawler:
    """Web crawler for tehisintellekt.ee website."""
    
    def __init__(self, base_url: str = "https://tehisintellekt.ee"):
        """Initialize crawler.
        
        Args:
            base_url: Base URL to start crawling from
        """
        self.base_url = base_url
        self.visited_urls: Set[str] = set()
        self.client: Optional[httpx.AsyncClient] = None
    
    async def _fetch_url(self, url: str) -> Optional[str]:
        """Fetch content from a URL.
        
        Args:
            url: URL to fetch
            
        Returns:
            HTML content as string, or None if fetch failed
        """
        try:
            if not self.client:
                self.client = httpx.AsyncClient(timeout=REQUEST_TIMEOUT, follow_redirects=True)
            
            response = await self.client.get(url)
            response.raise_for_status()
            
            # Check content type
            content_type = response.headers.get('content-type', '').lower()
            if 'text/html' not in content_type:
                logger.debug(f"Skipping {url}: not HTML content ({content_type})")
                return None
            
            return response.text
            
        except httpx.HTTPError as e:
            logger.warning(f"Error fetching {url}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error fetching {url}: {e}")
            return None
    
    async def _crawl_recursive(self, url: str, depth: int) -> None:
        """Recursively crawl URLs.
        
        Args:
            url: URL to crawl
            depth: Current crawl depth
        """
        # Skip if already visited or depth limit reached
        if url in self.visited_urls or depth > MAX_CRAWL_DEPTH:
            return
        
        # Check if we've reached the page limit
        if len(self.visited_urls) >= MAX_PAGES:
            logger.info(f"Reached maximum page limit ({MAX_PAGES}), stopping crawl")
            return
        
        # Mark as visited
        self.visited_urls.add(url)
        logger.info(f"Crawling {url} (depth {depth})...")
        
        # Fetch content
        html = await self._fetch_url(url)
        if not html:
            return
        
        # Clean and store content
        cleaned_content = clean_html_content(html, url)
        if cleaned_content:
            storage.add_content(url, cleaned_content)
        
        # If we haven't reached max depth, crawl links
        if depth < MAX_CRAWL_DEPTH:
            links = extract_links(html, url)
            
            # Limit number of links to follow per page
            max_links_per_page = 10
            links_to_follow = [link for link in links[:max_links_per_page] if link not in self.visited_urls]
            
            if not links_to_follow:
                return
            
            # Execute with limited concurrency (max 5 concurrent requests)
            semaphore = asyncio.Semaphore(5)
            
            async def crawl_with_semaphore(link_url: str, link_depth: int):
                async with semaphore:
                    await self._crawl_recursive(link_url, link_depth)
            
            await asyncio.gather(*[
                crawl_with_semaphore(link, depth + 1)
                for link in links_to_follow
            ], return_exceptions=True)
    
    async def crawl(self) -> None:
        """Start crawling from base URL."""
        logger.info(f"Starting crawl of {self.base_url}...")
        try:
            await self._crawl_recursive(self.base_url, depth=0)
            logger.info(f"Crawl completed. Visited {len(self.visited_urls)} pages.")
        except Exception as e:
            logger.error(f"Error during crawl: {e}")
        finally:
            if self.client:
                await self.client.aclose()
                self.client = None

