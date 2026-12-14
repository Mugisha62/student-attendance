import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "attendance.db")


def main():
    if not os.path.exists(DB_PATH):
        print(f"Database not found at {DB_PATH}. Run `python server.py` first.")
        return

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    tables = [r["name"] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    print("Database:", DB_PATH)
    print("Tables:", tables)
    if not tables:
        print("Database has no tables yet. Run `python server.py` once to initialize schema.sql.")
        conn.close()
        return

    print()
    for t in ["users", "students", "attendance_records"]:
        rows = conn.execute(f"SELECT * FROM {t}").fetchall()
        print(f"=== {t.upper()} ({len(rows)} row(s)) ===")
        if not rows:
            print("  (empty)")
        else:
            for r in rows:
                print(" ", dict(r))
        print()

    print("=== SUMMARY & AVERAGE VERIFICATION ===")
    students = conn.execute("SELECT * FROM students ORDER BY full_name ASC").fetchall()
    recs = conn.execute("SELECT * FROM attendance_records").fetchall()
    for s in students:
        sr = [r for r in recs if r["student_id"] == s["id"]]
        p = sum(1 for r in sr if r["status"] == "P")
        l = sum(1 for r in sr if r["status"] == "L")
        a = sum(1 for r in sr if r["status"] == "A")
        tot_days = p + l + a
        avg = round((p + l) / tot_days * 100) if tot_days else 0
        tot_fines = sum(r["fine_amount"] for r in sr)
        paid = sum(r["fine_amount"] for r in sr if r["is_paid"])
        unpaid = sum(r["fine_amount"] for r in sr if not r["is_paid"])
        print(
            f"  {s['full_name']} | Business: {s['business_name'] or '-'} | "
            f"Present:{p} Late:{l} Absent:{a} | Average:{avg}% | "
            f"Total Fines:{tot_fines:,} RWF (Paid:{paid:,} RWF, Unpaid:{unpaid:,} RWF)"
        )
    conn.close()


if __name__ == "__main__":
    main()
