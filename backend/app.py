import os
import smtplib
from email.message import EmailMessage
from flask import Flask, request, jsonify, g
from flask_cors import CORS
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity

# ---------- APP SETUP ----------
app = Flask(__name__)
CORS(app)

# JWT setup - use an env var in production
app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET_KEY', 'dev-secret')
if app.config['JWT_SECRET_KEY'] == 'dev-secret':
    print("WARNING: Using default JWT secret. Set JWT_SECRET_KEY in environment for production.")
jwt = JWTManager(app)

# ---------- EMAIL CONFIG ----------
# It's better to store credentials in environment variables. These fall back to
# the values you already had for convenience while developing.
EMAIL = os.environ.get("EMAIL_ADDRESS")
PASSWORD = os.environ.get("EMAIL_PASSWORD")

if not EMAIL or not PASSWORD:
    print("WARNING: EMAIL_ADDRESS or EMAIL_PASSWORD not set. Email sending will not work until these are configured as environment variables.")

# ---------- DATABASE ----------
def get_db():
    """Return a per-request SQLite connection stored on flask.g.

    Using a connection per request and closing it on teardown avoids leaking
    connections and reduces "database is locked" errors. We also set a
    timeout so brief transient locks will wait instead of failing immediately.
    """
    if 'db' not in g:
        here = os.path.dirname(__file__)
        db_path = os.path.join(here, "database.db")
        # timeout (seconds) helps when the DB is briefly locked by another
        # connection. detect_types is optional but kept for robustness.
        conn = sqlite3.connect(db_path, timeout=10, detect_types=sqlite3.PARSE_DECLTYPES)
        conn.row_factory = sqlite3.Row
        g.db = conn

    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop('db', None)
    if db is not None:
        try:
            db.close()
        except Exception:
            pass

