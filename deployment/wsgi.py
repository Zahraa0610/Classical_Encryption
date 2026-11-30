"""Serve the existing Flask API and built React app from one HTTPS website."""
import os
from pathlib import Path
import sys

from flask import abort, jsonify, send_from_directory


ROOT = Path(__file__).resolve().parents[1]
BACKEND = str(ROOT / "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)


def create_app(dist_dir: str | Path | None = None):
    """Gunicorn factory; dist_dir is optional for isolated deployment tests."""
    secret = os.environ.get("CIPHERLAB_SECRET", "").strip()
    if len(secret) < 32:
        raise RuntimeError("Set CIPHERLAB_SECRET to a random value of at least 32 characters.")
    dist = Path(dist_dir if dist_dir is not None else ROOT / "frontend" / "dist").resolve()
    if not (dist / "index.html").is_file():
        raise RuntimeError("React build missing: run npm run build in frontend first.")

    from app import create_app as create_backend_app

    app = create_backend_app({
        "SECRET_KEY": secret,
        "DEBUG": False,
        "SESSION_COOKIE_SECURE": True,
    })
    # Classroom/duel storage has a separate configuration from accounts.
    # Its source-folder default is not writable by the Docker runtime user.
    rooms_db = Path(os.environ.get("CIPHERLAB_ROOMS_DB") or
                    Path(app.config["CIPHERLAB_DB"]).with_name("rooms.sqlite3")).resolve()
    rooms_db.parent.mkdir(parents=True, exist_ok=True)
    app.config["ROOMS_DB"] = str(rooms_db)

    @app.get("/healthz")
    def health():
        return jsonify(ok=True, service="CipherLab")

    @app.get("/", defaults={"path": ""})
    @app.get("/<path:path>")
    def frontend(path):
        # Unknown API paths must remain errors, not return React's HTML.
        if path == "api" or path.startswith("api/"):
            return jsonify(ok=False, error="API endpoint not found."), 404
        candidate = (dist / path).resolve()
        if not candidate.is_relative_to(dist):
            abort(404)
        if candidate.is_file():
            # Vite fingerprints files in assets, so those can be cached long term.
            return send_from_directory(dist, path, max_age=31536000 if path.startswith("assets/") else 0)
        if path == "assets" or path.startswith("assets/") or Path(path).suffix:
            abort(404)
        # BrowserRouter pages must also open directly and survive refresh.
        return send_from_directory(dist, "index.html", max_age=0)

    return app
