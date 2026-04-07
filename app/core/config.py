"""Application settings loaded from environment variables and .env file."""

from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Global application configuration.

    Every field can be overridden via an environment variable prefixed with ``RRA_``.
    """

    # --- OpenAI / LLM ---------------------------------------------------------
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    llm_temperature: float = 0.2
    llm_max_tokens: int = 4000
    llm_timeout: int = 30

    # --- spaCy ----------------------------------------------------------------
    spacy_model: str = "en_core_web_sm"

    # --- Paths ----------------------------------------------------------------
    output_dir: str = "outputs"
    template_dir: str = "app/templates"

    # --- App ------------------------------------------------------------------
    app_name: str = "Resume Rewrite Agent"
    debug: bool = False

    model_config = {
        "env_file": ".env",
        "env_prefix": "RRA_",
        "extra": "ignore",
    }

    @property
    def output_path(self) -> Path:
        p = Path(self.output_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def template_path(self) -> Path:
        return Path(self.template_dir)


settings = Settings()
