import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


def _bool(name, default="0"):
    return str(os.getenv(name, default)).lower() in ("1", "true", "yes")


def _int(name, default):
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return int(default)


@dataclass(frozen=True)
class Config:
    base_url: str = os.getenv("INCEGUL_BASE_URL")
    customer_code: str = os.getenv("INCEGUL_CUSTOMER_CODE")
    user_code: str = os.getenv("INCEGUL_USER_CODE")
    password: str = os.getenv("INCEGUL_PASSWORD")

    headless: bool = _bool("HEADLESS", "0")
    slow_mo: int = _int("SLOW_MO_MS", "25")

    viewport_w: int = _int("VIEWPORT_WIDTH", "1280")
    viewport_h: int = _int("VIEWPORT_HEIGHT", "900")

    db_path: str = os.getenv("DB_PATH")
    storage_state: str = os.getenv("STORAGE_STATE_PATH")

    download_images: bool = _bool("DOWNLOAD_IMAGES", "0")

    scroll_max: int = _int("SCROLL_MAX_ROUNDS", "80")
    scroll_stable: int = _int("SCROLL_STABLE_ROUNDS", "4")
    scroll_pause: int = _int("SCROLL_PAUSE_MS", "350")

    def __post_init__(self):
        missing = []
        if not self.base_url:
            missing.append("INCEGUL_BASE_URL")
        if not self.customer_code:
            missing.append("INCEGUL_CUSTOMER_CODE")
        if not self.user_code:
            missing.append("INCEGUL_USER_CODE")
        if not self.password:
            missing.append("INCEGUL_PASSWORD")
        if not self.db_path:
            missing.append("DB_PATH")
        if not self.storage_state:
            missing.append("STORAGE_STATE_PATH")

        if missing:
            raise ValueError(f"Eksik çevre değişkenleri: {', '.join(missing)}. Lütfen .env dosyasını kontrol edin.")

        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        os.makedirs(os.path.dirname(self.storage_state), exist_ok=True)


CFG = Config()