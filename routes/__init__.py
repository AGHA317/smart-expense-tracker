"""Route blueprints."""
from .auth import auth_bp
from .main import main_bp
from .transactions import transactions_bp
from .budgets import budgets_bp
from .reports import reports_bp
from .categories import categories_bp

__all__ = [
    "auth_bp",
    "main_bp",
    "transactions_bp",
    "budgets_bp",
    "reports_bp",
    "categories_bp",
]
