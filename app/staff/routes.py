from flask import Blueprint, render_template, request, redirect, url_for, flash

from app.extensions import db
from app.models import Order, MenuItem, User, ORDER_STATUSES
from app.utils import login_required

staff_bp = Blueprint("staff", __name__)

NEXT_STATUS = {
    "Pending": "In Progress",
    "In Progress": "Ready for Pickup",
}


@staff_bp.route("/orders", methods=["GET", "POST"])
@login_required("staff")
def orders():
    if request.method == "POST":
        order_id = request.form.get("order_id")
        order = db.session.get(Order, order_id) if order_id else None
        if order and order.status in NEXT_STATUS:
            order.status = NEXT_STATUS[order.status]
            db.session.commit()
            flash(f"Order #{order.id} moved to {order.status}.", "success")
        return redirect(url_for("staff.orders"))

    active_orders = Order.query.filter(Order.status != "Ready for Pickup").order_by(Order.timestamp.asc()).all()
    ready_orders = Order.query.filter_by(status="Ready for Pickup").order_by(Order.timestamp.desc()).limit(20).all()
    return render_template("staff/orders.html", active_orders=active_orders, ready_orders=ready_orders)


@staff_bp.route("/topup", methods=["GET", "POST"])
@login_required("staff")
def topup():
    message = None
    if request.method == "POST":
        usn = request.form.get("usn", "").strip().upper()
        try:
            amount = int(request.form.get("amount", 0))
        except ValueError:
            amount = 0

        if amount <= 0:
            message = ("error", "Amount must be a positive number.")
        else:
            user = User.query.filter_by(usn=usn, role="student").first()
            if user:
                user.coin_balance += amount
                db.session.commit()
                message = ("success", f"Added {amount} coins to {usn}. New balance: {user.coin_balance}.")
            else:
                message = ("error", "Student not found.")

    return render_template("staff/topup.html", message=message)


@staff_bp.route("/menu_manage", methods=["GET", "POST"])
@login_required("staff")
def menu_manage():
    if request.method == "POST":
        action = request.form.get("action")

        if action == "add":
            name = request.form.get("item_name", "").strip()
            try:
                price = int(request.form.get("coin_price", 0))
            except ValueError:
                price = 0

            if not name or price <= 0:
                flash("Provide a valid item name and a positive price.", "error")
            else:
                db.session.add(MenuItem(item_name=name, coin_price=price, availability=True))
                db.session.commit()
                flash(f"Added {name} to the menu.", "success")

        elif action == "toggle":
            item_id = request.form.get("item_id")
            item = db.session.get(MenuItem, item_id) if item_id else None
            if item:
                item.availability = not item.availability
                db.session.commit()
                flash(f"{item.item_name} is now {'available' if item.availability else 'unavailable'}.", "success")

        return redirect(url_for("staff.menu_manage"))

    items = MenuItem.query.order_by(MenuItem.item_name).all()
    return render_template("staff/menu_manage.html", items=items)
