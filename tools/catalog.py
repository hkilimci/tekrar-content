#!/usr/bin/env python3
"""Validates the Tekrar content catalog and keeps manifest.json in sync.

    python3 tools/catalog.py            # validate; fails if the manifest hashes are stale
    python3 tools/catalog.py --write    # validate, then rewrite `files` (bytes + sha256) in manifest.json

Run it from any directory; it works on the folder that contains `tools/`. Standard library only.

The rules mirror the app's own checks (RoutineRules, Dhikr invariants, catalog limits). The app validates
again after every download, so this script exists to stop a broken catalog from being published at all.
"""
import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SCHEMA_VERSION = 1
FORMAT = "app.tekrar.catalog"
MAX_MANIFEST = 64 * 1024
MAX_DHIKRS_FILE = 2 * 1024 * 1024
MAX_ROUTINES_FILE = 1024 * 1024
MAX_IMAGE = 5 * 1024 * 1024
MAX_ITEMS = 2000
MAX_STEPS = 100
MAX_IMAGES = 8
MAX_CATEGORIES = 64
MAX_CATEGORY_NAME = 200
MAX_INT32 = 2**31 - 1

# The apps match these patterns against the whole value, so they are used with fullmatch here too
# (`$` would accept a trailing newline).
ID = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}")
LANGUAGE = re.compile(r"[a-z]{2,3}(-[A-Za-z0-9]{2,8})*")
IMAGE_PATH = re.compile(r"media/[A-Za-z0-9][A-Za-z0-9._-]{0,100}\.(png|jpe?g|webp)")
SHA256 = re.compile(r"[0-9a-f]{64}")
# The only instant form every app version parses: UTC with a literal Z (older Android rejects offsets).
INSTANT = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,9})?Z")

