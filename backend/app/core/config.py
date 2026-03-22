from pydantic import BaseModel
import os


class Settings(BaseModel):
    app_env: str = os.getenv("APP_ENV", "local")
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://saiv:saiv@postgres:5432/saiv",
    )
    redis_url: str = os.getenv("REDIS_URL", "redis://redis:6379/0")


settings = Settings()