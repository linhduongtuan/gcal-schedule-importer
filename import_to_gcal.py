#!/usr/bin/env python3
"""
Import lecture schedule into Google Calendar from a CSV or Excel file.

Usage:
    python import_to_gcal.py schedule.csv
    python import_to_gcal.py schedule.xlsx
    python import_to_gcal.py                  # uses default 'schedule.csv'

Setup:
    1. Follow README.md to set up Google Calendar API credentials.
    2. Place 'credentials.json' in the same directory as this script.
    3. pip install -r requirements.txt
    4. Prepare your schedule file (see sample_schedule.csv for format).
"""

import argparse
import csv
import datetime
import os
import pickle
import sys

from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# ---------- Configuration ----------
SCOPES = ["https://www.googleapis.com/auth/calendar"]
TIMEZONE = "Asia/Ho_Chi_Minh"
CREDENTIALS_FILE = "credentials.json"
TOKEN_FILE = "token.pickle"

# ---------- Period → Time mapping ----------
# Each period (tiết) is 42 minutes.
# Session 1 (tiết 1–6):  starts 08:00
# Session 2 (tiết 7–12): starts 13:00
# Session 3 (tiết 13–18): starts 17:30

SESSION_BASES = {
    1: (8, 0, 1),    # (hour, minute, first_period_number)
    2: (13, 0, 7),
    3: (17, 30, 13),
}
PERIOD_DURATION_MIN = 42


def _session_for_period(p):
    if 1 <= p <= 6:
        return 1
    if 7 <= p <= 12:
        return 2
    if 13 <= p <= 18:
        return 3
    raise ValueError(f"Period {p} out of range")


def period_to_times(period_start, period_end):
    """Return (start_hour, start_min), (end_hour, end_min)."""
    base_h, base_m, base_p = SESSION_BASES[_session_for_period(period_start)]
    start_offset = (period_start - base_p) * PERIOD_DURATION_MIN
    end_offset = (period_end - base_p + 1) * PERIOD_DURATION_MIN

    def _add(h, m, delta_min):
        total = h * 60 + m + delta_min
        return divmod(total, 60)

    return _add(base_h, base_m, start_offset), _add(base_h, base_m, end_offset)


# ---------- Day-of-week helpers ----------
DAY_OFFSETS = {
    "Thứ 2": 0,       # Monday
    "Thứ 3": 1,       # Tuesday
    "Thứ 4": 2,       # Wednesday
    "Thứ 5": 3,       # Thursday
    "Thứ 6": 4,       # Friday
    "Thứ 7": 5,       # Saturday
    "Chủ nhật": 6,    # Sunday
}


def week_start_date(week_range_str):
    """Parse 'DD/MM/YYYY-DD/MM/YYYY' → start date (Monday)."""
    start_str = week_range_str.split("-")[0].strip()
    d, m, y = map(int, start_str.split("/"))
    return datetime.date(y, m, d)


def event_date(week_range, day_name):
    """Exact calendar date for a given week-range + Vietnamese day name."""
    return week_start_date(week_range) + datetime.timedelta(days=DAY_OFFSETS[day_name])


# ---------- CSV / Excel loader ----------
REQUIRED_COLUMNS = ["code", "name", "credits", "group", "room", "periods", "day", "week_range"]

import re

def _extract_group(raw_group):
    """Extract 'Nhóm TH: X' from strings like
    'CNCQKTXNYH11-1A_700511503_2_2025-2026 1 Nhóm TH: 3'.
    Returns empty string if no match.
    """
    m = re.search(r"(Nhóm\s*TH:\s*\d+)", raw_group)
    return m.group(1) if m else raw_group.strip()


