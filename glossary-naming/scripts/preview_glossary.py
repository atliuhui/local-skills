#!/usr/bin/env python3
"""预览 glossary/glossary.csv 中全部业务术语及其标准命名。"""

from __future__ import annotations

import argparse
import json
import sys
import unicodedata
from pathlib import Path

from resolve_names import (
    DataError,
    load_glossary,
    load_words,
    resolve_paths,
    resolve_term,
)

SELECTABLE_COLUMNS = (
    "split_words",
    "pascal_case",
    "camel_case",
    "kebab_case",
    "snake_case",
    "upper_case",
)


def cell_value(item: dict, column: str) -> str:
    if column == "term":
        return str(item["term"])
    if column in ("split_words", "missing"):
        return "|".join(item[column])
    names = item["names"] or {}
    return str(names.get(column, ""))


def display_width(text: str) -> int:
    width = 0
    for char in text:
        width += 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1
    return width


def pad(text: str, width: int) -> str:
    return text + " " * (width - display_width(text))


def render_table(columns: list[str], rows: list[dict[str, str]]) -> str:
    widths = [
        max([display_width(column), *(display_width(row[column]) for row in rows)])
        for column in columns
    ]
    lines = [
        "  ".join(pad(column, width) for column, width in zip(columns, widths)).rstrip(),
        "  ".join("-" * width for width in widths),
    ]
    for row in rows:
        lines.append(
            "  ".join(
                pad(row[column], width) for column, width in zip(columns, widths)
            ).rstrip()
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="预览 glossary.csv 中全部业务术语及标准命名")
    parser.add_argument("--words", help="words.csv 路径；默认从当前目录向上查找 glossary/words.csv")
    parser.add_argument(
        "--glossary",
        help="glossary.csv 路径；默认使用 words.csv 同目录的 glossary.csv",
    )
    parser.add_argument(
        "-f",
        "--format",
        choices=("table", "json"),
        default="table",
        help="输出格式，默认 table",
    )
    parser.add_argument(
        "--columns",
        default=",".join(SELECTABLE_COLUMNS),
        help=f"选择输出列（term 与 missing 始终输出），逗号分隔；可选：{', '.join(SELECTABLE_COLUMNS)}",
    )
    parser.add_argument(
        "--sort",
        choices=("term", *SELECTABLE_COLUMNS, "missing"),
        help="排序列（升序）；默认不排序，保持 glossary.csv 物理顺序",
    )
    args = parser.parse_args(argv)

    selected = [column.strip() for column in args.columns.split(",") if column.strip()]
    if not selected:
        print("error: --columns 至少指定一列", file=sys.stderr)
        return 2
    unknown = [column for column in selected if column not in SELECTABLE_COLUMNS]
    if unknown:
        print(
            f"error: 未知输出列 {', '.join(unknown)}；term 与 missing 始终输出，可选：{', '.join(SELECTABLE_COLUMNS)}",
            file=sys.stderr,
        )
        return 2
    columns = ["term", *selected, "missing"]

    try:
        words_path, glossary_path = resolve_paths(args.words, args.glossary)
        if glossary_path is None:
            raise DataError(f"找不到术语表：{Path(words_path).parent / 'glossary.csv'}")
        words = load_words(words_path)
        glossary = load_glossary(glossary_path)
    except DataError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    items = [resolve_term(entry["term"], words, glossary) for entry in glossary.values()]
    if args.sort:
        items.sort(key=lambda item: cell_value(item, args.sort))
    rows = [
        {column: cell_value(item, column) for column in columns} for item in items
    ]
    if args.format == "json":
        print(json.dumps({"items": rows}, ensure_ascii=False, indent=2))
    else:
        print(render_table(columns, rows))
    return 1 if any(item["missing"] for item in items) else 0


if __name__ == "__main__":
    raise SystemExit(main())
