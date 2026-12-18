import json

from flask import Blueprint, Response, current_app

bp = Blueprint("misc", __name__)


@bp.route("/health", methods=["GET"])
def health():
    body = {"status": "ok", "service": "KSeF Integration API", "version": "1.4.1"}
    return Response(
        json.dumps(body, separators=(",", ":")),
        mimetype="application/json",
    )


@bp.route("/", methods=["GET"])
def index():
    # Only advertise the docs when they are mounted.
    docs_mounted = any(r.rule.startswith("/apidocs") for r in current_app.url_map.iter_rules())

    body = {
        "service": "KSeF Integration API 1.4.1",
        "docs": "/apidocs" if docs_mounted else None,
        "health": "/health",
        "generate_pdf": "/generatePDF",
    }
    return Response(
        json.dumps(body, separators=(",", ":")),
        mimetype="application/json",
    )