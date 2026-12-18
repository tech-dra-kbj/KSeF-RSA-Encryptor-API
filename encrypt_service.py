import logging
import os

from flask import Flask
from flasgger import Swagger
from flask_cors import CORS

from core.database import init_db

from routes.legacy_encrypt import bp as legacy_encrypt_bp
from routes.misc import bp as misc_bp
from routes.pdf import bp as pdf_bp
from routes.sign_link import bp as sign_link_bp
from routes.sign_xml import bp as sign_xml_bp
from routes.internal_keys import bp as internal_keys_bp
# from routes.consume import bp as consume_bp  # disabled pending further development


def apidocs_enabled(environ=None) -> bool:
    """Whether to mount /apidocs and /apispec_1.json. Both are unauthenticated, so opt-in."""
    if environ is None:
        environ = os.environ

    return environ.get("ENABLE_APIDOCS", "0").strip().lower() in {"1", "true", "yes", "on"}


def create_app() -> Flask:
    app = Flask(__name__)
    CORS(app)

    if apidocs_enabled():
        Swagger(app, template_file="swaggerapi.yaml")

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )

    init_db()

    app.register_blueprint(misc_bp)
    app.register_blueprint(pdf_bp)
    app.register_blueprint(legacy_encrypt_bp)
    app.register_blueprint(sign_link_bp)
    app.register_blueprint(sign_xml_bp)
    app.register_blueprint(internal_keys_bp)
    # app.register_blueprint(consume_bp)

    return app


app = create_app()


def debug_enabled(environ=None) -> bool:
    """Whether to enable the Werkzeug debugger. It serves /console, so opt-in only."""
    if environ is None:
        environ = os.environ

    return environ.get("FLASK_DEBUG", "0").strip().lower() in {"1", "true", "yes", "on"}


if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 5000))

    debug = debug_enabled()

    if debug:
        logging.warning(
            "FLASK_DEBUG is set: starting the Werkzeug development server with the "
            "interactive debugger enabled. Do not use this to serve real traffic."
        )
        app.run(host=host, port=port, debug=True)
    else:
        # waitress runs on Windows, where gunicorn cannot (it needs fcntl).
        try:
            from waitress import serve
        except ImportError:
            logging.warning(
                "waitress is not installed, falling back to the Werkzeug development "
                "server with the debugger disabled. Install waitress for production: "
                "pip install waitress"
            )
            app.run(host=host, port=port, debug=False)
        else:
            threads = int(os.getenv("THREADS", 8))
            logging.info("Serving on http://%s:%s via waitress (%s threads)", host, port, threads)
            serve(app, host=host, port=port, threads=threads)
