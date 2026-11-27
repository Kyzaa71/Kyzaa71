import base64, os, math, io
from PIL import Image
from xml.sax.saxutils import escape

ROOT = '/home/claude'
OUT = ROOT + '/assets'
ICON_DIR = OUT + '/icons'
os.makedirs(OUT, exist_ok=True)

# ------------------------------------------------------------------ portrait
PORTRAIT = base64.b64encode(open(OUT + '/portrait.jpg', 'rb').read()).decode()
PIMG = 'data:image/jpeg;base64,' + PORTRAIT
_p = Image.open(OUT + '/portrait.jpg')
RATIO = _p.height / _p.width


# ------------------------------------------------------------------ icons: recolor to the character palette
def hexrgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def gradient_map(img, stops):
    g = img.convert('L')
    st = [(p, hexrgb(c)) for p, c in stops]
    luts = ([], [], [])
    for v in range(256):
        p = v / 255
        for i in range(len(st) - 1):
            a, b = st[i], st[i + 1]
            if a[0] <= p <= b[0]:
                k = (p - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 0
                for ch in range(3):
                    luts[ch].append(round(a[1][ch] + (b[1][ch] - a[1][ch]) * k))
                break
    return Image.merge('RGB', tuple(g.point(l) for l in luts))


# character palette: silver-cream hair, teal ribbon, amber glow, deep night teal
SCHEMES = {
    1: [(0, '#06120f'), (0.35, '#0f4a45'), (0.7, '#3fc4b0'), (0.88, '#9fe8d4'), (1, '#fff1cf')],   # teal
    2: [(0, '#0a0805'), (0.35, '#4a3510'), (0.6, '#d9a93f'), (0.85, '#f7d98a'), (1, '#fff1cf')],  # amber glow
    3: [(0, '#06120f'), (0.35, '#1d5c58'), (0.6, '#7fd1bf'), (0.85, '#d9efe4'), (1, '#fffaf0')],  # silver mint
}
ICONS = {}
for i in (1, 2, 3):
    src = Image.open(f'{ICON_DIR}/icon-{i}.png').convert('RGB').resize((192, 192), Image.LANCZOS)
    col = gradient_map(src, SCHEMES[i])
    col.save(f'{ICON_DIR}/icon-{i}-color.png', optimize=True)
    buf = io.BytesIO()
    col.quantize(colors=96, method=Image.Quantize.MEDIANCUT).save(buf, 'PNG', optimize=True)
    ICONS[i] = 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()

FONT = "'JetBrains Mono','SFMono-Regular',Consolas,'Courier New',monospace"
FONT_JP = "'Noto Sans JP','Hiragino Sans','Yu Gothic',Meiryo,sans-serif"

T = {
    'dark': dict(bg='#07110e', panel='#0e1d18', panel2='#12261f', line='#1f4a3c',
                 accent='#7ff0c4', accent2='#3ddc97', amber='#f3c65f', text='#e6fff4',
                 muted='#8fb5a5', glow='#c8ff7a', onamber='#1a1405'),
    'light': dict(bg='#f3faf6', panel='#ffffff', panel2='#e9f6ef', line='#b5d9c7',
                  accent='#1f7a55', accent2='#2f9e6e', amber='#b7791f', text='#10281f',
                  muted='#4f7466', glow='#7aa100', onamber='#ffffff'),
}


# ------------------------------------------------------------------ helpers
def tx(x, y, s, size=12, fill='#fff', weight=400, anchor='start', ls=0, jp=False, op=1):
    fam = FONT_JP if jp else FONT
    return (f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" letter-spacing="{ls}" opacity="{op}">{escape(s)}</text>')


def svg(W, H, body, t):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img">'
            f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="16" fill="{t["bg"]}" stroke="{t["line"]}"/>'
            f'{body}</svg>')


def flies(t, pts):
    out = []
    for i, (x, y, r) in enumerate(pts):
        d = 2.6 + (i % 4) * 0.7
        b = (i * 0.45) % 3
        out.append(
            f'<g><circle cx="{x}" cy="{y}" r="{r*3}" fill="{t["glow"]}" opacity="0.12">'
            f'<animate attributeName="opacity" values="0.03;0.25;0.03" dur="{d:.1f}s" begin="{b:.1f}s" repeatCount="indefinite"/></circle>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="{t["glow"]}">'
            f'<animate attributeName="opacity" values="0.25;1;0.25" dur="{d:.1f}s" begin="{b:.1f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="cy" values="{y};{y-6};{y}" dur="{d*2:.1f}s" begin="{b:.1f}s" repeatCount="indefinite"/></circle></g>')
    return ''.join(out)


def badge(cx, cy, r, i, cid, ring):
    s = r * 2 * 1.42
    return (f'<clipPath id="{cid}"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#07110e"/>'
            f'<image href="{ICONS[i]}" x="{cx - s/2:.1f}" y="{cy - s/2:.1f}" width="{s:.1f}" height="{s:.1f}" clip-path="url(#{cid})"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{ring}" stroke-width="1.6"/>')


def pill(x, y, s, t, color, size=10.5, fill=None):
    w = len(s) * size * 0.62 + 24
    r = (f'<rect x="{x}" y="{y}" width="{w:.0f}" height="26" rx="13" fill="{fill or t["panel2"]}" stroke="{color}" stroke-opacity="0.9"/>'
         + tx(x + w / 2, y + 17.5, s, size, t['text'], 600, 'middle'))
    return r, w


def ring(cx, cy, r, pct, color, t, label):
    c = 2 * math.pi * r
    d = c * pct / 100
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{t["line"]}" stroke-width="7"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-width="7" stroke-linecap="round" '
            f'stroke-dasharray="{d:.1f} {c:.1f}" transform="rotate(-90 {cx} {cy})"/>'
            + tx(cx, cy + 5, f'{pct}%', 14, t['text'], 800, 'middle')
            + tx(cx, cy + r + 24, label, 9.5, t['muted'], 700, 'middle', 1))


