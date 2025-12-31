# browser.py - Playwright browser control
"""
Browser automation module using Playwright.
Handles browser launch, scrolling, navigation, and quiz detection.
"""

import asyncio
from playwright.async_api import async_playwright, Page, Browser

# Global browser instance for cleanup
_browser: Browser | None = None
_playwright = None


async def launch_browser() -> Page:
    """Launch a non-headless Chromium browser and return the page object. The browser stays open for manual login before automation starts."""
    global _browser, _playwright
    
    _playwright = await async_playwright().start()
    _browser = await _playwright.chromium.launch(
        headless=False,  # Visible browser for manual login
        slow_mo=100,     # Slight delay for stability
    )
    
    # Create a new browser context and page
    context = await _browser.new_context(
        viewport={"width": 1280, "height": 800}
    )
    page = await context.new_page()
    
    return page


async def scroll_loop(page: Page, stop_event: asyncio.Event) -> None:
    """Continuously scroll up and down every 5 seconds to keep the page active. """
    while not stop_event.is_set():
        try:
            # Get page height
            page_height = await page.evaluate("document.body.scrollHeight")
            viewport_height = await page.evaluate("window.innerHeight")
            
            # Scroll from top to bottom in steps
            current_pos = 0
            step = viewport_height // 2  # Half viewport at a time
            
            # Scroll down through the page
            while current_pos < page_height and not stop_event.is_set():
                await page.evaluate(f"window.scrollTo(0, {current_pos})")
                current_pos += step
                await asyncio.sleep(1)
            
            # Scroll back to top
            await page.evaluate("window.scrollTo(0, 0)")
            await asyncio.sleep(2)
            
        except Exception as e:
            print(f"Scroll error (may be normal during navigation): {e}")
            await asyncio.sleep(1)


async def is_timer_running(page: Page) -> bool:
    """Check if the Next button has a timer running inside it (locked state)."""
    import re
    
    # Scroll to bottom where Next button is
    await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    await asyncio.sleep(1)
    
    # Find the Next button (or where it should be)
    button_selectors = [
        "button:has-text('Next')",
        "button:has-text(':')",  # Button with timer shows XX:XX:XX
        "a:has-text('Next')", 
        "[class*='next']",
    ]
    
    for selector in button_selectors:
        try:
            count = await page.locator(selector).count()
            if count > 0:
                button = page.locator(selector).first
                button_text = await button.inner_text()
                button_text = button_text.strip()
                
                print(f"      Next button text: '{button_text}'")
                
                # Check if button contains a timer pattern (HH:MM:SS or MM:SS)
                timer_pattern = re.search(r'\d{1,2}:\d{2}(:\d{2})?', button_text)
                
                if timer_pattern:
                    # Button shows a timer - it's locked
                    print(f"      Timer in button: {timer_pattern.group()}")
                    return True
                elif "next" in button_text.lower():
                    # Button shows "Next" - it's ready
                    print("      Button shows 'Next' - ready to click")
                    return False
                    
        except Exception as e:
            print(f"      Error checking button: {e}")
            continue
    
    # If we can't find the button, assume no timer (proceed)
    print("      Could not determine button state, assuming ready")
    return False


async def wait_for_next_button(page: Page, timeout_minutes: int = 60) -> bool:
    """Wait until the Next button no longer shows a timer (changes from XX:XX to 'Next')."""
    import re
    
    # Scroll to bottom where Next button is
    await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    await asyncio.sleep(1)
    
    # Find the Next button
    button_selectors = [
        "button:has-text('Next')",
        "button:has-text(':')",  # Button with timer shows XX:XX:XX
        "[class*='next'] button",
        "[class*='next']",
    ]
    
    button = None
    for selector in button_selectors:
        try:
            count = await page.locator(selector).count()
            if count > 0:
                button = page.locator(selector).first
                break
        except Exception:
            continue
    
    if not button:
        print("      ❌ Could not find Next button")
        return False
    
    # Wait for button to show "Next" instead of a timer
    print("      Waiting for button timer to finish...")
    start_time = asyncio.get_event_loop().time()
    timeout_seconds = timeout_minutes * 60
    
    while asyncio.get_event_loop().time() - start_time < timeout_seconds:
        try:
            button_text = await button.inner_text()
            button_text = button_text.strip()
            
            # Check if button shows a timer pattern
            timer_pattern = re.search(r'\d{1,2}:\d{2}(:\d{2})?', button_text)
            
            if timer_pattern:
                # Still showing timer
                print(f"      ⏳ Button timer: {timer_pattern.group()}")
                await asyncio.sleep(10)
            elif "next" in button_text.lower():
                # Button now shows "Next" - ready!
                print("      ✓ Button is ready!")
                return True
            else:
                # Unknown state, try to click anyway
                print(f"      Button text: '{button_text}' - attempting...")
                return True
                
        except Exception as e:
            print(f"      Error checking button: {e}")
            return True  # Assume ready if we can't check
    
    print("      ❌ Timeout waiting for button timer")
    return False


