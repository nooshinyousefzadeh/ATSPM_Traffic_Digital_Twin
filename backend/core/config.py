import os
from typing import Optional


def _parse_cors_origins(default_origins: list[str]) -> list[str]:
    raw = os.getenv("CORS_ORIGINS", "").strip()
    if not raw:
        return default_origins
    parsed = [origin.strip() for origin in raw.split(",") if origin.strip()]
    return parsed or default_origins


class Settings:
                              

         
    APP_NAME: str = "Traffic Digital Twin API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"

              
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "sqlite:///traffic_digital_twin.db"
    )

          
    _DEFAULT_CORS_ORIGINS: list = [
        "http://localhost:3000",
        "http://localhost:8080",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8080",
        "http://192.168.1.135:3000",
        "http://192.168.1.135:8080",
    ]
    CORS_ORIGINS: list = _parse_cors_origins(_DEFAULT_CORS_ORIGINS)

         
    API_V1_PREFIX: str = "/api/v1"

                                  
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-change-me")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

            
    HOST: str = "0.0.0.0"
    PORT: int = int(os.getenv("PORT", "8001"))


settings = Settings()
