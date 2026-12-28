
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
from pydantic import SecretStr

# config.py -> my_personal_library -> src -> backend -> project root
PROJECT_ROOT = Path(__file__).resolve().parents[3]

class Settings(BaseSettings):

    app_name: str = "My Personal Library"

    app_version: str = "0.1.0"

    database_url: SecretStr # reduce the risk of sec exposure from logs or something
    storage_dir: Path = PROJECT_ROOT / "data" / "documents"
    max_upload_size_bytes: int = 25 * 1024 * 1024  # 25 MB
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT/".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False
    )


settings = Settings()
