# Google Calendar Schedule Importer

Import your lecture schedule into Google Calendar from a CSV or Excel file — via **command line** or a **click-to-run desktop app**.

---

## Quick Start (Desktop App — no programming required)

1. Place **`credentials.json`** in the **same folder** as the app (see [Google Credentials Setup](#google-credentials-setup-one-time) below).
2. **macOS**: Double-click `GCal Schedule Importer.app`
   **Windows**: Double-click `GCal Schedule Importer.exe`
3. In the app, click **Browse…** to select your schedule file, then click **Import**.

> On first launch a browser window opens for Google sign-in. After that a token is cached and you won't be asked again.

---

## Google Credentials Setup (one-time)

### 1. Create a Google Cloud project & enable Calendar API

1. Go to **[Google Cloud Console](https://console.cloud.google.com/)**.
2. **Select a project** → **New Project** → name it (e.g. `LectureCalendar`) → **Create**.
3. Go to **APIs & Services → Library** → search **Google Calendar API** → **Enable**.

### 2. Create OAuth 2.0 credentials

1. Go to **APIs & Services → Credentials** → **+ CREATE CREDENTIALS → OAuth client ID**.
2. If prompted, configure the **OAuth consent screen** first:
   - User type: **External** → Create.
   - App name: `LectureCalendar`, fill required fields, click through.
   - Under **Test users**, add your own Gmail address.
3. Back in Credentials → **+ CREATE CREDENTIALS → OAuth client ID**:
   - Application type: **Desktop app**
   - Name: anything (e.g. `Desktop`) → **Create**.
4. Click **⬇ Download JSON** → rename the file to **`credentials.json`**.

---

## Schedule File Format

Prepare a CSV or Excel file (`.csv` / `.xlsx`) with these **8 required columns**:

| Column       | Example                 | Description                       |
|--------------|-------------------------|-----------------------------------|
| `code`       | `700511503`             | Course code                       |
| `name`       | `Vi sinh 2`             | Course name                       |
| `credits`    | `3`                     | Number of credits                 |
| `group`      | `Nhóm TH: 3`           | Lab/practice group (can be empty) |
| `room`       | `HUPH B410_50`          | Room / location                   |
| `periods`    | `7 - 11`                | Period range (tiết)               |
| `day`        | `Thứ 4` or `Chủ nhật`  | Day of week (Vietnamese)          |
| `week_range` | `02/02/2026-08/02/2026` | Week date range (DD/MM/YYYY)      |

See `schedule.csv` for a complete example.

> **Tip:** Excel may auto-convert `1 - 5` → `01-May`. The app handles this automatically, but you can prevent it by formatting the column as **Text** before pasting.

### Period ↔ Time Mapping

| Periods (Tiết) | Time            |
|----------------|-----------------|
| 1 – 5          | 08:00 – 11:30   |
| 7 – 11         | 13:00 – 16:30   |
| 13 – 17        | 17:30 – 21:00   |

Each period = 42 minutes. Partial ranges (e.g. 1–4, 7–10) are calculated proportionally.

---

## Command-Line Usage

> Requires Python 3.10+ and dependencies from `requirements.txt`.

```bash
pip install -r requirements.txt
```

### Import events

```bash
python import_to_gcal.py schedule.csv          # from CSV
python import_to_gcal.py schedule.xlsx          # from Excel
python import_to_gcal.py                        # default: schedule.csv
```

Includes **duplicate detection** — re-running skips events that already exist.

### Preview (dry run)

```bash
python import_to_gcal.py schedule.csv --dry-run
```

### Remove events

```bash
python remove_from_gcal.py schedule.csv --dry-run   # preview
python remove_from_gcal.py schedule.csv              # delete
```

---

## Building the Desktop App

The desktop app is built with [PyInstaller](https://pyinstaller.org/). It bundles everything so end-users need **no Python installation**.

### macOS

```bash
source .venv/bin/activate        # or: uv run
python build_app.py              # → dist/GCal Schedule Importer.app
python build_app.py --clean      # clean rebuild
```

If macOS blocks the app:
- **Right-click → Open** (first time), or
- Run `xattr -cr 'dist/GCal Schedule Importer.app'`, or
- Go to **System Settings → Privacy & Security → Open Anyway**

### Windows

PyInstaller **cannot cross-compile**. You must build on a Windows machine:

```cmd
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python build_app.py
```

Produces `dist\GCal Schedule Importer.exe`.

### Distributing

| Platform | What to give the user | Notes |
|----------|----------------------|-------|
| macOS    | `GCal Schedule Importer.app` + `credentials.json` | Place both in the same folder |
| Windows  | `GCal Schedule Importer/` folder + `credentials.json` | Place `credentials.json` next to the `.exe` |

---

## What Gets Created in Google Calendar

Each event includes:
- **Title**: `Vi sinh 2 (700511503) - Nhóm TH: 3`
- **Location**: Room name
- **Description**: Course code, name, credits, group, period & time info
- **Reminder**: 30-minute popup notification

---

## File Structure

```
gcal-schedule-importer/
├── gui_app.py           # Desktop GUI application (tkinter)
├── build_app.py         # PyInstaller build script (macOS & Windows)
├── import_to_gcal.py    # CLI — import events
├── remove_from_gcal.py  # CLI — remove events
├── schedule.csv         # Sample schedule file
├── requirements.txt     # Python dependencies
├── credentials.json     # Google OAuth credentials (you provide)
└── token.pickle         # Auth token (auto-generated on first run)
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `credentials.json` not found | Download from Google Cloud Console → place next to the app/script. Or use the **"Browse credentials.json…"** button in the GUI. |
| Token expired | Delete `token.pickle` and run again |
| 403 / consent screen errors | Add your email as a test user in Google Cloud OAuth consent screen. If you can't find "Test users", look under the **"Audience"** tab, or click **"Publish App"** to remove the restriction. |
| `CSV is missing columns` | Ensure your CSV has headers: `code,name,credits,group,room,periods,day,week_range`. Both `,` and `;` delimiters are auto-detected. |
| `utf-8 codec can't decode byte` | Re-export your CSV with UTF-8 encoding. The app auto-detects UTF-8, Windows-1252, and Latin-1. |
| Duplicate events | Run `remove_from_gcal.py` to clean up, then re-import |
| Periods show as dates (`01-May`) | Auto-fixed by the app. To prevent: format column as Text in Excel |
| macOS blocks the app | Right-click → Open, or `xattr -cr` the `.app`, or System Settings → Open Anyway |
| Windows SmartScreen warning | Click **More info → Run anyway** |

> **📖 For a detailed step-by-step guide to getting `credentials.json`, see [HOW_TO_GET_CREDENTIALS.md](HOW_TO_GET_CREDENTIALS.md) (English) or [HOW_TO_GET_CREDENTIALS_VI.md](HOW_TO_GET_CREDENTIALS_VI.md) (Tiếng Việt).**