TEXT_LIMITS = {
    "name": 200,
    "description": 1000,
    "arabicText": 20000,
    "transliteration": 20000,
    "meaning": 20000,
    "source": 500,
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class Report:
    def __init__(self):
        self.problems = []

    def add(self, where, message):
        self.problems.append(f"{where}: {message}")


def read_json(path: Path, limit: int, report: Report):
    if not path.is_file():
        report.add(path.name, "missing")
        return None, b""
    data = path.read_bytes()
    if len(data) > limit:
        report.add(path.name, f"larger than {limit} bytes")
    try:
        return json.loads(data.decode("utf-8")), data
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        report.add(path.name, f"not valid JSON ({error})")
        return None, data


def optional_text(item, key, where, report):
    value = item.get(key)
    if value is None:
        return
    if not isinstance(value, str):
        report.add(where, f"{key} must be text or null")
    elif not value.strip():
        report.add(where, f"{key} must not be blank")
    elif len(value) > TEXT_LIMITS[key]:
        report.add(where, f"{key} is longer than {TEXT_LIMITS[key]}")


def check_common(item, kind, categories, seen, report):
    where = f"{kind}[{item.get('id', '?')}]"
    item_id = item.get("id")
    if not isinstance(item_id, str) or not ID.fullmatch(item_id):
        report.add(where, "id must match " + ID.pattern)
    elif item_id in seen:
        report.add(where, "duplicate id")
    else:
        seen.add(item_id)
    name = item.get("name")
    if not isinstance(name, str) or not name.strip():
        report.add(where, "name must not be blank")
    elif len(name) > TEXT_LIMITS["name"]:
        report.add(where, "name is too long")
    description = item.get("description", "")
    if not isinstance(description, str) or len(description) > TEXT_LIMITS["description"]:
        report.add(where, "description must be text of at most 1000 characters")
    if item.get("category") not in categories:
        report.add(where, f"unknown category {item.get('category')!r}")
    language = item.get("language")
    if not isinstance(language, str) or not LANGUAGE.fullmatch(language):
        report.add(where, "language must be a BCP-47 style code such as 'tr'")
    optional_text(item, "source", where, report)
    return where


def check_dhikr(item, categories, seen, report, root):
    where = check_common(item, "dhikr", categories, seen, report)
    for key in ("arabicText", "transliteration", "meaning"):
        optional_text(item, key, where, report)
    count = item.get("repetitionCount")
    if count is not None and (not isinstance(count, int) or isinstance(count, bool) or not 0 < count <= MAX_INT32):
        report.add(where, "repetitionCount must be a positive integer or null")
    images = item.get("images", [])
    if not isinstance(images, list) or len(images) > MAX_IMAGES:
        report.add(where, f"images must be a list of at most {MAX_IMAGES}")
        return
    for image in images:
        if not isinstance(image, dict) or not IMAGE_PATH.fullmatch(str(image.get("path"))):
            report.add(where, "image path must look like media/<name>.png|jpg|webp")
            continue
        if not SHA256.fullmatch(str(image.get("sha256"))):
            report.add(where, f"image {image['path']} needs a lowercase sha256")
            continue
        file = root / image["path"]
        if not file.is_file():
            report.add(where, f"image file {image['path']} is missing")
        elif file.stat().st_size > MAX_IMAGE:
            report.add(where, f"image {image['path']} is larger than {MAX_IMAGE} bytes")
        elif sha256(file.read_bytes()) != image["sha256"]:
            report.add(where, f"image {image['path']} does not match its sha256")


def check_routine(item, categories, dhikr_ids, seen, report):
    where = check_common(item, "routine", categories, seen, report)
    steps = item.get("steps")
    if not isinstance(steps, list) or not steps:
        report.add(where, "needs at least one step")
        return
    if len(steps) > MAX_STEPS:
        report.add(where, f"has more than {MAX_STEPS} steps")
    for index, step in enumerate(steps):
        if not isinstance(step, dict):
            report.add(where, f"step {index + 1} must be an object")
            continue
        if not isinstance(step.get("dhikrId"), str) or step["dhikrId"] not in dhikr_ids:
            report.add(where, f"step {index + 1} refers to unknown dhikr {step.get('dhikrId')!r}")
        if "targetCount" not in step:
            report.add(where, f"step {index + 1} needs targetCount (use null for unlimited)")
            continue
        target = step["targetCount"]
        if target is None:
            if index != len(steps) - 1:
                report.add(where, f"step {index + 1} is unlimited but not the last step")
        elif not isinstance(target, int) or isinstance(target, bool) or not 0 < target <= MAX_INT32:
            report.add(where, f"step {index + 1} targetCount must be a positive integer or null")
        if "soundOn" in step and not isinstance(step["soundOn"], bool):
            report.add(where, f"step {index + 1} soundOn must be true or false")


def validate(root: Path):
    report = Report()
    manifest, manifest_bytes = read_json(root / "manifest.json", MAX_MANIFEST, report)
    dhikrs, dhikrs_bytes = read_json(root / "dhikrs.json", MAX_DHIKRS_FILE, report)
    routines, routines_bytes = read_json(root / "routines.json", MAX_ROUTINES_FILE, report)
    if manifest is None or dhikrs is None or routines is None:
        return report, manifest, dhikrs_bytes, routines_bytes
    if not all(isinstance(document, dict) for document in (manifest, dhikrs, routines)):
        report.add("catalog", "manifest.json, dhikrs.json and routines.json must each be a JSON object")
        return report, None, dhikrs_bytes, routines_bytes

    if manifest.get("format") != FORMAT:
        report.add("manifest.json", f"format must be {FORMAT!r}")
    if manifest.get("schemaVersion") != SCHEMA_VERSION:
        report.add("manifest.json", f"schemaVersion must be {SCHEMA_VERSION}")
    version = manifest.get("contentVersion")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        report.add("manifest.json", "contentVersion must be a positive integer")
    updated = manifest.get("updatedAt")
    try:
        if not isinstance(updated, str) or not INSTANT.fullmatch(updated):
            raise ValueError(updated)
        datetime.strptime(updated[:19], "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        report.add("manifest.json", "updatedAt must be a UTC instant such as 2026-11-22T00:00:00Z")

    categories = set()
    category_list = manifest.get("categories")
    if not isinstance(category_list, list) or len(category_list) > MAX_CATEGORIES:
        report.add("manifest.json", f"categories must be a list of at most {MAX_CATEGORIES}")
        category_list = []
    for category in category_list:
        category_id = category.get("id") if isinstance(category, dict) else None
        names = category.get("names") if isinstance(category, dict) else None
        if not isinstance(category_id, str) or not ID.fullmatch(category_id) or category_id in categories:
            report.add("manifest.json", f"bad or duplicate category id {category_id!r}")
        elif (
            not isinstance(names, dict)
            or not names
            or not all(isinstance(v, str) and v.strip() and len(v) <= MAX_CATEGORY_NAME for v in names.values())
        ):
            report.add("manifest.json", f"category {category_id} needs non-blank names of at most {MAX_CATEGORY_NAME} characters")
        else:
            categories.add(category_id)

    dhikr_items = dhikrs.get("items")
    routine_items = routines.get("items")
    if not isinstance(dhikr_items, list) or not isinstance(routine_items, list):
        report.add("dhikrs.json/routines.json", "need an 'items' list")
        return report, manifest, dhikrs_bytes, routines_bytes
    if len(dhikr_items) > MAX_ITEMS or len(routine_items) > MAX_ITEMS:
        report.add("catalog", f"more than {MAX_ITEMS} items in a file")

    if not all(isinstance(item, dict) for item in dhikr_items + routine_items):
        report.add("catalog", "every item must be a JSON object")
        return report, manifest, dhikrs_bytes, routines_bytes
    seen = set()
    for item in dhikr_items:
        check_dhikr(item, categories, seen, report, root)
    dhikr_ids = set(seen)
    seen = set()
    for item in routine_items:
        check_routine(item, categories, dhikr_ids, seen, report)
    return report, manifest, dhikrs_bytes, routines_bytes


def main(argv):
    write = "--write" in argv
    report, manifest, dhikrs_bytes, routines_bytes = validate(ROOT)
    if manifest is not None:
        expected = {
            "dhikrs": {"path": "dhikrs.json", "bytes": len(dhikrs_bytes), "sha256": sha256(dhikrs_bytes)},
            "routines": {"path": "routines.json", "bytes": len(routines_bytes), "sha256": sha256(routines_bytes)},
        }
        if manifest.get("files") != expected:
            if write and not report.problems:
                manifest["files"] = expected
                (ROOT / "manifest.json").write_text(
                    json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
                )
                print("manifest.json: files updated (remember to raise contentVersion and updatedAt)")
            else:
                report.add("manifest.json", "files (bytes/sha256) are stale; run with --write")
    if report.problems:
        print("\n".join(report.problems), file=sys.stderr)
        return 1
    print("catalog is valid")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
