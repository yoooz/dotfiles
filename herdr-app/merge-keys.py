#!/usr/bin/env python3
"""Merge mod keybindings into ~/.config/herdr-app/keys.json without clobbering defaults."""

from __future__ import annotations

import json
import os
import platform
import sys
import tempfile
from pathlib import Path


def keys_path() -> Path:
    app_home = os.environ.get("HERDR_APP_HOME")
    if app_home:
        return Path(app_home) / "keys.json"
    xdg_config = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg_config) if xdg_config else Path.home() / ".config"
    return base / "herdr-app" / "keys.json"


def merge_keys(data: dict, system: str) -> tuple[bool, list[str]]:
    changed = False
    notes: list[str] = []

    global_map = data.setdefault("global", {})
    if not isinstance(global_map, dict):
        raise ValueError("keys.json: 'global' must be an object")

    if system == "Darwin":
        global_bindings = (
            ("cmd-p", "mod.open:go-to", {None, "mod.open:picker"}),
            ("ctrl-cmd-g", "layout.toggle:panel", {None}),
        )
    else:
        global_bindings = (
            ("alt-p", "mod.open:go-to", {None}),
            ("alt-g", "layout.toggle:panel", {None}),
        )

    for trigger_key, action, replaceable in global_bindings:
        current = global_map.get(trigger_key)
        if current in replaceable:
            global_map[trigger_key] = action
            changed = True
        elif current != action:
            notes.append(
                f"herdr-app: global.{trigger_key} は既に {current!r} が設定されているため変更しませんでした"
            )

    section_bindings = (
        (
            "mod:go-to",
            (("ctrl-p", "go-to.up"), ("ctrl-n", "go-to.down")),
        ),
        (
            "mod:go-to > Input",
            (
                ("up", "go-to.up"),
                ("down", "go-to.down"),
                ("ctrl-p", "go-to.up"),
                ("ctrl-n", "go-to.down"),
            ),
        ),
    )

    for section, bindings in section_bindings:
        section_map = data.setdefault(section, {})
        if not isinstance(section_map, dict):
            raise ValueError(f"keys.json: '{section}' must be an object")

        for key, action in bindings:
            existing = section_map.get(key)
            if existing is None:
                section_map[key] = action
                changed = True
            elif existing != action:
                notes.append(
                    f"herdr-app: {section}.{key} は既に {existing!r} が設定されているため変更しませんでした"
                )

    return changed, notes


def write_atomic(path: Path, text: str) -> None:
    target = path.resolve() if path.is_symlink() else path
    fd, tmp_name = tempfile.mkstemp(prefix=".keys.json.", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp_name, target)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def main() -> int:
    path = keys_path()
    if not path.exists():
        print(f"herdr-app: keys.json がまだ存在しないためマージをスキップ: {path}")
        return 0

    raw = path.read_text(encoding="utf-8")
    data = json.loads(raw)
    if not isinstance(data, dict):
        print(f"herdr-app: keys.json のルートがオブジェクトではありません: {path}", file=sys.stderr)
        return 1

    changed, notes = merge_keys(data, platform.system())
    for note in notes:
        print(note)

    if changed:
        write_atomic(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        print(f"herdr-app: mod キーバインドをマージしました: {path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