def load_schedule_csv(filepath):
    """Load schedule from a CSV file. Returns list of tuples."""
    schedule = []
    # Try UTF-8 first, fall back to common Windows encodings
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            with open(filepath, encoding=enc) as f:
                f.read()
            break
        except (UnicodeDecodeError, UnicodeError):
            continue
    with open(filepath, encoding=enc) as f:
        sample = f.read(1024)
        delimiter = ';' if ';' in sample.split('\n')[0] else ','
    with open(filepath, encoding=enc) as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        # Normalise header names (strip whitespace)
        reader.fieldnames = [h.strip() for h in reader.fieldnames]
        missing = [c for c in REQUIRED_COLUMNS if c not in reader.fieldnames]
        if missing:
            print(f"ERROR: CSV is missing columns: {missing}")
            print(f"Required columns: {REQUIRED_COLUMNS}")
            raise SystemExit(1)
        for row in reader:
            schedule.append((
                row["code"].strip(),
                row["name"].strip(),
                int(row["credits"]),
                _extract_group(row["group"]),
                row["room"].strip(),
                row["periods"].strip(),
                row["day"].strip(),
                row["week_range"].strip(),
            ))
    return schedule


def load_schedule_excel(filepath):
    """Load schedule from an Excel (.xlsx/.xls) file. Returns list of tuples."""
    try:
        import openpyxl
    except ImportError:
        print("ERROR: 'openpyxl' is required to read Excel files.")
        print("Install it with:  pip install openpyxl")
        raise SystemExit(1)

    wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
    ws = wb.active

    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        print("ERROR: Excel file is empty.")
        raise SystemExit(1)

    # First row = headers
    headers = [str(h).strip() if h else "" for h in rows[0]]
    missing = [c for c in REQUIRED_COLUMNS if c not in headers]
    if missing:
        print(f"ERROR: Excel is missing columns: {missing}")
        print(f"Required columns: {REQUIRED_COLUMNS}")
        raise SystemExit(1)

    col_idx = {name: headers.index(name) for name in REQUIRED_COLUMNS}
    schedule = []
    for row in rows[1:]:
        # Skip completely empty rows
        if all(cell is None or str(cell).strip() == "" for cell in row):
            continue
        schedule.append((
            str(row[col_idx["code"]]).strip(),
            str(row[col_idx["name"]]).strip(),
            int(row[col_idx["credits"]]),
            _extract_group(str(row[col_idx["group"]] or "")),
            str(row[col_idx["room"]]).strip(),
            str(row[col_idx["periods"]]).strip(),
            str(row[col_idx["day"]]).strip(),
            str(row[col_idx["week_range"]]).strip(),
        ))
    wb.close()
    return schedule


def load_schedule(filepath):
    """Auto-detect file type and load schedule."""
    ext = os.path.splitext(filepath)[1].lower()
    if ext == ".csv":
        return load_schedule_csv(filepath)
    elif ext in (".xlsx", ".xls"):
        return load_schedule_excel(filepath)
    else:
        print(f"ERROR: Unsupported file type '{ext}'. Use .csv or .xlsx")
        raise SystemExit(1)


# ---------- Google Calendar Auth ----------
def get_calendar_service():
    creds = None
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, "rb") as f:
            creds = pickle.load(f)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_FILE):
                print(f"ERROR: '{CREDENTIALS_FILE}' not found.")
                print("Follow README.md to download it from Google Cloud Console.")
                raise SystemExit(1)
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "wb") as f:
            pickle.dump(creds, f)

    return build("calendar", "v3", credentials=creds)


# ---------- Fix Excel date-mangled periods ----------
# Excel/Sheets auto-converts "1 - 5" → "01-May", "7 - 11" → "07-Nov", etc.
MONTH_TO_NUM = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


def fix_periods(periods_str):
    """Fix period strings mangled by Excel's date auto-format.

    '01-May' → '1 - 5', '07-Nov' → '7 - 11', '07-Oct' → '7 - 10', etc.
    Already correct strings like '13 - 17' pass through unchanged.
    """
    parts = periods_str.split("-")
    if len(parts) == 2:
        left, right = parts[0].strip(), parts[1].strip().lower()
        if right in MONTH_TO_NUM:
            return f"{int(left)} - {MONTH_TO_NUM[right]}"
    return periods_str


