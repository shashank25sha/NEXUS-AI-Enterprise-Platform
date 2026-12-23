import os

class Settings:
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./nexus_dev.db")
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    SECRET_KEY = os.getenv("SECRET_KEY", "local-development-only-change-me")
    ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
    ALGORITHM = "HS256"

settings = Settings()
