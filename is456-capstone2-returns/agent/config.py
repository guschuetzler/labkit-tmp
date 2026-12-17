"""Settings, read from environment variables (your .env file)."""

import os

from dotenv import load_dotenv

load_dotenv()

PROVIDER = os.getenv("PROVIDER", "ollama")  # ollama | openai
MODEL = os.getenv("MODEL", "qwen3:1.7b")

# PROVIDER=ollama
# 127.0.0.1, not localhost: on Windows, localhost adds about 2 seconds to every request
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
NUM_CTX = int(os.getenv("NUM_CTX", "8192"))  # context window, in tokens

# PROVIDER=openai: any service that speaks the OpenAI chat API
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

TEMPERATURE = float(os.getenv("TEMPERATURE", "0"))
MAX_STEPS = int(os.getenv("MAX_STEPS", "8"))  # the most model calls for one scenario

# For the cost column: US dollars per million tokens. 0 for a local model.
PRICE_IN = float(os.getenv("PRICE_IN", "0"))
PRICE_OUT = float(os.getenv("PRICE_OUT", "0"))

# Lab 7
EMBED_MODEL = os.getenv("EMBED_MODEL", "embeddinggemma")
