from functools import wraps

from flask import session, redirect, url_for, flash

from app.extensions import db
from app.models import User, Order

ACTIVE_STATUSES = ("Pending", "In Progress")
MINUTES_PER_ORDER_AHEAD = 3  # rough kitchen throughput estimate for the queue ETA


def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return db.session.get(User, user_id)


def queue_info(order):
    """Returns (position, ahead_count, eta_minutes) for an order still in the
    active queue, or None if the order is already done/not queued."""
    if order.status not in ACTIVE_STATUSES:
        return None

    active_orders = (
        Order.query.filter(Order.status.in_(ACTIVE_STATUSES))
        .order_by(Order.timestamp.asc())
        .all()
    )
    ids_in_order = [o.id for o in active_orders]
    if order.id not in ids_in_order:
        return None

    position = ids_in_order.index(order.id) + 1  # 1-indexed, human-friendly
    ahead = position - 1
    eta = ahead * MINUTES_PER_ORDER_AHEAD
    return {"position": position, "ahead": ahead, "eta_minutes": eta, "queue_length": len(ids_in_order)}


def login_required(role=None):
    """Decorator factory. Use as @login_required() or @login_required('staff')."""

    def decorator(view_func):
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            user = current_user()
            if user is None:
                flash("Please log in to continue.", "error")
                return redirect(url_for("auth.login"))
            if role is not None and user.role != role:
                flash("You don't have access to that page.", "error")
                return redirect(url_for("auth.login"))
            return view_func(*args, **kwargs)

        return wrapped

    return decorator
