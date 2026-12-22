"""Сборка index.html + css + js + assets в один автономный файл dist/russkaya-krasavitsa.html."""
import base64, re, pathlib
root = pathlib.Path(__file__).parent
mime = {'.woff': 'font/woff', '.woff2': 'font/woff2', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.png': 'image/png', '.svg': 'image/svg+xml'}
def data_uri(rel):
    p = root / rel
    return f'data:{mime[p.suffix]};base64,' + base64.b64encode(p.read_bytes()).decode()
html = (root / 'index.html').read_text(encoding='utf-8')
css = (root / 'css/style.css').read_text(encoding='utf-8').rstrip('\n')
css = re.sub(r'url\("\.\./(assets/[^"]+)"\)', lambda m: f'url("{data_uri(m.group(1))}")', css)
js = (root / 'js/main.js').read_text(encoding='utf-8').rstrip('\n')
lic = (root / 'assets/fonts/OFL.txt').read_text(encoding='utf-8').rstrip('\n')
html = html.replace('<link rel="stylesheet" href="css/style.css?v=yav3">', '<style>\n' + css + '\n  </style>')
html = html.replace('<script src="js/main.js?v=yav1"></script>',
    '<script>\n' + js + '\n  </script>\n  <script type="text/plain" id="playfair-license">\n' + lic + '\n\n  </script>')
html = re.sub(r'src="(assets/[^"]+)"', lambda m: f'src="{data_uri(m.group(1))}"', html)
out = root / 'dist/russkaya-krasavitsa.html'
out.parent.mkdir(exist_ok=True)
out.write_text(html, encoding='utf-8')
print(out, out.stat().st_size)
