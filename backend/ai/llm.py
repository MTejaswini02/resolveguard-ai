from langchain_groq import ChatGroq
from langchain_google_genai import ChatGoogleGenerativeAI
from backend.config import settings


def get_llm(temperature: float = 0.0):
    """Returns the configured LLM instance (Groq or Gemini)."""
    provider = settings.llm_provider.lower().strip()

    if provider == "groq":
        if not settings.groq_api_key:
            raise ValueError("GROQ_API_KEY is missing in .env")
        return ChatGroq(
            api_key=settings.groq_api_key,
            model="openai/gpt-oss-120b",
            temperature=temperature,
        )

    elif provider == "gemini":
        if not settings.gemini_api_key:
            raise ValueError("GEMINI_API_KEY is missing in .env")
        return ChatGoogleGenerativeAI(
            google_api_key=settings.gemini_api_key,
            model="gemini-4-hydrogen",
            temperature=temperature,
        )

    raise ValueError(f"Unsupported LLM_PROVIDER: '{provider}'. Use 'groq' or 'gemini'.")