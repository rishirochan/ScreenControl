# content.py - Page text extraction
"""
Content extraction module for scraping page text and titles.
"""

from playwright.async_api import Page


async def get_page_title(page: Page) -> str:
    """Extract lesson/section title from the page. Prioritizes numbered sub-section titles."""
    import re
    
    # First, look specifically for numbered section titles (like "01. Introduction...")
    # These are the teal-colored h2 headings below the main lesson title
    try:
        h2_elements = page.locator("h2")
        count = await h2_elements.count()
        
        for i in range(count):
            element = h2_elements.nth(i)
            if await element.is_visible():
                title = await element.inner_text()
                title = title.strip()
                
                # Check if it starts with a number pattern like "01." or "1."
                if re.match(r'^\d{1,2}\.', title):
                    print(f"   Found section title: {title[:60]}...")
                    return title
    except Exception:
        pass
    
    # Fallback: try other selectors
    title_selectors = [
        "h2",  # Any h2
        ".section-title",
        ".subsection-title",
        "h3",
        "h1",
    ]
    
    for selector in title_selectors:
        try:
            elements = page.locator(selector)
            count = await elements.count()
            
            for i in range(min(count, 3)):
                element = elements.nth(i)
                if await element.is_visible():
                    title = await element.inner_text()
                    title = title.strip()
                    
                    # Skip generic/navigation titles
                    if (title and 
                        len(title) > 5 and 
                        title.lower() not in ['fast track', 'home', 'menu', 'login', 'quiz'] and
                        not title.startswith('Lesson')):  # Skip main lesson title
                        print(f"   Found title: {title[:60]}...")
                        return title
        except Exception:
            continue
    
    # Fallback to page <title> tag
    try:
        return await page.title() or "Untitled Section"
    except Exception:
        return "Untitled Section"


async def get_page_text(page: Page) -> str:
    """Extract all visible text content from the page, focusing on main content areas."""
    # Try to get content from main content areas first
    content_selectors = [
        "main",
        "article",
        ".content",
        ".lesson-content",
        ".page-content",
        "#content",
        ".main-content",
    ]
    
    for selector in content_selectors:
        try:
            element = page.locator(selector).first
            if await element.is_visible():
                text = await element.inner_text()
                if text and len(text.strip()) > 100:  # Ensure meaningful content
                    return clean_text(text)
        except Exception:
            continue
    
    # Fallback: get body text but try to exclude nav/footer
    try:
        # Get all text from body
        body_text = await page.inner_text("body")
        return clean_text(body_text)
    except Exception as e:
        print(f"Error extracting page text: {e}")
        return ""


def clean_text(text: str) -> str:
    """Clean extracted text by removing excess whitespace and normalizing."""
    if not text:
        return ""
    
    # Split into lines and filter empty ones
    lines = [line.strip() for line in text.split('\n')]
    lines = [line for line in lines if line]
    
    # Rejoin with single newlines
    cleaned = '\n'.join(lines)
    
    # Limit length to prevent token overflow (roughly 50k chars for ~12k tokens)
    max_length = 50000
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length] + "\n\n[Content truncated due to length...]"
    
    return cleaned
