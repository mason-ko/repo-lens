from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

from alembic import context
from app.core.config import Settings
from app.domain.analysis.models import AnalysisRun, RepositoryFact  # noqa: F401
from app.domain.comparison.models import RepositoryRelation  # noqa: F401
from app.domain.evaluation.models import Evaluation  # noqa: F401
from app.domain.evidence.models import Evidence  # noqa: F401
from app.domain.recommendation.models import Recommendation, UserDecision  # noqa: F401
from app.domain.repositories.models import Repository  # noqa: F401
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import resolve_database_url

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Database URL comes from application settings (repo-root .env) via
# app.core.config.Settings; relative SQLite paths are resolved against the
# repository root by app.infrastructure.database.session (Phase 0-5
# convention). This overrides the placeholder sqlalchemy.url in alembic.ini.
config.set_main_option(
    "sqlalchemy.url",
    resolve_database_url(Settings().database_url),
)

# Domain model metadata wired in Phase 1-1 (docs/DATA_MODEL.md): the
# DeclarativeBase lives in app.infrastructure.database.base, and importing
# app.domain.repositories.models, app.domain.analysis.models (Phase 3-1),
# app.domain.evaluation.models (Phase 5-5), app.domain.evidence.models
# (Phase 4-1), app.domain.recommendation.models (Phase 6-1), and
# app.domain.comparison.models (Phase 8-1) above registers the Repository,
# AnalysisRun, RepositoryFact, Evaluation, Evidence, Recommendation,
# UserDecision, and RepositoryRelation tables on Base.metadata (the
# F401 noqa directives above silence those registration-only imports).
target_metadata = Base.metadata

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        # SQLite cannot ALTER tables in place; batch mode is the standard
        # Alembic convention for SQLite projects (needed by Phase 1+
        # migrations, harmless for the empty Phase 0-5 baseline).
        render_as_batch=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=True,  # SQLite convention, see run_migrations_offline
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
