import unittest

from page import Pair, parse
from rules import check


class PageTests(unittest.TestCase):
    def test_unclosed_p(self):
        html = '<p data-kk="Бір">Раз<b>!</b><p>Два'
        self.assertEqual(parse(html), [Pair(1, "Раз!", "Бір"), Pair(1, "Два", None)])

    def test_block_closes_p(self):
        self.assertEqual(parse('<p data-kk="Бір">Раз<div>Два</div>')[-1].kk, None)

    def test_nested_lists(self):
        html = '<ul><li data-kk="А">А<ul><li>Б<li>В</ul>Г<li>Д</ul>'
        self.assertEqual([(p.ru, p.kk) for p in parse(html)], [("А Б В Г", "А"), ("Д", None)])

    def test_unclosed_items(self):
        html = '<ol><li data-kk="Бір">Раз<li data-kk="Екі">Два</ol>'
        self.assertEqual([p.ru for p in parse(html)], ["Раз", "Два"])

    def test_nested_pairs(self):
        html = '<div data-kk="Бағасы 5">Цена <b data-kk="2-күн">День 3</b>5</div>'
        self.assertEqual([p.ru for p in parse(html)], ["Цена 5", "День 3"])
        count, rows = check(html)
        self.assertEqual(count, 2)
        self.assertEqual([r[0].ru for r in rows], ["День 3"])

    def test_void_tags(self):
        html = '<p data-kk="Бір<br>екі">Раз<br>два<img src="x"><br/>три</p>Четыре'
        self.assertEqual(parse(html), [Pair(1, "Раз два три", "Бір екі"), Pair(1, "Четыре", None)])

    def test_entities(self):
        html = '<b data-kk="Бағасы&#10;12&nbsp;000">Цена&#10;12&#8239;000</b>'
        self.assertEqual(parse(html), [Pair(1, "Цена 12 000", "Бағасы 12 000")])

    def test_line_for_uncovered_text(self):
        self.assertEqual(parse("<div>\n \n  Здравствуйте</div>")[0].line, 3)

    def test_inline_markup_line(self):
        html = '\n<p\n data-kk="Бағасы <b>9</b>">Цена <span>9</span></p>'
        self.assertEqual(parse(html), [Pair(2, "Цена 9", "Бағасы 9")])

    def test_ignored_sections(self):
        html = '<head><title>Сайт</title></head><style>текст</style><script>"Привет"</script>'
        self.assertEqual(parse(html + '<template>Шаблон</template><!-- Скрыто -->'), [])

    def test_translation_flags(self):
        html = '<html lang="ru"><body><div translate="NO"><p>Раз</p></div><i lang="en">Two</i>Три'
        self.assertEqual(parse(html), [Pair(1, "Три", None)])

    def test_russian_lang_is_checked(self):
        html = '<body lang="ru"><p data-kk="Сабақ 12 000">Занятие 14 000</p><p lang="ru-KZ">Без перевода</p>'
        self.assertEqual(len(check(html)[1]), 2)

    def test_table_cells_do_not_stick(self):
        html = '<table><tr data-kk="1-топ <i>12</i> 000 ₸"><td>1</td><td>12 000 ₸</td></tr></table>'
        self.assertEqual(parse(html), [Pair(1, "1 12 000 ₸", "1-топ 12 000 ₸")])

    def test_unclosed_options(self):
        html = '<select><option data-kk="Қолма-қол">Наличные<option>Картой</select>'
        self.assertEqual([r[0].ru for r in check(html)[1]], ["Картой"])

    def test_unclosed_cells(self):
        html = '<table><tr><td data-kk="Бір">Раз<td>Два<tr><td>Три</table>Четыре'
        self.assertEqual([p.kk for p in parse(html)], ["Бір", None, None, None])

    def test_inline_tag_keeps_word(self):
        self.assertEqual(parse('<p data-kk="Бес">Пя<b>ть</b></p>')[0].ru, "Пять")

    def test_child_is_covered(self):
        self.assertEqual(check('<section data-kk="Қош келдіңіз"><b>Добро пожаловать</b></section>'), (1, []))

    def test_text_outside_child(self):
        html = '<div>Цена <span data-kk="Екі">Два</span> рубля</div>'
        self.assertEqual([r[0].ru for r in check(html)[1]], ["Цена", "рубля"])
