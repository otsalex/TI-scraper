"""In-memory content storage for crawled and cleaned content."""

from typing import Dict, List
import logging

logger = logging.getLogger(__name__)

# Maximum total characters allowed across all stored content
MAX_TOTAL_CHARS = 200_000


class ContentStorage:
    """In-memory storage for crawled content.
    
    Stores content as a dictionary mapping URLs to cleaned text.
    Tracks total character count to ensure it doesn't exceed the limit.
    """
    
    def __init__(self):
        """Initialize empty storage."""
        self._content: Dict[str, str] = {}
        self._total_chars = 0
    
    def add_content(self, url: str, content: str) -> bool:
        """Add content for a URL.
        
        Args:
            url: The URL of the content
            content: The cleaned text content
            
        Returns:
            True if content was added successfully, False if it would exceed the limit
        """
        content_size = len(content)
        
        # Check if adding this content would exceed the limit
        if self._total_chars + content_size > MAX_TOTAL_CHARS:
            logger.warning(
                f"Adding content from {url} would exceed MAX_TOTAL_CHARS "
                f"({self._total_chars + content_size} > {MAX_TOTAL_CHARS}). Skipping."
            )
            return False
        
        # Remove existing content for this URL if it exists
        if url in self._content:
            self._total_chars -= len(self._content[url])
        
        # Add new content
        self._content[url] = content
        self._total_chars += content_size
        
        logger.debug(f"Added content from {url}. Total chars: {self._total_chars}")
        return True
    
    def get_content(self, url: str) -> str:
        """Get content for a specific URL.
        
        Args:
            url: The URL to get content for
            
        Returns:
            The content string, or empty string if URL not found
        """
        return self._content.get(url, "")
    
    def get_all_content(self) -> Dict[str, str]:
        """Get all stored content.
        
        Returns:
            Dictionary mapping URLs to content
        """
        return self._content.copy()
    
    def get_total_chars(self) -> int:
        """Get total character count.
        
        Returns:
            Total number of characters across all stored content
        """
        return self._total_chars
    
    def clear(self):
        """Clear all stored content."""
        self._content.clear()
        self._total_chars = 0
        logger.debug("Storage cleared")


# Global storage instance
storage = ContentStorage()

