import io
import random
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

import check
from otsenka import EXAMPLES, baseline, detected, mutations
from report import render
from rules import ERROR


def run(*args):
    output = io.StringIO()
    with redirect_stdout(output), redirect_stderr(output):
        code = check.main(list(args))
    return code, output.getvalue()


class CliTests(unittest.TestCase):
    def test_examples(self):
        paths = [str(EXAMPLES / s) for s in ("drive.html", "coffee.html")]
        code, text = run(*paths)
        self.assertEqual(code, 0)
        self.assertIn("Пар: 18, сообщений: 0", text)

    def test_missing_path(self):
        code, text = run("no-such-input.html")
        self.assertEqual(code, 2)
        self.assertIn("no-such-input.html", text)

    def test_invalid_input(self):
        for data in ("  \n", "\x00binary", "\ufeff"):
            with patch("check.read", return_value=data):
                self.assertEqual(run("bad.html")[0], 2)

    def test_invalid_encoding(self):
        with patch.object(Path, "read_text", side_effect=UnicodeError("UTF-8")):
            code, text = run("bad.html")
        self.assertEqual(code, 2)
        self.assertIn("UTF-8", text)

    def test_url(self):
        with patch("check.urlopen") as request:
            response = request.return_value.__enter__.return_value
            response.headers.get_content_charset.return_value = "utf-8"
            response.read.return_value = "<p>Цена".encode()
            code, text = run("https://example.invalid/")
        self.assertEqual(code, 1)
        self.assertIn("Цена", text)
        request.assert_called_once_with("https://example.invalid/", timeout=12)

    def test_continue_on_url_failure(self):
        with patch("check.urlopen", side_effect=URLError("offline")):
            code, text = run("https://example.invalid/", str(EXAMPLES / "drive.html"))
        self.assertEqual(code, 2)
        self.assertIn("offline", text)
        self.assertIn("Пар: 9", text)

    def test_warn(self):
        with patch("check.read", return_value='<b data-kk="Автомат">Автомат'):
            code, text = run("a.html")
        self.assertEqual(code, 0)
        self.assertIn("предупреждение", text)

    def test_output(self):
        with patch("check.read", return_value='\n<p data-kk="Бағасы 10">Цена 20'):
            code, text = run("a.html")
        self.assertEqual(code, 1)
        for piece in ("a.html:2:", "ошибка", "Бағасы 10", "Цена 20"):
            self.assertIn(piece, text)

    def test_ignore(self):
        with patch("check.read", return_value="<p>Альфа<p>В, бета<p>B, бета"):
            with patch.object(Path, "read_text", return_value="Альфа\nБета\n"):
                code, text = run("a.html", "--ignore", "exceptions")
        self.assertEqual(code, 1)
        self.assertIn("В, бета", text)
        self.assertIn("сообщений: 1", text)

    def test_report(self):
        html = '<p data-kk="&quot; &amp; 99">Цена &lt;script&gt; 100'
        with patch("check.read", return_value=html), patch.object(Path, "write_text") as write:
            code, _ = run("a.html", "--report", "out.html")
        self.assertEqual(code, 1)
        page = write.call_args.args[0]
        for piece in ("&lt;script&gt;", "&quot; &amp;", "<mark>99</mark>", "<mark>100</mark>",
                      "Ошибок: 1", "viewport", "Русский", "Казахский"):
            self.assertIn(piece, page)
        self.assertNotIn("<script>", page)
        self.assertEqual(write.call_args.kwargs["encoding"], "utf-8")

    def test_escape_metadata(self):
        pair = check.check("<p>Текст")[1][0][0]
        page = render([("<b>", pair, ERROR, "<img>", [], [])], 0)
        self.assertIn("&lt;img&gt;", page)
        self.assertIn("&lt;b&gt;", page)

    def test_report_collision(self):
        with patch("check.read", return_value="<p>Текст"), patch.object(Path, "write_text") as write:
            self.assertEqual(run("page.html", "--report", "page.html")[0], 2)
        write.assert_not_called()

    def test_incomplete_report(self):
        self.assertIn("неполная", render([], 0, True))
        self.assertNotIn("не найдено", render([], 0, True))

    def test_narrow_layout(self):
        page = render([], 0)
        self.assertIn("width=device-width", page)
        self.assertIn("repeat(2,minmax(0,1fr))", page)
        self.assertIn("overflow-wrap:anywhere", page)
        self.assertIn("@media(max-width:480px)", page)

    def test_write_failure(self):
        with patch.object(Path, "write_text", side_effect=OSError("нет доступа")):
            code, text = run(str(EXAMPLES / "drive.html"), "--report", "out.html")
        self.assertEqual(code, 2)
        self.assertIn("нет доступа", text)


class EvaluationTests(unittest.TestCase):
    def test_mutations(self):
        random.seed(42)
        for path in EXAMPLES.glob("*.html"):
            html = path.read_text(encoding="utf-8")
            cases = list(mutations(html))
            self.assertGreaterEqual(len(cases), 40)
            self.assertEqual(len({x[2] for x in cases}), len(cases))
            for line, kind, changed in cases:
                diff = [i for i, (a, b) in enumerate(zip(html.splitlines(), changed.splitlines()), 1) if a != b]
                self.assertEqual(diff, [line], kind)

    def test_baseline_misses_replacement(self):
        html = '<p data-kk="Бағасы 10">Цена 11'
        self.assertEqual(baseline(html), set())
        self.assertEqual(detected(html), {1})
