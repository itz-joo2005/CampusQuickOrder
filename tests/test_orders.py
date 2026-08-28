from app.models import User, MenuItem, Order


def _make_student(db, usn="1MP23AI010", balance=50):
    user = User(usn=usn, full_name="Test", role="student", coin_balance=balance)
    user.set_password("pw1234")
    db.session.add(user)
    db.session.commit()
    return user


def _make_item(db, name="Tea", price=10, available=True):
    item = MenuItem(item_name=name, coin_price=price, availability=available)
    db.session.add(item)
    db.session.commit()
    return item


def _login(client, usn, password="pw1234"):
    return client.post("/login", data={"usn": usn, "password": password})


def test_add_to_cart_and_checkout_deducts_balance(client, db):
    _make_student(db, usn="1MP23AI010", balance=50)
    item = _make_item(db, name="Tea", price=10)
    _login(client, "1MP23AI010")

    client.post("/student/menu", data={"item_id": item.id, "quantity": 2})
    resp = client.post("/student/cart", data={"action": "place_order"}, follow_redirects=True)

    assert resp.status_code == 200
    user = User.query.filter_by(usn="1MP23AI010").first()
    assert user.coin_balance == 30  # 50 - (10*2)

    order = Order.query.filter_by(user_id=user.id).first()
    assert order is not None
    assert order.total_coins == 20
    assert order.status == "Pending"


def test_checkout_blocked_when_balance_insufficient(client, db):
    _make_student(db, usn="1MP23AI011", balance=5)
    item = _make_item(db, name="Dosa", price=25)
    _login(client, "1MP23AI011")

    client.post("/student/menu", data={"item_id": item.id, "quantity": 1})
    resp = client.post("/student/cart", data={"action": "place_order"}, follow_redirects=True)

    assert b"Insufficient coin balance" in resp.data
    user = User.query.filter_by(usn="1MP23AI011").first()
    assert user.coin_balance == 5  # unchanged
    assert Order.query.filter_by(user_id=user.id).count() == 0


def test_unavailable_item_cannot_be_added_to_cart(client, db):
    _make_student(db, usn="1MP23AI012", balance=100)
    item = _make_item(db, name="Vada Pav", price=20, available=False)
    _login(client, "1MP23AI012")

    resp = client.post("/student/menu", data={"item_id": item.id, "quantity": 1}, follow_redirects=True)
    assert b"isn" in resp.data.lower() or b"not available" in resp.data.lower() or resp.status_code == 200

    with client.session_transaction() as sess:
        assert sess.get("cart", []) == []


def test_cart_quantity_merges_for_same_item(client, db):
    _make_student(db, usn="1MP23AI013", balance=100)
    item = _make_item(db, name="Coffee", price=12)
    _login(client, "1MP23AI013")

    client.post("/student/menu", data={"item_id": item.id, "quantity": 1})
    client.post("/student/menu", data={"item_id": item.id, "quantity": 2})

    with client.session_transaction() as sess:
        cart = sess["cart"]
        assert len(cart) == 1
        assert cart[0]["quantity"] == 3
