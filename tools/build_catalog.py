#!/usr/bin/env python3
"""Validate every config and generate catalog.json (the Umbra catalog index).

Layout: configs/<package>/<slug>.json        the umbra.hooks document
        configs/<package>/<slug>.meta.json   optional {versionName, author,
                                              description, testedAppVersion}
        templates/<slug>.json                a template document (placeholder
                                              package; applied to a chosen app)
        templates/<slug>.meta.json           {versionName, author, description}
                                              with "type": "template" implied
One config per file. Contributors never edit catalog.json by hand.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONFIGS = ROOT / "configs"
TEMPLATES = ROOT / "templates"
MAX_BYTES = 512 * 1024
MAX_RULES = 256
PACKAGE = re.compile(r"^[a-zA-Z][a-zA-Z0-9_]*(\.[a-zA-Z][a-zA-Z0-9_]*)+$")
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def fail(path, message):
    raise SystemExit(f"error: {path.relative_to(ROOT)}: {message}")


def load(path):
    if path.stat().st_size > MAX_BYTES:
        fail(path, f"larger than {MAX_BYTES} bytes")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        fail(path, f"invalid JSON: {e}")


def main():
    entries = []
    seen = set()
    for package_dir in sorted(p for p in CONFIGS.iterdir() if p.is_dir()):
        package = package_dir.name
        if not PACKAGE.match(package):
            fail(package_dir, "folder name must be an Android package name")
        for path in sorted(package_dir.glob("*.json")):
            if path.name.endswith(".meta.json"):
                continue
            slug = path.stem
            if not SLUG.match(slug):
                fail(path, "file name must be a lowercase slug, e.g. my-config.json")
            doc = load(path)
            if doc.get("format") != "umbra.hooks" or doc.get("schemaVersion") != 1:
                fail(path, 'expected "format": "umbra.hooks", "schemaVersion": 1')
            name = doc.get("name")
            if not isinstance(name, str) or not name.strip():
                fail(path, "missing config name")
            packages = doc.get("packages")
            if not isinstance(packages, list) or not packages or not all(
                isinstance(p, str) and PACKAGE.match(p) for p in packages
            ):
                fail(path, "packages must be a non-empty list of package names")
            if package not in packages:
                fail(path, f"folder package {package} is not in the config packages")
            rules = doc.get("rules")
            if not isinstance(rules, list) or not rules or len(rules) > MAX_RULES:
                fail(path, f"rules must be a list of 1..{MAX_RULES} rules")
            key = (name.lower(), tuple(sorted(packages)))
            if key in seen:
                fail(path, f"duplicate config {name!r} for {packages}")
            seen.add(key)
            meta = {}
            meta_path = path.with_name(slug + ".meta.json")
            if meta_path.exists():
                meta = load(meta_path)
                if not isinstance(meta, dict):
                    fail(meta_path, "metadata must be a JSON object")
            entry = {
                "name": name,
                "versionName": str(meta.get("versionName", "1.0")),
                "apps": [{"packageName": p} for p in packages],
                "downloadUrl": path.relative_to(ROOT).as_posix(),
            }
            for field in ("author", "description", "testedAppVersion"):
                if isinstance(meta.get(field), str) and meta[field].strip():
                    entry[field] = meta[field].strip()
            entries.append(entry)
    if TEMPLATES.is_dir():
        for path in sorted(TEMPLATES.glob("*.json")):
            if path.name.endswith(".meta.json"):
                continue
            slug = path.stem
            if not SLUG.match(slug):
                fail(path, "file name must be a lowercase slug, e.g. my-template.json")
            doc = load(path)
            if doc.get("format") != "umbra.hooks" or doc.get("schemaVersion") != 1:
                fail(path, 'expected "format": "umbra.hooks", "schemaVersion": 1')
            name = doc.get("name")
            if not isinstance(name, str) or not name.strip():
                fail(path, "missing template name")
            packages = doc.get("packages")
            if not isinstance(packages, list) or len(packages) != 1 or not PACKAGE.match(packages[0]):
                fail(path, "template packages must hold one placeholder package name")
            rules = doc.get("rules")
            if not isinstance(rules, list) or not rules or len(rules) > MAX_RULES:
                fail(path, f"rules must be a list of 1..{MAX_RULES} rules")
            key = (name.lower(), ("template",))
            if key in seen:
                fail(path, f"duplicate template {name!r}")
            seen.add(key)
            meta = {}
            meta_path = path.with_name(slug + ".meta.json")
            if meta_path.exists():
                meta = load(meta_path)
                if not isinstance(meta, dict):
                    fail(meta_path, "metadata must be a JSON object")
            if "testedAppVersion" in meta:
                fail(meta_path, "templates have no tested app version")
            entry = {
                "name": name,
                "versionName": str(meta.get("versionName", "1.0")),
                "type": "template",
                "apps": [],
                "downloadUrl": path.relative_to(ROOT).as_posix(),
            }
            for field in ("author", "description"):
                if isinstance(meta.get(field), str) and meta[field].strip():
                    entry[field] = meta[field].strip()
            entries.append(entry)
    entries.sort(key=lambda e: e["name"].lower())
    catalog = {
        "schemaVersion": 1,
        "provider": {"name": "Umbra Sources"},
        "configs": entries,
    }
    out = ROOT / "catalog.json"
    out.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"catalog.json: {len(entries)} config(s)")


if __name__ == "__main__":
    main()
