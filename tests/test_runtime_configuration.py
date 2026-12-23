from pathlib import Path

import pytest

from runtime_configuration import validate_production_configuration


def _safe_production_settings() -> dict[str, str]:
    return {
        "ACCOUNTIQ_DEPLOYMENT_ENV": "production",
        "SECRET_KEY": "a9c97e5d408e117cefc2aa1566a4519b7ebcf396d806f201d97a93ad6612c7b2",
        "COOKIE_SECURE": "true",
        "APP_BASE_URL": "https://accountiq.co.nz",
        "ACCOUNTIQ_PILOT_MODE": "true",
        "ACCOUNTIQ_DATA_DIR": "/var/lib/accountiq/data",
        "ACCOUNTIQ_DB_PATH": "/var/lib/accountiq/data/accountiq.db",
        "ACCOUNTIQ_AUTH_DISABLED": "false",
        "ACCOUNTIQ_DEMO_MODE": "false",
        "ACCOUNTIQ_E2E_MODE": "false",
        "ACCOUNTIQ_PAYMENTS_ENABLED": "false",
        "ACCOUNTIQ_SELF_REGISTRATION_ENABLED": "false",
        "ACCOUNTIQ_SERVE_LEGACY_FRONTEND": "false",
    }


def test_production_configuration_accepts_closed_operator_reviewed_pilot():
    validate_production_configuration(_safe_production_settings())


@pytest.mark.asyncio
async def test_production_pilot_flag_normalisation_matches_runtime(monkeypatch, client, fresh_all_db):
    from pilot import pilot_mode_enabled, registration_available, require_pilot_operator
    from fastapi import HTTPException

    settings = _safe_production_settings()
    settings["ACCOUNTIQ_PILOT_MODE"] = " TRUE "
    validate_production_configuration(settings)
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", settings["ACCOUNTIQ_PILOT_MODE"])
    monkeypatch.setenv("ACCOUNTIQ_SELF_REGISTRATION_ENABLED", "true")
    assert pilot_mode_enabled()
    assert not registration_available()
    with pytest.raises(HTTPException) as error:
        require_pilot_operator({"id": 1, "is_admin": False})
    assert error.value.status_code == 403
    require_pilot_operator({"id": 2, "is_admin": True})
    response = await client.post("/auth/register", data={"email": "closed@example.invalid", "password": "password123"})
    assert response.status_code == 403


@pytest.mark.parametrize(
    ("name", "value", "message"),
    [
        ("SECRET_KEY", "short", "SECRET_KEY"),
        ("SECRET_KEY", "e2e-secret-key-not-for-production-1234567890", "SECRET_KEY"),
        ("COOKIE_SECURE", "false", "COOKIE_SECURE"),
        ("COOKIE_SECURE", "", "COOKIE_SECURE"),
        ("APP_BASE_URL", "http://accountiq.example", "APP_BASE_URL"),
        ("APP_BASE_URL", "https://localhost", "APP_BASE_URL"),
        ("APP_BASE_URL", "https://127.0.0.1", "APP_BASE_URL"),
        ("APP_BASE_URL", "https://10.0.0.1", "APP_BASE_URL"),
        ("APP_BASE_URL", "https://accountiq.example", "APP_BASE_URL"),
        ("APP_BASE_URL", "https://user:pass@accountiq.co.nz", "APP_BASE_URL"),
        ("APP_BASE_URL", "https://accountiq.co.nz/?token=secret", "APP_BASE_URL"),
        ("ACCOUNTIQ_PILOT_MODE", "false", "ACCOUNTIQ_PILOT_MODE"),
        ("ACCOUNTIQ_PILOT_MODE", "on", "ACCOUNTIQ_PILOT_MODE"),
        ("ACCOUNTIQ_AUTH_DISABLED", "true", "ACCOUNTIQ_AUTH_DISABLED"),
        ("ACCOUNTIQ_DEMO_MODE", "true", "ACCOUNTIQ_DEMO_MODE"),
        ("ACCOUNTIQ_E2E_MODE", "true", "ACCOUNTIQ_E2E_MODE"),
        ("ACCOUNTIQ_PAYMENTS_ENABLED", "true", "ACCOUNTIQ_PAYMENTS_ENABLED"),
        ("ACCOUNTIQ_SELF_REGISTRATION_ENABLED", "true", "ACCOUNTIQ_SELF_REGISTRATION_ENABLED"),
        ("ACCOUNTIQ_SERVE_LEGACY_FRONTEND", "true", "ACCOUNTIQ_SERVE_LEGACY_FRONTEND"),
    ],
)
def test_production_configuration_rejects_unsafe_values(name, value, message):
    settings = _safe_production_settings()
    settings[name] = value

    with pytest.raises(RuntimeError, match=message):
        validate_production_configuration(settings)


def test_nonproduction_configuration_does_not_restrict_local_or_test_modes():
    validate_production_configuration(
        {
            "ACCOUNTIQ_DEPLOYMENT_ENV": "test",
            "ACCOUNTIQ_E2E_MODE": "true",
            "ACCOUNTIQ_DEMO_MODE": "true",
            "COOKIE_SECURE": "false",
            "APP_BASE_URL": "http://localhost:3000",
        }
    )


@pytest.mark.parametrize("deployment", ["prod", "prodution", "staging", "productionn"])
def test_unknown_deployment_names_fail_closed(deployment):
    with pytest.raises(RuntimeError, match="ACCOUNTIQ_DEPLOYMENT_ENV"):
        validate_production_configuration({"ACCOUNTIQ_DEPLOYMENT_ENV": deployment})


@pytest.mark.parametrize("deployment", ["", "development", "local", "test", " TEST "])
def test_supported_nonproduction_names_remain_available(deployment):
    validate_production_configuration({"ACCOUNTIQ_DEPLOYMENT_ENV": deployment})


@pytest.mark.asyncio
async def test_invalid_deployment_stops_lifespan_before_database_initialisation(monkeypatch):
    import main

    monkeypatch.setenv("ACCOUNTIQ_DEPLOYMENT_ENV", "prodution")
    monkeypatch.setattr(main, "init_db", lambda: pytest.fail("Database must not be initialized"))
    with pytest.raises(RuntimeError, match="ACCOUNTIQ_DEPLOYMENT_ENV"):
        async with main.lifespan(main.app):
            pass


@pytest.mark.parametrize(
    ("name", "value", "message"),
    [
        ("ACCOUNTIQ_DATA_DIR", "", "ACCOUNTIQ_DATA_DIR"),
        ("ACCOUNTIQ_DATA_DIR", "data/pilot", "ACCOUNTIQ_DATA_DIR"),
        ("ACCOUNTIQ_DATA_DIR", str(Path(__file__).resolve().parents[1] / "data"), "application source tree"),
        ("ACCOUNTIQ_DB_PATH", "", "ACCOUNTIQ_DB_PATH"),
        ("ACCOUNTIQ_DB_PATH", "data/accountiq.db", "ACCOUNTIQ_DB_PATH"),
        ("ACCOUNTIQ_DB_PATH", "/var/lib/accountiq/other.db", "beneath ACCOUNTIQ_DATA_DIR"),
        ("ACCOUNTIQ_DB_PATH", str(Path(__file__).resolve().parents[1] / "data" / "accountiq.db"), "application source tree"),
    ],
)
def test_production_configuration_rejects_implicit_or_source_tree_storage(name, value, message):
    settings = _safe_production_settings()
    settings[name] = value

    with pytest.raises(RuntimeError, match=message):
        validate_production_configuration(settings)
