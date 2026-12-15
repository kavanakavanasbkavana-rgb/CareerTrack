from flask import Flask, render_template, request, redirect
import sqlite3
from datetime import date

app = Flask(__name__)


def get_db_connection():
    conn = sqlite3.connect("careertrack.db")
    return conn


def init_db():
    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            date TEXT NOT NULL,
            status TEXT NOT NULL
        )
    """)

    columns = [
        row[1] for row in
        conn.execute("PRAGMA table_info(applications)").fetchall()
    ]

    if "follow_up_date" not in columns:
        conn.execute(
            "ALTER TABLE applications ADD COLUMN follow_up_date TEXT"
        )

    if "notes" not in columns:
        conn.execute(
            "ALTER TABLE applications ADD COLUMN notes TEXT"
        )

    conn.commit()
    conn.close()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/dashboard")
def dashboard():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM applications")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM applications WHERE status='Applied'")
    applied = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM applications WHERE status='Interview'")
    interview = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM applications WHERE status='Selected'")
    selected = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM applications WHERE status='Rejected'")
    rejected = cursor.fetchone()[0]

    conn.close()

    return render_template(
        "dashboard.html",
        total=total,
        applied=applied,
        interview=interview,
        selected=selected,
        rejected=rejected
    )


@app.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        company = request.form["company"]
        role = request.form["role"]
        application_date = request.form["date"]
        status = request.form["status"]
        follow_up_date = request.form.get("follow_up_date", "")
        notes = request.form.get("notes", "")

        conn = get_db_connection()

        conn.execute("""
            INSERT INTO applications
            (company, role, date, status, follow_up_date, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            company,
            role,
            application_date,
            status,
            follow_up_date,
            notes
        ))

        conn.commit()
        conn.close()

        return redirect("/view")

    return render_template("add.html")


@app.route("/view")
def view():
    search = request.args.get("search", "")
    status = request.args.get("status", "")

    conn = get_db_connection()
    cursor = conn.cursor()

    query = "SELECT * FROM applications WHERE 1=1"
    values = []

    if search:
        query += " AND (company LIKE ? OR role LIKE ?)"
        values.extend(["%" + search + "%", "%" + search + "%"])

    if status:
        query += " AND status = ?"
        values.append(status)

    query += " ORDER BY id DESC"

    cursor.execute(query, values)
    applications = cursor.fetchall()

    conn.close()

    return render_template(
        "view.html",
        applications=applications,
        search=search,
        status=status
    )


@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit(id):
    conn = get_db_connection()

    if request.method == "POST":
        company = request.form["company"]
        role = request.form["role"]
        application_date = request.form["date"]
        status = request.form["status"]
        follow_up_date = request.form.get("follow_up_date", "")
        notes = request.form.get("notes", "")

        conn.execute("""
            UPDATE applications
            SET company=?, role=?, date=?, status=?,
                follow_up_date=?, notes=?
            WHERE id=?
        """, (
            company,
            role,
            application_date,
            status,
            follow_up_date,
            notes,
            id
        ))

        conn.commit()
        conn.close()

        return redirect("/view")

    cursor = conn.cursor()
    cursor.execute("SELECT * FROM applications WHERE id=?", (id,))
    application = cursor.fetchone()

    conn.close()

    return render_template("edit.html", application=application)


@app.route("/delete/<int:id>")
def delete(id):
    conn = get_db_connection()

    conn.execute(
        "DELETE FROM applications WHERE id=?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect("/view")


@app.route("/reminders")
def reminders():
    today = date.today().isoformat()

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM applications
        WHERE follow_up_date IS NOT NULL
        AND follow_up_date != ''
        ORDER BY follow_up_date ASC
    """)

    applications = cursor.fetchall()
    conn.close()

    overdue_count = sum(
        1 for row in applications
        if row[5] and row[5] < today
    )

    today_count = sum(
        1 for row in applications
        if row[5] == today
    )

    upcoming_count = sum(
        1 for row in applications
        if row[5] and row[5] > today
    )

    return render_template(
        "reminders.html",
        applications=applications,
        today=today,
        overdue_count=overdue_count,
        today_count=today_count,
        upcoming_count=upcoming_count
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True)