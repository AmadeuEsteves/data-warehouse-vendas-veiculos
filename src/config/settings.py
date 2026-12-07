from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

class Settings(BaseSettings):
    # Caminhos dos bancos de dados
    sqlite_db_path: str = "data/source/revenda.db"
    duckdb_db_path: str = "data/target/revenda_dw.duckdb"
    
    # Configurações de log (podemos evoluir depois)
    log_level: str = "INFO"

    # Configura o Pydantic para ler de um arquivo .env (se existir)
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def sqlite_url(self) -> str:
        return f"sqlite:///{self.sqlite_db_path}"

# Instância global para ser importada pelos outros módulos
settings = Settings()