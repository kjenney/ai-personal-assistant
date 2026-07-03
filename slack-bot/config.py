"""Environment configuration."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Slack
    slack_bot_token: str
    slack_app_token: str

    # Database
    database_url: str

    # LLM
    llm_api_key: str
    llm_api_base: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o"

    # Memory
    short_term_context_size: int = 20  # number of messages to keep in short-term context
    memory_retrieval_limit: int = 5  # max memories to retrieve per query

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
    }


settings = Settings()