def save(name, mode, s):
    with open(f'{OUT}/{name}-{mode}.svg', 'w', encoding='utf-8') as f:
        f.write(s)


# ------------------------------------------------------------------ HERO
def hero(t):
    W, H = 900, 410
    pw = 220
    ph = round(pw * RATIO)
    px, py = 40, 36
    b = flies(t, [(300, 380, 2), (420, 40, 1.6), (700, 390, 2.2), (880, 200, 1.6), (270, 60, 1.8), (560, 372, 1.5), (850, 380, 1.8)])
    b += (f'<clipPath id="pc"><rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14"/></clipPath>'
          f'<image href="{PIMG}" x="{px}" y="{py}" width="{pw}" height="{ph}" preserveAspectRatio="xMidYMid slice" clip-path="url(#pc)"/>'
          f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14" fill="none" stroke="{t["amber"]}" stroke-width="2"/>')
    b += tx(px + pw / 2, py + ph + 20, 'artwork by UMR', 9, t['muted'], 500, 'middle', 0.6)
    X = 296
    b += tx(X, 62, 'NIGHT JOURNAL · 夜の記録', 10.5, t['accent'], 700, ls=2, jp=True)
    b += badge(828, 66, 28, 2, 'hb', t['amber'])
    b += tx(X, 124, 'Alvaro Zeka', 42, t['text'], 800)
    b += tx(X, 170, 'Ricardo Zeka', 42, t['text'], 800)
    b += tx(X, 204, 'Web Dev  ·  ERP  ·  QA', 14.5, t['amber'], 700, ls=1)
    x = X
    for s, c in [('@Kyzaa71', t['amber']), ('Malang · UTC+7', t['accent']), ('Main Game · Scroll Fesnuk · Turu', t['accent2'])]:
        p, w = pill(x, 226, s, t, c)
        b += p
        x += w + 10
    b += f'<rect x="{X}" y="282" width="564" height="84" rx="10" fill="{t["panel"]}" stroke="{t["line"]}"/>'
    b += f'<rect x="{X}" y="282" width="4" height="84" rx="2" fill="{t["amber"]}"/>'
    b += tx(X + 22, 316, '「命は蝶の羽ほど儚くはない。」', 16, t['text'], 700, jp=True)
    b += tx(X + 22, 342, 'Life is not as fragile as butterfly wings.', 11.5, t['muted'])
    return svg(W, H, b, t)


# ------------------------------------------------------------------ SECTION HEADERS
SECS = [('01', 'About me', 2), ('02', 'What I do', 1), ('03', 'Toolbox', 3), ('04', 'Activity', 2),
        ('05', 'Night palette', 1), ('06', 'Say hi', 3)]


def section(t, n, title, icon):
    W, H = 900, 64
    b = badge(44, 32, 17, icon, 'sb', t['amber'])
    b += tx(72, 39, title.upper(), 19, t['text'], 800, ls=2.5)
    x0 = 72 + len(title) * 19 * 0.62 + len(title) * 2.5 + 18
    b += f'<line x1="{x0:.0f}" y1="32" x2="862" y2="32" stroke="{t["line"]}" stroke-width="1.5"/>'
    b += (f'<circle cx="872" cy="32" r="4" fill="{t["glow"]}"><animate attributeName="opacity" values="0.3;1;0.3" dur="2.4s" repeatCount="indefinite"/></circle>'
          f'<circle cx="872" cy="32" r="10" fill="{t["glow"]}" opacity="0.14"/>')
    return svg(W, H, b, t)


# ------------------------------------------------------------------ ABOUT
def tile(x, y, w, h, label, l1, l2, color, t, jp=False, l3=None, s1=12.5):
    y1, y2 = (52, 70) if l3 else (56, 76)
    r = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{t["panel"]}" stroke="{t["line"]}"/>'
         f'<circle cx="{x+18}" cy="{y+22}" r="4" fill="{color}"/>'
         + tx(x + 30, y + 26, label, 9, color, 800, ls=1.4)
         + tx(x + 18, y + y1, l1, s1, t['text'], 700, jp=jp)
         + tx(x + 18, y + y2, l2, 9.5, t['muted']))
    if l3:
        r += tx(x + 18, y + 86, l3, 9.5, t['muted'])
    return r


