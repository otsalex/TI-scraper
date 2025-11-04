"""Content cleaning module for extracting and cleaning HTML content."""

from bs4 import BeautifulSoup
from typing import List
from urllib.parse import urljoin, urlparse
import re
import logging

logger = logging.getLogger(__name__)


def clean_html_content(html: str, url: str) -> str:
    """Extract and clean main content from HTML.
    
    Removes scripts, styles, navigation, footer, and other boilerplate.
    Extracts main article/body content and normalizes whitespace.
    
    Args:
        html: Raw HTML content
        url: URL of the page (for logging)
        
    Returns:
        Cleaned text content suitable for LLM processing
    """
    try:
        soup = BeautifulSoup(html, 'html.parser')
        
        # Remove script and style elements
        for element in soup(['script', 'style', 'noscript']):
            element.decompose()
        
        # Remove navigation elements
        for nav in soup.find_all(['nav', 'header', 'footer']):
            nav.decompose()
        
        # Try to find main content area
        # Common selectors for main content
        main_content = None
        content_selectors = [
            'main',
            'article',
            '[role="main"]',
            '.content',
            '.main-content',
            '#content',
            '#main',
            'body'
        ]
        
        for selector in content_selectors:
            main_content = soup.select_one(selector)
            if main_content:
                break
        
        # If no main content found, use body
        if not main_content:
            main_content = soup.find('body')
            if not main_content:
                main_content = soup
        
        # Remove common non-content elements
        for element in main_content.find_all([
            'aside', 'sidebar', 'menu', 'form', 'button',
            'input', 'select', 'textarea', 'iframe'
        ]):
            element.decompose()
        
        # Remove elements with common non-content classes/ids
        for element in main_content.find_all(class_=re.compile(
            r'(nav|menu|footer|header|sidebar|aside|social|share|comment|ad|advertisement)',
            re.I
        )):
            element.decompose()
        
        # Extract text
        text = main_content.get_text(separator=' ', strip=True)
        
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        logger.debug(f"Cleaned content from {url}: {len(text)} characters")
        return text
        
    except Exception as e:
        logger.error(f"Error cleaning content from {url}: {e}")
        return ""


def extract_links(html: str, base_url: str) -> List[str]:
    """Extract all links from HTML that are within the same domain.
    
    Args:
        html: Raw HTML content
        base_url: Base URL to resolve relative links
        
    Returns:
        List of absolute URLs
    """
    try:
        soup = BeautifulSoup(html, 'html.parser')
        base_domain = urlparse(base_url).netloc
        
        links = set()
        for anchor in soup.find_all('a', href=True):
            href = anchor['href']
            absolute_url = urljoin(base_url, href)
            
            # Only include links from the same domain
            parsed = urlparse(absolute_url)
            if parsed.netloc == base_domain and parsed.scheme in ['http', 'https']:
                links.add(absolute_url)
        
        return list(links)
        
    except Exception as e:
        logger.error(f"Error extracting links from {base_url}: {e}")
        return []

