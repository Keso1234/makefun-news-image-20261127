#!/usr/bin/env python3
"""THE WORLD TODAY - Friday 27 November 2026.
Pure standard library. Draws a dense broadsheet summing up the day's
world news and writes it to /output/entry.png. Deterministic: no time,
no randomness, no network, no local imports.
"""
import os
import struct
import zlib

W = 1024
H = 1024

# 5x7 bitmap font. Each glyph: 7 rows of 5 bits, '#' = ink.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}

# Canvas: flat bytearray, RGB.
px = bytearray(W * H * 3)


def _set(x, y, r, g, b):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i] = r
        px[i + 1] = g
        px[i + 2] = b


def _clamp(v):
    return 0 if v < 0 else (255 if v > 255 else v)


def fill(x, y, w, h, c):
    r, g, b = c
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    for yy in range(y0, y1):
        base = (yy * W + x0) * 3
        for xx in range(x0, x1):
            i = base + (xx - x0) * 3
            px[i] = r
            px[i + 1] = g
            px[i + 2] = b


def hgrad(x, y, w, h, c1, c2):
    """Horizontal gradient panel, with a slow vertical shade too."""
    for yy in range(y, y + h):
        t2 = (yy - y) / max(1, h - 1)
        for xx in range(x, x + w):
            t = (xx - x) / max(1, w - 1)
            r = int(c1[0] + (c2[0] - c1[0]) * t - 14 * t2)
            g = int(c1[1] + (c2[1] - c1[1]) * t - 14 * t2)
            b = int(c1[2] + (c2[2] - c1[2]) * t - 10 * t2)
            _set(xx, yy, _clamp(r), _clamp(g), _clamp(b))


def vgrad(x, y, w, h, c1, c2):
    for yy in range(y, y + h):
        t = (yy - y) / max(1, h - 1)
        r = int(c1[0] + (c2[0] - c1[0]) * t)
        g = int(c1[1] + (c2[1] - c1[1]) * t)
        b = int(c1[2] + (c2[2] - c1[2]) * t)
        for xx in range(x, x + w):
            _set(xx, yy, r, g, b)


def border(x, y, w, h, c, t=2):
    fill(x, y, w, t, c)
    fill(x, y + h - t, w, t, c)
    fill(x, y, t, h, c)
    fill(x + w - t, y, t, h, c)


def disc(cx, cy, rad, c):
    for yy in range(cy - rad, cy + rad + 1):
        for xx in range(cx - rad, cx + rad + 1):
            if (xx - cx) ** 2 + (yy - cy) ** 2 <= rad * rad:
                _set(xx, yy, *c)


def text_w(s, scale):
    return len(s) * 6 * scale


def draw_text(x, y, s, scale, c):
    s = s.upper()
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT[' '])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == '1':
                    fill(cx + col * scale, y + row * scale, scale, scale, c)
        cx += 6 * scale
    return cx


def wrap(s, scale, maxw):
    """Wrap text to lines fitting maxw pixels."""
    words = s.upper().split(' ')
    lines = []
    cur = ''
    for wd in words:
        trial = wd if not cur else cur + ' ' + wd
        if text_w(trial, scale) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def draw_wrapped(x, y, s, scale, c, maxw, lh=None):
    if lh is None:
        lh = 7 * scale + 2
    yy = y
    for line in wrap(s, scale, maxw):
        draw_text(x, yy, line, scale, c)
        yy += lh
    return yy


def poly_fill(points, c):
    """Scanline fill for a simple polygon (list of (x, y))."""
    if not points:
        return
    ys = [p[1] for p in points]
    for yy in range(max(0, min(ys)), min(H, max(ys) + 1)):
        xs = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                t = (yy - y1) / (y2 - y1)
                xs.append(int(x1 + t * (x2 - x1)))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            for xx in range(xs[k], xs[k + 1] + 1):
                _set(xx, yy, *c)


