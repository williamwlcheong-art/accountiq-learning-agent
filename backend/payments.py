"""Closed-by-default Stripe Checkout helpers for valuation engagements."""
from __future__ import annotations

import os
import secrets
import string
from dataclasses import dataclass
from urllib.parse import urlparse


class CheckoutNotEnabled(RuntimeError):
    """Checkout is unavailable or has incomplete operator configuration."""


@dataclass(frozen=True)
class CheckoutConfig:
    secret_key: str
    webhook_secret: str
    price_cents: int
    currency: str
    public_app_url: str
    terms_url: str
    terms_version: str


def checkout_config() -> CheckoutConfig:
    """Return validated server-side settings; no price or URL has a live default."""
    enabled = os.getenv("ACCOUNTIQ_PAYMENTS_ENABLED", "").strip().lower() in {"1", "true", "yes", "on"}
    if not enabled:
        raise CheckoutNotEnabled("Checkout is not open.")

    secret_key = os.getenv("STRIPE_SECRET_KEY", "").strip()
    webhook_secret = os.getenv("STRIPE_WEBHOOK_SECRET", "").strip()
    raw_price = os.getenv("ACCOUNTIQ_VALUATION_PRICE_CENTS", "").strip()
    public_app_url = os.getenv("ACCOUNTIQ_PUBLIC_APP_URL", "").strip().rstrip("/")
    terms_url = os.getenv("ACCOUNTIQ_PAYMENT_TERMS_URL", "").strip()
    terms_version = os.getenv("ACCOUNTIQ_PAYMENT_TERMS_VERSION", "").strip()
    if not secret_key or not webhook_secret or not raw_price or not public_app_url or not terms_url or not terms_version:
        raise CheckoutNotEnabled("Checkout is not configured for an approved offer.")
    if not secret_key.startswith(("sk_test_", "sk_live_", "rk_test_", "rk_live_")):
        raise CheckoutNotEnabled("The Stripe API key format is invalid.")
    if not raw_price.isdecimal() or not 0 < int(raw_price) <= 100_000_000:
        raise CheckoutNotEnabled("The approved valuation price is missing or invalid.")
    if not webhook_secret.startswith("whsec_"):
        raise CheckoutNotEnabled("The Stripe webhook signing secret is invalid.")
    parsed = urlparse(public_app_url)
    local_hosts = {"localhost", "127.0.0.1", "::1"}
    if parsed.scheme != "https" and not (parsed.scheme == "http" and parsed.hostname in local_hosts):
        raise CheckoutNotEnabled("The public application URL must use HTTPS.")
    if not parsed.netloc or parsed.username or parsed.password:
        raise CheckoutNotEnabled("The public application URL is invalid.")
    parsed_terms = urlparse(terms_url)
    if parsed_terms.scheme != "https" or not parsed_terms.netloc or parsed_terms.username or parsed_terms.password:
        raise CheckoutNotEnabled("Approved payment terms must be available at a public HTTPS URL.")
    if len(terms_version) > 80 or len(terms_url) > 300:
        raise CheckoutNotEnabled("The payment terms version is invalid.")

    return CheckoutConfig(
        secret_key=secret_key,
        webhook_secret=webhook_secret,
        price_cents=int(raw_price),
        currency="nzd",
        public_app_url=public_app_url,
        terms_url=terms_url,
        terms_version=terms_version,
    )


def checkout_is_enabled() -> bool:
    try:
        checkout_config()
    except CheckoutNotEnabled:
        return False
    return True


def _stripe_client(secret_key: str):
    try:
        from stripe import StripeClient
    except ImportError as exc:  # pragma: no cover - exercised only in a broken deployment
        raise CheckoutNotEnabled("Stripe support is not installed.") from exc
    return StripeClient(secret_key)


def create_checkout_session(*, config: CheckoutConfig, purchase_id: int, report_id: int,
                            user_id: int, user_email: str):
    """Create one idempotent, server-priced Checkout Session."""
    suffix = "".join(secrets.choice(string.ascii_lowercase) for _ in range(8))
    success_url = (
        f"{config.public_app_url}/wizard?payment=success&report_id={report_id}"
        "&session_id={CHECKOUT_SESSION_ID}"
    )
    cancel_url = f"{config.public_app_url}/wizard?payment=cancelled&report_id={report_id}"
    metadata = {
        "purchase_id": str(purchase_id),
        "report_id": str(report_id),
        "user_id": str(user_id),
        "report_type": "valuation_advisory",
    }
    params = {
        "mode": "payment",
        "line_items": [{
            "price_data": {
                "currency": config.currency,
                "unit_amount": config.price_cents,
                "product_data": {"name": "AccountIQ Valuation Advisory"},
            },
            "quantity": 1,
        }],
        "customer_email": user_email,
        "client_reference_id": str(purchase_id),
        "metadata": metadata,
        "payment_intent_data": {"metadata": metadata},
        "consent_collection": {"terms_of_service": "required"},
        "custom_text": {"submit": {"message": f"By paying, you agree to the engagement terms, version {config.terms_version}: {config.terms_url}"}},
        "success_url": success_url,
        "cancel_url": cancel_url,
        "integration_identifier": f"accountiq_valuation_{suffix}",
    }
    return _stripe_client(config.secret_key).v1.checkout.sessions.create(
        params,
        options={"idempotency_key": f"accountiq_valuation_purchase_{purchase_id}"},
    )


def construct_webhook_event(payload: bytes, signature: str, webhook_secret: str):
    """Verify the signed raw request body using Stripe's webhook helper."""
    try:
        import stripe
    except ImportError as exc:  # pragma: no cover - exercised only in a broken deployment
        raise CheckoutNotEnabled("Stripe support is not installed.") from exc
    return stripe.Webhook.construct_event(payload, signature, webhook_secret)


def field(value, key: str, default=None):
    """Read a field from dicts and StripeObject-like SDK values."""
    if isinstance(value, dict):
        return value.get(key, default)
    try:
        return getattr(value, key, default)
    except (AttributeError, TypeError):
        return default
