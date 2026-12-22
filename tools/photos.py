"""Обработка фото по ТЗ. Запуск: python3 photos.py <rk-root>"""
import sys, numpy as np
from PIL import Image, ImageFilter
root = sys.argv[1]; W = '/home/claude/work/'
PAGE = np.array([0xf5, 0xed, 0xe4], float)   # --section-light

def load(n): return np.asarray(Image.open(f'{root}/src/photos/{n}').convert('RGB')).astype(float)
def mask(n, box=None):
    m = Image.open(W + f'mask_{n}.png').convert('L')
    if box: m = m.crop(box)
    return np.asarray(m).astype(float) / 255

def warm_to_page(a, bgsel, strength=1.0):
    """Масштабирует каналы так, чтобы фон снимка стал цветом страницы (ровный тёплый тон)."""
    bg = a[bgsel].mean(axis=0)
    k = 1 + (PAGE / bg - 1) * strength
    return np.clip(a * k, 0, 255)

def tone_background(a, m, ref_pct=92):
    """Фон (вне героинь, малонасыщенный) переводится в цвет страницы с сохранением светотени:
    самая светлая часть стены = фон страницы, тени остаются тенями того же тёплого тона."""
    L = a.mean(axis=2)
    sat = (a.max(axis=2) - a.min(axis=2)) / np.maximum(a.max(axis=2), 1)
    bgw = (1 - protect(m, 9, 12)) * np.clip(1 - (sat - .08) / .12, 0, 1)
    ref = np.percentile(L[bgw > .8], ref_pct) if (bgw > .8).any() else L.max()
    toned = np.clip(PAGE[None, None, :] * (L / ref)[..., None], 0, 255)
    return a * (1 - bgw[..., None]) + toned * bgw[..., None]

def soft_edges(h, w, inset, power=1.6):
    """Плавное растворение краёв: 1 внутри, 0 на краю, без прямоугольной рамки."""
    y = np.linspace(-1, 1, h)[:, None]; x = np.linspace(-1, 1, w)[None, :]
    ix, iy = inset
    dx = np.clip((np.abs(x) - (1 - ix)) / ix, 0, 1); dy = np.clip((np.abs(y) - (1 - iy)) / iy, 0, 1)
    d = np.sqrt(dx ** 2 + dy ** 2)                 # скруглённая (суперэллипсная) кромка
    return np.clip(1 - d, 0, 1) ** power

def radial(h, w, cx, cy, rx, ry, soft=.38, edge=.06):
    """Органичное растворение от центра композиции (лица) к краям; у самой кромки строго 0."""
    y, x = np.mgrid[0:h, 0:w]
    r = np.sqrt(((x - cx * w) / (rx * w)) ** 2 + ((y - cy * h) / (ry * h)) ** 2)
    a = np.clip((1 - r) / soft, 0, 1)
    a = a * a * (3 - 2 * a)                      # smoothstep
    return np.minimum(a, soft_edges(h, w, (edge, edge), 1))

def protect(m, grow=25, blur=30):
    """Расширенная мягкая маска героинь: их края никогда не растворяются."""
    im = Image.fromarray((m * 255).astype('uint8')).filter(ImageFilter.MaxFilter(grow | 1)).filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(im).astype(float) / 255

def save(a, alpha, name, q=86):
    rgba = np.dstack([a, alpha * 255]).astype('uint8')
    Image.fromarray(rgba, 'RGBA').save(f'{root}/assets/img/{name}', 'WEBP', quality=q, method=6, alpha_quality=90)
    Image.fromarray(rgba, 'RGBA').save(W + 'prev_' + name.replace('.webp', '.png'))

# 1. Танец у стены: убрать постороннюю фигуру у правого края (обрезка), фон утеплить, тени сохранить
a = load('IMG_3653_2.jpg')[:, :772]
m = mask('IMG_3653_2', (0, 0, 772, 1280))
bright = a.mean(axis=2) > 200
a = warm_to_page(a, bright & (m < .05))
a = tone_background(a, m)
h, w = m.shape
# более плавное растворение: широкий мягкий спад от центра, героини защищены мягкой маской
alpha = np.maximum(radial(h, w, .5, .5, .6, .6, .55), protect(m, 15, 18) * soft_edges(h, w, (.03, .02), 1))
save(a, alpha, 'about-dance.webp')

# 2. Крупный план лёжа: фон и ткани в тёплую гамму; кадр плотнее к лицам, края растворяются глубоко
a = load('IMG_3649_2.jpg')
m = mask('IMG_3649_2')
light = (a.min(axis=2) > 170)
a = warm_to_page(a, light & (m < .2), .9)
a, m = a[170:1110], m[170:1110]
a = tone_background(a, m)
h, w = m.shape
alpha = radial(h, w, .47, .5, .5, .6, .42)
save(a, alpha, 'founders.webp')

# 3. Белые ободки: убрать чёрную полосу сверху и линию справа, красную рубашку перекрасить в бургунди
a = load('IMG_3658.jpg')[6:, :1148]
m = mask('IMG_3658', (0, 6, 1148, 2007))
img = Image.fromarray(a.astype('uint8')).convert('HSV')
hsv = np.asarray(img).astype(float)
H, S, V = hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2] / 255
yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
face_r = ((xx - 690) / 270) ** 2 + ((yy - 560) / 330) ** 2 < 1     # лицо правой героини
left = (xx < 640) & (yy < 1500)                                       # левая героиня целиком
red = ((H < 14) | (H > 340)) & (S > .42) & (V > .2) & ~face_r & ~left
red_soft = np.asarray(Image.fromarray((red * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(2))).astype(float) / 255
# цвет бургунди #59152A: hue ~341°, сохраняем светотень ткани
lum = a.mean(axis=2, keepdims=True) / 255
burg = np.array([0x59, 0x15, 0x2a], float)
recol = np.clip(burg * (0.55 + 1.6 * lum), 0, 255)
a = a * (1 - red_soft[..., None]) + recol * red_soft[..., None]
Image.fromarray((red * 255).astype('uint8')).save(W + 'redmask.png')
bright = a.min(axis=2) > 175
a = warm_to_page(a, bright & (m < .1), .9)
a = tone_background(a, m)
h, w = m.shape
alpha = radial(h, w, .5, .42, .54, .66, .4)
save(a, alpha, 'finale.webp')
print('ok')
