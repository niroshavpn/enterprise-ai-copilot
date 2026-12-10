from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")
    app_env: str = "local"
    api_key: str = "change-me"
    database_url: str
    openai_api_key: str | None = None


settings = Settings()
