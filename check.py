import argparse
import sys
from http.client import HTTPException
from pathlib import Path
from urllib.request import urlopen

from page import clean
from report import render
from rules import ERROR, check


def read(source):
    if source.lower().startswith(("http://", "https://")):
        with urlopen(source, timeout=12) as response:
            return response.read().decode(response.headers.get_content_charset() or "utf-8")
    return Path(source).read_text(encoding="utf-8")


def scan(sources, ignore):
    count, rows = 0, []
    failed = False
    for source in sources:
        try:
            html = read(source)
            if not html.lstrip("\ufeff").strip() or "\0" in html:
                raise ValueError("пустая страница или двоичный файл")
            total, findings = check(html, ignore)
        except (OSError, ValueError, LookupError, HTTPException, AssertionError) as exc:
            print(f"{source}: не удалось проверить страницу: {exc}", file=sys.stderr)
            failed = True
            continue
        count += total
        for pair, level, message, left, right in findings:
            print(f"{source}:{pair.line}: {level}: {message} | ru: {pair.ru} | kk: {pair.kk or '—'}")
            rows.append((source, pair, level, message, left, right))
    return count, rows, failed


def main(argv=None):
    parser = argparse.ArgumentParser(description="Проверить переводы data-kk")
    parser.add_argument("sources", nargs="+", help="файл HTML или URL")
    parser.add_argument("--report", type=Path, help="путь к HTML-отчёту")
    parser.add_argument("--ignore", type=Path, help="исключения, по одному на строку")
    args = parser.parse_args(argv)
    try:
        ignore = set()
        if args.ignore:
            ignore = {clean(s) for s in args.ignore.read_text(encoding="utf-8-sig").splitlines()}
        count, rows, failed = scan(args.sources, ignore)
        if args.report:
            inputs = [Path(s).resolve() for s in args.sources if "://" not in s]
            if args.ignore:
                inputs.append(args.ignore.resolve())
            if args.report.resolve() in inputs:
                raise ValueError("отчёт перезапишет входной файл")
            args.report.write_text(render(rows, count, failed), encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 2
    print(f"Пар: {count}, сообщений: {len(rows)}")
    if any(row[2] == ERROR for row in rows):
        return 1
    return 2 if failed else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if not stream.isatty():
            stream.reconfigure(encoding="utf-8")
    sys.exit(main())