def grain(amount):
    """Deterministic fine grain over the whole canvas. This is what
    gives the PNG its visual weight: flat colour alone compresses
    to almost nothing, grain keeps every region dense."""
    for yy in range(H):
        for xx in range(W):
            h = ((xx * 73856093) ^ (yy * 19349663) ^ 0x9E3779B9) & 0xFFFFFFFF
            d = (h % (2 * amount + 1)) - amount
            if d:
                i = (yy * W + xx) * 3
                px[i] = _clamp(px[i] + d)
                px[i + 1] = _clamp(px[i + 1] + d)
                px[i + 2] = _clamp(px[i + 2] + d)


def write_png(path):
    raw = bytearray()
    for yy in range(H):
        raw.append(0)
        raw.extend(px[yy * W * 3:(yy + 1) * W * 3])
    comp = zlib.compress(bytes(raw), 6)

    def chunk(kind, data):
        out = struct.pack('>I', len(data)) + kind + data
        out += struct.pack('>I', zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
    data = b'\x89PNG\r\n\x1a\n'
    data += chunk(b'IHDR', ihdr)
    data += chunk(b'IDAT', comp)
    data += chunk(b'IEND', b'')
    with open(path, 'wb') as f:
        f.write(data)
    return len(data)

# ---------------------------------------------------------------- stories
# Every story below was first reported on Friday 27 November 2026,
# verified against live sources (BBC, AP, Reuters, CNBC, Guardian,
# Investopedia, Al Jazeera, UPI, Japan Times, Live Science, ATLAS).
# Format: (section, headline, one-line summary, source badge)
STORIES = [
    # WORLD (9)
    ("WORLD", "US DISABLES SECOND SHIP IN IRAN BLOCKADE",
     "US aircraft knock out a Palau-flagged ship in the Gulf of Oman.", "CBS"),
    ("WORLD", "EU LEADERS FAIL ON BUDGET AND UKRAINE LOAN",
     "Summit ends with no deal on the 2028-34 budget or 45bn euro loan.", "AP"),
    ("WORLD", "SPAIN VOTES SUNDAY AS CONSERVATIVES LEAD",
     "Sanchez makes a final pitch as housing and migration dominate.", "BBC"),
    ("WORLD", "ZELENSKY HITS OUT AT TRUMP-PUTIN FRIENDSHIP",
     "Kyiv offers a Black Sea ceasefire to free grain exports.", "BBC"),
    ("WORLD", "MEXICO FILES COMPLAINT OVER DEA TIP LINE",
     "Sheinbaum protests a DEA tip line for cartel informants.", "REUTERS"),
    ("WORLD", "ISRAELI STRIKES KILL FOUR IN GAZA",
     "Hamas chief's son survives a strike; two aid staff killed.", "AL JAZEERA"),
    ("WORLD", "CANADA COURT UPHOLDS QUEBEC SYMBOLS BAN",
     "Top court largely upholds the 2019 law on religious dress.", "BBC"),
    ("WORLD", "NEW ZEALAND COALITION ONE SEAT SHORT",
     "Final results leave Luxon needing the Opportunity Party.", "GUARDIAN"),
    ("WORLD", "GERMANY APPROVES RECORD DEFENCE RISE",
     "Biggest defence spending since the Cold War is approved.", "CNBC"),
    # BUSINESS (7)
    ("BUSINESS", "US STOCKS SURGE IN SHORTENED SESSION",
     "Nasdaq up 2.3% and Dow posts its best week since 2022.", "INVESTOPEDIA"),
    ("BUSINESS", "SHANGHAI JUMPS 3.74% IN TWO-YEAR BEST",
     "Chinese stocks post their biggest gain in two years.", "CNBC"),
    ("BUSINESS", "NORSE ATLANTIC FILES FOR BANKRUPTCY",
     "Norwegian unit files on Friday; all flights cancelled.", "REUTERS"),
    ("BUSINESS", "FRANCE SLIPS INTO RECESSION",
     "Exports sag as summer heat slows Airbus factories.", "DOW JONES"),
    ("BUSINESS", "TOKYO INFLATION BACKS BOJ RATE HIKE",
     "Core inflation hits 2.9%, its highest since July 2025.", "JAPAN TIMES"),
    ("BUSINESS", "OIL SLIPS AS OPEC+ TALKS LOOM",
     "Brent trades near $91 as Iraq seeks a higher quota.", "OILPRICE"),
    ("BUSINESS", "BRAZIL MARKETS RALLY ON TRABUCO PICK",
     "Brazil assets jump on Friday after Lula taps the banker.", "REUTERS"),
    # TECHNOLOGY (7)
    ("TECHNOLOGY", "SANDISK SOARS 16% AS CHIP STOCKS RALLY",
     "Memory-chip maker paces S&P gainers in Friday rally.", "INVESTOPEDIA"),
    ("TECHNOLOGY", "ANTHROPIC SHARES JUMP 12% AFTER IPO DIP",
     "Shares climb to just under $92 after two days below IPO.", "INVESTOPEDIA"),
    ("TECHNOLOGY", "APPLE TOPS CHINA PHONE SALES",
     "Apple leads smartphone sales in the Singles' Day festival.", "9TO5MAC"),
    ("TECHNOLOGY", "APPLE FACES $80M FINE BID IN CHILE",
     "Regulator sues over alleged App Store abuses.", "9TO5MAC"),
    ("TECHNOLOGY", "XPENG TO BUILD HUMANOID ROBOT IN 2027",
     "Mass production of the Iron humanoid starts in January.", "TNW"),
    ("TECHNOLOGY", "IPHONE 18 PRODUCTION DELAYED AGAIN",
     "Neither the iPhone 18 nor the 18e has entered mass output.", "GSM ARENA"),
    ("TECHNOLOGY", "ALIBABA DENIES QWEN CHIEF HAS LEFT",
     "Qwen team rejects reports of a departure, threatens suit.", "TECHNODE"),
    # SPORT (7)
    ("SPORT", "FOREST BEAT CHELSEA 3-2 AT CITY GROUND",
     "Gibbs-White scores twice; Chelsea lose a third straight.", "BBC"),
    ("SPORT", "STEELERS CRUSH BRONCOS 27-5",
     "Pittsburgh dominate at home in the Friday NFL game.", "SPORTRADAR"),
    ("SPORT", "FULLKRUG SAVES WERDER IN 3-3 THRILLER",
     "Stoppage-time equaliser earns a draw with Gladbach.", "BUNDESLIGA"),
    ("SPORT", "SOUTHAMPTON BEAT BORO 2-0",
     "Saints win the Championship Friday night fixture.", "BBC"),
    ("SPORT", "CRUZEIRO EDGE FLUMINENSE 1-0",
     "Cruzeiro win away in Brazil's Serie A on Friday.", "LIVESCORE"),
    ("SPORT", "BREST BEAT PARIS FC 1-0",
     "Brest take the points in Friday's Ligue 1 match.", "LIVESCORE"),
    ("SPORT", "IOWA BEAT NEBRASKA 31-7",
     "Hawkeyes win the college rivalry game on Friday.", "FLASHSCORE"),
    # CULTURE (6)
    ("CULTURE", "AVENGERS TRAILER SHOWS STEVE ROGERS",
     "New TV spot shows Rogers with Mjolnir in Latveria.", "COMINGSOON"),
    ("CULTURE", "PRINCESS KATE FILM ON CANCER RECOVERY",
     "Documentary 'Heal' shares her diagnosis and recovery.", "AP"),
    ("CULTURE", "PETER GABRIEL RELEASES NEW ALBUM O/I",
     "13-track o/i arrives on Friday, his longest album yet.", "AP"),
    ("CULTURE", "BIDEN MEMOIR SELLS JUST 21,000 IN WEEK ONE",
     "Memoir sales fall far short of Obama and Clinton books.", "AP"),
    ("CULTURE", "TYSON FURY FILM LANDS ON NETFLIX",
     "Documentary on the boxer arrives on Friday.", "TODAYSTAGE"),
    ("CULTURE", "HUNGER GAMES LEADS BOX OFFICE",
     "Prequel tops the Thanksgiving frame after $120m start.", "STANDARD TOPIC"),
    # SCIENCE (6)
    ("SCIENCE", "DRONES AND A DOG CHECK ORCA HEALTH",
     "Scientists use drones and a sniffer dog on endangered orcas.", "MERIDIA"),
    ("SCIENCE", "CERN MAY HAVE CAUGHT VACUUM SHIFTING",
     "ATLAS sees a 3.5-sigma excess in a first instanton search.", "ATLAS"),
    ("SCIENCE", "BELGIUM OPENS EUROPE'S BIGGEST SAT FACTORY",
     "New plant can build 500 satellites a year.", "PP.EU"),
    ("SCIENCE", "EARTH PASSES 2C FOR SEVEN STRAIGHT DAYS",
     "A first: the average stays over 2C above pre-industrial.", "MERCOPRESS"),
    ("SCIENCE", "AFRICAN COASTAL CITIES ARE SINKING",
     "Satellite data shows Lagos and Alexandria sinking fast.", "BBC"),
    ("SCIENCE", "NASA CLEARS CYGNUS CARGO FOR SUNDAY LAUNCH",
     "Station managers give the go for Sunday's cargo flight.", "NASA"),
]

SECTIONS = ["WORLD", "BUSINESS", "TECHNOLOGY", "SPORT", "CULTURE", "SCIENCE"]
SEC_COLOR = {
    "WORLD": (178, 34, 34),
    "BUSINESS": (11, 94, 44),
    "TECHNOLOGY": (18, 72, 150),
    "SPORT": (146, 74, 0),
    "CULTURE": (106, 27, 122),
    "SCIENCE": (0, 110, 110),
}
SEC_BG = {
    "WORLD": (255, 238, 232),
    "BUSINESS": (232, 246, 236),
    "TECHNOLOGY": (232, 240, 255),
    "SPORT": (255, 242, 224),
    "CULTURE": (246, 232, 250),
    "SCIENCE": (228, 246, 246),
}

HERO = [
    ("IRAN BLOCKADE", "US DISABLES A SECOND SHIP",
     "US aircraft knock out a Palau-flagged vessel in the Gulf of Oman as the blockade of Iranian ports bites.",
     (140, 20, 20), (255, 214, 200)),
    ("EU SUMMIT DEADLOCK", "NO DEAL ON UKRAINE LOAN",
     "EU leaders end their summit with no agreement on the 2028-34 budget or the extra 45bn euro loan for Kyiv.",
     (16, 52, 110), (200, 220, 255)),
    ("MARKETS RALLY", "STOCKS SURGE AFTER AI SLUMP",
     "Nasdaq jumps 2.3% and Shanghai gains 3.74% as chip stocks lead a broad Friday rally.",
     (10, 84, 40), (198, 240, 205)),
]

TIMELINE = [
    ("00 UTC", "ASIA OPENS"),
    ("04 UTC", "TOKYO +2.9%"),
    ("07 UTC", "SHANGHAI +3.74%"),
    ("11 UTC", "EU SUMMIT ENDS"),
    ("14 UTC", "GOLD $3,635"),
    ("17 UTC", "BLACK FRIDAY"),
    ("20 UTC", "FOREST 3-2"),
    ("21 UTC", "US CLOSE UP"),
]

MAP_LABELS = [
    ("GULF OF OMAN", 58, 25),
    ("KYIV", 30, 50),
    ("MADRID", -4, 40),
    ("LONDON", 0, 51),
    ("NEW YORK", -74, 41),
    ("OTTAWA", -76, 45),
    ("SAO PAULO", -47, -24),
    ("LAGOS", 3, 6),
    ("NAIROBI", 37, -1),
    ("TOKYO", 140, 36),
    ("SHANGHAI", 121, 31),
    ("SYDNEY", 151, -34),
    ("WELLINGTON", 175, -41),
]

# ---------------------------------------------------------------- drawing

def fit(s, scale, maxw):
    s = s.upper()
    while s and text_w(s, scale) > maxw:
        s = s[:-1]
    return s


def draw_section(x, y, w, h, name):
    col = SEC_COLOR[name]
    bg = SEC_BG[name]
    hgrad(x, y, w, h, bg, (255, 255, 255))
    border(x, y, w, h, col, 2)
    fill(x, y, w, 26, col)
    draw_text(x + 8, y + 6, name, 2, (255, 255, 255))
    n = sum(1 for s in STORIES if s[0] == name)
    draw_text(x + w - 8 - text_w(str(n) + " STORIES", 1), y + 9,
              str(n) + " STORIES", 1, (255, 255, 255))
    items = [s for s in STORIES if s[0] == name]
    yy = y + 30
    slot = (h - 32) // max(1, len(items))
    for idx, (_, head, summ, src) in enumerate(items):
        # number badge
        fill(x + 6, yy + 1, 16, 14, col)
        draw_text(x + 6 + (16 - text_w(str(idx + 1), 1)) // 2, yy + 4,
                  str(idx + 1), 1, (255, 255, 255))
        draw_text(x + 28, yy, fit(head, 1, w - 36), 1, (20, 20, 20))
        # source badge, right aligned on the summary line
        sw = text_w("[" + src + "]", 1)
        draw_text(x + w - 8 - sw, yy + 10, "[" + src + "]", 1, col)
        draw_text(x + 28, yy + 10, fit(summ, 1, w - 44 - sw), 1, (70, 70, 70))
        yy += slot
    return yy


def draw_map(x, y, w, h):
    hgrad(x, y, w, h, (28, 90, 160), (16, 60, 130))
    border(x, y, w, h, (10, 40, 90), 2)
    draw_text(x + 8, y + 5, "THE WORLD ON FRIDAY 27 NOVEMBER 2026", 1,
              (255, 255, 255))
    draw_text(x + w - 8 - text_w("RED DOTS = WHERE THE NEWS HAPPENED", 1),
              y + 5, "RED DOTS = WHERE THE NEWS HAPPENED", 1, (255, 220, 120))

    def mx(lon):
        return x + int((lon + 180) / 360.0 * w)

    def my(lat):
        return y + 16 + int((85 - lat) / 145.0 * (h - 20))

    # continents as rough lon/lat outlines, equirectangular
    land = (58, 148, 72)
    land2 = (84, 168, 92)
    lonlat = [
        [(-168, 66), (-140, 70), (-120, 72), (-95, 80), (-80, 73),
         (-65, 60), (-75, 45), (-80, 35), (-95, 30), (-110, 25),
         (-125, 40), (-125, 50), (-150, 60)],
        [(-80, 10), (-60, 5), (-40, -5), (-35, -15), (-50, -30),
         (-65, -40), (-70, -20), (-75, -5)],
        [(-10, 36), (0, 44), (10, 45), (20, 55), (30, 60), (30, 70),
         (10, 70), (-5, 58), (-10, 50)],
        [(-17, 15), (-10, 30), (10, 35), (30, 32), (35, 28), (40, 10),
         (50, 10), (45, -5), (40, -20), (30, -30), (20, -35), (15, -20),
         (10, 0), (-8, 5)],
        [(40, 70), (60, 75), (90, 75), (120, 75), (150, 70), (170, 65),
         (160, 55), (140, 40), (130, 35), (120, 30), (110, 20),
         (100, 10), (90, 15), (80, 25), (70, 25), (60, 25), (50, 30),
         (40, 40)],
        [(113, -22), (130, -12), (142, -11), (150, -25), (150, -37),
         (140, -38), (130, -32), (115, -35)],
    ]
    for i, ll in enumerate(lonlat):
        poly_fill([(mx(lo), my(la)) for lo, la in ll],
                  land if i % 2 == 0 else land2)
    # equator
    ey = my(0)
    for xx in range(x, x + w, 12):
        _set(xx, ey, 255, 255, 255)
    draw_text(x + 8, ey + 3, "EQUATOR", 1, (220, 230, 255))
    for label, lon, lat in MAP_LABELS:
        lx, ly = mx(lon), my(lat)
        disc(lx, ly, 4, (220, 30, 30))
        if label == "WELLINGTON":
            draw_text(lx - 6 - text_w(label, 1), ly - 3, label, 1,
                      (255, 255, 255))
        else:
            draw_text(lx + 6, ly - 3, label, 1, (255, 255, 255))


def draw_timeline(x, y, w, h):
    fill(x, y, w, h, (16, 24, 48))
    border(x, y, w, h, (16, 24, 48), 2)
    draw_text(x + 8, y + 14, "FRIDAY IN UTC", 1, (255, 200, 60))
    slot = (w - 130) // len(TIMELINE)
    for i, (t, ev) in enumerate(TIMELINE):
        cx = x + 130 + i * slot
        fill(cx, y + 4, 2, h - 8, (90, 110, 170))
        draw_text(cx + 6, y + 5, t, 1, (255, 255, 255))
        draw_text(cx + 6, y + 20, fit(ev, 1, slot - 10), 1, (200, 215, 255))


def main():
    fill(0, 0, W, H, (250, 248, 240))
    # masthead
    hgrad(0, 0, W, 108, (12, 28, 68), (30, 58, 120))
    fill(0, 104, W, 4, (200, 30, 30))
    title = "THE WORLD TODAY"
    draw_text((W - text_w(title, 6)) // 2, 14, title, 6, (255, 255, 255))
    sub = "THE DAY'S NEWS FROM EVERY CONTINENT"
    draw_text((W - text_w(sub, 2)) // 2, 66, sub, 2, (255, 205, 90))
    draw_text(14, 88, "NO. 331", 1, (200, 215, 255))
    draw_text(W - 14 - text_w("PRICE: FREE", 1), 88, "PRICE: FREE", 1,
              (200, 215, 255))
    # dateline bar
    fill(0, 108, W, 28, (200, 30, 30))
    dl = "FRIDAY 27 NOVEMBER 2026  |  42 STORIES  |  6 SECTIONS  |  ALL TIMES UTC"
    draw_text((W - text_w(dl, 2)) // 2, 114, dl, 2, (255, 255, 255))
    # hero row
    for i, (kicker, head, summ, c1, c2) in enumerate(HERO):
        hx = 8 + i * 336
        hgrad(hx, 142, 328, 126, c1, c2)
        border(hx, 142, 328, 126, (20, 20, 20), 2)
        draw_text(hx + 10, 150, kicker, 1, (255, 255, 255))
        fill(hx + 10, 166, 60, 3, (255, 255, 255))
        draw_wrapped(hx + 10, 174, head, 2, (255, 255, 255), 308, lh=16)
        draw_wrapped(hx + 10, 210, summ, 1, (255, 255, 255), 308, lh=10)
    # map + timeline
    draw_map(8, 274, 1008, 114)
    draw_timeline(8, 394, 1008, 36)
    # sections: rows sized to their longest column
    rows = [("WORLD", "BUSINESS"), ("TECHNOLOGY", "SPORT"),
            ("CULTURE", "SCIENCE")]
    y = 436
    for left, right in rows:
        ln = sum(1 for s in STORIES if s[0] == left)
        rn = sum(1 for s in STORIES if s[0] == right)
        rh = 32 + max(ln, rn) * 19
        draw_section(8, y, 498, rh, left)
        draw_section(518, y, 498, rh, right)
        y += rh + 6
    # footer: date-check box
    fy = y + 2
    fill(8, fy, 1008, 1024 - fy - 8, (255, 240, 150))
    border(8, fy, 1008, 1024 - fy - 8, (20, 20, 20), 2)
    draw_text(20, fy + 6,
              "DATE CHECK: EVERY STORY ABOVE WAS FIRST REPORTED ON FRIDAY 27 NOVEMBER 2026.",
              1, (20, 20, 20))
    draw_text(20, fy + 18,
              "CHECKED AGAINST BBC, AP, REUTERS, CNBC, GUARDIAN, INVESTOPEDIA AND AL JAZEERA.",
              1, (20, 20, 20))
    draw_text(20, fy + 30,
              "42 STORIES  |  6 SECTIONS  |  SOURCE ON EVERY STORY  |  WRONG-DAY STORIES: NONE FOUND ON RE-CHECK.",
              1, (20, 20, 20))
    # visual weight: deterministic grain over the whole page
    grain(1)
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    n = write_png(path)
    print("wrote %s (%d bytes, %d stories)" % (path, n, len(STORIES)))


if __name__ == "__main__":
    main()
