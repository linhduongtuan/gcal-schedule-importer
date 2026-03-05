#!/usr/bin/env python3
"""
Google Calendar Schedule Importer — GUI Application

A user-friendly GUI that wraps the import/remove functionality
so non-technical users can click and run without terminal commands.
"""

import csv
import datetime
import os
import pickle
import re
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# ──────────────────────────────────────────────
#  Resolve base path (works both in dev & PyInstaller bundle)
# ──────────────────────────────────────────────
def get_base_path():
    """Return the directory where the app lives.
    - macOS .app bundle: the folder *containing* the .app (not inside Contents/MacOS)
    - Windows .exe: the folder containing the .exe
    - Development: the script's directory
    """
    if getattr(sys, "frozen", False):
        exe_dir = os.path.dirname(sys.executable)
        # macOS .app bundle: exe is at  …/Foo.app/Contents/MacOS/Foo
        # We want the directory that *contains* the .app
        if exe_dir.endswith(os.path.join("Contents", "MacOS")):
            app_dir = os.path.dirname(os.path.dirname(exe_dir))  # → …/Foo.app
            return os.path.dirname(app_dir)                      # → …/
        return exe_dir
    return os.path.dirname(os.path.abspath(__file__))


BASE_PATH = get_base_path()

# ──────────────────────────────────────────────
#  Google Calendar configuration (from import_to_gcal.py)
# ──────────────────────────────────────────────
SCOPES = ["https://www.googleapis.com/auth/calendar"]
TIMEZONE = "Asia/Ho_Chi_Minh"
CREDENTIALS_FILE = os.path.join(BASE_PATH, "credentials.json")
TOKEN_FILE = os.path.join(BASE_PATH, "token.pickle")

# ──────────────────────────────────────────────
#  Period → Time mapping
# ──────────────────────────────────────────────
SESSION_BASES = {
    1: (8, 0, 1),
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
    base_h, base_m, base_p = SESSION_BASES[_session_for_period(period_start)]
    start_offset = (period_start - base_p) * PERIOD_DURATION_MIN
    end_offset = (period_end - base_p + 1) * PERIOD_DURATION_MIN

    def _add(h, m, delta_min):
        total = h * 60 + m + delta_min
        return divmod(total, 60)

    return _add(base_h, base_m, start_offset), _add(base_h, base_m, end_offset)


# ──────────────────────────────────────────────
#  Day-of-week helpers
# ──────────────────────────────────────────────
DAY_OFFSETS = {
    "Thứ 2": 0,
    "Thứ 3": 1,
    "Thứ 4": 2,
    "Thứ 5": 3,
    "Thứ 6": 4,
    "Thứ 7": 5,
    "Chủ nhật": 6,
}


def week_start_date(week_range_str):
    start_str = week_range_str.split("-")[0].strip()
    d, m, y = map(int, start_str.split("/"))
    return datetime.date(y, m, d)


def event_date(week_range, day_name):
    return week_start_date(week_range) + datetime.timedelta(days=DAY_OFFSETS[day_name])


# ──────────────────────────────────────────────
#  CSV / Excel loader
# ──────────────────────────────────────────────
REQUIRED_COLUMNS = ["code", "name", "credits", "group", "room", "periods", "day", "week_range"]


def _extract_group(raw_group):
    m = re.search(r"(Nhóm\s*TH:\s*\d+)", raw_group)
    return m.group(1) if m else raw_group.strip()


def load_schedule_csv(filepath):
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
        reader.fieldnames = [h.strip() for h in reader.fieldnames]
        missing = [c for c in REQUIRED_COLUMNS if c not in reader.fieldnames]
        if missing:
            raise ValueError(f"CSV is missing columns: {missing}\nRequired: {REQUIRED_COLUMNS}")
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
    try:
        import openpyxl
    except ImportError:
        raise ImportError("'openpyxl' is required to read Excel files but is not installed.")

    wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        raise ValueError("Excel file is empty.")

    headers = [str(h).strip() if h else "" for h in rows[0]]
    missing = [c for c in REQUIRED_COLUMNS if c not in headers]
    if missing:
        raise ValueError(f"Excel is missing columns: {missing}\nRequired: {REQUIRED_COLUMNS}")

    col_idx = {name: headers.index(name) for name in REQUIRED_COLUMNS}
    schedule = []
    for row in rows[1:]:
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
    ext = os.path.splitext(filepath)[1].lower()
    if ext == ".csv":
        return load_schedule_csv(filepath)
    elif ext in (".xlsx", ".xls"):
        return load_schedule_excel(filepath)
    else:
        raise ValueError(f"Unsupported file type '{ext}'. Use .csv or .xlsx")


# ──────────────────────────────────────────────
#  Fix Excel date-mangled periods
# ──────────────────────────────────────────────
MONTH_TO_NUM = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


def fix_periods(periods_str):
    parts = periods_str.split("-")
    if len(parts) == 2:
        left, right = parts[0].strip(), parts[1].strip().lower()
        if right in MONTH_TO_NUM:
            return f"{int(left)} - {MONTH_TO_NUM[right]}"
    return periods_str


# ──────────────────────────────────────────────
#  Google Calendar Auth
# ──────────────────────────────────────────────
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
                raise FileNotFoundError(
                    f"'{CREDENTIALS_FILE}' not found.\n"
                    "Please place your credentials.json file next to the application."
                )
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "wb") as f:
            pickle.dump(creds, f)

    return build("calendar", "v3", credentials=creds)


