from app.models import User


def test_signup_creates_hashed_password(client, db):
    resp = client.post("/signup", data={
        "full_name": "Test Student",
        "usn": "1mp23cs099",
        "email": "test@example.edu",
        "password": "secret123",
    }, follow_redirects=True)

    assert resp.status_code == 200
    user = User.query.filter_by(usn="1MP23CS099").first()
    assert user is not None
    assert user.password_hash != "secret123"
    assert user.check_password("secret123")
    assert user.coin_balance == 100


def test_signup_normalizes_usn_case(client, db):
    client.post("/signup", data={
        "full_name": "A", "usn": "1mp23ai036", "email": "a@x.com", "password": "abcd",
    })
    # attempting to sign up again with different case should be rejected as a duplicate
    resp = client.post("/signup", data={
        "full_name": "B", "usn": "1MP23AI036", "email": "b@x.com", "password": "wxyz",
    })
    assert b"already exists" in resp.data
    assert User.query.filter_by(usn="1MP23AI036").count() == 1


def test_login_rejects_wrong_password(client, db):
    client.post("/signup", data={
        "full_name": "A", "usn": "1MP23AI001", "email": "a@x.com", "password": "correct",
    })
    resp = client.post("/login", data={"usn": "1MP23AI001", "password": "wrong"})
    assert b"Invalid USN or password" in resp.data


def test_login_succeeds_and_redirects_student(client, db):
    client.post("/signup", data={
        "full_name": "A", "usn": "1MP23AI002", "email": "a@x.com", "password": "correct",
    })
    with client.session_transaction() as sess:
        sess.clear()
    resp = client.post("/login", data={"usn": "1MP23AI002", "password": "correct"})
    assert resp.status_code == 302
    assert "/student/dashboard" in resp.headers["Location"]
