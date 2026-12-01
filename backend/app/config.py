"""App settings, loaded from environment variables or a .env file.

I keep every configurable value here so the rest of the code never reads os.environ
directly. Secrets like the LLM API key only live in .env, which is gitignored, so they
never end up in the public repo.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # pydantic-settings fills each field below from an environment variable with the
    # same name (case-insensitive), e.g. LLM_API_KEY -> llm_api_key.
    # I list two .env paths so it works whether I start the server from backend/
    # or from the repo root. extra="ignore" means unknown variables in .env don't crash it.
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    # --- LLM ---
    # Any provider that speaks the OpenAI chat-completions format works here; switching
    # providers is just changing these three values in .env.
    # Default: Google Gemini's free tier through its OpenAI-compatible endpoint.
    # (I originally used GitHub Models, but GitHub retired it on 2026-07-30.)
    llm_api_key: str = ""  # empty by default; the /ask endpoint explains how to set it
    llm_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    # The "-latest" alias always points to the current Flash-Lite model, which has the
    # most generous free-tier limits. It's fast and cheap, good for development.
    llm_model: str = "gemini-flash-lite-latest"

    # --- CORS ---
    # Comma-separated list of frontend origins allowed to call this API from a browser.
    # 5173 is the default port of the Vite dev server.
    cors_origins: str = "http://localhost:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        # Turn "a, b,c" into ["a", "b", "c"] and drop empty entries.
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    # lru_cache makes this a singleton: the .env file is read once, and every caller
    # (including FastAPI dependencies) gets the same Settings object.
    return Settings()
