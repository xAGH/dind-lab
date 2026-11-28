"""Configuración centralizada — todos los valores vienen de variables de entorno."""
import secrets as _secrets
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    domain: str = "localhost"
    session_image: str = "dind-lab-session:latest"
    traefik_network: str = "public"
    traefik_entrypoint: str = "web"
    mem_limit: str = "512m"
    pids_limit: int = 200
    local_mode: bool = False
    secret_key: str = Field(default_factory=lambda: _secrets.token_hex(32))
    app_internal_url: str = "http://app:8000"
    admin_user: str = "admin"
    admin_password: str = "changeme"
    nano_cpus: float = 1.0


_settings = Settings()

DOMAIN: str = _settings.domain
SESSION_IMAGE: str = _settings.session_image
TRAEFIK_NETWORK: str = _settings.traefik_network
TRAEFIK_ENTRYPOINT: str = _settings.traefik_entrypoint
MEM_LIMIT: str = _settings.mem_limit
PIDS_LIMIT: int = _settings.pids_limit
LOCAL_MODE: bool = _settings.local_mode
SECRET_KEY: str = _settings.secret_key
APP_INTERNAL_URL: str = _settings.app_internal_url
ADMIN_USER: str = _settings.admin_user
ADMIN_PASSWORD: str = _settings.admin_password
NANO_CPUS: int = int(_settings.nano_cpus * 1_000_000_000)
