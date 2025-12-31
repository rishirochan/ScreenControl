# notifications.py - Pushover notifications
"""
Notification module using Pushover for mobile alerts.
"""

import os
import httpx
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from project root
project_root = Path(__file__).parent.parent
load_dotenv(project_root / ".env")

PUSHOVER_API_URL = "https://api.pushover.net/1/messages.json"


def send_notification(title: str, message: str) -> bool:
    """Send a push notification via Pushover. Returns True if successful."""
    user_key = os.getenv("PUSHOVER_USER_KEY")
    api_token = os.getenv("PUSHOVER_API_TOKEN")
    
    if not user_key or not api_token:
        print("Warning: Pushover credentials not configured. Skipping notification.")
        print(f"  Title: {title}")
        print(f"  Message: {message}")
        return False
    
    try:
        response = httpx.post(
            PUSHOVER_API_URL,
            data={
                "token": api_token,
                "user": user_key,
                "title": title,
                "message": message,
                "priority": 1,  # High priority - shows as popup
                "sound": "cosmic",  # Attention-grabbing sound
            },
            timeout=30.0,
        )
        
        if response.status_code == 200:
            print(f"✅ Notification sent: {title}")
            return True
        else:
            print(f"❌ Pushover error: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Failed to send notification: {e}")
        return False


def send_quiz_alert(lesson_title: str) -> bool:
    """Send a quiz detection alert. Returns True if successful."""
    return send_notification(
        title="🎯 Quiz Time!",
        message=f"Quiz detected after: {lesson_title}\n\nThe automation has stopped. Time to take your quiz!"
    )


def send_error_alert(error_message: str) -> bool:
    """Send an error alert notification. Returns True if successful."""
    return send_notification(
        title="⚠️ ScreenControl Error",
        message=f"An error occurred:\n{error_message}"
    )


def send_session_timeout_alert() -> bool:
    """Send a session timeout/logout alert. Returns True if successful."""
    return send_notification(
        title="🔒 Session Expired!",
        message="Your course session has timed out or you were logged out.\n\nPlease re-login and run the script again to resume."
    )
