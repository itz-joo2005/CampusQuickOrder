from datetime import datetime, timezone

from werkzeug.security import generate_password_hash, check_password_hash

from app.extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    usn = db.Column(db.String(32), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(120))
    email = db.Column(db.String(120))
    password_hash = db.Column(db.String(255), nullable=False)
    coin_balance = db.Column(db.Integer, nullable=False, default=100)
    role = db.Column(db.String(16), nullable=False, default="student")  # student | staff

    orders = db.relationship("Order", backref="user", lazy="dynamic")

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    @property
    def is_staff(self) -> bool:
        return self.role == "staff"

    def __repr__(self):
        return f"<User {self.usn} ({self.role})>"


class MenuItem(db.Model):
    __tablename__ = "menu_items"

    id = db.Column(db.Integer, primary_key=True)
    item_name = db.Column(db.String(80), nullable=False)
    coin_price = db.Column(db.Integer, nullable=False)
    availability = db.Column(db.Boolean, nullable=False, default=True)

    def __repr__(self):
        return f"<MenuItem {self.item_name} ({self.coin_price} coins)>"


ORDER_STATUSES = ("Pending", "In Progress", "Ready for Pickup", "Completed", "Cancelled")


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    total_coins = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.String(24), nullable=False, default="Pending")
    timestamp = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    items = db.relationship("OrderItem", backref="order", lazy="joined", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Order {self.id} {self.status}>"


class OrderItem(db.Model):
    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    item_name = db.Column(db.String(80), nullable=False)
    coin_price = db.Column(db.Integer, nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)

    @property
    def subtotal(self) -> int:
        return self.coin_price * self.quantity
