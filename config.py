
import os
from dotenv import load_dotenv

load_dotenv()


class Config:

    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

    GROQ_MODEL = os.getenv(
        "GROQ_MODEL",
        "openai/gpt-oss-20b"
    )

    CHECK_INTERVAL = int(
        os.getenv("CHECK_INTERVAL", "60")
    )

    SLOW_THRESHOLD_MS = int(
        os.getenv("SLOW_THRESHOLD_MS", "2000")
    )

    REQUEST_TIMEOUT = int(
        os.getenv("REQUEST_TIMEOUT", "10")
    )

    DATABASE_PATH = os.getenv(
        "DATABASE_PATH", "sitewatch.db"
    )

    MAX_WEBSITES = int(
        os.getenv("MAX_WEBSITES", "20")
    )

    DEMO_MODE = os.getenv(
        "DEMO_MODE", "false"
    ).lower() == "true"
