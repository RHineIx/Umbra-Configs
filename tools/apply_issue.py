#!/usr/bin/env python3
"""Apply an approved "Add a configuration" issue to the catalog.

Reads the issue body (GitHub issue-form format) from --body-file or the
ISSUE_BODY environment variable, validates the submitted configuration,
and writes configs/<package>/<slug>.json plus <slug>.meta.json.

The name and packages inside the JSON document itself are authoritative;
the form's name/package fields are only a convenience for reviewers.

Usage:
    ISSUE_BODY=... ISSUE_AUTHOR=login python3 tools/apply_issue.py
    python3 tools/apply_issue.py --body-file issue.md --author login

Prints the written config path on success. On any error, prints a clear
message to stderr and exits non-zero without writing anything.
"""
import argparse
import json
import os
import pathlib
import re
import sys
from decimal import Decimal, InvalidOperation

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAX_BYTES = 512 * 1024
MAX_RULES = 256
PACKAGE = re.compile(r"^[a-zA-Z][a-zA-Z0-9_]*(\.[a-zA-Z][a-zA-Z0-9_]*)+$")

LABELS = {
    "Configuration name": "name",
    "App package": "package",
    "Your name": "author",
    "Tested app version": "tested",
    "What does it do?": "description",
    "Configuration JSON": "config",
}


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def parse_issue_body(body):
    """Split a GitHub issue-form body into {field_id: value}."""
    fields = {}
    current = None
    buffer = []

    def flush():
        if current is None:
            return
        value = "\n".join(buffer).strip()
        if value == "_No response_":
            value = ""
        fields[current] = value

    for line in body.splitlines():
        match = re.match(r"^###\s+(.+?)\s*$", line)
        if match and match.group(1) in LABELS:
            flush()
            current = LABELS[match.group(1)]
            buffer = []
        elif current is not None:
            buffer.append(line)
    flush()
    return fields


def extract_config(raw):
    raw = raw.strip()
    fence = re.match(r"^```(?:json)?\s*\n(.*?)\n?```\s*$", raw, re.DOTALL)
    if fence:
        raw = fence.group(1).strip()
    return raw


def slugify(name):
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not slug:
        fail(f"configuration name {name!r} does not produce a usable file name")
    return slug


def bumped_version(meta_path):
    """Existing config at the same path: minor version +0.1, else 1.0."""
    if not meta_path.exists():
        return "1.0"
    try:
        current = json.loads(meta_path.read_text(encoding="utf-8")).get("versionName", "1.0")
        return format(Decimal(str(current)) + Decimal("0.1"), "f")
    except (json.JSONDecodeError, InvalidOperation, AttributeError):
        return "1.1"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--body-file", help="file containing the issue body")
    parser.add_argument("--author", default=os.environ.get("ISSUE_AUTHOR", ""),
                        help="GitHub login of the issue author")
    args = parser.parse_args()

    if args.body_file:
        body = pathlib.Path(args.body_file).read_text(encoding="utf-8")
    else:
        body = os.environ.get("ISSUE_BODY", "")
    if not body.strip():
        fail("empty issue body")

    fields = parse_issue_body(body)
    raw = extract_config(fields.get("config", ""))
    if not raw:
        fail("the Configuration JSON field is empty")
    if len(raw.encode("utf-8")) > MAX_BYTES:
        fail(f"configuration is larger than {MAX_BYTES} bytes")
    try:
        doc = json.loads(raw)
    except json.JSONDecodeError as e:
        fail(f"invalid JSON: {e}")
    if not isinstance(doc, dict) or doc.get("format") != "umbra.hooks" or doc.get("schemaVersion") != 1:
        fail('expected an Umbra configuration: "format": "umbra.hooks", "schemaVersion": 1')

    name = doc.get("name")
    if not isinstance(name, str) or not name.strip():
        fail("the configuration has no name")
    packages = doc.get("packages")
    if not isinstance(packages, list) or not packages or not all(
        isinstance(p, str) and PACKAGE.match(p) for p in packages
    ):
        fail("packages must be a non-empty list of Android package names")
    rules = doc.get("rules")
    if not isinstance(rules, list) or not 1 <= len(rules) <= MAX_RULES:
        fail(f"rules must be a list of 1..{MAX_RULES} rules")

    package = packages[0]
    slug = slugify(name)
    directory = ROOT / "configs" / package
    config_path = directory / f"{slug}.json"
    meta_path = directory / f"{slug}.meta.json"

    meta = {"versionName": bumped_version(meta_path) if config_path.exists() else "1.0"}
    author = fields.get("author", "").strip() or args.author.strip()
    if author:
        meta["author"] = author
    if fields.get("description", "").strip():
        meta["description"] = fields["description"].strip()
    if fields.get("tested", "").strip():
        meta["testedAppVersion"] = fields["tested"].strip()

    # Everything validated; only now write, via temp files + rename.
    directory.mkdir(parents=True, exist_ok=True)
    config_text = json.dumps(doc, indent=2, ensure_ascii=False) + "\n"
    meta_text = json.dumps(meta, indent=2, ensure_ascii=False) + "\n"
    tmp_config = config_path.with_suffix(".json.tmp")
    tmp_meta = meta_path.with_suffix(".json.tmp")
    try:
        tmp_config.write_text(config_text, encoding="utf-8")
        tmp_meta.write_text(meta_text, encoding="utf-8")
        tmp_config.replace(config_path)
        tmp_meta.replace(meta_path)
    finally:
        tmp_config.unlink(missing_ok=True)
        tmp_meta.unlink(missing_ok=True)

    print(config_path.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    main()