async def click_next(page: Page) -> bool:
    """Click the 'Next' button to navigate to the next lesson."""
    
    # Remember current URL to detect navigation
    current_url = page.url
    
    # Scroll to bottom first since Next button is at bottom-right
    await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    await asyncio.sleep(1)
    
    next_button_selectors = [
        "button:has-text('Next')",
        "a:has-text('Next')",
        "input[value='Next']",
        "[class*='next']:has-text('Next')",
        "button:has-text('Continue')",
        "a:has-text('Continue')",
    ]
    
    for selector in next_button_selectors:
        try:
            button = page.locator(selector).first
            count = await page.locator(selector).count()
            if count > 0:
                print(f"      Clicking button with selector: {selector}")
                await button.click()
                
                # Wait a moment for navigation to start
                await asyncio.sleep(3)
                
                # Check if URL changed (navigation happened)
                new_url = page.url
                if new_url != current_url:
                    print(f"      ✓ Navigation successful! New URL: {new_url[:50]}...")
                    return True
                else:
                    # Sometimes React apps don't change URL but content changes
                    # Wait a bit more and try to detect content change
                    await asyncio.sleep(2)
                    if page.url != current_url:
                        print(f"      ✓ Navigation successful!")
                        return True
                    else:
                        print("      URL didn't change, but click was sent")
                        return True  # Assume it worked
                        
        except Exception as e:
            print(f"      Click attempt failed: {e}")
            continue
    
    print("      ❌ No Next button found to click")
    return False


async def is_quiz_page(page: Page) -> bool:
    """Check if current page is a quiz page. Uses URL, headings, and content detection."""
    try:
        # First check URL
        url = page.url.lower()
        if "quiz" in url or "exam" in url or "test" in url:
            print("   🎯 Quiz detected in URL")
            return True
        
        # Check page title
        title = await page.title()
        if title and "quiz" in title.lower():
            print("   🎯 Quiz detected in page title")
            return True
        
        # Check h1 and h2 headings for "Quiz" text
        for heading_tag in ["h1", "h2", "h3"]:
            try:
                headings = page.locator(heading_tag)
                count = await headings.count()
                for i in range(min(count, 5)):
                    heading_text = await headings.nth(i).inner_text()
                    if heading_text and "quiz" in heading_text.lower():
                        print(f"   🎯 Quiz detected in {heading_tag}: '{heading_text}'")
                        return True
            except Exception:
                continue
        
        # Check for exam-related content (like "pass this exam", "your score")
        try:
            body_text = await page.inner_text("body")
            body_lower = body_text.lower()
            exam_phrases = [
                "pass this exam",
                "your score has to be",
                "quiz questions",
                "start quiz",
                "begin exam",
            ]
            for phrase in exam_phrases:
                if phrase in body_lower:
                    print(f"   🎯 Quiz detected - found phrase: '{phrase}'")
                    return True
        except Exception:
            pass
        
        # Look for quiz-specific CSS elements
        quiz_selectors = [
            ".quiz-container",
            ".quiz-content",
            "#quiz",
            "[class*='quiz-question']",
            "form[class*='quiz']",
        ]
        
        for selector in quiz_selectors:
            try:
                count = await page.locator(selector).count()
                if count > 0:
                    print(f"   🎯 Quiz detected via selector: {selector}")
                    return True
            except Exception:
                continue
        
        return False
        
    except Exception as e:
        print(f"Error checking for quiz: {e}")
        return False


async def get_current_url(page: Page) -> str:
    """Get the current page URL."""
    return page.url


async def is_logged_out(page: Page) -> bool:
    """Check if the session has timed out or user was logged out."""
    try:
        # Check URL for login-related paths
        url = page.url.lower()
        if "/login" in url or "/signin" in url or "/auth" in url or "/session" in url:
            print("   🔒 Detected login page in URL")
            return True
        
        # Check for common login page elements
        login_indicators = [
            "input[type='password']",
            "form[action*='login']",
            "form[action*='signin']",
            "#login-form",
            ".login-form",
            "button:has-text('Log In')",
            "button:has-text('Sign In')",
        ]
        
        for selector in login_indicators:
            try:
                count = await page.locator(selector).count()
                if count > 0:
                    # Double-check by looking for password field visibility
                    if selector == "input[type='password']":
                        if await page.locator(selector).first.is_visible():
                            print("   🔒 Detected login form on page")
                            return True
                    else:
                        print(f"   🔒 Detected login element: {selector}")
                        return True
            except Exception:
                continue
        
        # Check for session expired messages
        try:
            body_text = await page.inner_text("body")
            body_lower = body_text.lower()
            timeout_phrases = [
                "session expired",
                "session timed out",
                "please log in",
                "please sign in",
                "your session has expired",
                "you have been logged out",
            ]
            for phrase in timeout_phrases:
                if phrase in body_lower:
                    print(f"   🔒 Detected timeout phrase: '{phrase}'")
                    return True
        except Exception:
            pass
        
        return False
        
    except Exception as e:
        print(f"Error checking logout status: {e}")
        return False


async def close_browser() -> None:
    """Gracefully close the browser and cleanup resources."""
    global _browser, _playwright
    
    if _browser:
        await _browser.close()
        _browser = None
    
    if _playwright:
        await _playwright.stop()
        _playwright = None
