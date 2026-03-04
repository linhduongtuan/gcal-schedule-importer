#!/usr/bin/env python3
"""
Remove lecture schedule events from Google Calendar.

Searches for events matching your schedule and deletes them (including duplicates).

Usage:
    python remove_from_gcal.py lich_giang_day.csv              # delete matching events
    python remove_from_gcal.py lich_giang_day.csv --dry-run    # preview what would be deleted
"""

import argparse
import os
import sys

# Reuse auth and schedule loading from import_to_gcal
from import_to_gcal import (
    get_calendar_service,
    load_schedule,
    fix_periods,
    period_to_times,
    event_date,
    TIMEZONE,
)


def find_and_delete_events(service, schedule, dry_run=False):
    """Find and delete all calendar events matching the schedule entries."""
    total_found = 0
    total_deleted = 0

    for i, entry in enumerate(schedule, 1):
        code, name, credits, group, room, periods_str, day, week_range = entry

        # Calculate the expected start/end times
        periods_str = fix_periods(periods_str)
        p_start, p_end = [int(x.strip()) for x in periods_str.split("-")]
        (sh, sm), (eh, em) = period_to_times(p_start, p_end)
        date = event_date(week_range, day)

        import datetime
        start_dt = datetime.datetime(date.year, date.month, date.day, sh, sm)
        end_dt = datetime.datetime(date.year, date.month, date.day, eh, em)

        # Build the expected title prefix to match
        title_prefix = f"{name} ({code})"

        # Search for events in that time window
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
            print(f"  [{i}] ERROR searching: {e}")
            continue

        events = events_result.get("items", [])
        # Filter to exact matches (title starts with our prefix)
        matching = [e for e in events if e.get("summary", "").startswith(title_prefix)]

        if not matching:
            continue

        total_found += len(matching)
        label = f"{title_prefix}"
        if group:
            label += f" - {group}"

        for ev in matching:
            ev_start = ev["start"].get("dateTime", "")[:16]
            if dry_run:
                print(f"  [{i}] Would delete: {ev['summary']}  ({ev_start})")
            else:
                try:
                    service.events().delete(
                        calendarId="primary", eventId=ev["id"]
                    ).execute()
                    print(f"  [{i}] ✓ Deleted: {ev['summary']}  ({ev_start})")
                    total_deleted += 1
                except Exception as e:
                    print(f"  [{i}] ✗ Failed to delete: {ev['summary']} — {e}")

    return total_found, total_deleted


def main():
    parser = argparse.ArgumentParser(
        description="Remove lecture schedule events from Google Calendar."
    )
    parser.add_argument(
        "file",
        nargs="?",
        default="schedule.csv",
        help="Path to the same schedule file used for import (.csv or .xlsx).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview events that would be deleted without actually deleting.",
    )
    args = parser.parse_args()

    if not os.path.exists(args.file):
        print(f"ERROR: File '{args.file}' not found.")
        raise SystemExit(1)

    print(f"Loading schedule from '{args.file}'...")
    schedule = load_schedule(args.file)
    print(f"Loaded {len(schedule)} entries.\n")

    print("Authenticating with Google Calendar...")
    service = get_calendar_service()
    print("Authenticated!\n")

    if args.dry_run:
        print("=== DRY RUN (nothing will be deleted) ===\n")

    found, deleted = find_and_delete_events(service, schedule, dry_run=args.dry_run)

    if args.dry_run:
        print(f"\nFound {found} matching events that would be deleted.")
        print("Run without --dry-run to actually delete them.")
    else:
        print(f"\nDone! Deleted {deleted} events.")


if __name__ == "__main__":
    main()
