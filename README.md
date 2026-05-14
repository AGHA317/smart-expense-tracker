# Smart Expense Tracker (Cashflow)

A full-stack personal finance tracker built with **Python Flask**, **SQLite**, and **vanilla JS + Chart.js** for an Object-Oriented Programming university course.

The app is branded **"Cashflow"** in the UI, but it is the Smart Expense Tracker project — track income & expenses, set monthly budgets, view dashboards with charts, and generate monthly reports.

---

## Features

- **Authentication** — register, login, logout (passwords hashed with Werkzeug).
- **Transactions** — add / edit / delete income and expenses, with category, date, and description.
- **Categories** — sensible defaults seeded per user, plus full CRUD for custom ones.
- **Budgets** — set monthly spending caps per category, see live progress bars.
- **Dashboard** — current balance, monthly totals, month-over-month trends.
- **Charts** — expense pie (doughnut), 6-month income vs expense bars, daily spend line. Built with Chart.js, theme-aware.
- **Filters** — by type, category, and date range.
- **Monthly reports** — savings rate, largest expense, top categories, income sources.
- **Dark mode** — system-aware, with manual toggle. Preference persisted to `localStorage`.
- **Mobile-first** — sidebar collapses to a drawer below 880px.

---

## Tech stack

| Layer    | Choice                                                          |
| -------- | --------------------------------------------------------------- |
| Backend  | Flask 3, Werkzeug security, blueprints                          |
| Database | SQLite (raw `sqlite3`, no ORM — to keep the OOP layer explicit) |
| Frontend | Jinja2 + vanilla JS + Chart.js 4 (via CDN)                      |
| Styling  | Hand-written CSS with a token-based design system               |
| Fonts    | Fraunces (display) + Plus Jakarta Sans (UI)                     |

---

## Project structure

```
smart-expense-tracker/
├── app.py                  # Flask factory, blueprint registration, error handlers
├── config.py               # Config + ProductionConfig (env-driven)
├── seed.py                 # Populates a demo user with 3 months of data
├── requirements.txt
├── Procfile                # Render / Railway / Heroku entry
├── runtime.txt             # Pinned Python version
├── .env.example
├── models/                 # OOP layer
│   ├── database.py         # DatabaseManager (singleton)
│   ├── user.py             # User
│   ├── transaction.py      # Transaction (ABC) → Income, Expense
│   ├── category.py         # Category
│   ├── budget.py           # Budget
│   └── report.py           # ReportManager
├── routes/                 # Flask blueprints
│   ├── auth.py
│   ├── main.py             # dashboard + chart JSON API
│   ├── transactions.py
│   ├── budgets.py
│   ├── reports.py
│   └── categories.py
├── templates/              # Jinja2 templates
│   ├── base.html
│   ├── auth/
│   ├── dashboard.html
│   ├── transactions.html
│   ├── transaction_form.html
│   ├── budgets.html
│   ├── reports.html
│   ├── categories.html
│   └── error.html
└── static/
    ├── css/style.css
    └── js/
        ├── theme.js        # dark mode toggle + persistence
        ├── main.js         # sidebar drawer, flash auto-dismiss
        └── charts.js       # Chart.js helpers, theme-aware
```

---

## OOP design

The brief asked for clear demonstrations of the four OOP pillars. Here is where each one lives.

### Abstraction — `models/transaction.py`

`Transaction` is an `abc.ABC` with two abstract methods:

```python
class Transaction(ABC):
    @abstractmethod
    def signed_amount(self) -> Decimal: ...

    @abstractmethod
    def kind(self) -> str: ...
```

Callers work with the abstract interface; they never need to know whether they hold an `Income` or an `Expense`.

### Inheritance — `Income(Transaction)` and `Expense(Transaction)`

Both concrete subclasses share storage, validation, persistence, and the `from_row()` factory through inheritance — they only override what genuinely differs.

### Polymorphism

- `signed_amount()` returns `+amount` on `Income` and `-amount` on `Expense`. The dashboard balance calculation just sums `signed_amount()` over a list — it never branches on type.
- `Transaction.from_row()` is a polymorphic factory: it inspects the `type` column and returns the right subclass.

### Encapsulation

Every model class stores state in `_private` attributes and exposes them through `@property` getters with **validated setters**. Example from `Transaction`:

```python
@amount.setter
def amount(self, value):
    amount = Decimal(str(value))
    if amount < 0:
        raise ValueError("Amount must be non-negative")
    self._amount = amount
```

