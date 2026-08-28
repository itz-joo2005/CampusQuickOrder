# 🍽️ CampusQuickOrder

A Flask web app for college canteen pre-ordering with a coin-based payment system and a **live Token Board** — a public "now serving" display styled after the physical token boards real canteens already use.

## Standout feature: the Live Token Board

Real canteens run on physical tokens: you get a coupon, and a board above the counter calls out "now serving #14." This app has a digital equivalent at **`/board`** — a public, no-login page meant to be shown on a TV or monitor above the counter. It auto-refreshes every few seconds via polling and shows:

- Which token numbers are **ready for pickup** (glowing tiles)
- Which token numbers are **being prepared**
- The current **queue length and estimated wait**

Students also see their own **queue position and ETA** on their order-tracking page ("Token #4 — 2 orders ahead, ~6 min"), turning "refresh and hope" into a live status system. This is the feature that separates the app from a generic CRUD ordering form — it's designed around how the physical canteen counter actually works.

## Tech stack

- **Backend:** Flask 3, application-factory pattern, blueprints (`auth`, `student`, `staff`, `board`)
- **Database:** SQLite via SQLAlchemy ORM (swappable for Postgres/MySQL by changing `DATABASE_URL`)
- **Auth:** Session-based, passwords hashed with Werkzeug's PBKDF2 (`generate_password_hash`/`check_password_hash`)
- **Forms/CSRF:** Flask-WTF
- **Templates:** Jinja2, no inline HTML strings in Python
- **Design system:** Custom "token counter" visual identity — perforated ticket-stub cards, a steel-counter teal + turmeric-yellow palette, Space Grotesk for headers and IBM Plex Mono for order numbers/receipts (see Design below)
- **Testing:** pytest, 8 tests covering auth, USN normalization, and order/balance logic
- **Deployment:** Dockerfile + docker-compose, served with gunicorn

## Design

The UI is built around the physical artifacts of a real canteen counter rather than generic dashboard styling:

- **Ticket-stub cards** (`.ticket`) — a perforated tear-line divider (dashed border + circular notches) separates a card's main content from its "stub," mirroring a physical coupon
- **Palette** — deep steel-counter teal (`#163c36`) as the primary surface, turmeric/marigold yellow (`#f2b705`) as the token/CTA accent, warm ticket-paper cream (`#fbf3e4`) for card surfaces, chutney red (`#d64933`) for alerts
- **Type system** — Space Grotesk (display/headers), IBM Plex Mono (order numbers, coin balances, timestamps — anything that reads like a register printout), Work Sans (body text)
- **The Token Board** (`/board`) is the signature screen: large glowing tiles for ready orders, a dark cinema/departure-board feel, built to be legible from across a room on a mounted TV

## Architecture

```
config.py              # env-driven config (dev / testing / prod)
run.py                 # entry point
app/
  __init__.py           # application factory, blueprint registration, DB init
  extensions.py          # shared db / csrf singletons
  models.py              # User, MenuItem, Order, OrderItem
  seed.py                # anonymized demo data, seeded once on first run
  utils.py               # login_required decorator, current_user()
  auth/routes.py         # signup, login, logout
  student/routes.py      # dashboard, menu, cart, order tracking (+ queue position)
  staff/routes.py        # order queue, coin top-up, menu management
  board/routes.py        # public live Token Board + its polling JSON API
  templates/             # Jinja2 templates, one base.html + per-page views
  static/css/style.css   # shared styling
tests/                   # pytest suite (auth + order/balance logic)
```

Each blueprint owns its own routes and templates subfolder, so the auth, student, and staff surfaces can be reasoned about (and extended) independently.

## Getting started

### Local (Python)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env             # then edit SECRET_KEY to a random string
export $(cat .env | xargs)       # or use python-dotenv / your shell's env loading

python run.py
```

Visit `http://localhost:5000`. The database is created automatically on first run at `instance/campus_quick_order.db`, seeded with two demo accounts (see below).

### Docker

```bash
docker compose up --build
```

This builds the image, runs it behind gunicorn, and persists the SQLite file in a named volume so data survives restarts.

### Running tests

```bash
pytest -v
```

## Demo accounts

| Role    | USN          | Password    | Notes                    |
|---------|--------------|-------------|---------------------------|
| Staff   | `STAFF`      | `admin123`  | Order queue, top-ups, menu management |
| Student | `1MS21CS001` | `student123`| Starts with 100 coins     |

These are fake seed accounts — no real names/emails are stored in this repo. New students can also sign up directly and receive 100 starting coins.

## Design decisions

**Coin system.** 1 coin = ₹1, tracked as a simple integer balance on the `User` model. This keeps the payment flow demoable without touching a real payment gateway, while still exercising the same logic (balance checks, atomic deduction on checkout, top-ups) a real wallet system would need.

**Why SQLite over JSON files.** The original prototype used JSON files as a database, which meant every request did a full read-modify-write with no locking — two students checking out at the same moment could corrupt each other's writes. Moving to SQLAlchemy models gives transactional writes and makes the schema explicit, while still requiring zero external services to run.

**USN normalization.** USNs are uppercased and validated (`^[A-Za-z0-9]{3,20}$`) on both signup and login so `1mp23ai036` and `1MP23AI036` are always treated as the same account — a bug that existed in the original dataset.

**Session-based cart.** The cart itself stays in the Flask session (not a DB table) since it's ephemeral, per-browser-session state that's cleared on checkout — this avoids an extra table for data that doesn't need to persist.

## Possible next steps

- Real-time order status via WebSockets/SSE instead of manual refresh
- Staff analytics view (revenue by day, most-ordered items)
- Flask-Login for more robust session/auth management
- Postgres in production via `DATABASE_URL`
- Rate limiting on `/login` to slow down credential stuffing