def about(t):
    W, H = 900, 390
    b = flies(t, [(880, 370, 1.6), (20, 370, 1.5)])
    # bio card with avatar crop from the portrait
    b += f'<rect x="24" y="24" width="420" height="204" rx="14" fill="{t["panel"]}" stroke="{t["line"]}"/>'
    cx, cy, r = 84, 84, 40
    iw = 190
    ih = iw * RATIO
    b += (f'<clipPath id="av"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
          f'<image href="{PIMG}" x="{cx - iw*0.5:.1f}" y="{cy - ih*0.29:.1f}" width="{iw}" height="{ih:.1f}" clip-path="url(#av)"/>'
          f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{t["amber"]}" stroke-width="2"/>')
    b += tx(138, 74, 'Hi, I\'m Zeka', 19, t['text'], 800)
    b += tx(138, 96, '@Kyzaa71 · Malang (UTC+7)', 10.5, t['accent'], 700)
    for i, ln in enumerate(['I build web apps, set up ERP systems (mostly Odoo)',
                            'and test everything before users find the bugs.',
                            'Off duty: games, endless scrolling and a lot of sleep.',
                            'Always learning, one bug at a time.']):
        b += tx(44, 148 + i * 20, ln, 11, t['muted'])
    # fact tiles
    b += tile(460, 24, 204, 98, 'FOCUS', 'Web Dev · ERP · QA', 'Odoo, Python, JavaScript', t['amber'], t)
    b += tile(672, 24, 204, 98, 'PLAYGROUND', 'Main Game', 'Scroll Fesnuk · Turu', t['accent'], t)
    b += tile(460, 130, 204, 98, 'BASE', 'Malang', 'Indonesia · UTC+7', t['accent2'], t)
    b += tile(672, 130, 204, 98, 'MOTTO', '「命は蝶の羽ほど儚くはない」', 'Life is not as fragile', t['amber'], t, jp=True, l3='as butterfly wings.', s1=11)
    # gauges
    b += f'<rect x="24" y="244" width="852" height="124" rx="14" fill="{t["panel"]}" stroke="{t["line"]}"/>'
    g = [('ERP · ODOO', 90, t['amber']), ('PYTHON', 95, t['accent']), ('JAVASCRIPT', 87, t['accent2'])]
    for i, (lab, v, c) in enumerate(g):
        b += ring(24 + 852 / 6 * (2 * i + 1), 290, 30, v, c, t, lab)
    return svg(W, H, b, t)


# ------------------------------------------------------------------ WHAT I DO
def skills(t):
    W, H = 900, 300
    cards = [
        (1, 'BUILD', 'Web Development', ['Web apps built with Python and', 'JavaScript: clean, readable and', 'ready to grow after release.'], ['Python', 'JavaScript', 'Web'], t['accent']),
        (2, 'CONFIGURE', 'ERP · Odoo', ['Odoo setups that match how the', 'business really works: modules,', 'workflows and reports that fit.'], ['Odoo', 'Modules', 'Reports'], t['amber']),
        (3, 'VERIFY', 'Quality Assurance', ['Test cases and bug hunting so the', 'problems get found by me before', 'they ever reach the users.'], ['Testing', 'Bugs', 'Checks'], t['accent2']),
    ]
    b = flies(t, [(450, 285, 1.6), (880, 22, 1.4), (20, 285, 1.8)])
    cw = 270
    for i, (ic, head, sub, lines, tags, c) in enumerate(cards):
        x = 30 + i * (cw + 15)
        b += f'<rect x="{x}" y="24" width="{cw}" height="252" rx="16" fill="{t["panel"]}" stroke="{t["line"]}"/>'
        b += badge(x + 52, 82, 34, ic, f'sk{i}', c)
        b += tx(x + 100, 74, head, 17, t['text'], 800, ls=2)
        b += tx(x + 100, 94, sub, 9.5, c, 700)
        b += f'<line x1="{x+18}" y1="132" x2="{x+cw-18}" y2="132" stroke="{t["line"]}"/>'
        for j, ln in enumerate(lines):
            b += tx(x + 20, 160 + j * 20, ln, 10.5, t['muted'])
        px = x + 20
        for s in tags:
            p, w = pill(px, 228, s, t, c, 9.5)
            b += p
            px += w + 8
    return svg(W, H, b, t)


# ------------------------------------------------------------------ TOOLBOX
def chips(t, x, y, items, color):
    out = ''
    cx = x
    for it in items:
        p, w = pill(cx, y, it, t, color, 10)
        out += p
        cx += w + 8
    return out


def toolbox(t):
    W, H = 900, 300
    rows = [('WEB', 'development', t['amber'], ['Python', 'JavaScript', 'HTML', 'CSS', 'REST']),
            ('ERP', 'business systems', t['accent'], ['Odoo', 'PostgreSQL', 'Modules', 'Reports']),
            ('QA', 'quality assurance', t['accent2'], ['Test cases', 'Bug reports', 'Regression', 'Checklists'])]
    b = f'<rect x="24" y="24" width="852" height="252" rx="16" fill="{t["panel"]}" stroke="{t["line"]}"/>'
    for i, (lab, sub, c, items) in enumerate(rows):
        y = 24 + i * 84
        if i:
            b += f'<line x1="44" y1="{y}" x2="856" y2="{y}" stroke="{t["line"]}"/>'
        b += f'<rect x="44" y="{y+22}" width="4" height="40" rx="2" fill="{c}"/>'
        b += tx(60, y + 40, lab, 14, t['text'], 800, ls=2)
        b += tx(60, y + 58, sub, 9.5, c, 700)
        b += chips(t, 200, y + 29, items, c)
    b += tx(856, 292, 'placeholder stack · edit tools/build_assets.py', 8, t['muted'], 500, 'end')
    return svg(W, H + 8, b, t)


# ------------------------------------------------------------------ PALETTE
def palette(t):
    W, H = 900, 236
    sw = [('#07110E', 'Night'), ('#2A9D8F', 'Teal'), ('#9FE8D4', 'Mint'), ('#E8E4D8', 'Silver'), ('#F3C65F', 'Amber'), ('#FFF1CF', 'Cream')]
    b = flies(t, [(850, 220, 1.6), (40, 215, 1.5)])
    b += f'<rect x="24" y="24" width="852" height="112" rx="16" fill="{t["panel"]}" stroke="{t["line"]}"/>'
    for i, (hx, nm) in enumerate(sw):
        cx = 24 + 852 / 12 * (2 * i + 1)
        b += f'<circle cx="{cx:.0f}" cy="68" r="26" fill="{hx}" stroke="{t["line"]}" stroke-width="2"/>'
        b += tx(cx, 112, nm, 10, t['text'], 700, 'middle')
        b += tx(cx, 126, hx, 8, t['muted'], 600, 'middle')
    b += f'<rect x="24" y="148" width="852" height="64" rx="16" fill="{t["panel2"]}" stroke="{t["amber"]}" stroke-opacity="0.7"/>'
    b += badge(64, 180, 20, 3, 'pq', t['amber'])
    b += tx(100, 176, '「最後の瞬間が訪れるまで、私はここで待ち続ける。」', 14, t['text'], 700, jp=True)
    b += tx(100, 196, 'I will wait here until the final instant arrives.', 10, t['muted'])
    return svg(W, H, b, t)


# ------------------------------------------------------------------ BUTTONS
def button(t, letter, label, handle, c):
    W, H = 210, 56
    b = f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="28" fill="{t["panel"]}" stroke="{c}" stroke-width="1.5"/>'
    b += f'<circle cx="30" cy="28" r="15" fill="{c}"/>'
    b += tx(30, 33, letter, 12, t['onamber'], 800, 'middle')
    b += tx(54, 25, label, 10.5, t['text'], 800, ls=1)
    b += tx(54, 42, handle, 8.5, t['muted'], 600)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img">{b}</svg>'


# ------------------------------------------------------------------ FOOTER
def footer(t):
    W, H = 900, 110
    b = flies(t, [(80, 80, 2), (200, 30, 1.5), (330, 85, 1.8), (610, 30, 1.4), (720, 82, 2.2), (840, 40, 1.6)])
    b += badge(450, 30, 18, 2, 'fb', t['amber'])
    b += tx(450, 70, 'Thanks for stopping by · ありがとう', 12.5, t['text'], 800, 'middle', 1.2, jp=True)
    b += tx(450, 88, 'Portrait art by UMR · emblem icons © HoYoverse · shown here as fan-made credit', 8, t['muted'], 500, 'middle')
    b += tx(450, 101, 'All rights belong to their respective owners.', 8, t['muted'], 500, 'middle')
    return svg(W, H, b, t)


BTN = [('github', 'GH', 'GITHUB', '@Kyzaa71', 'accent2'),
       ('instagram', 'IG', 'INSTAGRAM', '@zekarc14', 'amber'),
       ('facebook', 'f', 'FACEBOOK', 'keyza.keixz', 'accent')]

for mode, t in T.items():
    save('hero', mode, hero(t))
    for n, title, ic in SECS:
        save(f'sec-{n}', mode, section(t, n, title, ic))
    save('about', mode, about(t))
    save('skills', mode, skills(t))
    save('toolbox', mode, toolbox(t))
    save('palette', mode, palette(t))
    save('footer', mode, footer(t))
    for key, letter, lab, handle, ck in BTN:
        save(f'btn-{key}', mode, button(t, letter, lab, handle, t[ck]))

print(sorted(f for f in os.listdir(OUT) if f.endswith('.svg')))
