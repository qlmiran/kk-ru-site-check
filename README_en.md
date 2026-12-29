# kk-ru-site-check

Check Russian and Kazakh business pages before publishing. The Russian text is inside the element and the Kazakh text is in `data-kk`.

```html
<p data-kk="Сабақ 90 минут, бағасы 12 000 ₸">Занятие 90 минут, цена 14 000 ₸</p>
```

The checker reports a price mismatch on line 1 and exits with code 1. The matching duration is left alone.

## Run

Use Python 3.11 with the standard library.

```powershell
python check.py examples/drive.html examples/coffee.html
python check.py page.html --ignore ignore.txt --report otchet.html
python check.py https://example.org/
python -m unittest discover -s tests
python otsenka.py
```

Use your own URL and a UTF-8 list of names or shared labels, one per line. The list applies only to missing translations. Exit codes are 0 for no errors, 1 for translation errors and 2 for input or output failures. Messages and the offline HTML report are in Russian.

The parser tracks open tags. Each text node belongs to its closest translated parent. Rules compare numeric values with repeats, flag missing or copied translations and look for mixed alphabets. The report escapes page text and highlights differences.

## Results and limits

70 tests pass. A script breaks one line at a time in two correct pages. The checker noticed 190 of 191 changes (99.5%) and raised no false alerts on the correct pages. Simply counting numbers on both sides noticed 12 (6.3%) with 2 false alerts.

The script creates the same kinds of errors the rules were written for, so 99.5% says nothing about real sites. I also checked [four of my own sites](REAL.md): 252 pairs, 26 alerts, and every one of them was false. With a list of exceptions 4 false alerts remain.

The checker does not see text added by JavaScript, does not understand numbers written as words and misses two prices swapped inside one sentence.

Code and the invented example pages: [MIT](LICENSE). My sites are not included.

Made with help from AI assistants.
