# GTTI 47NB SGD — College Attendance & Records Management System

A complete web-based system for **GTTI 47NB SGD** to manage students, teachers,
staff, daily attendance (trade-wise), and yearly fee tracking across 6 trades:

- Electronics Application
- Electrician
- Welding
- HVACR
- Mechanical Draftsman
- Civil Draftsman

Each trade runs **2 shifts**:
- **Morning** → 2-year diploma → fee paid **twice** (Year 1 + Year 2)
- **Evening** → 1-year diploma → fee paid **once**

The system automatically creates the correct number of yearly fee records for
every student at admission time, and flags a fee as **Due** the moment its
due date arrives (Year 2 fee auto-flags one year after admission for Morning
students) — but staff can also mark it paid early via a checkbox at any time.

---

## 1. Default Login

| Field    | Value                  |
|----------|------------------------|
| Username | `gtti_admin`           |
| Password | `gtti@attendance2026`  |

You can change these later directly in the `admins` table (use
`werkzeug.security.generate_password_hash` to create a new hash), or add a
"change password" feature yourself later.

---

## 2. Tech Stack

- **Backend:** Python (Flask)
- **Database:** MySQL / MariaDB (works with XAMPP's MySQL out of the box)
- **Frontend:** HTML, CSS, Bootstrap 5, Bootstrap Icons, vanilla JS, Chart.js
- **Excel export:** openpyxl
- **Production server:** waitress (used both for local desktop mode and can
  be used on PythonAnywhere-style hosts)

---

## 3. Project Structure

```
gtti/
├── app.py                 # Main Flask app (routes are split into blueprints/)
├── wsgi.py                # Entry point for PythonAnywhere deployment
├── run_desktop.py         # Entry point for turning this into a .exe
├── config.py              # All settings (DB credentials, college info, trades)
├── db.py                  # MySQL connection pool + one-time DB/table setup
├── utils.py                # Photo upload helpers, Excel column autofit, date math
├── requirements.txt
├── database/
│   └── schema.sql         # Full MySQL schema (import via phpMyAdmin if needed)
├── blueprints/             # One file per feature area
│   ├── auth.py             # Login / logout
│   ├── dashboard.py         # Stats, chart, Excel backup
│   ├── students.py          # Student CRUD + print
│   ├── attendance.py        # Trade-wise attendance, reports, export, chart data
│   ├── fees.py               # Yearly fee tracking
│   ├── teachers.py           # Teacher CRUD + attendance + reports
│   └── staff.py               # Other staff CRUD + attendance + reports
├── templates/               # All HTML pages (Jinja2)
└── static/
    ├── css/style.css        # Light green & white "government" theme
    ├── js/script.js         # Password toggle, delete-confirm, etc.
    ├── img/logo.png          # Placeholder college logo (replace with real one)
    └── uploads/               # Uploaded student/teacher/staff photos go here
```

---

## 4. Running Locally with XAMPP (Recommended for first test)

1. **Install XAMPP** and start the **MySQL** module from the XAMPP control
   panel (you do NOT need Apache — Flask runs its own server).

2. **Install Python 3.10+** if you don't already have it.

3. Open a terminal inside the `gtti/` folder and install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. By default the app connects to XAMPP's MySQL using:
   - host: `localhost`
   - user: `root`
   - password: *(empty)*
   - database: `gtti_47nb_sgd` (created automatically)

   If your XAMPP MySQL uses a different user/password, either edit
   `config.py` directly, or set environment variables before running:

   ```bash
   set MYSQL_USER=root
   set MYSQL_PASSWORD=yourpassword
   ```
   (use `export` instead of `set` on macOS/Linux)

5. Run the app:

   ```bash
   python app.py
   ```

   The first run automatically creates the `gtti_47nb_sgd` database, all
   tables, the 6 trades, and the default admin account.

6. Open your browser at **http://127.0.0.1:5000** and log in.

> Alternative: you can also import `database/schema.sql` manually via
> phpMyAdmin if you prefer not to let the app create it automatically —
> the app will detect the existing tables and just use them.

---

## 5. Deploying Live on PythonAnywhere

1. Create a free/paid account on [pythonanywhere.com](https://www.pythonanywhere.com).
2. Upload this whole `gtti` folder (Files tab → upload zip → extract, or use
   `git clone` if you push this project to GitHub first).
3. Open a **Bash console** and install dependencies:

   ```bash
   cd ~/gtti
   pip install --user -r requirements.txt
   ```

4. Go to the **Databases** tab, create a MySQL database, and note the host
   shown there (usually `YOURUSERNAME.mysql.pythonanywhere-services.com`).

5. Set your DB credentials as environment variables in the **Web** tab's
   WSGI configuration file, or edit `config.py` directly with:
   - `MYSQL_HOST` = the host shown on the Databases tab
   - `MYSQL_USER` = your PythonAnywhere username
   - `MYSQL_PASSWORD` = the database password you set
   - `MYSQL_DB` = `YOURUSERNAME$gtti_47nb_sgd` (PythonAnywhere prefixes DB
     names with your username — update `Config.MYSQL_DB` accordingly)

6. In a Bash console, initialize the database once:

   ```bash
   cd ~/gtti
   python3 -c "from db import init_database; init_database()"
   ```

7. Go to the **Web** tab → **Add a new web app** → **Manual configuration**
   → Python 3.10 → set the **Source code** path to `/home/YOURUSERNAME/gtti`.

8. Edit the **WSGI configuration file** it gives you and replace its content
   with:

   ```python
   import sys
   path = '/home/YOURUSERNAME/gtti'
   if path not in sys.path:
       sys.path.insert(0, path)

   from wsgi import application
   ```

9. Set the **Static files** mapping: URL `/static/` → Directory
   `/home/YOURUSERNAME/gtti/static/`

10. Click **Reload** and visit your PythonAnywhere URL.

---

## 6. Turning it into a Desktop `.exe`

The app can run as a normal desktop program: it starts a local Flask server
and automatically opens your default browser — no console typing needed for
day-to-day use.

**On a Windows machine** (PyInstaller must build on the OS you're targeting):

1. Make sure XAMPP is installed on that Windows PC (its MySQL service is
   what the .exe will connect to — the .exe itself does not include a
   database server).

2. Install build tools:

   ```bash
   pip install -r requirements.txt
   pip install pyinstaller
   ```

3. From inside the `gtti` folder, run:

   ```bash
   pyinstaller --noconfirm --onefile ^
       --add-data "templates;templates" ^
       --add-data "static;static" ^
       --add-data "database;database" ^
       --name GTTI_47NB_SGD run_desktop.py
   ```

4. The finished program will be at `dist\GTTI_47NB_SGD.exe`. Double-clicking
   it will:
   - Start XAMPP's MySQL check
   - Auto-create the database/tables if needed
   - Launch a local server
   - Open your browser to the login page automatically

5. To distribute it to another PC, that PC also needs XAMPP (MySQL) running
   — copy the `.exe` there, and it will create its own fresh database on
   first run.

> Note: PyInstaller must be run on Windows to produce a Windows `.exe`. If
> you build this on Linux/macOS you'll get a Linux/macOS executable instead.
> This project was prepared and fully tested in a Linux dev environment,
> so the `.exe` build step itself must be completed on a Windows machine.

---

## 7. Feature Checklist (matches your requirements)

- [x] Login page — green & white theme, logo, password show/hide toggle
- [x] Student records — name, father name, roll no, CNIC, DOB, phone, father
      contact, photo, admission date, trade, shift, address
- [x] Daily attendance — trade-wise and shift-wise (Morning/Evening)
- [x] Yearly fee tracking — 2x for Morning (2-year), 1x for Evening (1-year),
      auto Year-2 due flag, manual "mark paid" checkbox
- [x] Attendance reports — daily & monthly, per-trade or all trades, print
      and Excel export
- [x] Dashboard chart — daily trade-wise attendance trend (today vs
      yesterday)
- [x] Dashboard — total students, backup-to-Excel button, logout
- [x] Student profile print (single + full list)
- [x] Teachers — name, photo, contact, rank, trade, daily/weekly/monthly
      attendance + reports (individual & all), print
- [x] Other staff — name, photo, contact, rank, daily attendance +
      daily/weekly/monthly reports (individual & all), print
- [x] Add/Delete for students, teachers, and staff
- [x] Responsive Bootstrap layout (mobile/tablet/desktop)
- [x] Ready for XAMPP (local), PythonAnywhere (live), and `.exe` (desktop)

---

## 8. Notes & Tips

- **Photos** are stored in `static/uploads/<students|teachers|staff>/` — back
  this folder up along with your database backups.
- **Full backup**: the Dashboard's "Backup (Excel)" button exports every
  table (students, attendance, fees, teachers, staff) into one multi-sheet
  `.xlsx` file, and also keeps a dated copy inside the `backups/` folder.
- **Changing the college name/logo**: edit `config.py` (`COLLEGE_NAME`,
  `COLLEGE_FULL_NAME`) and replace `static/img/logo.png` with your real crest.
- **Security**: change `SECRET_KEY` in `config.py` before going live, and
  consider changing the default admin password after first login.
