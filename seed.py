"""
Seed the database with a demo user and a few months of realistic
sample transactions.

Run:
    python seed.py

Demo credentials:
    username: demo
    password: demo1234
"""
import random
from datetime import date, timedelta

from app import create_app
from models import (DatabaseManager, User, Category, Income, Expense,
                    Budget)


SAMPLE_EXPENSES = [
    ("Food & Dining", [
        ("Grocery run at Rimi", 45, 95),
        ("Coffee with friends", 8, 22),
        ("Lunch out", 12, 28),
        ("Dinner takeaway", 18, 40),
        ("Bakery", 4, 12),
    ]),
    ("Transportation", [
        ("Monthly bus pass", 30, 30),
        ("Uber ride", 7, 25),
        ("Fuel", 40, 80),
    ]),
    ("Shopping", [
        ("New jeans", 35, 80),
        ("Headphones", 60, 180),
        ("Bookstore", 15, 45),
    ]),
    ("Bills & Utilities", [
        ("Internet bill", 30, 30),
        ("Electricity", 45, 90),
        ("Mobile plan", 15, 25),
    ]),
    ("Entertainment", [
        ("Netflix subscription", 12, 12),
        ("Cinema ticket", 9, 14),
        ("Concert ticket", 35, 80),
    ]),
    ("Health & Fitness", [
        ("Gym membership", 25, 50),
        ("Pharmacy", 6, 22),
    ]),
    ("Education", [
        ("Online course", 19, 49),
        ("Textbook", 25, 60),
    ]),
]

SAMPLE_INCOME = [
    ("Salary", "Monthly salary", 1800, 2400),
    ("Freelance", "Side project payment", 200, 800),
    ("Investment", "Dividends", 20, 120),
]


def seed():
    app = create_app()
    with app.app_context():
        db = DatabaseManager()

        # Wipe existing demo data if present
        existing = db.fetch_one("SELECT id FROM users WHERE username='demo'")
        if existing:
            db.execute("DELETE FROM users WHERE id=?", (existing["id"],))
            print("• Removed existing demo user.")

        # Create demo user
        user = User.register("demo", "demo@example.com", "demo1234")
        print(f"• Created demo user (id={user.id})")

        # Build a lookup of seeded categories by (name, type)
        cats = {(c.name, c.type): c.id
                for c in Category.list_for_user(user.id)}

        # Generate 3 months of transactions
        today = date.today()
        start = today.replace(day=1) - timedelta(days=70)
        cursor = start
        n_txn = 0
        while cursor <= today:
            # ~2-3 transactions per day on average
            for _ in range(random.randint(1, 4)):
                if random.random() < 0.85:
                    cat_name, options = random.choice(SAMPLE_EXPENSES)
                    desc, lo, hi = random.choice(options)
                    amount = round(random.uniform(lo, hi), 2)
                    cat_id = cats.get((cat_name, "expense"))
                    Expense(None, user.id, amount, desc,
                            cursor.isoformat(), cat_id).save()
                else:
                    cat_name, desc, lo, hi = random.choice(SAMPLE_INCOME)
                    amount = round(random.uniform(lo, hi), 2)
                    cat_id = cats.get((cat_name, "income"))
                    Income(None, user.id, amount, desc,
                           cursor.isoformat(), cat_id).save()
                n_txn += 1
            cursor += timedelta(days=1)

        # Always add a guaranteed monthly salary on the 1st
        for delta_months in range(3):
            y = today.year
            m = today.month - delta_months
            while m <= 0:
                m += 12; y -= 1
            d = date(y, m, 1).isoformat()
            cat_id = cats.get(("Salary", "income"))
            Income(None, user.id, 2200, "Monthly salary",
                   d, cat_id).save()

        print(f"• Inserted {n_txn} transactions.")

        # Set a few sample budgets for the current month
        budget_specs = [
            ("Food & Dining", 400),
            ("Transportation", 150),
            ("Entertainment", 100),
            ("Shopping", 200),
        ]
        for cat_name, amt in budget_specs:
            cat_id = cats.get((cat_name, "expense"))
            if cat_id:
                Budget(None, user.id, cat_id, amt,
                       today.month, today.year).save()
        print(f"• Created {len(budget_specs)} budgets for {today.strftime('%B %Y')}.")

        print("\n✅ Seed complete.")
        print("   Login with username 'demo' and password 'demo1234'.")


if __name__ == "__main__":
    seed()
