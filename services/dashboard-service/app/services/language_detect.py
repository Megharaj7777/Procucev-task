import re
from typing import Tuple

# Unambiguous Hindi romanized words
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

# Unambiguous Kannada romanized words (Kanglish)
DISTINCT_KANGLISH_WORDS = {
    "namaskara", "namaskar", "hegiddira", "hegiddiri", "hegiddeera", "hegide", "hegidira",
    "chennagidiya", "chennagiddene", "chennagide", "enu", "yenu", "beku", "beda", "houdu", "illa",
    "gottu", "gottilla", "gotta", "banni", "hogi", "madbeku", "madona", "madtidini", "madthini", "madtivi",
    "nodona", "nodi", "hege", "elli", "yaake", "yake", "yavaga", "nanna", "nimma", "namma",
    "avaru", "ivaru", "nanu", "neevu", "naavu", "kelasa", "kelsa", "oota", "aayitha", "aithu", "ayta",
    "dayavittu", "dhanyavadagalu", "dhanyavada", "tumba", "thumba", "swalpa", "ondhu", "eradu", "muru",
    "naale", "ivathu", "ivattu", "matte", "kodu", "togo", "helu", "keli", "kelsa", "guru", "maga",
    "machha", "ide", "idya", "alla", "adre", "aadre", "eshtu", "ishtena", "bekilla"
}

def analyze_multilingual_content(text: str) -> Tuple[str, str, dict]:
    """
    Analyzes text to detect language composition: Hindi, Kannada, English,
    Hinglish (Hindi+English), or Kanglish (Kannada+English).
    Returns (language_label, language_code, stats_dict).
    """
    if not text or not text.strip():
        return "Unknown", "unknown", {
            "devanagari_chars": 0,
            "kannada_chars": 0,
            "english_tokens": 0,
            "hinglish_tokens": 0,
            "kanglish_tokens": 0
        }

    # Count Script characters
    devanagari_chars = len(re.findall(r'[\u0900-\u097F]', text))
    kannada_chars = len(re.findall(r'[\u0C80-\u0CFF]', text))
    
    # Extract Latin words
    latin_words = [w.lower() for w in re.findall(r'[a-zA-Z]+', text)]
    total_words = len(re.findall(r'\b\w+\b', text))
    
    hinglish_count = sum(1 for w in latin_words if w in DISTINCT_HINGLISH_WORDS)
    kanglish_count = sum(1 for w in latin_words if w in DISTINCT_KANGLISH_WORDS)
    english_count = sum(1 for w in latin_words if w not in DISTINCT_HINGLISH_WORDS and w not in DISTINCT_KANGLISH_WORDS)
            
    stats = {
        "devanagari_chars": devanagari_chars,
        "kannada_chars": kannada_chars,
        "total_words": total_words,
        "hinglish_tokens": hinglish_count,
        "kanglish_tokens": kanglish_count,
        "english_tokens": english_count
    }

    # 1. Kannada Script handling
    if kannada_chars > 0:
        if english_count > 0 or kanglish_count > 0 or hinglish_count > 0:
            return "Kanglish (Kannada + English)", "kn-en", stats
        elif (kannada_chars / (len(text.replace(' ', '')) or 1)) > 0.4:
            return "Kannada", "kn", stats
        else:
            return "Kanglish (Kannada + English)", "kn-en", stats

    # 2. Devanagari Hindi Script handling
    if devanagari_chars > 0:
        if english_count > 0 or hinglish_count > 0:
            return "Hinglish (Hindi + English)", "hi-en", stats
        elif (devanagari_chars / (len(text.replace(' ', '')) or 1)) > 0.4:
            return "Hindi", "hi", stats
        else:
            return "Hinglish (Hindi + English)", "hi-en", stats

    # 3. Romanized Latin Code-Mixing (Kanglish vs Hinglish vs English)
    if kanglish_count > 0 and english_count > 0:
        return "Kanglish (Code-Mixed)", "kn-en", stats
    elif kanglish_count > 1 and english_count == 0:
        return "Kannada (Romanized)", "kn", stats
    elif hinglish_count > 0 and english_count > 0:
        return "Hinglish (Code-Mixed)", "hi-en", stats
    elif hinglish_count > 1 and english_count == 0:
        return "Hindi (Romanized)", "hi", stats
    elif english_count > 0:
        return "English", "en", stats
    else:
        return "Multilingual", "multi", stats
