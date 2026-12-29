from app.database import normalize_database_url


def test_normalizes_postgres_urls_for_psycopg():
    assert normalize_database_url("postgres://u:p@db:5432/app") == (
        "postgresql+psycopg://u:p@db:5432/app"
    )
    assert normalize_database_url("postgresql://u:p@db:5432/app") == (
        "postgresql+psycopg://u:p@db:5432/app"
    )


def test_leaves_other_database_urls_unchanged():
    url = "postgresql+psycopg://u:p@db:5432/app"
    assert normalize_database_url(url) == url
    assert normalize_database_url("sqlite:///./db.sqlite") == "sqlite:///./db.sqlite"
