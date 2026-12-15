"""Main Flask application factory for Daily Brew."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from flask import Flask, g, render_template, request

from database.db import get_db_path, init_db
from routes.analytics_routes import analytics_bp
from routes.chatbot_routes import chatbot_bp
from routes.product_routes import product_bp
from routes.support_routes import support_bp
from services.cache_service import AnswerCache
from services.chatbot_service import BrewBuddyOptimized, load_country_config
from services.offer_service import get_active_offer
from services.retrieval_service import BM25Retriever

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    """Create and configure the modular monolithic Flask application."""
    app = Flask(
        __name__,
        template_folder=str(BASE_DIR / "templates"),
        static_folder=str(BASE_DIR / "static"),
    )
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "daily-brew-local-dev-key")
    app.config["DATABASE_PATH"] = str(get_db_path())

    if test_config:
        app.config.update(test_config)

    init_db(app.config["DATABASE_PATH"])
    app.extensions["brew_buddy_bot"] = BrewBuddyOptimized(
        retriever=BM25Retriever(),
        cache=AnswerCache(db_path=app.config["DATABASE_PATH"]),
    )

    @app.before_request
    def _set_locale_context() -> None:
        country = request.args.get("country", "india").strip().lower()
        if country not in {"india", "uae"}:
            country = "india"
        country_cfg = load_country_config(country)

        lang = request.args.get("lang", country_cfg.get("default_language", "en")).strip().lower()
        supported = country_cfg.get("supported_languages", ["en"])
        if lang not in supported:
            lang = supported[0]

        g.country = country
        g.lang = lang
        g.country_cfg = country_cfg
        ui_map = country_cfg.get("ui", {})
        g.ui_strings = ui_map.get(lang, ui_map.get("en", {}))
        g.text_dir = g.ui_strings.get("dir", "ltr")

    @app.context_processor
    def _inject_global_template_vars() -> dict[str, Any]:
        country = getattr(g, "country", "india")
        lang = getattr(g, "lang", "en")
        country_cfg = getattr(g, "country_cfg", load_country_config("india"))
        ui_strings = getattr(g, "ui_strings", {})
        text_dir = getattr(g, "text_dir", "ltr")
        active_offer = get_active_offer(country=country)
        return {
            "active_country": country,
            "active_lang": lang,
            "country_cfg": country_cfg,
            "ui_strings": ui_strings,
            "text_dir": text_dir,
            "active_offer": active_offer,
        }

    app.register_blueprint(product_bp)
    app.register_blueprint(chatbot_bp)
    app.register_blueprint(support_bp)
    app.register_blueprint(analytics_bp)

    @app.errorhandler(404)
    def not_found(_err):
        return render_template("error.html", code=404, message="We couldn't find that Daily Brew page."), 404

    @app.errorhandler(500)
    def server_error(_err):
        return render_template("error.html", code=500, message="Something went wrong on our server. Please try again."), 500

    return app


app = create_app()

if __name__ == "__main__":
    debug_flag = os.getenv("FLASK_DEBUG", "0") == "1"
    app.run(host="127.0.0.1", port=5000, debug=debug_flag)