# ──────────────────────────────────────────────
#  Event builder
# ──────────────────────────────────────────────
def build_event(entry):
    code, name, credits, group, room, periods_str, day, week_range = entry

    periods_str = fix_periods(periods_str)
    p_start, p_end = [int(x.strip()) for x in periods_str.split("-")]
    (sh, sm), (eh, em) = period_to_times(p_start, p_end)
    date = event_date(week_range, day)

    start_dt = datetime.datetime(date.year, date.month, date.day, sh, sm)
    end_dt = datetime.datetime(date.year, date.month, date.day, eh, em)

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
        "start": {"dateTime": start_dt.isoformat(), "timeZone": TIMEZONE},
        "end": {"dateTime": end_dt.isoformat(), "timeZone": TIMEZONE},
        "reminders": {
            "useDefault": False,
            "overrides": [{"method": "popup", "minutes": 30}],
        },
    }


# ══════════════════════════════════════════════
#  GUI Application
# ══════════════════════════════════════════════
class GCalScheduleApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Google Calendar Schedule Importer")
        self.root.geometry("750x620")
        self.root.minsize(600, 500)

        # Make the window look decent on macOS
        try:
            self.root.tk.call("tk::mac::useCompatibilityMetrics", False)
        except tk.TclError:
            pass

        self.schedule_file = tk.StringVar()
        self._build_ui()
        self._check_credentials()

    # ── Build UI ──────────────────────────────
    def _build_ui(self):
        # --- Top frame: credentials status ---
        cred_frame = ttk.LabelFrame(self.root, text="① Google Credentials", padding=10)
        cred_frame.pack(fill="x", padx=12, pady=(12, 4))

        self.cred_status = ttk.Label(cred_frame, text="Checking...")
        self.cred_status.pack(side="left", fill="x", expand=True)

        ttk.Button(cred_frame, text="Browse credentials.json…",
                   command=self._browse_credentials).pack(side="right")

        # --- File selection ---
        file_frame = ttk.LabelFrame(self.root, text="② Schedule File", padding=10)
        file_frame.pack(fill="x", padx=12, pady=4)

        ttk.Entry(file_frame, textvariable=self.schedule_file, state="readonly"
                  ).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(file_frame, text="Browse…",
                   command=self._browse_schedule).pack(side="right")

        # --- Action buttons ---
        btn_frame = ttk.LabelFrame(self.root, text="③ Actions", padding=10)
        btn_frame.pack(fill="x", padx=12, pady=4)

        self.btn_import = ttk.Button(btn_frame, text="📅  Import to Calendar",
                                     command=self._on_import)
        self.btn_import.pack(side="left", padx=(0, 6))

        self.btn_remove = ttk.Button(btn_frame, text="🗑  Remove from Calendar",
                                     command=self._on_remove)
        self.btn_remove.pack(side="left", padx=6)

        self.btn_preview = ttk.Button(btn_frame, text="👁  Preview (Dry Run)",
                                      command=self._on_preview)
        self.btn_preview.pack(side="left", padx=6)

        # --- Progress bar ---
        self.progress = ttk.Progressbar(self.root, mode="determinate")
        self.progress.pack(fill="x", padx=12, pady=4)

        # --- Log output ---
        log_frame = ttk.LabelFrame(self.root, text="Log", padding=6)
        log_frame.pack(fill="both", expand=True, padx=12, pady=(4, 12))

        self.log_text = scrolledtext.ScrolledText(
            log_frame, wrap="word", height=14, font=("Menlo", 11)
        )
        self.log_text.pack(fill="both", expand=True)
        self.log_text.configure(state="disabled")

    # ── Logging ───────────────────────────────
    def log(self, msg):
        """Thread-safe logging to the text widget."""
        def _append():
            self.log_text.configure(state="normal")
            self.log_text.insert("end", msg + "\n")
            self.log_text.see("end")
            self.log_text.configure(state="disabled")
        self.root.after(0, _append)

    def clear_log(self):
        def _clear():
            self.log_text.configure(state="normal")
            self.log_text.delete("1.0", "end")
            self.log_text.configure(state="disabled")
        self.root.after(0, _clear)

    # ── Credentials ───────────────────────────
    def _check_credentials(self):
        if os.path.exists(CREDENTIALS_FILE):
            self.cred_status.configure(
                text="✅ credentials.json found", foreground="green"
            )
        else:
            self.cred_status.configure(
                text="❌ credentials.json not found — click Browse to locate it",
                foreground="red",
            )

    def _browse_credentials(self):
        path = filedialog.askopenfilename(
            title="Select credentials.json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
        )
        if path:
            import shutil
            dest = CREDENTIALS_FILE
            if os.path.abspath(path) != os.path.abspath(dest):
                shutil.copy2(path, dest)
                self.log(f"Copied credentials.json to {dest}")
            self._check_credentials()

    # ── Schedule file ─────────────────────────
    def _browse_schedule(self):
        path = filedialog.askopenfilename(
            title="Select schedule file",
            filetypes=[
                ("Schedule files", "*.csv *.xlsx *.xls"),
                ("CSV files", "*.csv"),
                ("Excel files", "*.xlsx *.xls"),
                ("All files", "*.*"),
            ],
        )
        if path:
            self.schedule_file.set(path)
            self.log(f"Selected: {path}")

    # ── Button guards ─────────────────────────
    def _pre_check(self):
        if not os.path.exists(CREDENTIALS_FILE):
            messagebox.showerror(
                "Missing Credentials",
                "credentials.json not found.\n\n"
                "Please click 'Browse credentials.json…' to locate your file.\n"
                "See README for how to obtain it from Google Cloud Console.",
            )
            return False
        if not self.schedule_file.get():
            messagebox.showwarning(
                "No Schedule File",
                "Please select a schedule file (.csv or .xlsx) first.",
            )
            return False
        if not os.path.exists(self.schedule_file.get()):
            messagebox.showerror(
                "File Not Found",
                f"File not found:\n{self.schedule_file.get()}",
            )
            return False
        return True

    def _set_buttons_state(self, state):
        """Enable/disable action buttons (use 'normal' or 'disabled')."""
        def _set():
            self.btn_import.configure(state=state)
            self.btn_remove.configure(state=state)
            self.btn_preview.configure(state=state)
        self.root.after(0, _set)

    # ── Import ────────────────────────────────
    def _on_import(self):
        if not self._pre_check():
            return
        self._set_buttons_state("disabled")
        self.clear_log()
        threading.Thread(target=self._do_import, daemon=True).start()

    def _do_import(self):
        try:
            filepath = self.schedule_file.get()
            self.log(f"Loading schedule from '{filepath}'...")
            schedule = load_schedule(filepath)
            self.log(f"Loaded {len(schedule)} entries.\n")

            self.log("Authenticating with Google Calendar...")
            service = get_calendar_service()
            self.log("Authenticated!\n")

            self.root.after(0, lambda: self.progress.configure(
                maximum=len(schedule), value=0
            ))

            success = 0
            skipped = 0
            failed = 0

            for i, entry in enumerate(schedule, 1):
                event_body = build_event(entry)

                # Duplicate check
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
                        self.log(
                            f"  [{i}/{len(schedule)}] ⏭ SKIP (exists): "
                            f"{event_body['summary']}  ({event_body['start']['dateTime'][:16]})"
                        )
                        skipped += 1
                        self.root.after(0, lambda v=i: self.progress.configure(value=v))
                        continue
                except Exception:
                    pass

                try:
                    service.events().insert(
                        calendarId="primary", body=event_body
                    ).execute()
                    self.log(
                        f"  [{i}/{len(schedule)}] ✓ {event_body['summary']}  "
                        f"({event_body['start']['dateTime'][:16]})"
                    )
                    success += 1
                except Exception as e:
                    self.log(f"  [{i}/{len(schedule)}] ✗ {event_body['summary']} — {e}")
                    failed += 1

                self.root.after(0, lambda v=i: self.progress.configure(value=v))

            self.log(f"\n✅ Done! {success} created, {skipped} skipped, {failed} failed.")
        except Exception as e:
            self.log(f"\n❌ Error: {e}")
            messagebox.showerror("Error", str(e))
        finally:
            self._set_buttons_state("normal")

    # ── Preview (Dry Run) ─────────────────────
    def _on_preview(self):
        if not self._pre_check():
            return
        self._set_buttons_state("disabled")
        self.clear_log()
        threading.Thread(target=self._do_preview, daemon=True).start()

    def _do_preview(self):
        try:
            filepath = self.schedule_file.get()
            self.log(f"Loading schedule from '{filepath}'...")
            schedule = load_schedule(filepath)
            self.log(f"Loaded {len(schedule)} entries.\n")
            self.log("=== PREVIEW (no events will be created) ===\n")

            for i, entry in enumerate(schedule, 1):
                ev = build_event(entry)
                start = ev["start"]["dateTime"][:16]
                end = ev["end"]["dateTime"][11:16]
                self.log(f"  {i:3d}. {ev['summary']}")
                self.log(f"       {start} – {end}  |  {ev['location']}")

            self.log(f"\nTotal: {len(schedule)} events would be created.")
        except Exception as e:
            self.log(f"\n❌ Error: {e}")
            messagebox.showerror("Error", str(e))
        finally:
            self._set_buttons_state("normal")

    # ── Remove ────────────────────────────────
    def _on_remove(self):
        if not self._pre_check():
            return
        confirm = messagebox.askyesno(
            "Confirm Removal",
            "This will DELETE all matching events from your Google Calendar.\n\n"
            "Are you sure?",
        )
        if not confirm:
            return
        self._set_buttons_state("disabled")
        self.clear_log()
        threading.Thread(target=self._do_remove, daemon=True).start()

    def _do_remove(self):
        try:
            filepath = self.schedule_file.get()
            self.log(f"Loading schedule from '{filepath}'...")
            schedule = load_schedule(filepath)
            self.log(f"Loaded {len(schedule)} entries.\n")

            self.log("Authenticating with Google Calendar...")
            service = get_calendar_service()
            self.log("Authenticated!\n")

            self.root.after(0, lambda: self.progress.configure(
                maximum=len(schedule), value=0
            ))

            total_found = 0
            total_deleted = 0

            for i, entry in enumerate(schedule, 1):
                code, name, credits, group, room, periods_str, day, week_range = entry
                periods_str = fix_periods(periods_str)
                p_start, p_end = [int(x.strip()) for x in periods_str.split("-")]
                (sh, sm), (eh, em) = period_to_times(p_start, p_end)
                date = event_date(week_range, day)

                start_dt = datetime.datetime(date.year, date.month, date.day, sh, sm)
                end_dt = datetime.datetime(date.year, date.month, date.day, eh, em)

                title_prefix = f"{name} ({code})"

                time_min = start_dt.isoformat() + "+07:00"
                time_max = end_dt.isoformat() + "+07:00"

                try:
                    events_result = (
                        service.events()
                        .list(
                            calendarId="primary",
                            timeMin=time_min,
                            timeMax=time_max,
                            singleEvents=True,
                            q=title_prefix,
                            maxResults=50,
                        )
                        .execute()
                    )
                except Exception as e:
                    self.log(f"  [{i}] ERROR searching: {e}")
                    self.root.after(0, lambda v=i: self.progress.configure(value=v))
                    continue

                events = events_result.get("items", [])
                matching = [e for e in events if e.get("summary", "").startswith(title_prefix)]

                if matching:
                    total_found += len(matching)
                    for ev in matching:
                        ev_start = ev["start"].get("dateTime", "")[:16]
                        try:
                            service.events().delete(
                                calendarId="primary", eventId=ev["id"]
                            ).execute()
                            self.log(f"  [{i}] ✓ Deleted: {ev['summary']}  ({ev_start})")
                            total_deleted += 1
                        except Exception as e:
                            self.log(f"  [{i}] ✗ Failed: {ev['summary']} — {e}")

                self.root.after(0, lambda v=i: self.progress.configure(value=v))

            self.log(f"\n✅ Done! Found {total_found}, deleted {total_deleted}.")
        except Exception as e:
            self.log(f"\n❌ Error: {e}")
            messagebox.showerror("Error", str(e))
        finally:
            self._set_buttons_state("normal")


# ══════════════════════════════════════════════
#  Main
# ══════════════════════════════════════════════
def main():
    root = tk.Tk()

    # Apply a modern style
    style = ttk.Style()
    available_themes = style.theme_names()
    if "aqua" in available_themes:
        style.theme_use("aqua")
    elif "clam" in available_themes:
        style.theme_use("clam")

    app = GCalScheduleApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
