from html import escape

from rules import ERROR

HEAD = """<!doctype html>
<html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Проверка перевода</title>
<style>
*{box-sizing:border-box}body{background:#f2f5f7;color:#16293b;font:16px/1.5 "Segoe UI",Roboto,Arial,sans-serif;
max-width:940px;margin:auto;padding:16px;overflow-wrap:anywhere}
h1{font-size:1.7rem;margin:18px 0 6px}
header{margin-bottom:24px}article{margin:16px 0;background:white;padding:16px;
border-radius:12px;border:1px solid #d6dfe3}
small{color:#516272}strong{display:block;margin:6px 0 14px;color:#a32528}
.warn{color:#835100}section{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
h2{font-size:.85rem;color:#316260;border-top:1px solid #d6dfe3;padding-top:10px;margin:0 0 6px}
mark{background:#ffe298;color:#3c2600;border-radius:3px}
@media(max-width:480px){body{padding:10px}article{padding:12px}section{gap:12px}}
</style><body><h1>Проверка перевода</h1>"""


def highlight(text, spans):
    parts = []
    pos = 0
    for start, end in spans:
        parts.append(escape(text[pos:start]))
        parts.append("<mark>" + escape(text[start:end]) + "</mark>")
        pos = end
    return "".join(parts) + escape(text[pos:])


def card(source, pair, level, message, left, right):
    kind = "error" if level == ERROR else "warn"
    return f"""<article><small>{escape(source)} · строка {pair.line}</small>
<strong class="{kind}">{escape(level)} · {escape(message)}</strong><section>
<div><h2>Русский</h2>{highlight(pair.ru, left) or "—"}</div>
<div lang="kk"><h2 lang="ru">Казахский</h2>{highlight(pair.kk or "", right) or "—"}</div>
</section></article>"""


def render(rows, count, failed=False):
    errors = sum(row[2] == ERROR for row in rows)
    header = f"<header>Пар: {count} · Ошибок: {errors} · Предупреждений: {len(rows)-errors}</header>"
    body = "".join(card(*row) for row in rows)
    if failed:
        header += "<p>Проверка неполная. Ошибки чтения указаны в консоли.</p>"
    elif not rows:
        body = "<p>Расхождений не найдено.</p>"
    return HEAD + header + body + "</body></html>"
