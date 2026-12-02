import os
import tempfile
from pathlib import Path
from typing import Dict, List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, model_validator


def _default_sqlite_url() -> str:
    if os.getenv("VERCEL") or os.getenv("VERCEL_ENV") or not os.access(".", os.W_OK):
        tmp_db = Path(tempfile.gettempdir()) / "incidents.db"
        return f"sqlite:///{tmp_db.as_posix()}"
    return "sqlite:///./incidents.db"


class Settings(BaseSettings):
    APP_NAME: str = "IT Incident Management & RCA Platform"
    APP_ENV: str = "development"
    DEBUG: bool = True
    PORT: int = 8000
    HOST: str = "0.0.0.0"

    # SQLite persistence by default (uses writable /tmp on Vercel serverless)
    DATABASE_URL: str = Field(default_factory=_default_sqlite_url)
    AUTO_SEED: bool = False

    @model_validator(mode="after")
    def _configure_serverless_defaults(self):
        if (os.getenv("VERCEL") or os.getenv("VERCEL_ENV") or not os.access(".", os.W_OK)) and "AUTO_SEED" not in os.environ:
            self.AUTO_SEED = True
        return self

    # CORS configuration (comma-separated origins, or "*" for open access)
    CORS_ORIGINS: str = "*"

    # Security & Authentication
    AUTH_ENABLED: bool = True
    API_KEY_ADMIN: str = "adm-key-secret-999"
    API_KEY_ENGINEER: str = "eng-key-secret-555"
    API_KEY_VIEWER: str = "view-key-secret-111"

    # Format: username:password:role
    BASIC_AUTH_USERS: str = "admin:admin123:Admin,engineer:engineer123:Engineer,viewer:viewer123:Viewer"

    # Configurable SLA Resolution Targets (in hours)
    SLA_RESOLUTION_CRITICAL_HOURS: float = 4.0
    SLA_RESOLUTION_HIGH_HOURS: float = 8.0
    SLA_RESOLUTION_MEDIUM_HOURS: float = 24.0
    SLA_RESOLUTION_LOW_HOURS: float = 72.0

    # Configurable SLA Response / Acknowledgment Targets (in hours)
    SLA_RESPONSE_CRITICAL_HOURS: float = 0.25
    SLA_RESPONSE_HIGH_HOURS: float = 0.5
    SLA_RESPONSE_MEDIUM_HOURS: float = 2.0
    SLA_RESPONSE_LOW_HOURS: float = 4.0

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_SENSITIVE_DATA_MASKING: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    def get_resolution_sla_hours(self, severity: str) -> float:
        mapping = {
            "Critical": self.SLA_RESOLUTION_CRITICAL_HOURS,
            "High": self.SLA_RESOLUTION_HIGH_HOURS,
            "Medium": self.SLA_RESOLUTION_MEDIUM_HOURS,
            "Low": self.SLA_RESOLUTION_LOW_HOURS,
        }
        return mapping.get(severity, self.SLA_RESOLUTION_MEDIUM_HOURS)

    def get_response_sla_hours(self, severity: str) -> float:
        mapping = {
            "Critical": self.SLA_RESPONSE_CRITICAL_HOURS,
            "High": self.SLA_RESPONSE_HIGH_HOURS,
            "Medium": self.SLA_RESPONSE_MEDIUM_HOURS,
            "Low": self.SLA_RESPONSE_LOW_HOURS,
        }
        return mapping.get(severity, self.SLA_RESPONSE_MEDIUM_HOURS)

    def get_basic_auth_dict(self) -> Dict[str, Dict[str, str]]:
        """Parses username:password:role from BASIC_AUTH_USERS."""
        users = {}
        for entry in self.BASIC_AUTH_USERS.split(","):
            parts = entry.strip().split(":")
            if len(parts) == 3:
                u, p, r = parts
                users[u] = {"password": p, "role": r}
        return users

    def get_cors_origins(self) -> List[str]:
        """Parses comma-separated CORS_ORIGINS into a list."""
        origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        return origins or ["*"]

settings = Settings()
