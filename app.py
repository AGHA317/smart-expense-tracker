"""
Smart Expense Tracker — main entry point.

Run locally:
    python app.py

Production (Render / Railway / Heroku):
    gunicorn "app:create_app()"
"""
from flask import Flask, render_template

from config import get_config
from models import DatabaseManager
from routes import (auth_bp, main_bp, transactions_bp, budgets_bp,
                    reports_bp, categories_bp)


def create_app() -> Flask:
    """Application factory pattern (Flask best practice)."""
    app = Flask(__name__, instance_relative_config=False)
    config = get_config()
    app.config.from_object(config)

    # Initialise the DatabaseManager singleton with the configured path
    db = DatabaseManager(app.config["DATABASE_PATH"])
    db.set_db_path(app.config["DATABASE_PATH"])
    db.init_schema()

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(transactions_bp)
    app.register_blueprint(budgets_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(categories_bp)

    # Friendly currency filter
    @app.template_filter("money")
    def money_filter(value):
        try:
            return f"${float(value):,.2f}"
        except (TypeError, ValueError):
            return "$0.00"

    # Error handlers
    @app.errorhandler(404)
    def not_found(_):
        return render_template("error.html",
                               code=404,
                               message="Page not found."), 404

    @app.errorhandler(500)
    def server_error(_):
        return render_template("error.html",
                               code=500,
                               message="Something went wrong."), 500

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="0.0.0.0", port=5000, debug=True)
