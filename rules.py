import re

from page import parse
from values import unmatched

ERROR = "ошибка"
WARN = "предупреждение"
CYR = r"[а-яёәғқңөұүһі]"
KAZAKH = re.compile("[әғқңөұүһі]", re.I)
# Этих слов в казахском нет. Остальные считаем, только если нет ни одной казахской буквы.
RUSSIAN = re.compile(r"\b(для|или|это|что|при|если|цена|время|ваш)\b", re.I)
SHORT_RUSSIAN = re.compile(r"\b(как|мы|вы|на|по|без|до|от)\b", re.I)
WORD = re.compile(r"[a-zа-яёәғқңөұүһі]+", re.I)
LOOKALIKE = set("aceopxyihkmtb")


def latin_letters(text):
    """Места латинских букв, спрятанных в кириллическом слове: «бiздің» с латинской i."""
    marks = []
    for word in WORD.finditer(text):
        latin = [i for i in range(word.start(), word.end()) if text[i].isascii()]
        # «Kaspiмен» не ошибка: буква s на кириллицу не похожа, это название.
        if len(latin) < len(word[0]) and all(text[i].lower() in LOOKALIKE for i in latin):
            marks += [(i, i + 1) for i in latin]
    return marks


def mixed(text, side):
    marks = latin_letters(text)
    if marks:
        letters = ", ".join(text[a:b] for a, b in marks)
        left, right = (marks, []) if side == "ru" else ([], marks)
        yield ERROR, f"Латиница внутри кириллицы ({side}): {letters}", left, right


def label(text):
    """Кириллические слова и числа без значков: «• Тест-драйв» и «тест драйв» дают одно и то же."""
    return " ".join(re.findall(rf"{CYR}+|\d+", text.casefold()))


def excluded(text, ignore):
    # Короткая метка вроде «B» или «VIP» не мешает, а английское предложение исключать нельзя.
    english = re.search(r"[a-z]{4,}", text, re.I)
    return text.casefold() in ignore or (not english and label(text) in ignore)


def issues(pair, ignore):
    ru, kk = pair.ru, pair.kk
    yield from mixed(ru, "ru")
    if kk is None:
        if re.search("[а-яё]", ru, re.I) and not excluded(ru, ignore):
            yield ERROR, "Нет data-kk", [], []
        return
    if not kk:
        yield ERROR, "Пустой data-kk", [], []
        return
    yield from mixed(kk, "kk")
    left, right = unmatched(ru, kk), unmatched(kk, ru)
    if left or right:
        a = ", ".join(ru[i:j] for i, j in left) or "—"
        b = ", ".join(kk[i:j] for i, j in right) or "—"
        yield ERROR, f"Числа расходятся (ru: {a}, kk: {b})", left, right
    if ru.casefold() == kk.casefold() and re.search(CYR, ru, re.I):
        short = len(ru) <= 12 and " " not in ru
        yield WARN if short else ERROR, "Тексты совпадают", [], []
        return
    word = RUSSIAN.search(kk)
    if not word and not KAZAKH.search(kk):
        word = SHORT_RUSSIAN.search(kk)
    if word:
        yield WARN, f"Возможно, осталось русское слово «{word[0]}»", [], [word.span()]


def check(html, ignore=()):
    pairs = parse(html)
    names = {text.casefold() for text in ignore} | {label(text) for text in ignore}
    names.discard("")
    findings = [(p, *issue) for p in pairs for issue in issues(p, names)]
    return sum(p.kk is not None for p in pairs), findings
