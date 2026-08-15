import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask
from flask_socketio import SocketIO

# Load .env from project root
load_dotenv(Path(__file__).parent.parent / ".env")

from routes import all_blueprints

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = int(os.environ.get("MAX_UPLOAD_MB", 2048)) * 1024 * 1024
app.secret_key = os.environ.get("SECRET_KEY") or "dev-only-change-me"

flask_port = int(os.environ.get("FLASK_PORT", 5001))
cors_origins = [
    f"http://localhost:{flask_port}",
    f"http://127.0.0.1:{flask_port}",
]

socketio = SocketIO(
    app,
    cors_allowed_origins=cors_origins,
    max_http_buffer_size=50 * 1024 * 1024,
)

for bp in all_blueprints:
    app.register_blueprint(bp)

# Import realtime events (registers socketio handlers)
from routes.realtime import register_socketio_events
register_socketio_events(socketio)


@app.errorhandler(413)
def too_large(e):
    max_mb = app.config["MAX_CONTENT_LENGTH"] // (1024 * 1024)
    return f"El archivo es demasiado grande. Maximo: {max_mb} MB.", 413


if __name__ == "__main__":
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    host = os.environ.get("FLASK_HOST", "127.0.0.1")
    logger.info("Starting Sonus on %s:%s (debug=%s)", host, flask_port, debug)
    socketio.run(
        app,
        debug=debug,
        host=host,
        port=flask_port,
    )
