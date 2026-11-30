"""Configuração lida de variáveis de ambiente (prefixo FLUXO_) ou do arquivo .env."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="FLUXO_", extra="ignore")

    ambiente: Literal["dev", "prod", "teste"] = "dev"
    database_url: str = "sqlite:///./fluxo.db"

    # Origens aceitas em requisições que alteram dados (proteção CSRF).
    # Em produção, é a URL do próprio app.
    origens_permitidas: list[str] = ["http://localhost:5173"]

    # Só deve ser False em dev servido por http fora de localhost.
    cookie_secure: bool = True
    # A sessão expira depois desse tempo sem uso...
    sessao_inatividade_horas: int = 24 * 14
    # ...ou desse tempo depois do login, o que vier primeiro.
    sessao_maxima_dias: int = 60

    login_max_falhas: int = 5
    login_janela_segundos: int = 15 * 60

    # Pasta com as telas compiladas (frontend/dist). Vazio: só a API (em dev, o Vite
    # serve as telas). Em produção, o container define /app/telas.
    pasta_telas: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
