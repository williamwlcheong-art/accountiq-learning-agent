"""Fail-closed checks for a hosted private-pilot deployment."""
from __future__ import annotations

import ipaddress
import os
from collections.abc import Mapping
from pathlib import Path
from urllib.parse import urlparse


_TRUE_VALUES = {"1", "true", "yes", "on"}
_FALSE_VALUES = {"", "0", "false", "no", "off"}
_INSECURE_SECRET_MARKERS = (
    "change-me",
    "e2e",
    "example",
    "not-for",
    "placeholder",
    "replace-with",
    "your-",
)


def validate_production_configuration(settings: Mapping[str, str] | None = None) -> None:
    """Reject unsafe settings when the operator explicitly declares production.

    Local development and test environments remain unchanged. Hosted instances
    must set ``ACCOUNTIQ_DEPLOYMENT_ENV=production`` to opt into this contract.
    """
    env = os.environ if settings is None else settings
    deployment = env.get("ACCOUNTIQ_DEPLOYMENT_ENV", "").strip().lower()
    if deployment not in {"", "development", "local", "test", "production"}:
        raise RuntimeError(
            "Startup blocked: ACCOUNTIQ_DEPLOYMENT_ENV must be development, local, test or production."
        )
    if deployment != "production":
        return

    problems: list[str] = []
    secret = env.get("SECRET_KEY", "").strip()
    secret_lower = secret.lower()
    if len(secret) < 32 or any(marker in secret_lower for marker in _INSECURE_SECRET_MARKERS):
        problems.append("SECRET_KEY must be a private non-placeholder value of at least 32 characters")

    if env.get("COOKIE_SECURE", "").strip().lower() not in _TRUE_VALUES:
        problems.append("COOKIE_SECURE must be explicitly true")

    app_url = env.get("APP_BASE_URL", "").strip()
    parsed_app_url = urlparse(app_url)
    app_hostname = (parsed_app_url.hostname or "").lower().rstrip(".")
    reserved_suffixes = (".example", ".invalid", ".localhost", ".local", ".test")
    is_nonpublic_host = (
        app_hostname == "localhost"
        or app_hostname.endswith(reserved_suffixes)
        or "." not in app_hostname
    )
    try:
        is_nonpublic_host = is_nonpublic_host or not ipaddress.ip_address(app_hostname).is_global
    except ValueError:
        pass
    if (
        parsed_app_url.scheme != "https"
        or not parsed_app_url.hostname
        or is_nonpublic_host
        or parsed_app_url.username is not None
        or parsed_app_url.password is not None
        or parsed_app_url.query
        or parsed_app_url.fragment
    ):
        problems.append("APP_BASE_URL must use HTTPS and a non-local, non-reserved host without credentials, query or fragment")

    required_true = {
        "ACCOUNTIQ_PILOT_MODE": "the operator-reviewed private pilot must be enabled",
    }
    required_false = {
        "ACCOUNTIQ_AUTH_DISABLED": "authentication bypass must be disabled",
        "ACCOUNTIQ_DEMO_MODE": "demo report generation must be disabled",
        "ACCOUNTIQ_E2E_MODE": "E2E mode must be disabled",
        "ACCOUNTIQ_PAYMENTS_ENABLED": "checkout must remain disabled until separately approved",
        "ACCOUNTIQ_SELF_REGISTRATION_ENABLED": "public registration must remain disabled",
        "ACCOUNTIQ_SERVE_LEGACY_FRONTEND": "the legacy frontend must remain disabled",
    }
    for name, description in required_true.items():
        value = env.get(name, "").strip().lower()
        # Match pilot_mode_enabled(), which intentionally accepts these values.
        if value not in {"true", "1", "yes"}:
            problems.append(f"{name} must be true because {description}")
    for name, description in required_false.items():
        if env.get(name, "").strip().lower() not in _FALSE_VALUES:
            problems.append(f"{name} must be false because {description}")

    data_dir_value = env.get("ACCOUNTIQ_DATA_DIR", "").strip()
    db_path_value = env.get("ACCOUNTIQ_DB_PATH", "").strip()
    data_dir: Path | None = None
    db_path: Path | None = None
    project_root = Path(__file__).resolve().parents[1]

    if not data_dir_value:
        problems.append("ACCOUNTIQ_DATA_DIR must explicitly name the hosted data volume")
    else:
        candidate = Path(data_dir_value).expanduser()
        if not candidate.is_absolute():
            problems.append("ACCOUNTIQ_DATA_DIR must be an absolute path")
        else:
            data_dir = candidate.resolve()
            if data_dir == Path("/"):
                problems.append("ACCOUNTIQ_DATA_DIR cannot be the filesystem root")
            if data_dir.is_relative_to(project_root):
                problems.append("ACCOUNTIQ_DATA_DIR must be outside the application source tree")

    if not db_path_value:
        problems.append("ACCOUNTIQ_DB_PATH must explicitly name the hosted SQLite database")
    else:
        candidate = Path(db_path_value).expanduser()
        if not candidate.is_absolute():
            problems.append("ACCOUNTIQ_DB_PATH must be an absolute path")
        else:
            db_path = candidate.resolve()
            if db_path.is_relative_to(project_root):
                problems.append("ACCOUNTIQ_DB_PATH must be outside the application source tree")

    if data_dir is not None and db_path is not None:
        if db_path == data_dir or not db_path.is_relative_to(data_dir):
            problems.append("ACCOUNTIQ_DB_PATH must be a file beneath ACCOUNTIQ_DATA_DIR")

    if problems:
        raise RuntimeError("Production startup blocked: " + "; ".join(problems))
