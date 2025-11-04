"""Unit tests for content cleaner."""

import pytest
from scraper.cleaner import clean_html_content, extract_links


def test_clean_html_content_basic():
    """Test basic HTML cleaning."""
    html = """
    <html>
        <head>
            <title>Test Page</title>
            <script>console.log('test');</script>
            <style>.test { color: red; }</style>
        </head>
        <body>
            <nav>Navigation</nav>
            <main>
                <h1>Main Title</h1>
                <p>This is the main content.</p>
            </main>
            <footer>Footer</footer>
        </body>
    </html>
    """
    
    result = clean_html_content(html, "https://example.com")
    
    assert "Main Title" in result
    assert "main content" in result
    assert "console.log" not in result
    assert "Navigation" not in result
    assert "Footer" not in result


def test_clean_html_content_with_article():
    """Test cleaning HTML with article tag."""
    html = """
    <html>
        <body>
            <article>
                <h1>Article Title</h1>
                <p>Article content here.</p>
            </article>
        </body>
    </html>
    """
    
    result = clean_html_content(html, "https://example.com")
    
    assert "Article Title" in result
    assert "Article content" in result


def test_extract_links():
    """Test link extraction."""
    html = """
    <html>
        <body>
            <a href="/page1">Page 1</a>
            <a href="https://example.com/page2">Page 2</a>
            <a href="https://external.com/page">External</a>
        </body>
    </html>
    """
    
    base_url = "https://example.com"
    links = extract_links(html, base_url)
    
    assert "https://example.com/page1" in links
    assert "https://example.com/page2" in links
    assert "https://external.com/page" not in links  # External domain excluded


def test_clean_html_content_empty():
    """Test cleaning empty HTML."""
    html = "<html><body></body></html>"
    result = clean_html_content(html, "https://example.com")
    assert result == ""


def test_clean_html_content_removes_scripts():
    """Test that scripts are removed."""
    html = """
    <html>
        <body>
            <script>alert('test');</script>
            <p>Content</p>
        </body>
    </html>
    """
    
    result = clean_html_content(html, "https://example.com")
    
    assert "alert" not in result
    assert "Content" in result

