import asyncio
from app.database import init_db, AsyncSessionLocal
from app.models import Transcription
from app.services.language_detect import analyze_multilingual_content

SEED_DATA = [
    {
        "title": "Hindi-English Sprint Planning",
        "content": "Good morning team, aaj hum multilingual transcription model evaluate karenge and latency optimize karenge. Let's finish sprint goals today.",
        "duration": 22.4,
        "engine": "gemini",
        "notes": "Engineering team sprint backlog grooming"
    },
    {
        "title": "Customer Feedback Discussion",
        "content": "नमस्ते, मुझे आपके नए सॉफ्टवेयर का डेमो बहुत अच्छा लगा। Can you also support PostgreSQL and Docker deployment?",
        "duration": 18.0,
        "engine": "whisper_groq",
        "notes": "Enterprise client inquiry"
    },
    {
        "title": "Product Architecture Review",
        "content": "Yeh feature users ke liye bohot zaroori hai, especially Indian market ke code-mixed Hinglish speech scenarios mein.",
        "duration": 15.6,
        "engine": "gemini",
        "notes": "AI product strategy"
    },
    {
        "title": "Daily Standup Check-in",
        "content": "Namaste sabhi ko, kal maine relational database schema design complete kiya tha and today I will write unit tests for the CRUD API.",
        "duration": 12.8,
        "engine": "browser_webspeech",
        "notes": "Daily progress update"
    },
    {
        "title": "Cloud Deployment Sync",
        "content": "Docker compose container setup verify ho gaya hai. We are ready to publish on Render and GitHub.",
        "duration": 14.5,
        "engine": "whisper_groq",
        "notes": "DevOps milestone"
    },
    {
        "title": "Bangalore Team Sync (Kanglish)",
        "content": "Namaskara everyone, ee assignment tumba important ide. Today we will complete the real-time transcription and deploy on cloud.",
        "duration": 19.2,
        "engine": "gemini",
        "notes": "Bangalore engineering standup"
    },
    {
        "title": "Kannada Speech Demo",
        "content": "ನಮಸ್ಕಾರ, ನಿಮ್ಮ ಅಪ್ಲಿಕೇಶನ್ ತುಂಬಾ ಚೆನ್ನಾಗಿದೆ. Real-time transcription latency is very fast.",
        "duration": 16.0,
        "engine": "whisper_groq",
        "notes": "Customer review in Kannada & English"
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
        print("🌱 Seeding realistic multilingual transcription records into relational database...")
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
        print(f"✅ Successfully seeded {len(SEED_DATA)} multilingual records!")

if __name__ == "__main__":
    asyncio.run(seed())
