import asyncio
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), "services", "dashboard-service"))

from app.database import init_db, AsyncSessionLocal
from app.models import Transcription
from app.services.language_detect import analyze_multilingual_content

SEED_DATA = [
    {
        "title": "Bangalore Tech Sync (Kanglish)",
        "content": "Namaskara everyone, ee project tumba important ide. Today we will complete the real-time transcription and deploy on cloud.",
        "duration": 22.4,
        "engine": "gemini",
        "notes": "Bangalore engineering standup"
    },
    {
        "title": "Kannada Speech Demo",
        "content": "ನಮಸ್ಕಾರ, ನಿಮ್ಮ ಅಪ್ಲಿಕೇಶನ್ ತುಂಬಾ ಚೆನ್ನಾಗಿದೆ. Real-time transcription latency is very fast.",
        "duration": 18.0,
        "engine": "whisper_groq",
        "notes": "Customer review in Kannada & English"
    },
    {
        "title": "Hindi-English Sprint Planning",
        "content": "Good morning team, aaj hum multilingual transcription model evaluate karenge and latency optimize karenge. Let's finish sprint goals today.",
        "duration": 19.5,
        "engine": "gemini",
        "notes": "Engineering backlog grooming"
    },
    {
        "title": "Hinglish Product Architecture",
        "content": "Yeh feature users ke liye bohot zaroori hai, especially Indian market ke code-mixed Hinglish speech scenarios mein.",
        "duration": 15.6,
        "engine": "gemini",
        "notes": "AI product strategy"
    },
    {
        "title": "Tech Hiring Discussion (Kanglish)",
        "content": "Interview dalli Kannada and English code-mixing check madtidini, model accuracy is impressive.",
        "duration": 13.5,
        "engine": "browser_webspeech",
        "notes": "AI hiring evaluation"
    }
]

async def seed():
    await init_db()
    async with AsyncSessionLocal() as session:
        print("🌱 Seeding realistic multilingual transcription records into shared database...")
        for data in SEED_DATA:
            content = data["content"]
            lang_label, lang_code, _ = analyze_multilingual_content(content)
            words = len(content.split())
            
            record = Transcription(
                title=data["title"],
                content=content,
                language=lang_label,
                language_code=lang_code,
                duration=data["duration"],
                word_count=words,
                engine=data["engine"],
                notes=data["notes"],
                status="completed"
            )
            session.add(record)
        
        await session.commit()
        print(f"✅ Successfully seeded {len(SEED_DATA)} multilingual records into shared database!")

if __name__ == "__main__":
    asyncio.run(seed())

