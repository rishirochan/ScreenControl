# summarizer.py - Groq AI summarization
"""
AI summarization module using Groq with Llama 3.3 70B.
"""

import os
from groq import Groq
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Groq client
_client: Groq | None = None


def get_client() -> Groq:
    """Get or create the Groq client."""
    global _client
    if _client is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not found in environment variables")
        _client = Groq(api_key=api_key)
    return _client


def summarize(text: str, title: str) -> str:
    """Summarize text using Groq Llama 3.3 70B. Returns concise summary with key points."""
    if not text or len(text.strip()) < 50:
        return "No significant content found on this page."
    
    client = get_client()
    
    prompt = f"""You are an expert at summarizing educational content for real estate licensing exams.
    
Summarize the following lesson content. Focus on:
- Key concepts, definitions, and legal terms
- Important facts, rules, and regulations
- Main takeaways the student should remember for exams
- Any formulas, percentages, or specific numbers to memorize

IMPORTANT: Scale your summary length to match the content depth:
- Short/simple content → Brief summary (150-250 words)
- Medium content → Standard summary (250-400 words)  
- Dense/complex content → Detailed summary (400-600 words)

Use bullet points and clear formatting. Include ALL important information.

Lesson Title: {title}

Content:
{text}

Provide a comprehensive, well-organized summary:"""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": "You are an educational content summarizer. Create clear, concise summaries that capture the essential information."
                },
                {
                    "role": "user", 
                    "content": prompt
                }
            ],
            temperature=0.3,  # Lower temperature for focused summaries
            max_tokens=2000,
        )
        return response.choices[0].message.content.strip()
        
    except Exception as e:
        error_msg = f"Error generating summary: {e}"
        print(error_msg)
        return error_msg
