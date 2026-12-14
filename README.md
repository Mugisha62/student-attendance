# Student Attendance & Fines Web Application

A lightweight, zero-dependency Python + SQLite web application for tracking daily student attendance, business names, excused reasons, RWF fines, fine payments, and Excel/JSON exports.

## Key Features & Business Rules
- **Role-Based Sign-In:** Select **Admin** or **Teacher** on the login page (`admin` / `admin123` default Admin account).
- **Auto-Logout Security:** Automatically signs out after **5 minutes** of inactivity.
- **Student & Business Directory:** Track Student ID, Full Name, Business Name, Class, and Phone Number.
- **Fine Rules:**
  - **Present:** `0 RWF`
  - **Late (without valid reason):** `5,000 RWF`
  - **Absent (without valid reason):** `10,000 RWF`
  - **Has valid reason (Late or Absent):** `0 RWF` (fine removed)
- **Attendance Average Rule:** Calculated as `round((Present + Late) / Total Days * 100)`. Paying or not paying a fine never reduces a student's attendance average.
- **Database & Exports:**
  - Local SQLite database (`attendance.db`) initialized automatically from `schema.sql`.
  - Inspect database records anytime with `python inspect_db.py`.
  - Export formatted `.xlsx` reports or `.json` backups.

## How to Run Locally (Python 3)
1. Extract this zip into a single folder (do not create nested duplicate folders).
2. Open a terminal in that folder and run:
   ```bash
   python server.py
   ```
3. Open `http://127.0.0.1:5000` in your browser.
4. To check the SQLite database tables and verify saved records, run:
   ```bash
   python inspect_db.py
   ```

## How to Host on GitHub Pages ($0 Static Hosting)
1. Upload `index.html` (and `README.md`, `schema.sql`, `server.py`, `inspect_db.py`) to your public GitHub repository.
2. Go to **Settings -> Pages**, choose **Deploy from a branch** (`main` / `/ (root)`), and save.
3. Use **Backup JSON** and **Restore JSON** in the app to save or transfer browser records across devices.
