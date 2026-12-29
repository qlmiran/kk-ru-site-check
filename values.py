import re
from collections import Counter
from decimal import Decimal

PHONE = r"(?<!\d)(?:\+?7|8)[ -]?\(?\d{3}\)?[ -]?\d{3}[ -]?\d\d[ -]?\d\d(?!\d)"
DATE = r"(?:\d{4}-\d\d?-\d\d?|\d\d?[./-]\d\d?[./-](?:\d{4}|\d\d))(?!\d)"
TIME = r"\d{1,2}:\d{2}"
NUMBER = r"(?:\d{1,3}(?: \d{3})+(?!\d)|\d+)(?:[.,]\d+)?"
FACTOR = r"(?:тыс\.?|мың)"
ATOM = rf"(?:{DATE}|{TIME}|{NUMBER}(?: ?{FACTOR})?(?: ?%)?)"
DASH = r" *(?:[-–—‑−]|до) *"
# «9:00-ден 18:00-ге дейін»: без слова «дейін» это не диапазон, а два разных числа.
FROM = r"-?(?:дан|ден|тан|тен|нан|нен) +"
UNTIL = r"(?=-?(?:ға|ге|қа|ке|на|не)? *дейін)"
SIZE = rf"{NUMBER}(?: *[xх×] *{NUMBER})+"
RANGE = rf"(?P<a>{ATOM})(?:{DASH}(?P<b>{ATOM})|{FROM}(?P<c>{ATOM}){UNTIL})?"
TOKEN = re.compile(rf"(?P<phone>{PHONE})|(?P<size>{SIZE})|{RANGE}", re.I)


def number(raw):
    """Число без слова «тыс.» и знака процента: «12 тыс.» даёт 12."""
    return Decimal(re.sub(rf"{FACTOR}|[ %]", "", raw.lower()).replace(",", "."))


def scalar(raw):
    text = raw.lower().replace(" ", "")
    if ":" in text:
        hour, minute = text.split(":")
        return f"{int(hour)}:{minute}"
    if re.fullmatch(DATE, text):
        parts = re.split(r"[./-]", text)
        if len(parts[0]) == 4:
            parts.reverse()
        return ".".join(n.zfill(2) for n in parts)
    suffix = "%" if text.endswith("%") else ""
    value = number(text)
    if re.search(FACTOR, text):
        value *= 1000
    text = f"{value:f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text + suffix


def key(match):
    if match["phone"]:
        return "+7" + re.sub(r"\D", "", match[0])[1:]
    if match["size"]:
        return "×".join(scalar(n) for n in re.split("[xх×]", match[0].lower()))
    first = scalar(match["a"])
    end = match["b"] or match["c"]
    if not end:
        return first
    if re.search(FACTOR, end, re.I) and re.fullmatch(NUMBER, match["a"]):
        # «12–15 тыс.» это 12 000–15 000, а «500–2 тыс.» начинается с пятисот.
        if number(match["a"]) < number(end):
            first = scalar(match["a"] + "тыс")
    last = scalar(end)
    if last.endswith("%"):
        first = first.removesuffix("%")
    return first + "–" + last


def unmatched(text, other):
    """Вычёркиваем только одно вхождение за раз, чтобы заметить потерянный повтор."""
    left = Counter(key(m) for m in TOKEN.finditer(other))
    result = []
    for match in TOKEN.finditer(text):
        value = key(match)
        if left[value]:
            left[value] -= 1
        else:
            result.append(match.span())
    return result