def init_db():
    # Initialize the database file directly (don't use get_db/g here because
    # get_db uses flask.g which requires an application context). This allows
    # init_db() to run at import time during startup.
    here = os.path.dirname(__file__)
    db_path = os.path.join(here, "database.db")
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE,
        password TEXT
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        amount REAL,
        category TEXT,
        date TEXT
    )
    """)
    conn.commit()
    conn.close()

init_db()

# ---------- SEND EMAIL FUNCTION ----------
def send_email(to_email, subject, body):
    try:
        print("Sending email to:", to_email)

        msg = EmailMessage()
        msg["From"] = EMAIL
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(body)

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            # enable debug output to stdout — this prints the SMTP conversation
            server.set_debuglevel(1)
            server.login(EMAIL, PASSWORD)
            server.send_message(msg)

        print("✅ Email sent successfully")
        return True, None

    except Exception as e:
        print("❌ Email failed:", e)
        return False, str(e)


# ---------- SMS (email-to-SMS) SUPPORT ----------
# Many carriers provide an email-to-SMS gateway. If you have the user's phone
# number and carrier, you can send an SMS by sending an email to
# <number>@<gateway>. This is simple and requires no third-party service,
# but it's unreliable compared to a proper SMS API (Twilio, Vonage, etc.).

CARRIER_GATEWAYS = {
    # US carriers (examples)
    "verizon": "vtext.com",
    "att": "txt.att.net",
    "tmobile": "tmomail.net",
    "sprint": "messaging.sprintpcs.com",
    # Add other carriers / countries as needed
}

def send_sms_via_email(phone_number, carrier_key, message):
    """Send an SMS by emailing the carrier gateway. Returns True on success."""
    try:
        gateway = CARRIER_GATEWAYS.get(carrier_key.lower()) if carrier_key else None
        if not gateway:
            print(f"No gateway for carrier: {carrier_key}")
            return False

        to_address = f"{phone_number}@{gateway}"
        # Re-use the same send_email function — carriers accept short plain text.
        send_email(to_address, "", message)
        print("✅ SMS (via email gateway) sent to", phone_number)
        return True

    except Exception as e:
        print("❌ SMS via email failed:", e)
        return False

# Alternative: Use Twilio for reliable SMS. Example (uncomment and pip install twilio):
# from twilio.rest import Client
# TWILIO_SID = os.environ.get('TWILIO_SID')
# TWILIO_TOKEN = os.environ.get('TWILIO_TOKEN')
# TWILIO_FROM = os.environ.get('TWILIO_FROM')
# def send_sms_twilio(to, body):
#     client = Client(TWILIO_SID, TWILIO_TOKEN)
#     msg = client.messages.create(body=body, from_=TWILIO_FROM, to=to)
#     return msg.sid

# ---------- SIGNUP ----------
@app.route("/signup", methods=["POST"])
def signup():
    data = request.json
    email = data.get("email")
    password = data.get("password")
    phone = data.get("phone")         # optional: phone number string, e.g. "1234567890"
    carrier = data.get("carrier")     # optional: carrier key like "verizon", "att"

    try:
        db = get_db()
        # store a hashed password, do not persist plaintext
        pwd_hash = generate_password_hash(password)
        db.execute("INSERT INTO users(email,password) VALUES (?,?)", (email, pwd_hash))
        db.commit()
        # connection will be closed by teardown
        send_email(email, "Welcome to Expense Tracker 🎉",
                   "Hi!\n\nThank you for signing up for Expense Tracker.\nEnjoy tracking your expenses!\n\nRegards,\nExpense Tracker Team")

        # send an SMS notification if phone+carrier provided
        if phone and carrier:
            sms_body = "Welcome to Expense Tracker! Your signup was successful."
            send_sms_via_email(phone, carrier, sms_body)

        return jsonify({"message": "Signup successful"}), 200

    except sqlite3.IntegrityError:
        return jsonify({"message": "User already exists"}), 400

# ---------- LOGIN ----------
@app.route("/login", methods=["POST"])
def login():
    data = request.json
    email = data.get("email")
    password = data.get("password")
    phone = data.get("phone")
    carrier = data.get("carrier")

    db = get_db()
    user = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()

    if user and check_password_hash(user['password'], password):
        # valid credentials; issue JWT access token containing the user id as identity
        access_token = create_access_token(identity=user['id'])
        send_email(email, "Login Successful ✅",
                   "Hi!\n\nYou have successfully logged in to Expense Tracker.\n\nRegards,\nExpense Tracker Team")
        # Also notify by SMS if phone+carrier provided
        if phone and carrier:
            sms_body = "Login successful to Expense Tracker. If this wasn't you, please secure your account."
            send_sms_via_email(phone, carrier, sms_body)
        return jsonify({"message": "Login successful", "user_id": user['id'], "access_token": access_token}), 200

    return jsonify({"message": "Invalid credentials"}), 401

# ---------- ADD EXPENSE ----------
@app.route("/expense", methods=["POST"])
@jwt_required()
def add_expense():
    data = request.json
    db = get_db()
    user_id = get_jwt_identity()
    cur = db.execute("""
        INSERT INTO expenses(user_id, amount, category, date)
        VALUES (?,?,?,?)
    """, (user_id, data["amount"], data["category"], data["date"]))
    db.commit()
    expense_id = cur.lastrowid
    return jsonify({"message": "Expense added", "expense_id": expense_id}), 200

# ---------- GET EXPENSES ----------
@app.route("/expenses/<int:user_id>")
@jwt_required()
def get_expenses(user_id):
    # ensure token identity matches requested user_id
    identity = get_jwt_identity()
    if int(identity) != int(user_id):
        return jsonify({'message': 'Not authorized'}), 403

    db = get_db()
    rows = db.execute("SELECT * FROM expenses WHERE user_id=?", (user_id,)).fetchall()
    expenses = [dict(row) for row in rows]
    return jsonify(expenses)


# Update an expense
@app.route('/expense/<int:expense_id>', methods=['PUT'])
@jwt_required()
def update_expense(expense_id):
    data = request.json
    amount = data.get('amount')
    category = data.get('category')
    date = data.get('date')

    db = get_db()
    # ensure the expense belongs to the user
    cur = db.execute('SELECT user_id FROM expenses WHERE id=?', (expense_id,)).fetchone()
    if not cur:
        return jsonify({'message': 'Expense not found'}), 404
    if int(cur['user_id']) != int(get_jwt_identity()):
        return jsonify({'message': 'Not authorized'}), 403

    db.execute('UPDATE expenses SET amount=?, category=?, date=? WHERE id=?', (amount, category, date, expense_id))
    db.commit()
    return jsonify({'message': 'Expense updated'}), 200


# Delete an expense
@app.route('/expense/<int:expense_id>', methods=['DELETE'])
@jwt_required()
def delete_expense(expense_id):
    db = get_db()
    cur = db.execute('SELECT user_id FROM expenses WHERE id=?', (expense_id,)).fetchone()
    if not cur:
        return jsonify({'message': 'Expense not found'}), 404
    if int(cur['user_id']) != int(get_jwt_identity()):
        return jsonify({'message': 'Not authorized'}), 403

    db.execute('DELETE FROM expenses WHERE id=?', (expense_id,))
    db.commit()
    return jsonify({'message': 'Expense deleted'}), 200


# ---------- SYNC ENDPOINT ----------
@app.route('/sync', methods=['POST'])
@jwt_required()
def sync_expenses():
    """Accepts a payload { expenses: [ {id: 'local-..', amount, category, date}, ... ] }
    Inserts any local-only expenses into the DB and returns a mapping of local_id -> server_id
    """
    payload = request.json or {}
    items = payload.get('expenses', []) or []
    user_id = get_jwt_identity()
    db = get_db()
    mapping = {}

    for it in items:
        local_id = it.get('id')
        # only insert items that don't have a numeric server id
        if not local_id or str(local_id).startswith('local-'):
            cur = db.execute('INSERT INTO expenses(user_id, amount, category, date) VALUES (?,?,?,?)',
                             (user_id, it.get('amount'), it.get('category'), it.get('date')))
            db.commit()
            server_id = cur.lastrowid
            if local_id:
                mapping[local_id] = server_id

    return jsonify({'mapping': mapping}), 200

# ---------- TEST EMAIL ----------
@app.route("/test-email")
def test_email():
    # Accept optional ?to= parameter so you can test other addresses
    to = request.args.get('to') or EMAIL
    success, error = send_email(to, "Test Email", "If you see this, email works!")
    if success:
        return jsonify({"success": True, "message": f"Test email sent to {to}"}), 200
    else:
        return jsonify({"success": False, "error": error}), 500

# ---------- RUN SERVER ----------
if __name__ == "__main__":
    print("🔥 Starting Expense Tracker Backend...")
    # Use PORT env var when deployed (Render sets $PORT). Bind to 0.0.0.0
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() in ("1", "true", "yes")
    app.run(host="0.0.0.0", port=port, debug=debug)
from flask_cors import CORS
CORS(app)
