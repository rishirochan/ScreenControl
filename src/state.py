# state.py - Progress tracking and state management
"""
State management module for saving/loading progress and summaries.
"""

import os
import json
from datetime import datetime
from pathlib import Path

# Paths
PROJECT_ROOT = Path(__file__).parent.parent
STATE_FILE = PROJECT_ROOT / "state.json"
SUMMARIES_FILE = PROJECT_ROOT / "output" / "summaries.md"


def save_state(url: str, title: str, lesson_number: int = 0) -> None:
    """Save current progress to state.json. Auto-increments lesson_number if 0."""
    state = load_state()
    
    # Auto-increment lesson number if not provided
    if lesson_number == 0:
        lesson_number = state.get("lesson_number", 0) + 1
    
    state = {
        "url": url,
        "title": title,
        "lesson_number": lesson_number,
        "last_updated": datetime.now().isoformat(),
    }
    
    try:
        with open(STATE_FILE, "w") as f:
            json.dump(state, f, indent=2)
        print(f"💾 State saved: Lesson {lesson_number} - {title}")
    except Exception as e:
        print(f"Error saving state: {e}")


def load_state() -> dict:
    """Load saved progress from state.json. Returns empty dict if none exists."""
    if not STATE_FILE.exists():
        return {}
    
    try:
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading state: {e}")
        return {}


def get_last_position() -> tuple[str | None, str | None, int]:
    """Get last saved position. Returns (url, title, lesson_number) or (None, None, 0)."""
    state = load_state()
    return (
        state.get("url"),
        state.get("title"),
        state.get("lesson_number", 0),
    )


def append_summary(title: str, summary: str, lesson_number: int) -> None:
    """Append a lesson summary to the summaries markdown file."""
    # Ensure output directory exists
    SUMMARIES_FILE.parent.mkdir(parents=True, exist_ok=True)
    
    # Format the summary entry
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    entry = f"""
---

## Lesson {lesson_number}: {title}

*Summarized on {timestamp}*

{summary}

"""
    
    # Check if file exists and has content
    is_new_file = not SUMMARIES_FILE.exists() or SUMMARIES_FILE.stat().st_size == 0
    
    try:
        with open(SUMMARIES_FILE, "a") as f:
            if is_new_file:
                # Add header for new file
                f.write("# Course Summaries\n\n")
                f.write("This document contains AI-generated summaries of each lesson.\n\n")
            f.write(entry)
        print(f"📝 Summary appended: Lesson {lesson_number} - {title}")
    except Exception as e:
        print(f"Error appending summary: {e}")


def clear_state() -> None:
    """Clear the saved state and summaries (start fresh)."""
    if STATE_FILE.exists():
        STATE_FILE.unlink()
        print("🗑️ State cleared")
    
    if SUMMARIES_FILE.exists():
        SUMMARIES_FILE.unlink()
        print("🗑️ Summaries cleared")