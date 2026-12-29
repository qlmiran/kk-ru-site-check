import unittest

from rules import ERROR, WARN, check
from values import unmatched


class ValueTests(unittest.TestCase):
    def test_thousands(self):
        for a in ("12 000", "12000", "12 тыс.", "12 мың", "12тыс"):
            self.assertEqual(unmatched(a, "12 000"), [], a)

    def test_fraction(self):
        self.assertEqual(unmatched("1,25 тыс.", "1250"), [])

    def test_order(self):
        self.assertEqual(check('<p data-kk="90 минут, 12 мың">12&nbsp;000 за 90 минут')[1], [])

    def test_repetition(self):
        self.assertEqual(unmatched("5 и 5", "5"), [(4, 5)])

    def test_phone_formats(self):
        self.assertEqual(unmatched("+7 (700) 000-00-00", "8 700 000 00 00"), [])

    def test_phone_one_span(self):
        phone = "+7 700 000 00 00"
        self.assertEqual(unmatched(phone, "+7 700 000 00 01"), [(0, len(phone))])

    def test_percentage(self):
        self.assertEqual(unmatched("10 %", "10"), [(0, 4)])
        self.assertEqual(unmatched("10%–20%", "10-20 %"), [])

    def test_size(self):
        self.assertEqual(unmatched("12 х 16", "12×16"), [])
        self.assertEqual(unmatched("12x16", "16×12"), [(0, 5)])

    def test_date(self):
        self.assertEqual(unmatched("1.2.2026", "2026-02-01"), [])
        self.assertEqual(unmatched("01.02.2026", "02.01.2026"), [(0, 10)])

    def test_percent_after_date(self):
        self.assertEqual(unmatched("10.02.2026%", "дата"), [(0, 10)])

    def test_midnight(self):
        self.assertEqual(unmatched("00:00", "0:00"), [])

    def test_range(self):
        self.assertEqual(unmatched("9:00–18:00", "09:00 - 18:00"), [])
        self.assertEqual(unmatched("9:00–18:00", "18:00–9:00"), [(0, 10)])

    def test_case_endings(self):
        html = '<p data-kk="9:00&#8288;-&#8288;ден 19:00-ге дейін">С 9:00 до 19:00'
        self.assertEqual(check(html)[1], [])

    def test_kazakh_range_needs_until(self):
        self.assertEqual(unmatched("от 10 до 20", "10-нан 20-ға дейін"), [])
        self.assertEqual(unmatched("12–15 тыс.", "12 мыңнан 15 мыңға дейін"), [])
        self.assertEqual(unmatched("с 9:00 идёт 2 часа", "9:00-ден 2 сағат өтеді"), [])

    def test_range_from_hundreds(self):
        self.assertEqual(unmatched("500–2 тыс. ₸", "500–2 000 ₸"), [])
        self.assertEqual(unmatched("500–2 тыс. ₸", "500 000–2 000 ₸"), [(0, 10)])

    def test_price_range(self):
        self.assertEqual(unmatched("12–15 тыс.", "12 000 — 15 000"), [])
        self.assertEqual(unmatched("12–15 тыс.", "15000 и 12000"), [(0, 10)])

    def test_diff_message(self):
        rows = check('<p data-kk="90 минут, 12 мың">90 минут, 13 000')[1]
        self.assertEqual(rows[0][1], ERROR)
        self.assertIn("13 000", rows[0][2])
        self.assertIn("12 мың", rows[0][2])
        self.assertNotIn("90", rows[0][2])


class RuleTests(unittest.TestCase):
    def test_extra_number_in_translation(self):
        # Лишнее число есть только в казахском тексте: русская сторона «чистая».
        found = check('<p data-kk="Бағасы 12 000 ₸, 2 сағат">Цена 12 000 ₸</p>')[1]
        self.assertEqual([f[1] for f in found], [ERROR])

    def test_missing(self):
        self.assertIn("Нет data-kk", check("<p>Записаться")[1][0][2])

    def test_numeric_only(self):
        self.assertEqual(check("<p>12 000 ₸<p>+7 700 000 00 00<p>BC1")[1], [])

    def test_names(self):
        rows = check("<p>Зенит<p>Зенит открыт", {"Зенит"})[1]
        self.assertEqual([r[0].ru for r in rows], ["Зенит открыт"])

    def test_exceptions_keep_extra_numbers(self):
        rows = check("<p>Фото 15<p>VIP • фото", {"Фото"})[1]
        self.assertEqual([r[0].ru for r in rows], ["Фото 15"])

    def test_ignore_marks_and_english(self):
        html = "<p>• Тест-драйв<p>Please enter your number in Телефон"
        rows = check(html, {"Тест-драйв", "Телефон"})[1]
        self.assertEqual([r[0].ru for r in rows], ["Please enter your number in Телефон"])

    def test_ignore_does_not_hide_difference(self):
        self.assertEqual(check('<p data-kk="Бағасы 1">Цена 2', {"Цена 2"})[1][0][1], ERROR)

    def test_empty(self):
        for attr in ('data-kk', 'data-kk=" "', 'data-kk="&nbsp;"'):
            self.assertIn("Пустой", check(f"<p {attr}>Слово")[1][0][2])

    def test_short_copy(self):
        self.assertEqual(check('<p data-kk="Автомат">Автомат')[1][0][1], WARN)

    def test_long_copy(self):
        rows = check('<p data-kk="Цена за урок">Цена за урок')[1]
        self.assertEqual([row[1] for row in rows], [ERROR])

    def test_russian_words(self):
        self.assertEqual(check('<p data-kk="Для вас">Предложение')[1][0][1], WARN)

    def test_kazakh_letters(self):
        for c in "әғқңөұүһіӘҒҚҢӨҰҮҺІ":
            self.assertEqual(check(f'<p data-kk="на {c}">Урок')[1], [], c)

    def test_russian_word_next_to_kazakh(self):
        self.assertEqual(check('<p data-kk="Сабақ для вас">Урок для вас')[1][0][1], WARN)

    def test_category_is_not_a_russian_word(self):
        self.assertEqual(check('<p data-kk="В санаты">Категория В')[1], [])

    def test_brand_with_kazakh_ending(self):
        self.assertEqual(check('<p data-kk="Kaspiмен төлеу">Оплата Kaspi')[1], [])

    def test_homoglyphs(self):
        for c in "ihoacepxykmtIHOACEPXYKMTB":
            row = check(f'<p data-kk="С{c}з">Вы')[1][0]
            self.assertEqual((row[1], row[4]), (ERROR, [(1, 2)]), c)

    def test_mixed_russian(self):
        self.assertEqual(check('<p data-kk="Баға">Цeна')[1][0][3], [(1, 2)])

    def test_separate_scripts(self):
        self.assertEqual(check('<p data-kk="WhatsApp арқылы">Через WhatsApp')[1], [])
