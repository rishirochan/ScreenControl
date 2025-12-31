# main.py - CLI entry point and main orchestrator
"""
ScreenControl - Course Automation Agent
Main entry point that orchestrates browser automation, content extraction,
AI summarization, and progress tracking.
"""

import asyncio
import sys
from browser import (
    launch_browser,
    scroll_loop,
    wait_for_next_button,
    click_next,
    is_quiz_page,
    is_timer_running,
    is_logged_out,
    get_current_url,
    close_browser,
)
from content import get_page_title, get_page_text
from summarizer import summarize
from notifications import send_quiz_alert, send_error_alert, send_session_timeout_alert
from state import save_state, get_last_position, append_summary


async def process_page(page, stop_scroll: asyncio.Event, lesson_number: int) -> int:
    """Process a single page: extract content, summarize, and save. Returns updated lesson number."""
    # Get page info
    url = await get_current_url(page)
    title = await get_page_title(page)
    
    print(f"\n📖 Processing: {title}")
    print(f"   URL: {url}")
    
    # Extract page content
    print("   Extracting content...")
    text = await get_page_text(page)
    
    if text:
        # Summarize with AI
        print("   Generating summary...")
        summary = summarize(text, title)
        
        # Save to markdown file
        lesson_number += 1
        append_summary(title, summary, lesson_number)
        
        # Save state for resume capability
        save_state(url, title, lesson_number)
    else:
        print("   ⚠️ No content found on this page")
    
    return lesson_number


async def automation_loop(page, lesson_number: int) -> None:
    """Main automation loop that processes pages until quiz is found."""
    stop_scroll = asyncio.Event()
    scroll_task = None
    
    try:
        while True:
            # Check for session timeout / logged out
            if await is_logged_out(page):
                print("\n🔒 Session expired! You've been logged out.")
                send_session_timeout_alert()
                print("   Please re-login and run the script again to resume.")
                break
            
            # Check for quiz
            if await is_quiz_page(page):
                print("\n🎯 Quiz detected! Stopping automation.")
                title = await get_page_title(page)
                send_quiz_alert(title)
                break
            
            # Check if timer is running on this page
            print("\n   Checking page status...")
            timer_running = await is_timer_running(page)
            
            if not timer_running:
                # No timer - this page is done, try to click Next immediately
                print("   Page already complete, clicking Next...")
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await asyncio.sleep(1)
                
                if await click_next(page):
                    print("   ✓ Moved to next page")
                    await asyncio.sleep(2)
                    continue
                else:
                    print("   ⚠️ Could not click Next button")
                    break
            
            # Timer is running - process this page
            print(f"\n📖 Processing current page...")
            
            # Start scrolling in background
            stop_scroll.clear()
            scroll_task = asyncio.create_task(scroll_loop(page, stop_scroll))
            
            # Process current page (extract + summarize)
            lesson_number = await process_page(page, stop_scroll, lesson_number)
            
            # Wait for timer to finish
            print("   ⏳ Waiting for timer to finish...")
            button_ready = await wait_for_next_button(page)
            
            # Stop scrolling
            stop_scroll.set()
            if scroll_task:
                scroll_task.cancel()
                try:
                    await scroll_task
                except asyncio.CancelledError:
                    pass
            
            if not button_ready:
                print("   ⚠️ Timer wait failed")
                break
            
            # Click Next to navigate
            print("   ➡️ Clicking Next...")
            if not await click_next(page):
                print("   ⚠️ Failed to click Next button")
                break
            
            # Wait for new page to load
            await asyncio.sleep(2)
            
    except Exception as e:
        error_msg = f"Automation error: {e}"
        print(f"\n❌ {error_msg}")
        send_error_alert(str(e))
    finally:
        stop_scroll.set()
        if scroll_task:
            scroll_task.cancel()


async def main():
    """Main entry point."""
    print("=" * 60)
    print("🎓 ScreenControl - Course Automation Agent")
    print("=" * 60)
    
    # Check for resume position
    last_url, last_title, lesson_number = get_last_position()
    resume_url = None
    
    if last_url:
        print(f"\n📍 Resume position found:")
        print(f"   Lesson {lesson_number}: {last_title}")
        print(f"   URL: {last_url}")
        
        # Ask if user wants to resume
        resume_choice = input("\n> Resume from this position? (y/n): ").strip().lower()
        if resume_choice == 'y' or resume_choice == 'yes':
            resume_url = last_url
            print("   ✓ Will resume from saved position")
        else:
            print("   Starting fresh (you'll need to navigate manually)")
            lesson_number = 0
    else:
        lesson_number = 0
    
    # Launch browser
    print("\n🌐 Launching browser...")
    page = await launch_browser()
    
    # Navigate to starting point
    if resume_url:
        print(f"   Navigating to saved position...")
        await page.goto(resume_url)
        await asyncio.sleep(3)  # Wait for page to load
    else:
        await page.goto("https://www.fasttrackrealtyschool.com/")
    
    print("\n" + "=" * 60)
    print("📝 INSTRUCTIONS:")
    print("   1. Login to your course website in the browser (if needed)")
    print("   2. Navigate to the lesson you want to start from")
    print("   3. Return here and type 'start' to begin automation")
    print("   4. Type 'quit' to exit without starting")
    print("=" * 60)
    
    # Wait for user command
    while True:
        try:
            command = await asyncio.get_event_loop().run_in_executor(
                None, lambda: input("\n> Enter command: ").strip().lower()
            )
            
            if command == "start":
                print("\n🚀 Starting automation...")
                await automation_loop(page, lesson_number)
                break
            elif command == "quit":
                print("\n👋 Exiting...")
                break
            elif command == "clear":
                from state import clear_state
                clear_state()
                lesson_number = 0
            elif command == "status":
                url = await get_current_url(page)
                title = await get_page_title(page)
                print(f"   Current: {title}")
                print(f"   URL: {url}")
            else:
                print("   Commands: start, quit, clear, status")
        except KeyboardInterrupt:
            print("\n\n👋 Interrupted. Exiting...")
            break
    
    # Cleanup
    await close_browser()
    print("\n✅ Done!")


if __name__ == "__main__":
    asyncio.run(main())
