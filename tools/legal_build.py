"""Страницы оферты и политики из docx (pandoc -> html). Запуск: python3 tools/legal_build.py"""
import re, subprocess, pathlib, html
root = pathlib.Path(__file__).resolve().parent.parent
docs = [
 ('oferta', 'Публичная оферта', sorted(pathlib.Path('/mnt/user-data/uploads').glob('51a0351c-*.docx'))[0]),
 ('privacy', 'Политика обработки персональных данных', sorted(pathlib.Path('/mnt/user-data/uploads').glob('73e63321-*.docx'))[0]),
]
def convert(path):
    h = subprocess.run(['pandoc', str(path), '-t', 'html5', '--wrap=none'], capture_output=True, text=True, check=True).stdout
    h = re.sub(r'</?(u|mark)>', '', h)
    paras = re.findall(r'<p>(.*?)</p>', h, flags=re.S)
    out, lst, first, seen_num = [], [], True, False
    def flush():
        nonlocal lst
        if lst: out.append('<ul>' + ''.join(f'<li>{x}</li>' for x in lst) + '</ul>'); lst = []
    for p in paras:
        p = p.strip()
        if not p: continue
        if p.startswith('- '):
            lst.append(p[2:]); continue
        flush()
        m = re.fullmatch(r'<strong>(.*?)</strong>', p, flags=re.S)
        if m and first: out.append(f'<h1>{m.group(1)}</h1>'); first = False
        elif m and not seen_num and not re.match(r'\d', m.group(1)): out.append(f'<p class="legal-sub">{m.group(1)}</p>')
        elif m:
            seen_num = True; out.append(f'<h2>{m.group(1)}</h2>')
        else: out.append(f'<p>{p}</p>'); first = False if first and not m else first
    flush()
    res = '\n'.join(out)
    # правки редакции 22.12.2026 (по присланным PDF)
    res = res.replace('с момента ее размещения Организатором', 'с момента ее размещения на сайте https://russkiekrasavici.ru Организатором')
    res = res.replace('Telegram: t.me/zlakolya</p>', 'Telegram: t.me/zlakoly</p>\n<p>Сайт: https://russkiekrasavici.ru</p>')
    res = res.replace('<a href="https://t.me/zlakolya">https://t.me/zlakolya</a></p>', '<a href="https://t.me/zlakoly">https://t.me/zlakoly</a></p>\n<p>Сайт: https://russkiekrasavici.ru</p>')
    return res
tpl = '''<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#350913">
  <title>{title} — ЯВЬ</title>
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="canonical" href="https://russkiekrasavici.ru/{slug}/">
  <link rel="stylesheet" href="/css/style.css?v=yav4">
  <link rel="stylesheet" href="/css/legal.css?v=1">
</head>
<body class="legal-page">
  <header class="legal-top"><div class="legal-wrap"><a class="legal-back" href="/"><span class="legal-arrow" aria-hidden="true">←</span> ЯВЬ</a></div></header>
  <main class="legal-wrap legal-doc">
{body}
  </main>
  <footer><div class="legal-wrap"><p>Индивидуальный предприниматель Злаказова Ольга Вячеславовна · ИНН 695206092417 · <a href="mailto:zlakolya@mail.ru">zlakolya@mail.ru</a></p></div></footer>
</body>
</html>
'''
for slug, title, path in docs:
    d = root / slug; d.mkdir(exist_ok=True)
    (d / 'index.html').write_text(tpl.format(title=title, slug=slug, body=convert(path)), encoding='utf-8')
    print(slug, (d / 'index.html').stat().st_size)