# ---------- Event creation ----------
def build_event(entry):
    code, name, credits, group, room, periods_str, day, week_range = entry

    # Parse periods (fix Excel date-mangling first)
    periods_str = fix_periods(periods_str)
    p_start, p_end = [int(x.strip()) for x in periods_str.split("-")]
    (sh, sm), (eh, em) = period_to_times(p_start, p_end)

    # Exact date
    date = event_date(week_range, day)

    start_dt = datetime.datetime(date.year, date.month, date.day, sh, sm)
    end_dt = datetime.datetime(date.year, date.month, date.day, eh, em)

    # Build title & description
    title = f"{name} ({code})"
    if group:
        title += f" - {group}"

    description_lines = [
        f"Mã môn: {code}",
        f"Môn: {name}",
        f"Số tín chỉ: {credits}",
        f"Phòng: {room}",
        f"Tiết: {periods_str}",
        f"Thời gian: {sh:02d}:{sm:02d} – {eh:02d}:{em:02d}",
    ]
    if group:
        description_lines.insert(3, f"Nhóm: {group}")

    return {
        "summary": title,
        "location": room,
        "description": "\n".join(description_lines),
        "start": {
            "dateTime": start_dt.isoformat(),
            "timeZone": TIMEZONE,
        },
        "end": {
            "dateTime": end_dt.isoformat(),
            "timeZone": TIMEZONE,
        },
        "reminders": {
            "useDefault": False,
            "overrides": [
                {"method": "popup", "minutes": 30},
            ],
        },
    }


def main():
    parser = argparse.ArgumentParser(
        description="Import lecture schedule from CSV/Excel into Google Calendar."
    )
    parser.add_argument(
        "file",
        nargs="?",
        default="schedule.csv",
        help="Path to schedule file (.csv or .xlsx). Default: schedule.csv",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview events without creating them in Google Calendar.",
    )
    args = parser.parse_args()

    # Load schedule from file
    if not os.path.exists(args.file):
        print(f"ERROR: File '{args.file}' not found.")
        print("Provide a schedule CSV or Excel file. See sample_schedule.csv for format.")
        raise SystemExit(1)

    print(f"Loading schedule from '{args.file}'...")
    schedule = load_schedule(args.file)
    print(f"Loaded {len(schedule)} entries.\n")

    if not schedule:
        print("No entries found. Check your file.")
        raise SystemExit(1)

    if args.dry_run:
        print("=== DRY RUN (no events will be created) ===\n")
        for i, entry in enumerate(schedule, 1):
            ev = build_event(entry)
            start = ev["start"]["dateTime"][:16]
            end = ev["end"]["dateTime"][11:16]
            print(f"  {i:3d}. {ev['summary']}")
            print(f"       {start} – {end}  |  {ev['location']}")
        print(f"\nTotal: {len(schedule)} events would be created.")
        return

    print("Authenticating with Google Calendar...")
    service = get_calendar_service()
    print(f"Authenticated! Importing {len(schedule)} events...\n")

    success = 0
    skipped = 0
    failed = 0

    for i, entry in enumerate(schedule, 1):
        event_body = build_event(entry)

        # --- Duplicate check: search for existing event with same title & time ---
        try:
            existing = (
                service.events()
                .list(
                    calendarId="primary",
                    timeMin=event_body["start"]["dateTime"] + "+07:00",
                    timeMax=event_body["end"]["dateTime"] + "+07:00",
                    singleEvents=True,
                    q=event_body["summary"],
                    maxResults=5,
                )
                .execute()
            )
            duplicates = [
                e for e in existing.get("items", [])
                if e.get("summary") == event_body["summary"]
            ]
            if duplicates:
                print(
                    f"  [{i}/{len(schedule)}] ⏭ SKIP (already exists): "
                    f"{event_body['summary']}  ({event_body['start']['dateTime'][:16]})"
                )
                skipped += 1
                continue
        except Exception:
            pass  # If check fails, proceed with insert anyway

        try:
            service.events().insert(
                calendarId="primary", body=event_body
            ).execute()
            print(
                f"  [{i}/{len(schedule)}] ✓ {event_body['summary']}  "
                f"({event_body['start']['dateTime'][:16]})"
            )
            success += 1
        except Exception as e:
            print(f"  [{i}/{len(schedule)}] ✗ {event_body['summary']} — {e}")
            failed += 1

    print(f"\nDone! {success} created, {skipped} skipped (duplicates), {failed} failed.")


if __name__ == "__main__":
    main()
