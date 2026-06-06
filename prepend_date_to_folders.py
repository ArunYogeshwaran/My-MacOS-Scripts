#!/usr/bin/env python3
"""
prepend_date_to_folders.py

Renames every DIRECT sub-folder inside a target directory by prepending
"YYYY MonthName – " to the folder name, based on the dates of the files
it contains (recursively).

Rules
─────
• Only direct children of the target folder are renamed (no deeper nesting).
• The date used is derived from the files inside the folder (recursively).
  - "Most common month" wins: whichever YYYY-MM appears most among all files.
  - If there's a tie the earliest month is used.
• Folders that already start with the pattern "DDDD <MonthName>" (4-digit year
  followed by a full English month name) are left completely untouched.
• Folders that contain NO files are skipped with a warning.
• Nothing outside the target folder is ever touched.

Usage
─────
    python3 prepend_date_to_folders.py /path/to/target/folder

Example
───────
    Before:  ~/Photos/holidays
    After:   ~/Photos/2023 January – holidays
"""

import os
import sys
import re
import stat
from typing import Optional, Tuple, List
from collections import Counter
from datetime import datetime


# ── Constants ────────────────────────────────────────────────────────────────

MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

# Matches folders that already start with "YYYY <MonthName>" (optionally
# followed by any separator and the rest of the name).
ALREADY_DATED = re.compile(
    r"^\d{4}\s+(?:" + "|".join(MONTHS) + r")\b",
    re.IGNORECASE,
)

SEPARATOR = " – "   # change to " - " or " " if you prefer a different separator


# ── Helpers ──────────────────────────────────────────────────────────────────

def get_file_date(filepath: str) -> Optional[datetime]:
    """Return the best available date for a file (mtime, falling back to ctime)."""
    try:
        st = os.stat(filepath)
        ts = st.st_mtime or st.st_ctime
        return datetime.fromtimestamp(ts)
    except OSError:
        return None


def dominant_year_month(folder_path: str) -> Optional[Tuple[int, str]]:
    """
    Walk folder_path recursively, collect (year, month_name) for every file,
    and return the most frequent pair.  Ties are broken by choosing the earliest.
    Returns None if no files are found.
    """
    counter: Counter = Counter()

    for dirpath, _, filenames in os.walk(folder_path):
        for fname in filenames:
            fpath = os.path.join(dirpath, fname)
            dt = get_file_date(fpath)
            if dt:
                key = (dt.year, MONTHS[dt.month - 1])
                counter[key] += 1

    if not counter:
        return None

    # Most common; break ties by earliest date
    max_count = max(counter.values())
    candidates = [k for k, v in counter.items() if v == max_count]
    candidates.sort(key=lambda x: (x[0], MONTHS.index(x[1])))
    return candidates[0]


def safe_rename(old_path: str, new_name: str,
                renamed: List, skipped: List, errors: List) -> None:
    """Rename old_path so its basename becomes new_name (handles macOS case-insensitive FS)."""
    parent = os.path.dirname(old_path)
    new_path = os.path.join(parent, new_name)
    old_name = os.path.basename(old_path)

    if new_name == old_name:
        skipped.append((old_path, "already correct"))
        return

    if os.path.exists(new_path) and old_path.lower() != new_path.lower():
        print(f"  SKIP  (conflict): '{old_name}'  →  '{new_name}' already exists")
        skipped.append((old_path, "name conflict"))
        return

    try:
        if old_path.lower() == new_path.lower():
            tmp = old_path + "__tmp_rename__"
            os.rename(old_path, tmp)
            os.rename(tmp, new_path)
        else:
            os.rename(old_path, new_path)

        print(f"  OK    '{old_name}'")
        print(f"    →   '{new_name}'")
        renamed.append((old_path, new_path))

    except OSError as exc:
        print(f"  ERROR renaming '{old_path}': {exc}")
        errors.append((old_path, str(exc)))


# ── Main logic ───────────────────────────────────────────────────────────────

def process(root_path: str) -> None:
    root_path = os.path.abspath(root_path)

    if not os.path.isdir(root_path):
        print(f"Error: '{root_path}' is not a valid directory.")
        sys.exit(1)

    # Collect only immediate sub-folders (no deeper)
    try:
        entries = os.listdir(root_path)
    except PermissionError as exc:
        print(f"Error reading '{root_path}': {exc}")
        sys.exit(1)

    sub_folders = sorted(
        e for e in entries
        if os.path.isdir(os.path.join(root_path, e))
    )

    if not sub_folders:
        print("No sub-folders found inside the target directory.")
        return

    renamed, skipped, errors = [], [], []

    for folder in sub_folders:
        folder_path = os.path.join(root_path, folder)

        # ── Skip if already in "YYYY MonthName" format ──────────────────────
        if ALREADY_DATED.match(folder):
            print(f"  SKIP  (already dated): '{folder}'")
            skipped.append((folder_path, "already dated"))
            continue

        # ── Determine dominant year/month from contained files ───────────────
        result = dominant_year_month(folder_path)

        if result is None:
            print(f"  SKIP  (no files found): '{folder}'")
            skipped.append((folder_path, "no files"))
            continue

        year, month_name = result
        new_name = f"{year} {month_name}{SEPARATOR}{folder}"

        safe_rename(folder_path, new_name, renamed, skipped, errors)

    # ── Summary ──────────────────────────────────────────────────────────────
    print("\n─── Summary ────────────────────────────────────────────")
    print(f"  Renamed : {len(renamed)}")
    print(f"  Skipped : {len(skipped)}")
    for path, reason in skipped:
        print(f"            • {os.path.basename(path)}  ({reason})")
    print(f"  Errors  : {len(errors)}")
    print("─────────────────────────────────────────────────────────")


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage:   python3 prepend_date_to_folders.py <path-to-folder>")
        print("Example: python3 prepend_date_to_folders.py ~/Pictures")
        sys.exit(1)

    target = sys.argv[1]
    print(f"Target folder: {os.path.abspath(target)}\n")
    process(target)


if __name__ == "__main__":
    main()
