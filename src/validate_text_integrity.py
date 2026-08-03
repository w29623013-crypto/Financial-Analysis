from __future__ import annotations

import argparse
from pathlib import Path


TEXT_EXTENSIONS = {".py", ".mjs", ".js", ".md", ".ps1", ".json", ".csv"}
IGNORED_PARTS = {".git", ".venv", "node_modules", "tmp"}


def validate(root: Path) -> list[str]:
    errors: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in TEXT_EXTENSIONS:
            continue
        if any(part in IGNORED_PARTS for part in path.parts):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"{path}: invalid UTF-8 ({exc})")
            continue
        for line_no, line in enumerate(text.splitlines(), start=1):
            if "\ufffd" in line:
                errors.append(f"{path}:{line_no}: Unicode replacement character")
            if any("\u0e00" <= char <= "\u0e7f" for char in line):
                errors.append(f"{path}:{line_no}: unexpected Thai character")
            if any(
                ord(char) < 32 and char not in {"\t", "\n", "\r"}
                for char in line
            ):
                errors.append(f"{path}:{line_no}: unexpected control character")
    return errors


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    root = args.root.resolve()
    errors = validate(root)
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Text integrity OK: {root}")


if __name__ == "__main__":
    main()
