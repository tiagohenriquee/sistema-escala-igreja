import logging
from functools import lru_cache

from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)

_INSECURE_DEFAULTS = {"change-me", "change-me-in-production", "admin", "password", "123456", ""}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "escala-midia"
    # "local" | "production". Em produção a API se recusa a subir com senhas padrão.
    environment: str = "local"

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5433/escala"

    # Deterministic scheduling when seed is provided
    scheduling_seed: int | None = None
    scheduling_history_days: int = 56

    cors_origins: list[str] = ["http://localhost:5173"]

    # Primeiro usuário de cada ministério, criado pelo seed se o ministério ainda
    # não tiver nenhum. Depois disso, senhas e novos usuários são geridos no painel.
    admin_username: str = "admin"
    admin_password: str = "change-me"
    louvor_username: str = "louvor"
    louvor_password: str = "change-me"
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expires_minutes: int = 720

    # Proteção contra força bruta no login
    login_max_failures_per_user: int = 5
    login_max_failures_per_ip: int = 20
    login_failure_window_seconds: int = 15 * 60
    login_lockout_seconds: int = 15 * 60

    @property
    def is_production(self) -> bool:
        return self.environment.strip().lower() in {"production", "prod"}

    def security_problems(self) -> tuple[list[str], list[str]]:
        """(erros, avisos) da configuração de autenticação.

        Erros impedem o boot em produção; avisos só vão para o log.
        """
        # As senhas ADMIN_*/LOUVOR_* só servem para criar o primeiro usuário de
        # cada ministério — quem valida é o seed (app.db.seed.bootstrap_users).
        errors: list[str] = []
        warnings: list[str] = []
        if self.jwt_secret in _INSECURE_DEFAULTS:
            errors.append("JWT_SECRET está no valor padrão")
        elif len(self.jwt_secret) < 32:
            warnings.append("JWT_SECRET tem menos de 32 caracteres")
        if self.jwt_algorithm not in {"HS256", "HS384", "HS512"}:
            errors.append("JWT_ALGORITHM deve ser HS256, HS384 ou HS512")
        return errors, warnings

    def validate_security(self) -> None:
        errors, warnings = self.security_problems()
        if errors and self.is_production:
            raise RuntimeError(
                "Configuração de autenticação insegura em produção: " + "; ".join(errors)
            )
        for problem in errors + warnings:
            logger.warning("Segurança: %s", problem)


class ApiInfo(BaseModel):
    name: str
    environment: str


@lru_cache
def get_settings() -> Settings:
    return Settings()
