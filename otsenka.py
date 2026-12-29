import random
import re
from collections import Counter
from pathlib import Path

from page import parse
from rules import check

EXAMPLES = Path(__file__).parent / "examples"
PAIR = re.compile(r' data-kk="([^"]*)">([^<]+)<')
LETTERS = dict(zip("іоасерхукмт", "ioacepxykmt"))


def baseline(html):
    result = set()
    for p in parse(html):
        if p.kk is not None and len(re.findall(r"\d+", p.ru)) != len(re.findall(r"\d+", p.kk)):
            result.add(p.line)
    return result


def detected(html):
    return {row[0].line for row in check(html)[1]}


def variants(kk, ru):
    yield "пропуск", None
    yield "пусто", ""
    yield "копия", ru
    if not re.search(r"\d", kk):
        yield "русский", "это для вас"
    for match in re.finditer(r"\d+", kk):
        i = match.end() - 1
        new = random.choice("0123456789".replace(kk[i], ""))
        yield "число", kk[:i] + new + kk[i+1:]
    for old, new in LETTERS.items():
        if old in kk:
            yield "латиница", kk.replace(old, new, 1)


def mutations(html):
    for match in PAIR.finditer(html):
        kk, ru = match.groups()
        line = html.count("\n", 0, match.start()) + 1
        for kind, replacement in variants(kk, ru):
            attr = "" if replacement is None else f' data-kk="{replacement}"'
            changed = html[:match.start()] + attr + html[match.end(1)+1:]
            yield line, kind, changed


def score(name, method, pages):
    hits, total = Counter(), Counter()
    false = 0
    for html in pages:
        clean = method(html)
        false += len(clean)
        for line, kind, changed in mutations(html):
            total[kind] += 1
            if line in method(changed) - clean:
                hits[kind] += 1
    tp = hits.total()
    print(name, ", ".join(f"{k} {hits[k]}/{n}" for k, n in total.items()))
    print(f"Найдено {tp} из {total.total()} ({tp/total.total():.1%}), "
          f"ложных строк на правильных страницах: {false}")


def main():
    pages = [(EXAMPLES / f).read_text(encoding="utf-8") for f in ("drive.html", "coffee.html")]
    for name, method in [("Правила", detected), ("Подсчёт чисел", baseline)]:
        random.seed(42)
        score(name, method, pages)


if __name__ == "__main__":
    main()
