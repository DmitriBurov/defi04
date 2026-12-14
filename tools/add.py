#!/usr/bin/env python
"""Добавление картинок в ленту defi04.ru.

    python tools/add.py [--tags "теги через пробел"] [--date ГГГГ-ММ-ДДTЧЧ:ММ:СС] [--no-push] файл [файл ...]

- картинка пережимается в i/<дата-время>.jpg (ffmpeg, длинная сторона до 1600 px);
- теги чистятся: нижний регистр, тире и подчёркивания убираются, дубликаты схлопываются;
- запись дописывается в images.json;
- коммит и push в main (токен берётся из D:/projects/!sites/deploy.sh), если не --no-push.
"""
import argparse
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "images.json"
IMG_DIR = ROOT / "i"
DEPLOY_SH = ROOT.parent / "deploy.sh"
REPO_URL = "https://github.com/DmitriBurov/defi04.git"

DASHES = "\u2010\u2011\u2012\u2013\u2014\u2015\u2212_-"
LONG_SIDE = 1600


def norm_tag(t: str) -> str:
    t = t.strip().lower()
    return t.translate({ord(c): None for c in DASHES})


def parse_tags(s: str) -> list[str]:
    # Тире и подчёркивания — такие же разделители, как пробел: в теги они не попадают.
    s = (s or "").translate({ord(c): " " for c in DASHES})
    out = []
    for raw in re.split(r"[\s,;]+", s):
        t = norm_tag(raw)
        if t and t not in out:
            out.append(t)
    return out


def find_ffmpeg() -> str:
    return "ffmpeg"


def convert(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(src),
            "-vf", f"scale='min({LONG_SIDE},iw)':'min({LONG_SIDE},ih)':force_original_aspect_ratio=decrease",
            "-q:v", "3",
            str(dst),
        ],
        check=True,
    )


def load_index() -> list[dict]:
    if not INDEX.exists():
        return []
    return json.loads(INDEX.read_text(encoding="utf-8"))


def save_index(items: list[dict]) -> None:
    INDEX.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def deploy_token() -> str | None:
    if not DEPLOY_SH.exists():
        return None
    m = re.search(r"(gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})",
                  DEPLOY_SH.read_text(encoding="utf-8"))
    return m.group(1) if m else None


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)


def publish(msg: str) -> None:
    if not git("status", "--porcelain").stdout.strip():
        print("нечего публиковать")
        return
    git("add", "-A")
    r = git("commit", "-m", msg)
    if r.returncode:
        print(r.stdout, r.stderr)
        raise SystemExit("коммит не прошёл")
    r = git("push", "origin", "main")
    if r.returncode:
        tok = deploy_token()
        if not tok:
            print(r.stdout, r.stderr)
            raise SystemExit("push не прошёл, токен не найден")
        url = f"https://x-access-token:{tok}@github.com/DmitriBurov/defi04.git"
        r = git("push", url, "main:main")
        if r.returncode:
            print(r.stdout, r.stderr)
            raise SystemExit("push не прошёл")
    print("опубликовано")


def main() -> None:
    ap = argparse.ArgumentParser(description="Добавить картинки в ленту defi04.ru")
    ap.add_argument("files", nargs="+", help="файлы картинок")
    ap.add_argument("--tags", default="", help="теги через пробел/запятую")
    ap.add_argument("--date", default="", help="время добавления первой картинки (ISO локальное)")
    ap.add_argument("--no-push", action="store_true", help="только записать, без коммита и push")
    a = ap.parse_args()

    tags_raw = a.tags
    if not tags_raw:
        if sys.stdin.isatty():
            tags_raw = input("Теги (через пробел или запятую): ")
        else:
            tags_raw = ""
    tags = parse_tags(tags_raw)

    if a.date:
        base = datetime.fromisoformat(a.date)
    else:
        base = datetime.now().replace(microsecond=0)

    items = load_index()
    added = []
    for i, f in enumerate(a.files):
        src = Path(f).expanduser()
        if not src.exists():
            raise SystemExit(f"нет файла: {src}")
        when = base + timedelta(seconds=i)
        stem = when.strftime("%Y%m%d-%H%M%S")
        dst = IMG_DIR / f"{stem}.jpg"
        n = 1
        while dst.exists():
            n += 1
            dst = IMG_DIR / f"{stem}-{n}.jpg"
        convert(src, dst)
        entry = {
            "file": dst.relative_to(ROOT).as_posix(),
            "added": when.isoformat(timespec="seconds"),
            "tags": tags,
        }
        items.append(entry)
        added.append(dst.name)
        print(f"+ {src.name} -> {entry['file']} [{', '.join(tags) or 'без тегов'}]")

    save_index(items)
    if not a.no_push:
        publish("Добавлены картинки: " + ", ".join(added))


if __name__ == "__main__":
    main()
