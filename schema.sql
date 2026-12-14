-- Student Attendance, Business & Fines Database Schema (SQLite)
-- Fine rules:
--   Late (L) without valid reason   = 5,000 RWF
--   Absent (A) without valid reason = 10,000 RWF
--   With valid reason (L or A)      = 0 RWF (fine removed)
--   Present (P)                     = 0 RWF
-- Attendance Average Rule:
--   Average = round((Present + Late) / (Present + Late + Absent) * 100)
--   Paying or not paying a fine NEVER reduces or changes attendance average.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    username TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'teacher')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS students (
    id TEXT PRIMARY KEY,
    student_code TEXT DEFAULT '',
    full_name TEXT NOT NULL,
    business_name TEXT DEFAULT '',
    class_name TEXT DEFAULT '',
    phone_number TEXT DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS attendance_records (
    attendance_date TEXT NOT NULL,
    student_id TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('P', 'L', 'A')),
    has_reason INTEGER NOT NULL DEFAULT 0,
    reason_comment TEXT DEFAULT '',
    fine_amount INTEGER NOT NULL DEFAULT 0,
    is_paid INTEGER NOT NULL DEFAULT 0,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (attendance_date, student_id),
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
);

INSERT OR IGNORE INTO users (id, full_name, username, password, role)
VALUES ('u1', 'Administrator', 'admin', 'admin123', 'admin');
