from dynaconf import Dynaconf

# Dynaconf carrega configurações na seguinte ordem de precedência (maior → menor):
#   1. Variáveis de ambiente prefixadas com TODOLIST_
#      ex: TODOLIST_DATABASE_URL, TODOLIST_JWT_SECRET
#   2. .secrets.toml  (segredos locais — nunca commitar)
#   3. settings.toml  (configurações por ambiente — pode commitar)
#
# O ambiente ativo é controlado pela variável ENV_FOR_DYNACONF:
#   ENV_FOR_DYNACONF=production  →  carrega [production] de ambos os toml
#   Padrão: development
#
# Arquivos são buscados a partir do diretório raiz do projeto (ROOT_PATH_FOR_DYNACONF).

settings = Dynaconf(
    envvar_prefix="TODOLIST",       # TODOLIST_DATABASE_URL sobrescreve settings.database_url
    settings_file=["settings.toml", ".secrets.toml"],
    environments=True,              # habilita seções [development], [production], etc.
    env_switcher="ENV_FOR_DYNACONF",
    load_dotenv=True,               # lê .env se existir (útil para CI/CD)
    dotenv_path=".env",
)


def get_database_url() -> str:
    """Garante que a URL sempre use o driver asyncpg."""
    url: str = settings.DATABASE_URL
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+asyncpg://", 1)
    return url