Negative amounts, blank descriptions, bad dates, and out-of-range months are all rejected at the model layer — the routes can stay thin.

### Bonus patterns

- **Singleton** — `DatabaseManager.__new__` returns the same instance app-wide, so connections are coordinated.
- **Factory methods** — `User.register()`, `Category.create_defaults_for()`, `Transaction.from_row()`.
- **Aggregator / facade** — `ReportManager` hides all the SQL aggregation behind a clean API (`dashboard_summary`, `monthly_report`, `category_breakdown`, …).

---

## Database schema

Five tables, all with `ON DELETE CASCADE` so deleting a user cleans up everything else.

| Table          | Key columns                                                                                  |
| -------------- | -------------------------------------------------------------------------------------------- |
| `users`        | `id`, `username` UNIQUE, `email` UNIQUE, `password_hash`, `created_at`                       |
| `categories`   | `id`, `user_id`, `name`, `icon`, `type` (income/expense), UNIQUE(`user_id`, `name`, `type`)  |
| `transactions` | `id`, `user_id`, `category_id`, `type`, `amount` ≥ 0, `description`, `date`, `created_at`    |
| `budgets`      | `id`, `user_id`, `category_id`, `amount`, `month` 1-12, `year`, UNIQUE per user/cat/month/yr |

Indexes on `(user_id, date)`, `category_id`, and `(user_id, year, month)` keep the dashboard and report queries snappy. `PRAGMA foreign_keys = ON` is enforced on every connection.

---

## Running locally

You need **Python 3.10+**.

```bash
# 1. Clone & enter
git clone <your-repo-url> smart-expense-tracker
cd smart-expense-tracker

# 2. Virtual env
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 3. Install
pip install -r requirements.txt

# 4. (optional) seed demo data
python seed.py

# 5. Run
python app.py
```

Then open <http://127.0.0.1:5000>.

### Demo credentials

After running `python seed.py`:

- **Username:** `demo`
- **Password:** `demo1234`

The demo account has roughly three months of randomised transactions and four active budgets so the dashboard and reports look populated immediately.

---

## Configuration

Copy `.env.example` to `.env` and edit:

```env
SECRET_KEY=change-me-to-something-long-and-random
FLASK_ENV=development
DATABASE_PATH=instance/expenses.db
```

`SECRET_KEY` **must** be set in production. `DATABASE_PATH` defaults to `instance/expenses.db` — the folder is created automatically.

---

## Deployment

The app is ready for **Render**, **Railway**, **Fly.io**, or any platform that reads a `Procfile`.

### Render (recommended)

1. Push the repo to GitHub.
2. On Render → **New → Web Service** → connect the repo.
3. Settings:
   - **Build command:** `pip install -r requirements.txt`
   - **Start command:** `gunicorn "app:create_app()"`
   - **Environment:** add `SECRET_KEY` (a long random string) and `FLASK_ENV=production`.
4. Deploy. The free tier is fine for this project.

> SQLite on Render's free tier lives on ephemeral disk — fine for a coursework demo, but for real persistence attach a Render Disk or swap in Postgres.

### Railway

1. New project → Deploy from GitHub.
2. Railway auto-detects the `Procfile`.
3. Add the same env vars as above.

### Seeding in production

After the first deploy, open the platform's shell and run:

```bash
python seed.py
```

(Only once — re-running will skip if `demo` already exists.)

---

## Error handling & validation

- **Model layer:** every setter validates; bad input raises `ValueError` before SQL ever runs.
- **Route layer:** `try / except ValueError` converts model errors into flash messages.
- **Auth:** `@login_required` decorator on every protected route; passwords hashed with `werkzeug.security.generate_password_hash`.
- **HTTP errors:** custom `404` and `500` pages via `templates/error.html`.
- **SQL:** parameterised queries everywhere — no string interpolation into queries.

---

## Screenshots

> Run the app locally with the seeded demo account to view:
>
> - **Login** — split-screen, emerald art panel.
> - **Dashboard** — balance tile, 3 charts, recent transactions, budget cards.
> - **Transactions** — filterable table with edit/delete.
> - **Budgets** — month picker, progress bars (green / amber / red).
> - **Reports** — savings rate, daily spend line, top categories.
> - **Dark mode** — toggle in the top right of the sidebar.

Drop screenshots into `static/img/` and reference them here if needed for submission.

---

## License

MIT — coursework project, free to learn from.
