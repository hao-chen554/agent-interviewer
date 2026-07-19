from app.core.config import Settings


def test_settings_read_environment_variables(
    monkeypatch,
) -> None:
    monkeypatch.setenv("LLM_API_KEY", "test-secret-key")
    monkeypatch.setenv("LLM_BASE_URL", "https://example.com/v1")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+asyncpg://user:password@localhost:5432/test_db",
    )
    monkeypatch.setenv(
        "CHECKPOINT_DATABASE_URL",
        (
            "postgresql://user:password"
            "@localhost:5432/test_db"
            "?sslmode=disable"
        ),
    )

    settings = Settings(_env_file=None)

    assert settings.llm_api_key.get_secret_value() == "test-secret-key"
    assert settings.llm_base_url == "https://example.com/v1"
    assert settings.llm_model == "test-model"
    assert "test-secret-key" not in str(settings)
    assert settings.database_url == (
        "postgresql+asyncpg://user:password@localhost:5432/test_db"
    )
    assert settings.checkpoint_database_url == (
        "postgresql://user:password"
        "@localhost:5432/test_db"
        "?sslmode=disable"
    )
