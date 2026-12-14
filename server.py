import json
import os
import sqlite3
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
DB_PATH = os.path.join(BASE_DIR, "attendance.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")

FINE_LATE = 5000
FINE_ABSENT = 10000


def calculate_fine(status: str, has_reason: bool) -> int:
    if has_reason:
        return 0
    if status == "L":
        return FINE_LATE
    if status == "A":
        return FINE_ABSENT
    return 0


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        sql = f.read()
    conn = get_db()
    conn.executescript(sql)
    cols = [r["name"] for r in conn.execute("PRAGMA table_info(students)").fetchall()]
    if "business_name" not in cols:
        conn.execute("ALTER TABLE students ADD COLUMN business_name TEXT DEFAULT ''")
    conn.commit()
    conn.close()


class AttendanceHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=STATIC_DIR, **kwargs)

    def send_json(self, payload, status=200):
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        if not length:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/state":
            conn = get_db()
            students = [
                dict(r)
                for r in conn.execute(
                    "SELECT id, student_code AS sid, full_name AS name, business_name AS biz, "
                    "class_name AS cls, phone_number AS phone FROM students ORDER BY full_name ASC"
                ).fetchall()
            ]
            users = [
                dict(r)
                for r in conn.execute(
                    "SELECT id, full_name AS name, username AS u, role FROM users ORDER BY full_name ASC"
                ).fetchall()
            ]
            recs = conn.execute("SELECT * FROM attendance_records").fetchall()
            conn.close()

            rec, paid, ex, note = {}, {}, {}, {}
            for r in recs:
                dt, sid = r["attendance_date"], r["student_id"]
                rec.setdefault(dt, {})[sid] = r["status"]
                key = dt + sid
                ex[key] = bool(r["has_reason"])
                note[key] = r["reason_comment"] or ""
                paid[key] = bool(r["is_paid"])

            return self.send_json({"students": students, "users": users, "rec": rec, "paid": paid, "ex": ex, "note": note})

        if path == "/" or path == "":
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        b = self.read_json()

        if path == "/api/login":
            username = b.get("u", "").strip()
            password = b.get("p", "")
            role = b.get("role", "").strip().lower()
            conn = get_db()
            if role:
                user = conn.execute(
                    "SELECT id, full_name AS name, username AS u, role FROM users WHERE username = ? AND password = ? AND role = ?",
                    (username, password, role),
                ).fetchone()
            else:
                user = conn.execute(
                    "SELECT id, full_name AS name, username AS u, role FROM users WHERE username = ? AND password = ?",
                    (username, password),
                ).fetchone()
            conn.close()
            if not user:
                return self.send_json({"error": "Invalid role, username, or password."}, 401)
            return self.send_json(dict(user))

        if path == "/api/students":
            conn = get_db()
            conn.execute(
                "INSERT INTO students (id, student_code, full_name, business_name, class_name, phone_number) "
                "VALUES (?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(id) DO UPDATE SET "
                "student_code = excluded.student_code, "
                "full_name = excluded.full_name, "
                "business_name = excluded.business_name, "
                "class_name = excluded.class_name, "
                "phone_number = excluded.phone_number",
                (b["id"], b.get("sid", ""), b["name"], b.get("biz", ""), b.get("cls", ""), b.get("phone", "")),
            )
            conn.commit()
            conn.close()
            return self.send_json({"ok": True})

        if path == "/api/attendance":
            dt = b["date"]
            sid = b["student_id"]
            status = b.get("status")
            conn = get_db()
            if not status:
                conn.execute("DELETE FROM attendance_records WHERE attendance_date = ? AND student_id = ?", (dt, sid))
            else:
                has_reason = bool(b.get("has_reason", False))
                reason_comment = b.get("reason_comment", "")
                is_paid = bool(b.get("is_paid", False))
                fine = calculate_fine(status, has_reason)
                conn.execute(
                    "INSERT INTO attendance_records (attendance_date, student_id, status, has_reason, reason_comment, fine_amount, is_paid) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?) "
                    "ON CONFLICT(attendance_date, student_id) DO UPDATE SET "
                    "status = excluded.status, "
                    "has_reason = excluded.has_reason, "
                    "reason_comment = excluded.reason_comment, "
                    "fine_amount = excluded.fine_amount, "
                    "is_paid = excluded.is_paid, "
                    "updated_at = CURRENT_TIMESTAMP",
                    (dt, sid, status, int(has_reason), reason_comment, fine, int(is_paid)),
                )
            conn.commit()
            conn.close()
            return self.send_json({"ok": True})

        if path == "/api/users":
            conn = get_db()
            if conn.execute("SELECT 1 FROM users WHERE username = ?", (b["u"],)).fetchone():
                conn.close()
                return self.send_json({"error": "That username is already in use."}, 400)
            conn.execute(
                "INSERT INTO users (id, full_name, username, password, role) VALUES (?, ?, ?, ?, ?)",
                (b["id"], b["name"], b["u"], b["p"], b["role"]),
            )
            conn.commit()
            conn.close()
            return self.send_json({"ok": True})

        return self.send_json({"error": "Not found"}, 404)

    def do_PATCH(self):
        path = urlparse(self.path).path
        b = self.read_json()
        if path.startswith("/api/users/") and path.endswith("/password"):
            uid = unquote(path[len("/api/users/") : -len("/password")])
            conn = get_db()
            conn.execute("UPDATE users SET password = ? WHERE id = ?", (b["p"], uid))
            conn.commit()
            conn.close()
            return self.send_json({"ok": True})
        return self.send_json({"error": "Not found"}, 404)

    def do_DELETE(self):
        path = urlparse(self.path).path
        if path.startswith("/api/students/"):
            sid = unquote(path[len("/api/students/") :])
            conn = get_db()
            conn.execute("DELETE FROM students WHERE id = ?", (sid,))
            conn.commit()
            conn.close()
            return self.send_json({"ok": True})

        if path.startswith("/api/users/"):
            uid = unquote(path[len("/api/users/") :])
            conn = get_db()
            conn.execute("DELETE FROM users WHERE id = ?", (uid,))
            conn.commit()
            conn.close()
            return self.send_json({"ok": True})

        return self.send_json({"error": "Not found"}, 404)


if __name__ == "__main__":
    init_db()
    host = "0.0.0.0"
    port = 5000
    print("====================================================")
    print("Student Attendance & Fines Server Started")
    print("Database file:", DB_PATH)
    print(f"Open on PC: http://127.0.0.1:{port}")
    print("====================================================")
    server = ThreadingHTTPServer((host, port), AttendanceHandler)
    server.serve_forever()
