import re, json, sys, pathlib
rk = pathlib.Path('/home/claude/rk'); out = pathlib.Path('/home/claude/canvas')
blobs = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
mode = sys.argv[2] if len(sys.argv) > 2 else 'local'
def asset(rel):   # rel like assets/img/x.webp
    if mode == 'local': return str(rk / rel)
    return blobs[pathlib.Path(rel).name]
css = (rk / 'css/style.css').read_text(encoding='utf-8')
css = re.sub(r'url\("\.\./(assets/[^"]+)"\)', lambda m: f'url("{asset(m.group(1))}")', css)
for a, b in [('min-height: max(660px, 100svh)', 'min-height: 900px'),
             ('clamp(104px, 13vh, 140px)', '117px'),
             ('min-height: 74svh', 'min-height: 640px'),
             ('min-height: max(625px, 100svh); padding-bottom: max(84px, 10svh);', 'min-height: 760px; padding-bottom: 84px;'),
             ('clamp(300px, 46lvh, 435px)', '388px'),
             ('105lvh', '900px'),
             ('(min-width: 621px) and (max-aspect-ratio: 4/3)', '(min-width: 621px) and (max-width: 1100px) and (max-aspect-ratio: 4/3)')]:
    assert a in css, a; css = css.replace(a, b)
css = css.replace('body { margin: 0; line-height: 1.55; }', 'body { margin: 0; line-height: 1.55; }\n.rk-page { position: relative; }')
(out / 'site.css').write_text(css, encoding='utf-8')
html = (rk / 'index.html').read_text(encoding='utf-8')
body = html[html.index('<body>') + 6: html.index('<script src="js/main.js"></script>')]
body = body.replace('<div class="snow" aria-hidden="true"></div>\n', '')
body = re.sub(r'src="(assets/[^"]+)"', lambda m: f'src="{asset(m.group(1))}"', body)
body = body.replace('&nbsp;', ' ').replace(' loading="lazy" decoding="async"', '')
body = body.replace(' data-depth', '')
body = re.sub(r'\s*<!--.*?-->', '', body, flags=re.S)
body = '<div class="rk-page">\n' + body.strip() + '\n</div>'
if mode == 'local':
    (out / 'preview.html').write_text(f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="stylesheet" href="site.css"></head><body>{body}<script src="{rk}/js/main.js"></script></body></html>', encoding='utf-8')
else:
    css_url = blobs['site.css']
    sizes = {}
    import asyncio
    from playwright.async_api import async_playwright
    (out / 'preview.html').write_text(f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="stylesheet" href="site.css"></head><body>{body}<script src="{rk}/js/main.js"></script></body></html>', encoding='utf-8')
    async def baked(width):
        async with async_playwright() as p:
            b = await p.chromium.launch()
            pg = await b.new_page(viewport={'width': width, 'height': 900}, is_mobile=width < 500, reduced_motion='reduce')
            await pg.goto('file://' + str(out / 'preview.html')); await pg.wait_for_timeout(600)
            res = await pg.evaluate('''(() => { const t = document.querySelector('.thread');
              const svg = t.outerHTML.replace(/ style="[^"]*"/, ` style="height:${t.style.height}"`);
              const knots = [...document.querySelectorAll('.knot')].map(k => k.outerHTML).join(' ');
              return [svg, knots, document.documentElement.scrollHeight]; })()''')
            await b.close(); return res
    async def heights(width):
        async with async_playwright() as p:
            b = await p.chromium.launch()
            pg = await b.new_page(viewport={'width': width, 'height': 900}, is_mobile=width < 500, reduced_motion='reduce')
            await pg.goto('file://' + str(out / 'preview.html')); await pg.wait_for_timeout(600)
            r = await pg.evaluate('document.documentElement.scrollHeight')
            await b.close(); return r
    for fn, title, w, h in [('Main.dc.html', 'Русская красавица — десктоп', 1440, int(sys.argv[3])), ('Mobile.dc.html', 'Русская красавица — телефон', 390, int(sys.argv[4]))]:
        page_body = body
        if '<svg class="thread"' in body:
            svg, knots, real_h = asyncio.run(baked(w))
            i = page_body.index('<svg class="thread"'); j = page_body.index('</svg>', i) + 6
            l = page_body.rindex('</span>', 0, page_body.index('<section class="hero"')) + 7
            knots = re.sub(r'--ks: ([0-9.]+px);', r'width: \1;', knots)
            page_body = page_body[:i] + svg + '\n' + knots + page_body[l:]
        else:
            real_h = asyncio.run(heights(w))
        h = real_h
        sizes[fn] = h
        props = json.dumps({"$preview": {"width": w, "height": h}}, ensure_ascii=False)
        doc = f'''<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
<link rel="stylesheet" href="{css_url}">
</head>
<body>
<x-dc>
<helmet>
<style>
body{{margin:0}}
</style>
</helmet>
{page_body}
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{props}'>
class Component extends DCLogic {{
renderVals() {{
return {{}};
}}
}}
</script>
</body>
</html>
'''
        (out / 'project' / fn).write_text(doc, encoding='utf-8')
print('ok', mode, locals().get('sizes'))
