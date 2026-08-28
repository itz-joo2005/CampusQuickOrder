"""Seeds the database with clearly-fake demo data on first run.

No real student names, emails, or credentials from the original dataset
are used here on purpose - this file is safe to commit.
"""
from app.extensions import db
from app.models import User, MenuItem


DEMO_USERS = [
    {"usn": "STAFF", "password": "admin123", "role": "staff", "coin_balance": 0, "full_name": "Canteen Staff"},
    {"usn": "1MS21CS001", "password": "student123", "role": "student", "coin_balance": 100,
     "full_name": "Demo Student", "email": "demo.student@example.edu"},
]

DEMO_MENU = [
    {"item_name": "Samosa", "coin_price": 15, "availability": True},
    {"item_name": "Tea", "coin_price": 10, "availability": True},
    {"item_name": "Dosa", "coin_price": 25, "availability": True},
    {"item_name": "Coffee", "coin_price": 12, "availability": True},
    {"item_name": "Vada Pav", "coin_price": 20, "availability": True},
]


def seed_if_empty():
    if User.query.first() is None:
        for u in DEMO_USERS:
            user = User(
                usn=u["usn"],
                full_name=u.get("full_name"),
                email=u.get("email"),
                role=u["role"],
                coin_balance=u["coin_balance"],
            )
            user.set_password(u["password"])
            db.session.add(user)

    if MenuItem.query.first() is None:
        for m in DEMO_MENU:
            db.session.add(MenuItem(**m))

    db.session.commit()
