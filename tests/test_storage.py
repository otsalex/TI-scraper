"""Unit tests for content storage."""

import pytest
from scraper.storage import ContentStorage


def test_storage_add_content():
    """Test adding content to storage."""
    storage = ContentStorage()
    
    storage.add_content("https://example.com", "Test content")
    
    assert storage.get_content("https://example.com") == "Test content"
    assert len(storage.get_all_content()) == 1


def test_storage_get_all_content():
    """Test getting all content."""
    storage = ContentStorage()
    
    storage.add_content("https://example.com/page1", "Content 1")
    storage.add_content("https://example.com/page2", "Content 2")
    
    all_content = storage.get_all_content()
    
    assert len(all_content) == 2
    assert all_content["https://example.com/page1"] == "Content 1"
    assert all_content["https://example.com/page2"] == "Content 2"


def test_storage_max_chars_limit():
    """Test that storage respects max character limit."""
    storage = ContentStorage()
    
    # Add content that exceeds limit
    large_content = "x" * 250_000
    
    result = storage.add_content("https://example.com", large_content)
    
    # Should fail because it exceeds the limit
    assert result is False
    assert storage.get_content("https://example.com") == ""


def test_storage_replace_content():
    """Test replacing existing content."""
    storage = ContentStorage()
    
    storage.add_content("https://example.com", "Old content")
    storage.add_content("https://example.com", "New content")
    
    assert storage.get_content("https://example.com") == "New content"
    assert len(storage.get_all_content()) == 1


def test_storage_clear():
    """Test clearing storage."""
    storage = ContentStorage()
    
    storage.add_content("https://example.com/page1", "Content 1")
    storage.add_content("https://example.com/page2", "Content 2")
    
    storage.clear()
    
    assert len(storage.get_all_content()) == 0
    assert storage.get_total_chars() == 0

