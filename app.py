import os
import io
import pandas as pd
from flask import Flask, render_template, request, redirect, url_for, session, send_file, flash
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from database import (
    init_db, add_admin_if_missing, add_villager, delete_villager, get_villagers,
    get_alerts, list_areas, log_alert, stats_villagers_by_area,
    get_numbers_for_areas, get_all_numbers, count_villagers_in_areas
)
from twilio_sender import send_many

load_dotenv()
app = Flask(__name__, static_url_path="/static")
app.secret_key = os.getenv("SECRET_KEY", "change_me")

# Default admin (change password after first login)
DEFAULT_ADMIN_USER = "admin"
DEFAULT_ADMIN_PASS = "admin123"

# Initialize DB and admin
init_db()
add_admin_if_missing(DEFAULT_ADMIN_USER, generate_password_hash(DEFAULT_ADMIN_PASS))

# googletrans/httpx may fail to import on newer Python (eg. 3.13) because
# stdlib modules like `cgi` were removed. Do lazy import at send time so the
# app can still start even if translation libs are unavailable.
translator = None
DEFAULT_EMERGENCY_HI = os.getenv("DEFAULT_EMERGENCY_HI",
                                 "आपातकालीन सूचना: कृपया पीने का पानी उबालें और स्वच्छ पात्र में रखें।")
DEFAULT_NORMAL_HI = os.getenv("DEFAULT_NORMAL_HI",
                              "कृपया पीने का पानी उबालें और साफ बर्तन में संग्रह करें।")

def login_required(f):
    from functools import wraps
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("user"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper

@app.route("/login", methods=["GET","POST"])
def login():
    from database import connect
    if request.method == "POST":
        username = request.form.get("username","").strip()
        password = request.form.get("password","").strip()
        with connect() as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, password_hash FROM users WHERE username=?", (username,))
            row = cur.fetchone()
        if row and check_password_hash(row[1], password):
            session["user"] = username
            return redirect(url_for("dashboard"))
        flash("Invalid credentials")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
@login_required
def dashboard():
    villagers = get_villagers()
    alerts = get_alerts()
    areas = list_areas()
    # chart data
    area_stats = stats_villagers_by_area()
    chart_labels = [a if a else "Unknown" for a,_ in area_stats]
    chart_values = [c for _,c in area_stats]
    return render_template("index.html",
                           villagers=villagers,
                           alerts=alerts,
                           areas=areas,
                           chart_labels=chart_labels,
                           chart_values=chart_values)

@app.route("/villager/add", methods=["POST"])
@login_required
def villager_add():
    name = request.form.get("name","").strip()
    phone = request.form.get("phone","").strip()
    area = request.form.get("area","").strip()
    if not name or not phone:
        flash("Name and phone are required")
        return redirect(url_for("dashboard"))
    add_villager(name, phone, area or "")
    return redirect(url_for("dashboard"))

@app.route("/villager/delete", methods=["POST"])
@login_required
def villager_delete():
    vid = request.form.get("villager_id")
    try:
        delete_villager(int(vid))
    except:
        pass
    return redirect(url_for("dashboard"))

@app.route("/upload", methods=["POST"])
@login_required
def upload():
    file = request.files.get("file")
    if not file:
        flash("No file uploaded")
        return redirect(url_for("dashboard"))
    try:
        if file.filename.lower().endswith(".csv"):
            df = pd.read_csv(file)
        else:
            df = pd.read_excel(file)
        # expected columns: name, phone, area
        for _, row in df.iterrows():
            n = str(row.get("name","")).strip()
            p = str(row.get("phone","")).strip()
            a = str(row.get("area","")).strip()
            if n and p:
                add_villager(n, p, a)
        flash("Upload successful")
    except Exception as e:
        flash(f"Upload failed: {e}")
    return redirect(url_for("dashboard"))

@app.route("/download-template")
@login_required
def download_template():
    # Provide a simple CSV template
    csv = "name,phone,area\nRaju,+9198XXXXXXXX,Street 1\nSunita,+9199XXXXXXXX,Street 2\n"
    return send_file(io.BytesIO(csv.encode("utf-8")),
                     mimetype="text/csv",
                     as_attachment=True,
                     download_name="villagers_template.csv")

@app.route("/send", methods=["POST"])
@login_required
def send():
    msg_en = request.form.get("message_en","").strip()
    to_areas = request.form.getlist("areas")
    use_hindi = request.form.get("use_hindi") == "on"
    emergency = request.form.get("emergency") == "on"

    if emergency:
        msg_hi = DEFAULT_EMERGENCY_HI
        if not msg_en:
            msg_en = "EMERGENCY: Please boil drinking water and use clean storage immediately."
    else:
        if use_hindi:
            try:
                # Lazy import translator to avoid top-level import errors
                from googletrans import Translator as _Translator
                _tr = _Translator()
                msg_hi = _tr.translate(msg_en, src="en", dest="hi").text
            except Exception:
                # If translation package or network fails, fall back to default.
                msg_hi = DEFAULT_NORMAL_HI
        else:
            msg_hi = ""

    # recipients
    if to_areas:
        numbers = get_numbers_for_areas(to_areas)
        areas_str = ", ".join(to_areas)
    else:
        numbers = get_all_numbers()
        areas_str = "ALL"

    # Choose message: If Hindi selected, send the Hindi text; else English
    body = msg_hi if use_hindi or emergency else msg_en

    if not body:
        flash("Message cannot be empty")
        return redirect(url_for("dashboard"))

    sent = send_many(numbers, body)
    log_alert(msg_en, msg_hi, areas_str, sent)
    flash(f"Sent {sent}/{len(numbers)} messages.")
    return redirect(url_for("dashboard"))

if __name__ == "__main__":
    app.run(debug=True)
