"""Lazy provider factories: imports never create a client or embed the catalog."""
import os
from functools import lru_cache

@lru_cache(maxsize=1)
def load_config():
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    return {"chat": os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini"),
            "embedding": os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"),
            "stt": os.getenv("OPENAI_STT_MODEL", "whisper-1"),
            "tts": os.getenv("OPENAI_TTS_MODEL", "tts-1")}

def require_key():
    load_config()
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("Set OPENAI_API_KEY in .env for live or voice mode.")

@lru_cache(maxsize=1)
def get_llm():
    require_key()
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(model=load_config()["chat"], temperature=0, timeout=30, max_retries=2)

@lru_cache(maxsize=1)
def get_embeddings():
    require_key()
    from langchain_openai import OpenAIEmbeddings
    return OpenAIEmbeddings(model=load_config()["embedding"], request_timeout=30, max_retries=2)

@lru_cache(maxsize=1)
def get_client():
    require_key()
    from openai import OpenAI
    return OpenAI(timeout=30, max_retries=2)
