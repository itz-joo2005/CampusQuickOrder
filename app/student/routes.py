from flask import Blueprint, render_template, request, redirect, url_for, session, flash

from app.extensions import db
from app.models import MenuItem, Order, OrderItem
from app.utils import current_user, login_required, queue_info

student_bp = Blueprint("student", __name__)


def _cart():
    return session.setdefault("cart", [])


@student_bp.route("/dashboard")
@login_required("student")
def dashboard():
    user = current_user()
    return render_template("student/dashboard.html", user=user, cart_count=len(_cart()))


@student_bp.route("/menu", methods=["GET", "POST"])
@login_required("student")
def menu():
    user = current_user()

    if request.method == "POST":
        try:
            item_id = int(request.form["item_id"])
            quantity = int(request.form["quantity"])
        except (KeyError, ValueError):
            flash("Invalid item or quantity.", "error")
            return redirect(url_for("student.menu"))

        if quantity < 1:
            flash("Quantity must be at least 1.", "error")
            return redirect(url_for("student.menu"))

        item = db.session.get(MenuItem, item_id)
        if not item or not item.availability:
            flash("That item isn't available right now.", "error")
            return redirect(url_for("student.menu"))

        cart = _cart()
        existing = next((c for c in cart if c["item_id"] == item_id), None)
        if existing:
            existing["quantity"] += quantity
        else:
            cart.append({
                "item_id": item.id,
                "item_name": item.item_name,
                "coin_price": item.coin_price,
                "quantity": quantity,
            })
        session["cart"] = cart
        session.modified = True
        flash(f"Added {item.item_name} to your cart.", "success")
        return redirect(url_for("student.cart"))

    items = MenuItem.query.order_by(MenuItem.item_name).all()
    return render_template("student/menu.html", items=items, user=user, cart_count=len(_cart()))


@student_bp.route("/cart", methods=["GET", "POST"])
@login_required("student")
def cart():
    user = current_user()

    if request.method == "POST":
        action = request.form.get("action")
        cart_items = _cart()

        if action == "update":
            item_id = int(request.form["item_id"])
            new_quantity = int(request.form["quantity"])
            for ci in cart_items:
                if ci["item_id"] == item_id:
                    if new_quantity > 0:
                        ci["quantity"] = new_quantity
                    else:
                        cart_items.remove(ci)
                    break
            session["cart"] = cart_items
            session.modified = True

        elif action == "remove":
            item_id = int(request.form["item_id"])
            session["cart"] = [c for c in cart_items if c["item_id"] != item_id]
            session.modified = True

        elif action == "place_order":
            if not cart_items:
                flash("Your cart is empty.", "error")
                return redirect(url_for("student.cart"))

            total_cost = sum(c["coin_price"] * c["quantity"] for c in cart_items)

            if user.coin_balance < total_cost:
                flash("Insufficient coin balance for this order.", "error")
                return redirect(url_for("student.cart"))

            order = Order(user_id=user.id, total_coins=total_cost, status="Pending")
            for c in cart_items:
                order.items.append(OrderItem(
                    item_name=c["item_name"],
                    coin_price=c["coin_price"],
                    quantity=c["quantity"],
                ))
            user.coin_balance -= total_cost

            db.session.add(order)
            db.session.commit()

            session["cart"] = []
            session.modified = True
            flash(f"Order #{order.id} placed successfully!", "success")
            return redirect(url_for("student.track"))

    cart_items = _cart()
    total_cost = sum(c["coin_price"] * c["quantity"] for c in cart_items)
    return render_template("student/cart.html", cart=cart_items, total_cost=total_cost, user=user,
                            cart_count=len(cart_items))


@student_bp.route("/track")
@login_required("student")
def track():
    user = current_user()
    orders = user.orders.order_by(Order.timestamp.desc()).all()
    queue_by_order = {order.id: queue_info(order) for order in orders}
    return render_template("student/track.html", orders=orders, user=user, cart_count=len(_cart()),
                            queue_by_order=queue_by_order)
