import asyncio
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), "services", "dashboard-service"))

from app.database import init_db, AsyncSessionLocal
from app.models import Transcription
from app.services.language_detect import analyze_multilingual_content

SEED_DATA = [
    {
        "title": "Hindi-English Sprint Planning",
        "content": "Good morning team, aaj hum multilingual transcription model evaluate karenge and latency optimize karenge. Let's finish sprint goals today.",
        "duration": 19.5,
        "engine": "whisper_groq",
        "notes": "Engineering backlog grooming"
    },
    {
        "title": "Hinglish Product Architecture",
        "content": "Yeh feature users ke liye bohot zaroori hai, especially Indian market ke code-mixed Hinglish speech scenarios mein.",
        "duration": 15.6,
        "engine": "whisper_groq",
        "notes": "AI product strategy"
    },
    {
        "title": "Customer Feedback (Hindi Devanagari)",
        "content": "नमस्ते, आपका रियल-टाइम स्पीच ट्रांसक्रिप्शन सिस्टम बहुत तेज़ और सटीक है। Congratulations to the team.",
        "duration": 14.2,
        "engine": "whisper_groq",
        "notes": "Hindi customer feedback"
    },
    {
        "title": "DevOps Cloud Deployment Standup",
        "content": "Railway par deployment complete ho gaya hai and all health checks are passing. Docker containers are running properly.",
        "duration": 17.8,
        "engine": "whisper_groq",
        "notes": "DevOps cloud review"
    },
    {
        "title": "Engineering Technical Discussion",
        "content": "Humne Groq Whisper Large-v3 integrate kar liya hai, which gives sub-second transcription with zero latency.",
        "duration": 13.5,
        "engine": "browser_webspeech",
        "notes": "AI hiring evaluation"
    }
]

async def seed():
    await init_db()
    async with AsyncSessionLocal() as session:
        print("🌱 Seeding realistic Hindi/English Hinglish records into database...")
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
        print("✅ Seeding completed successfully!")

if __name__ == "__main__":
    asyncio.run(seed())
