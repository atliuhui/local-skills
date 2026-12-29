#!/usr/bin/env python3
"""基于仓库 glossary/words.csv 与 glossary.csv 生成中文业务术语的标准命名。"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from pathlib import Path

CAMEL_BOUNDARY_1 = re.compile(r"([a-z\d])([A-Z])")
CAMEL_BOUNDARY_2 = re.compile(r"([A-Z]+)([A-Z][a-z])")
ENGLISH_SEPARATOR = re.compile(r"[\s_-]+")
WHITESPACE = re.compile(r"\s+")


class DataError(Exception):
    pass


def normalize_text(value: str) -> str:
    return unicodedata.normalize("NFKC", value or "").strip()


def lookup_key(value: str) -> str:
    return WHITESPACE.sub(" ", normalize_text(value)).casefold()


def read_table(path: Path, required_columns: tuple[str, ...]) -> list[tuple[int, dict[str, str]]]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None:
                raise DataError(f"{path}: 缺少表头，应包含 {', '.join(required_columns)}")
            fieldnames = [normalize_text(name) for name in reader.fieldnames]
            missing_columns = [name for name in required_columns if name not in fieldnames]
            if missing_columns:
                raise DataError(
                    f"{path}: 缺少列 {', '.join(missing_columns)}，应包含 {', '.join(required_columns)}"
                )
            rows = []
            for line_number, row in enumerate(reader, start=2):
                cleaned = {
                    normalize_text(key): normalize_text(value)
                    for key, value in row.items()
                    if key is not None
                }
                rows.append((line_number, cleaned))
            return rows
    except OSError as exc:
        raise DataError(f"无法读取 {path}: {exc.strerror or exc}") from exc


def load_words(path: Path) -> dict[str, dict[str, str]]:
    rows = read_table(path, ("term", "en"))
    words: dict[str, dict[str, str]] = {}
    for line_number, row in rows:
        term = row.get("term", "")
        if not term:
            continue
        key = lookup_key(term)
        if key in words:
            raise DataError(f"{path}:{line_number}: 重复的基础词“{term}”")
        words[key] = {
            "term": term,
            "en": row.get("en", ""),
        }
    if not words:
        raise DataError(f"{path}: 基础词表为空")
    return words


def load_glossary(path: Path) -> dict[str, dict[str, object]]:
    rows = read_table(path, ("term", "split_words"))
    glossary: dict[str, dict[str, object]] = {}
    for line_number, row in rows:
        term = row.get("term", "")
        if not term:
            continue
        key = lookup_key(term)
        if key in glossary:
            raise DataError(f"{path}:{line_number}: 重复的术语“{term}”")
        split_words = [
            normalize_text(part)
            for part in row.get("split_words", "").split("|")
            if normalize_text(part)
        ]
        if not split_words:
            raise DataError(f"{path}:{line_number}: 术语“{term}”缺少 split_words")
        glossary[key] = {"term": term, "split_words": split_words}
    return glossary


def find_glossary_dir() -> Path | None:
    cwd = Path.cwd().resolve()
    for directory in (cwd, *cwd.parents):
        candidate = directory / "glossary"
        if (candidate / "words.csv").is_file():
            return candidate
    return None


def resolve_paths(words_arg: str | None, glossary_arg: str | None) -> tuple[Path, Path | None]:
    if words_arg:
        words_path = Path(words_arg).expanduser()
    else:
        glossary_dir = find_glossary_dir()
        if glossary_dir is None:
            raise DataError(
                "未找到 glossary/words.csv；请在项目根目录运行，或使用 --words 指定基础词表路径"
            )
        words_path = glossary_dir / "words.csv"
    if not words_path.is_file():
        raise DataError(f"找不到基础词表：{words_path}")

    if glossary_arg:
        glossary_path = Path(glossary_arg).expanduser()
        if not glossary_path.is_file():
            raise DataError(f"找不到术语表：{glossary_path}")
        return words_path, glossary_path

    sibling = words_path.parent / "glossary.csv"
    return words_path, sibling if sibling.is_file() else None


def segment_term(term: str, words: dict[str, dict[str, str]]) -> tuple[list[str], list[str]]:
    text = lookup_key(term)
    if not text:
        return [], []
    max_length = max(len(key) for key in words)
    length = len(text)
    best: list[tuple[int, int] | None] = [None] * (length + 1)
    previous: list[tuple[int, str | None] | None] = [None] * (length + 1)
    best[0] = (0, 0)

    for start in range(length):
        state = best[start]
        if state is None:
            continue
        covered, tokens = state
        for end in range(start + 1, min(length, start + max_length) + 1):
            matched = text[start:end]
            if matched not in words:
                continue
            candidate = (covered + (end - start), tokens + 1)
            current = best[end]
            if current is None or candidate[0] > current[0] or (
                candidate[0] == current[0] and candidate[1] < current[1]
            ):
                best[end] = candidate
                previous[end] = (start, matched)
        candidate = (covered, tokens + 1)
        current = best[start + 1]
        if current is None or candidate[0] > current[0] or (
            candidate[0] == current[0] and candidate[1] < current[1]
        ):
            best[start + 1] = candidate
            previous[start + 1] = (start, None)

    pieces: list[tuple[str | None, str]] = []
    cursor = length
    while cursor > 0:
        step = previous[cursor]
        if step is None:
            raise DataError(f"分词失败：{term}")
        start, matched = step
        pieces.append((matched, text[start:cursor]))
        cursor = start
    pieces.reverse()

    split_words: list[str] = []
    missing: list[str] = []
    unknown_chars: list[str] = []
    for matched, raw in pieces:
        if matched is None:
            unknown_chars.append(raw)
            continue
        if unknown_chars:
            span = "".join(unknown_chars)
            split_words.append(span)
            missing.append(span)
            unknown_chars = []
        split_words.append(words[matched]["term"])
    if unknown_chars:
        span = "".join(unknown_chars)
        split_words.append(span)
        missing.append(span)
    return split_words, missing


def tokenize_en(value: str) -> list[str]:
    prepared = normalize_text(value)
    prepared = CAMEL_BOUNDARY_1.sub(r"\1 \2", prepared)
    prepared = CAMEL_BOUNDARY_2.sub(r"\1 \2", prepared)
    return [
        token.lower()
        for token in ENGLISH_SEPARATOR.split(prepared)
        if token
    ]


def resolve_tokens(
    split_words: list[str], words: dict[str, dict[str, str]]
) -> tuple[list[str], list[str]]:
    tokens: list[str] = []
    unresolved: list[str] = []
    for word in split_words:
        entry = words.get(lookup_key(word))
        if entry is None:
            unresolved.append(word)
            continue
        en_tokens = tokenize_en(entry["en"])
        if not en_tokens:
            unresolved.append(word)
            continue
        tokens.extend(en_tokens)
    return tokens, unresolved


def build_names(tokens: list[str]) -> dict[str, str]:
    def capitalize(token: str) -> str:
        return token[:1].upper() + token[1:]

    return {
        "pascal_case": "".join(capitalize(token) for token in tokens),
        "camel_case": tokens[0] + "".join(capitalize(token) for token in tokens[1:]),
        "kebab_case": "-".join(tokens),
        "snake_case": "_".join(tokens),
        "upper_case": "_".join(tokens).upper(),
    }


def dedupe(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result


def resolve_term(
    term: str,
    words: dict[str, dict[str, str]],
    glossary: dict[str, dict[str, object]],
) -> dict[str, object]:
    normalized_term = normalize_text(term)
    curated = glossary.get(lookup_key(normalized_term))
    if curated is not None:
        split_words = list(curated["split_words"])
        missing_spans: list[str] = []
    else:
        split_words, missing_spans = segment_term(normalized_term, words)

    tokens, unresolved = resolve_tokens(split_words, words)
    missing = dedupe(missing_spans + unresolved)
    names = None if missing else build_names(tokens)
    return {
        "term": normalized_term,
        "split_words": split_words,
        "missing": missing,
        "names": names,
    }


def read_terms(positional: list[str]) -> list[str]:
    if positional:
        return [term for term in (normalize_text(value) for value in positional) if term]
    if sys.stdin is not None and not sys.stdin.isatty():
        return [term for term in (normalize_text(line) for line in sys.stdin) if term]
    return []


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    if sys.stdin is not None and hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="基于 glossary/words.csv 与 glossary.csv 为中文业务术语生成标准命名"
    )
    parser.add_argument("terms", nargs="*", metavar="TERM", help="待处理的中文业务术语")
    parser.add_argument("--words", help="words.csv 路径；默认从当前目录向上查找 glossary/words.csv")
    parser.add_argument(
        "--glossary",
        help="glossary.csv 路径；默认使用 words.csv 同目录的 glossary.csv（存在时）",
    )
    args = parser.parse_args(argv)

    terms = read_terms(args.terms)
    if not terms:
        print("error: 请传入至少一个业务术语，例如：resolve_names.py \"指标词条\"", file=sys.stderr)
        return 2

    try:
        words_path, glossary_path = resolve_paths(args.words, args.glossary)
        words = load_words(words_path)
        glossary = load_glossary(glossary_path) if glossary_path is not None else {}
        items = [resolve_term(term, words, glossary) for term in terms]
    except DataError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(json.dumps({"items": items}, ensure_ascii=False, indent=2))
    return 1 if any(item["missing"] for item in items) else 0


if __name__ == "__main__":
    raise SystemExit(main())
