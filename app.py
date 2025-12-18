from flask import Flask, render_template, request, redirect, flash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "secret123"

# -------------------------------------------------
# DATABASE CONNECTION
# -------------------------------------------------
def get_db():
    return sqlite3.connect("database.db")


# -------------------------------------------------
# CREATE TABLES (AUTO RUN)
# -------------------------------------------------
def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS event (
        event_id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        start_time TEXT,
        end_time TEXT,
        description TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS resource (
        resource_id INTEGER PRIMARY KEY AUTOINCREMENT,
        resource_name TEXT,
        resource_type TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS allocation (
        allocation_id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id INTEGER,
        resource_id INTEGER
    )
    """)

    conn.commit()
    conn.close()


# -------------------------------------------------
# HOME PAGE
# -------------------------------------------------
@app.route("/")
def index():
    conn = get_db()
    cur = conn.cursor()

    events = cur.execute("SELECT * FROM event").fetchall()
    resources = cur.execute("SELECT * FROM resource").fetchall()

    conn.close()
    return render_template("index.html", events=events, resources=resources)


# -------------------------------------------------
# ADD EVENT
# -------------------------------------------------
@app.route("/add_event", methods=["GET", "POST"])
def add_event():
    if request.method == "POST":
        title = request.form["title"]
        start = request.form["start"]
        end = request.form["end"]
        desc = request.form["desc"]

        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO event VALUES (NULL, ?, ?, ?, ?)",
            (title, start, end, desc)
        )
        conn.commit()
        conn.close()

        flash("✅ Event added successfully")
        return redirect("/")

    return render_template("add_event.html")


# -------------------------------------------------
# ADD RESOURCE
# -------------------------------------------------
@app.route("/add_resource", methods=["GET", "POST"])
def add_resource():
    if request.method == "POST":
        name = request.form["name"]
        rtype = request.form["type"]

        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO resource VALUES (NULL, ?, ?)",
            (name, rtype)
        )
        conn.commit()
        conn.close()

        flash("✅ Resource added successfully")
        return redirect("/")

    return render_template("add_resource.html")


# -------------------------------------------------
# ALLOCATE RESOURCE WITH CONFLICT CHECK
# -------------------------------------------------
@app.route("/allocate", methods=["GET", "POST"])
def allocate():
    conn = get_db()
    cur = conn.cursor()

    events = cur.execute("SELECT * FROM event").fetchall()
    resources = cur.execute("SELECT * FROM resource").fetchall()

    if request.method == "POST":
        event_id = request.form["event"]
        resource_id = request.form["resource"]

        # Get new event time
        new_event = cur.execute(
            "SELECT start_time, end_time FROM event WHERE event_id=?",
            (event_id,)
        ).fetchone()

        try:
            new_start = datetime.fromisoformat(new_event[0])
            new_end = datetime.fromisoformat(new_event[1])
        except ValueError:
            flash("❌ Invalid date format. Please re-create the event.")
            conn.close()
            return redirect("/allocate")

        # Get existing allocations for this resource
        existing = cur.execute("""
            SELECT e.start_time, e.end_time
            FROM allocation a
            JOIN event e ON a.event_id = e.event_id
            WHERE a.resource_id = ?
        """, (resource_id,)).fetchall()

        # Conflict detection
        for e in existing:
            try:
                start = datetime.fromisoformat(e[0])
                end = datetime.fromisoformat(e[1])
            except ValueError:
                continue

            if new_start < end and new_end > start:
                flash("❌ Resource conflict detected!")
                conn.close()
                return redirect("/allocate")

        # No conflict → allocate
        cur.execute(
            "INSERT INTO allocation VALUES (NULL, ?, ?)",
            (event_id, resource_id)
        )
        conn.commit()
        conn.close()

        flash("✅ Resource allocated successfully")
        return redirect("/")

    conn.close()
    return render_template(
        "allocate.html",
        events=events,
        resources=resources
    )


# -------------------------------------------------
# RUN APPLICATION
# -------------------------------------------------
if __name__ == "__main__":
    init_db()
    app.run(debug=True)
