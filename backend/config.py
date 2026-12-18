
import os
from pathlib import Path
from dotenv import load_dotenv

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Load root .env file
load_dotenv(BASE_DIR / ".env", override=True)

# Read credentials
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
SUPABASE_DB_URL = os.getenv("SUPABASE_DB_URL")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing in .env")

if not SUPABASE_DB_URL:
    raise ValueError("SUPABASE_DB_URL is missing in .env")
