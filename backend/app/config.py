import secrets
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]
HOME = ROOT / ".local" / "backend"
V1 = "/api/v1"
MODES = (
    "optimized",
    "rrf",
    "content",
    "collaborative",
    "semantic",
    "behaviour",
    "learned",
    "balanced",
    "discovery",
    "session",
    "trending",
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="RECMIND_",
        env_file=ROOT / ".env",
        extra="ignore",
        hide_input_in_errors=True,
    )
    database_url: SecretStr = SecretStr("sqlite:///" + (HOME / "api.sqlite").as_posix())
    signing_key: SecretStr = Field(
        default_factory=lambda: SecretStr(secrets.token_urlsafe(48)), min_length=32
    )
    issuer: str = "recmind-local"
    audience: str = "recmind-client"
    minutes: int = Field(15, ge=1, le=60)
    login_rate: int = Field(12, ge=1)
    rate: int = Field(600, ge=1)
    max_bytes: int = Field(131072, ge=1024)
    origins: list[str] = ["http://127.0.0.1:5173", "http://localhost:5173"]
    showcase_root: Path = HOME
    showcase: bool = False
    demo: bool = False
    media_dir: Path = HOME / "media"

    def model_post_init(self, context):
        if self.showcase and self.showcase_root != HOME:
            self.showcase_root.mkdir(parents=True,exist_ok=True)
        if self.showcase:
            # Dedicated store even if the parent process has a personal DB configured.
            self.database_url=SecretStr("sqlite:///"+(self.showcase_root/"showcase.sqlite").as_posix())
            self.media_dir=self.showcase_root/"showcase_media"
            self.signing_key=SecretStr(secrets.token_urlsafe(48))
            self.demo=False
        if self.demo and "database_url" not in self.model_fields_set:
            self.database_url = SecretStr(
                "sqlite:///" + (HOME / "demo.sqlite").as_posix()
            )
        elif self.demo and not self.database_url.get_secret_value().endswith(
            "/demo.sqlite"
        ):
            raise ValueError("Use a separate demo.sqlite for demo mode")
        if "*" in self.origins:
            raise ValueError("Explicit origins required")
