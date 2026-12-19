"""Cross-platform repository checks for the electronic design contest repo.

Usage:
    python scripts/verify.py
"""

from __future__ import print_function

import json
import os
import py_compile
import re
import subprocess
import sys
from urllib.parse import unquote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

COMPILE_FILES = [
    os.path.join("Wokwi仿真任务", "work 01", "main.py"),
    os.path.join("Wokwi仿真任务", "work 01", "selftest.py"),
    os.path.join("Wokwi仿真任务", "work 02", "main.py"),
    os.path.join("Wokwi仿真任务", "work 02", "selftest.py"),
    os.path.join("Wokwi仿真任务", "work 03", "main.py"),
    os.path.join("Wokwi仿真任务", "work 03", "selftest.py"),
    os.path.join("Wokwi仿真任务", "work 04", "main.py"),
    os.path.join("Wokwi仿真任务", "work 04", "selftest.py"),
    os.path.join("K210开发板", "work 01", "01.py"),
    os.path.join("scripts", "verify.py"),
]

DIAGRAMS = [
    os.path.join("Wokwi仿真任务", "work 01", "diagram.json"),
    os.path.join("Wokwi仿真任务", "work 02", "diagram.json"),
    os.path.join("Wokwi仿真任务", "work 03", "diagram.json"),
    os.path.join("Wokwi仿真任务", "work 04", "diagram.json"),
]

SELFTESTS = [
    os.path.join("Wokwi仿真任务", "work 01"),
    os.path.join("Wokwi仿真任务", "work 02"),
    os.path.join("Wokwi仿真任务", "work 03"),
    os.path.join("Wokwi仿真任务", "work 04"),
]

LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
SKIP_DIRS = {".git", "__pycache__", ".venv"}


def fail(message):
    print("FAIL", message)
    return 1


def check_compile():
    errors = 0
    for rel in COMPILE_FILES:
        path = os.path.join(ROOT, rel)
        try:
            py_compile.compile(path, doraise=True)
            print("PASS compile", rel)
        except py_compile.PyCompileError as exc:
            errors += fail("compile %s: %s" % (rel, exc))
    return errors


def check_diagrams():
    errors = 0
    for rel in DIAGRAMS:
        path = os.path.join(ROOT, rel)
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError) as exc:
            errors += fail("json %s: %s" % (rel, exc))
            continue
        parts = {part.get("id"): part for part in data.get("parts", [])}
        rgb = parts.get("rgb1", {})
        if rgb.get("attrs", {}).get("common") != "cathode":
            errors += fail("%s rgb1 is not common cathode" % rel)
            continue
        print("PASS json", rel)
    return errors


def check_selftests():
    errors = 0
    for rel in SELFTESTS:
        cwd = os.path.join(ROOT, rel)
        result = subprocess.run(
            [sys.executable, "selftest.py"],
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
        )
        sys.stdout.write(result.stdout)
        if result.returncode != 0:
            errors += fail("selftest %s" % rel)
        else:
            print("PASS selftest", rel)
    return errors


def iter_markdown():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [name for name in dirnames if name not in SKIP_DIRS]
        for name in filenames:
            if name.endswith(".md"):
                yield os.path.join(dirpath, name)


def check_markdown_links():
    errors = 0
    for path in iter_markdown():
        rel = os.path.relpath(path, ROOT)
        with open(path, "r", encoding="utf-8") as fh:
            text = fh.read()
        for href in LINK_RE.findall(text):
            href = href.strip()
            if href.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = unquote(href.split("#", 1)[0])
            if not target:
                continue
            resolved = os.path.normpath(os.path.join(os.path.dirname(path), target))
            if not os.path.exists(resolved):
                errors += fail("broken link %s -> %s" % (rel, href))
    if errors == 0:
        print("PASS markdown relative links")
    return errors


def main():
    errors = 0
    errors += check_compile()
    errors += check_diagrams()
    errors += check_selftests()
    errors += check_markdown_links()
    if errors:
        print("\n%d check(s) failed" % errors)
        return 1
    print("\nall checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
