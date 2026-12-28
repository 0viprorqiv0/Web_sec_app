"""Flask application for a single local TLS demonstration."""

import os
import re
import secrets
from datetime import timedelta

from flask import Flask, Response, abort, request
from werkzeug.middleware.proxy_fix import ProxyFix

from .routes import portal


def create_app(password_digest: str | None = None) -> Flask:
    """Require a digest of the random, high-entropy demo access key."""
    digest = password_digest or os.environ.get("DEMO_KEY_SHA256", "")
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise RuntimeError("Missing or invalid demo key. Run lab.py first.")

    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=secrets.token_bytes(32),
        DEMO_KEY_SHA256=digest,
        # Public form fixture only. It never grants access to the portal.
        SAMPLE_PASSWORD="LAB-" + secrets.token_hex(4).upper(),
        TRUSTED_HOSTS=["localhost", "127.0.0.1"],
        SESSION_COOKIE_NAME="__Host-tls-portal",
        SESSION_COOKIE_SECURE=True,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Strict",
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=15),
        MAX_CONTENT_LENGTH=4096,
    )
    # The only ingress is Nginx, which replaces the protocol header.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_for=0)
    app.before_request(require_https)
    app.after_request(protect_response)
    app.register_blueprint(portal)
    return app


def require_https() -> None:
    """Allow only the stateless simulation and internal readiness over HTTP."""
    public = {"portal.demo_login", "portal.legacy_compare", "portal.health", "static"}
    if not request.is_secure and request.endpoint not in public:
        abort(404)


def protect_response(response: Response) -> Response:
    """Keep private pages out of caches and forbid third-party resources."""
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "Content-Security-Policy": (
                "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; "
                "form-action 'self'; object-src 'none'; script-src 'none'"
            ),
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
        }
    )
    return response
