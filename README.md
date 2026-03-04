# Lecture Calendar → Google Calendar Importer

Import your lecture schedule into Google Calendar automatically from a CSV or Excel file.

## Prerequisites

- Python 3.8+
- A Google account

## Setup (one-time)

### 1. Create a Google Cloud project & enable Calendar API

1. Go to **[Google Cloud Console](https://console.cloud.google.com/)**.
2. Click **Select a project** → **New Project** → name it (e.g. `LectureCalendar`) → **Create**.
3. In the left sidebar, go to **APIs & Services → Library**.
4. Search for **Google Calendar API** → click it → **Enable**.

### 2. Create OAuth 2.0 credentials

1. Go to **APIs & Services → Credentials**.
2. Click **+ CREATE CREDENTIALS → OAuth client ID**.
3. If prompted, configure the **OAuth consent screen** first:
   - User type: **External** → Create.
   - App name: `LectureCalendar`, fill required fields, click through to finish.
   - Under **Test users**, add your own Gmail address.
4. Back in Credentials → **+ CREATE CREDENTIALS → OAuth client ID**:
   - Application type: **Desktop app**
   - Name: anything (e.g. `Desktop`)
   - Click **Create**.
5. Click **⬇ Download JSON** → save the file as **`credentials.json`** in this folder.

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

For Excel file support, also install:
```bash
pip install openpyxl
```

## Prepare your schedule file

Create a CSV or Excel file (`.csv` / `.xlsx`) with these **8 required columns**:

| Column       | Example                      | Description                        |
|--------------|------------------------------|------------------------------------|
| `code`       | `700511503`                  | Course code                        |
| `name`       | `Vi sinh 2`                  | Course name                        |
| `credits`    | `3`                          | Number of credits                  |
| `group`      | `Nhóm TH: 3`                | Lab/practice group (can be empty)  |
| `room`       | `HUPH B410_50`               | Room / location                    |
| `periods`    | `7 - 11`                     | Period range (tiết)                |
| `day`        | `Thứ 4` or `Chủ nhật`       | Day of week (Vietnamese)           |
| `week_range` | `02/02/2026-08/02/2026`      | Week date range (DD/MM/YYYY)       |

See `schedule.csv` for a complete example.

> **Tip:** If you paste data into Excel/Google Sheets, the `periods` column (e.g. `1 - 5`)
> may be auto-converted to dates like `01-May`. The script handles this automatically,
> but to avoid it, format the column as **Text** before pasting.

## Usage

### Import events

```bash
# From a CSV file
python import_to_gcal.py lich_giang_day.csv

# From an Excel file
python import_to_gcal.py schedule.xlsx

# Default (looks for schedule.csv)
python import_to_gcal.py
```

On the first run, a browser window will open asking you to log in to Google and
grant calendar access. A `token.pickle` file is saved so you won't need to log in again.

The script includes **duplicate detection** — re-running it will skip events that already exist.

### Preview (dry run)

Preview all events without creating them:

```bash
python import_to_gcal.py lich_giang_day.csv --dry-run
```

### Remove events

Delete all schedule events from your calendar (useful if you have duplicates):

```bash
# Preview what would be deleted
python remove_from_gcal.py lich_giang_day.csv --dry-run

# Actually delete
python remove_from_gcal.py lich_giang_day.csv
```

This removes **all** matching events. After cleanup, re-import once:

```bash
python import_to_gcal.py lich_giang_day.csv
```

## What gets created

Each event in Google Calendar includes:
- **Title**: Course name + code + group (e.g. `Vi sinh 2 (700511503) - Nhóm TH: 3`)
- **Location**: Room name
- **Description**: Course details, period info, time
- **Reminder**: 30-minute popup notification

## Period ↔ Time mapping

| Periods (Tiết) | Time            |
|-----------------|-----------------|
| 1 – 5           | 08:00 – 11:30   |
| 7 – 11          | 13:00 – 16:30   |
| 13 – 17         | 17:30 – 21:00   |

Each period = 42 minutes. Partial ranges (e.g. 1–4, 7–10, 13–16) are
calculated proportionally.

## File structure

```
lecture_calendar/
├── import_to_gcal.py    # Main import script
├── remove_from_gcal.py  # Cleanup/delete script
├── schedule.csv         # Sample schedule file
├── requirements.txt     # Python dependencies
├── credentials.json     # Google OAuth credentials (you provide this)
└── token.pickle         # Auth token (auto-generated on first run)
```

## Troubleshooting

- **`credentials.json` not found**: Download the OAuth JSON from Google Cloud Console
  and place it in the same directory as the script.
- **Token expired**: Delete `token.pickle` and run again.
- **403 / consent screen errors**: Make sure your email is added as a test user
  in the Google Cloud OAuth consent screen.
- **Duplicate events**: Run `remove_from_gcal.py` to clean up, then re-import once.
- **`periods` show as dates (01-May, 07-Nov)**: This is Excel auto-formatting.
  The script fixes this automatically, but you can prevent it by formatting
  the column as Text before pasting.
