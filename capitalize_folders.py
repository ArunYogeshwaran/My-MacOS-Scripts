#!/usr/bin/env python3
"""
capitalize_folders.py
Recursively renames all folders AND files inside a given directory so that
the first letter of each name is capitalized (file extensions are preserved
exactly as-is).

Usage:
    python3 capitalize_folders.py /path/to/target/folder
"""

import os
import sys


def capitalize_first(name: str) -> str:
    """Return name with its very first character uppercased; rest untouched."""
    return name[0].upper() + name[1:] if name else name


def safe_rename(old_full: str, new_name: str, label: str,
                renamed: list, skipped: list, errors: list) -> None:
    """
    Rename old_full to a path where the last component is new_name.
    Handles macOS case-insensitive file systems via a two-step temp rename.
    """
    dirpath = os.path.dirname(old_full)
    old_name = os.path.basename(old_full)
    new_full = os.path.join(dirpath, new_name)

    if new_name == old_name:
        skipped.append(old_full)
        return

    # Conflict: target exists and it's not just a case change of the same entry
    if os.path.exists(new_full) and old_full.lower() != new_full.lower():
        print(f"  SKIP  (conflict) [{label}]: '{old_name}'  →  '{new_name}' already exists")
        skipped.append(old_full)
        return

    try:
        if old_full.lower() == new_full.lower():
            # Case-only change — use temp name to work around APFS/HFS+
            tmp_full = old_full + "__tmp_rename__"
            os.rename(old_full, tmp_full)
            os.rename(tmp_full, new_full)
        else:
            os.rename(old_full, new_full)

        print(f"  OK    [{label}] '{old_name}'  →  '{new_name}'  (in {dirpath})")
        renamed.append(new_full)

    except OSError as exc:
        print(f"  ERROR [{label}] renaming '{old_full}': {exc}")
        errors.append(old_full)


def capitalize_all(root_path: str) -> None:
    """
    Walk the directory tree bottom-up and capitalize the first letter of
    every folder name and file name found under root_path.

    For files the extension is left completely unchanged, e.g.:
        my_photo.JPG  →  My_photo.JPG
        report.pdf    →  Report.pdf
    """
    root_path = os.path.abspath(root_path)

    if not os.path.isdir(root_path):
        print(f"Error: '{root_path}' is not a valid directory.")
        sys.exit(1)

    folders_renamed, folders_skipped, folders_errors = [], [], []
    files_renamed,   files_skipped,   files_errors   = [], [], []

    # topdown=False → deepest items first, so parent paths stay valid
    for dirpath, dirnames, filenames in os.walk(root_path, topdown=False):

        # ── Files ────────────────────────────────────────────────────────────
        for filename in filenames:
            # Split on the FIRST dot after position 0 so hidden files like
            # ".gitignore" are treated as having no extension.
            if filename.startswith(".") or "." not in filename[1:]:
                # No extension (or hidden file): capitalize the whole name
                new_filename = capitalize_first(filename)
            else:
                # Preserve extension exactly; capitalize only the stem's first char
                dot_idx = filename.index(".", 1)
                stem = filename[:dot_idx]
                ext  = filename[dot_idx:]          # includes the leading dot
                new_filename = capitalize_first(stem) + ext

            safe_rename(
                os.path.join(dirpath, filename),
                new_filename,
                "file",
                files_renamed, files_skipped, files_errors,
            )

        # ── Folders ──────────────────────────────────────────────────────────
        for dirname in dirnames:
            safe_rename(
                os.path.join(dirpath, dirname),
                capitalize_first(dirname),
                "folder",
                folders_renamed, folders_skipped, folders_errors,
            )

    # ── Summary ──────────────────────────────────────────────────────────────
    print("\n─── Summary ────────────────────────────────────────────")
    print(f"  Folders  renamed : {len(folders_renamed)}")
    print(f"  Folders  skipped : {len(folders_skipped)}  (already correct or conflict)")
    print(f"  Folders  errors  : {len(folders_errors)}")
    print(f"  Files    renamed : {len(files_renamed)}")
    print(f"  Files    skipped : {len(files_skipped)}  (already correct or conflict)")
    print(f"  Files    errors  : {len(files_errors)}")
    print("─────────────────────────────────────────────────────────")


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python3 capitalize_folders.py <path-to-folder>")
        print("Example: python3 capitalize_folders.py ~/Documents/my_project")
        sys.exit(1)

    target = sys.argv[1]
    print(f"Capitalizing folders and files under: {os.path.abspath(target)}\n")
    capitalize_all(target)


if __name__ == "__main__":
    main()
