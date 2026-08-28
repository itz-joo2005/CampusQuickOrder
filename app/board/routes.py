"""The Live Token Board — a public, no-login "now serving" display,
meant to be shown on a TV or monitor above the canteen counter, mirroring
the physical token boards real canteens already use. Also powers the
queue-position indicator on a student's own order tracking page.
"""
from flask import Blueprint, render_template, jsonify

from app.models import Order
from app.utils import ACTIVE_STATUSES, MINUTES_PER_ORDER_AHEAD

board_bp = Blueprint("board", __name__)


def _serialize_order(order, ready=False):
    return {"token": f"{order.id:03d}", "ready": ready}


@board_bp.route("/board")
def board():
    return render_template("board/board.html")


@board_bp.route("/api/board")
def board_api():
    preparing = (
        Order.query.filter_by(status="In Progress").order_by(Order.timestamp.asc()).all()
    )
    ready = (
        Order.query.filter_by(status="Ready for Pickup").order_by(Order.timestamp.desc()).limit(8).all()
    )
    pending_count = Order.query.filter_by(status="Pending").count()
    queue_length = pending_count + len(preparing)
    eta = queue_length * MINUTES_PER_ORDER_AHEAD

    return jsonify({
        "preparing": [_serialize_order(o) for o in preparing],
        "ready": [_serialize_order(o, ready=True) for o in ready],
        "queue_length": queue_length,
        "eta_minutes": eta,
    })
