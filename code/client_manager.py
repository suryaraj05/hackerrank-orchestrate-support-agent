import os
from google import genai
from dotenv import load_dotenv

# Load repo root .env, then code/.env so keys next to this package win (override=True).
_code_dir = os.path.dirname(os.path.abspath(__file__))
_root_dir = os.path.dirname(_code_dir)
load_dotenv(os.path.join(_root_dir, ".env"))
load_dotenv(os.path.join(_code_dir, ".env"), override=True)

GEMINI_API_KEY = (os.getenv("GEMINI_API_KEY") or "").strip()
# How many times to retry a failing LLM call (same key; replaces old per-key round-robin).
GEMINI_MAX_ATTEMPTS = max(1, int(os.getenv("GEMINI_MAX_ATTEMPTS", "3")))

# Backwards compat: code that imported KEYS for len() now uses GEMINI_MAX_ATTEMPTS in classifier/generator
KEYS = [GEMINI_API_KEY] if GEMINI_API_KEY else []


def get_client():
    if not GEMINI_API_KEY:
        raise ValueError("Set GEMINI_API_KEY in .env (repo root or code/.env).")

    return genai.Client(api_key=GEMINI_API_KEY)
