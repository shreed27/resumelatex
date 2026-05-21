from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="INTENTOS_", env_file=".env", extra="ignore")

    llm_provider: str = "mock"
    openai_api_key: str | None = None
    google_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    google_model: str = "gemini-2.0-flash"
    database_path: str = "data/intentos.db"
    skills_dir: str = "python/skills"
    host: str = "127.0.0.1"
    port: int = 8787
    max_questions: int = 5

    @property
    def repo_root(self) -> Path:
        return Path(__file__).resolve().parents[4]

    @property
    def skills_path(self) -> Path:
        path = Path(self.skills_dir)
        if path.is_absolute():
            return path
        return self.repo_root / path

    @property
    def schema_path(self) -> Path:
        return self.repo_root / "schemas" / "intent-contract.v1.json"


settings = Settings()
