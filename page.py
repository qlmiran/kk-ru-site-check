import re
from dataclasses import dataclass
from html.parser import HTMLParser

VOID = "area base br col embed hr img input link meta param source track wbr".split()
# Эти теги стоят внутри слова или фразы, пробела они не добавляют.
INLINE = "a abbr b bdi bdo cite code em font i kbd mark q s small span strong sub sup u wbr".split()
BLOCK = "address article aside blockquote div dl fieldset footer form h1 h2 h3 h4 h5 h6 header hr li main nav ol p pre section table ul".split()
# В HTML можно не закрывать эти теги: новый тег сам закрывает предыдущие.
CLOSES = {"li": ["li"], "option": ["option"], "td": ["td", "th"], "th": ["td", "th"],
          "tr": ["td", "th", "tr"], "dt": ["dt", "dd"], "dd": ["dt", "dd"]}
LISTS = {"ol", "ul", "menu", "select", "table", "dl"}


@dataclass
class Pair:
    line: int
    ru: str
    kk: str | None


def clean(text):
    return " ".join(text.replace("\u2060", "").split())  # \u2060 это невидимый символ «не переносить»


def without_tags(text):
    """В data-kk бывает разметка. Теги блоков заменяем пробелом, чтобы слова не слиплись."""
    return re.sub(r"</?([a-zA-Z][a-zA-Z0-9]*)[^>]*>",
                  lambda tag: "" if tag[1].lower() in INLINE else " ", text)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = [("", None, False)]
        self.pairs = []

    def close_before(self, tag, stops):
        for i in range(len(self.stack) - 1, 0, -1):
            name = self.stack[i][0]
            if name == tag:
                del self.stack[i:]
                break
            if name in stops:
                break

    def handle_starttag(self, tag, attrs):
        if tag in BLOCK:
            self.close_before("p", {"table"})
        for previous in CLOSES.get(tag, []):
            self.close_before(previous, LISTS)
        attrs = dict(attrs)
        _, pair, skip = self.stack[-1]
        if pair and (tag not in INLINE or "data-kk" in attrs):
            pair.ru += " "
        if tag in VOID:
            return
        if tag in ("head", "style", "script", "template") or self.not_russian(tag, attrs):
            skip = True
        if not skip and "data-kk" in attrs:
            pair = Pair(self.getpos()[0], "", clean(without_tags(attrs["data-kk"] or "")))
            self.pairs.append(pair)
        self.stack.append((tag, pair, skip))

    def not_russian(self, tag, attrs):
        """Кусок на другом языке или с пометкой «не переводить» проверять не нужно."""
        lang = (attrs.get("lang") or "ru").lower()
        foreign = tag != "html" and not lang.startswith("ru")
        return foreign or (attrs.get("translate") or "").lower() == "no"

    def handle_endtag(self, tag):
        pair = self.stack[-1][1]
        if pair and tag not in INLINE:
            pair.ru += " "
        self.close_before(tag, set())

    def handle_data(self, data):
        _, pair, skip = self.stack[-1]
        if skip:
            return
        if pair:
            pair.ru += data
        elif data.strip():
            leading = data[:len(data) - len(data.lstrip())]
            line = self.getpos()[0] + leading.count("\n")
            self.pairs.append(Pair(line, clean(data), None))


def parse(html):
    page = Page()
    page.feed(html)
    page.close()
    for pair in page.pairs:
        pair.ru = clean(pair.ru)
    return page.pairs
