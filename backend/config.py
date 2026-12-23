from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "ResolveGuard AI"
    database_url: str
    langgraph_db_url: str
    llm_provider: str = "groq"
    groq_api_key: str = ""
    gemini_api_key: str = ""
    auto_refund_limit_inr: float = 2000.0

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()