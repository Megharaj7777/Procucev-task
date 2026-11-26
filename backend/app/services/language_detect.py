import re
from typing import Tuple

# Unambiguous Hindi romanized words (avoiding single English collisions like "to", "in", "is", "me")
DISTINCT_HINGLISH_WORDS = {
    "hai", "ho", "hain", "kya", "kyun", "kaun", "kaha", "kahan", "nahi", "nahin",
    "mera", "meri", "mere", "aap", "aapka", "aapki", "tum", "tumhara",
    "kaise", "kaisa", "kaisi", "karna", "kar", "karo", "karta", "karti", "karte",
    "raha", "rahe", "rahi", "tha", "thi", "the", "hoga", "hogi", "honge",
    "bhi", "toh", "aur", "lekin", "magar", "hum", "hamara", "hamari",
    "yeh", "woh", "voh", "kuch", "bahut", "bohot", "theek", "shukriya",
    "namaste", "dhanyawad", "accha", "achha", "batao", "bolo", "samajh",
    "bhai", "yaar", "dost", "kaam", "ghar", "aaj", "kal", "abhi", "baad",
    "kripya", "suno", "dekho", "chahiye", "zaroori", "shuru"
}

def analyze_multilingual_content(text: str) -> Tuple[str, str, dict]:
    """
    Analyzes text to detect language composition: Hindi, English, or Hinglish (Code-mixed).
    Returns (language_label, language_code, stats_dict).
    """
    if not text or not text.strip():
        return "Unknown", "unknown", {"hindi_chars": 0, "english_words": 0, "hinglish_words": 0}

    # Count Devanagari characters
    devanagari_chars = len(re.findall(r'[\u0900-\u097F]', text))
    
    # Extract Latin words
    latin_words = [w.lower() for w in re.findall(r'[a-zA-Z]+', text)]
    total_words = len(re.findall(r'\b\w+\b', text))
    
    hinglish_count = sum(1 for w in latin_words if w in DISTINCT_HINGLISH_WORDS)
    english_count = sum(1 for w in latin_words if w not in DISTINCT_HINGLISH_WORDS)
            
    stats = {
        "devanagari_chars": devanagari_chars,
        "total_words": total_words,
        "hinglish_tokens": hinglish_count,
        "english_tokens": english_count
    }

    # Classification logic
    if devanagari_chars > 0 and (english_count > 0 or hinglish_count > 0):
        return "Hinglish (Hindi + English)", "hi-en", stats
    elif devanagari_chars > 0 and (devanagari_chars / (len(text.replace(' ', '')) or 1)) > 0.4:
        return "Hindi", "hi", stats
    elif hinglish_count > 0 and english_count > 0:
        return "Hinglish (Code-Mixed)", "hi-en", stats
    elif hinglish_count > 1 and english_count == 0:
        return "Hindi (Romanized)", "hi", stats
    elif english_count > 0:
        return "English", "en", stats
    else:
        return "Multilingual", "multi", stats
