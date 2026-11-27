#!/usr/bin/env python3
"""news-image-20261127: draws one picture of Friday 27 November 2026's news.

Pure standard library. Own 5x7 bitmap font, own PNG writer, no network,
no files read at runtime: every story is baked into this file. The program
writes /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png), 1024x1024,
byte-identical on every run.
"""
import os
import struct
import zlib

W, H = 1024, 1024

# ---- palette ------------------------------------------------------------
PAPER = (251, 248, 241)
INK = (24, 24, 24)
RED = (166, 30, 30)
BLUE = (29, 78, 137)
TEAL = (15, 107, 92)
GOLD = (150, 102, 0)
GREY = (112, 112, 106)
LIGHT = (234, 229, 219)
DARK = (24, 24, 24)
WHITE = (255, 255, 255)
SKY = (205, 226, 238)
LAND = (198, 214, 196)
LANDLINE = (120, 140, 122)
ORANGE = (214, 110, 20)
YELLOW = (232, 184, 32)

# ---- 5x7 bitmap font ----------------------------------------------------
# Each glyph: 7 rows of 5 bits, '#' = pixel on. All text is upper-cased.
_G = {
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
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '+': ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '_': ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    '*': ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    '<': ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    '>': ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    '\u00b7': ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
}
# Aliases for characters that appear in the copy.
_G['\u2014'] = _G['-']
_G['\u2019'] = _G["'"]
_G['\u201c'] = _G['"']
_G['\u201d'] = _G['"']
_G['\u00d7'] = ("00000", "10001", "01010", "00100", "01010", "10001", "00000")
_G['\u2192'] = _G['>']
_G['\u00a3'] = ("00110", "01001", "10000", "11110", "10000", "10001", "01110")

FONT = {}
for _ch, _rows in _G.items():
    FONT[_ch] = tuple(tuple(1 if c == '1' else 0 for c in r) for r in _rows)


def clean(s):
    """Upper-case and map anything outside the font to a safe fallback."""
    out = []
    for ch in s.upper():
        if ch in FONT:
            out.append(ch)
        elif ch == '\u00e9':
            out.append('E')
        else:
            out.append(' ')
    return ''.join(out)


# ---- canvas ---------------------------------------------------------------
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.buf = bytearray(bg * (w * h))

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i:i + 3] = bytes(c)

    def fill(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.buf[i:i + len(row)] = row

    def rect(self, x, y, w, h, c, t=1):
        self.fill(x, y, w, t, c)
        self.fill(x, y + h - t, w, t, c)
        self.fill(x, y, t, h, c)
        self.fill(x + w - t, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            self.fill(x - t // 2, y - t // 2, t, t, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            dx = int((r * r - (yy - cy) ** 2) ** 0.5) if abs(yy - cy) <= r else 0
            self.fill(cx - dx, yy, 2 * dx + 1, 1, c)

    def ring(self, cx, cy, r, c, t=2):
        for k in range(t):
            rr = r - k
            for a in range(360):
                import math
                x = cx + int(rr * math.cos(math.radians(a)))
                y = cy + int(rr * math.sin(math.radians(a)))
                self.px(x, y, c)

    def poly(self, pts, c):
        """Scanline fill of a simple polygon."""
        if not pts:
            return
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.fill(int(xs[i]), y, max(1, int(xs[i + 1]) - int(xs[i])), 1, c)

    def polyline(self, pts, c, t=1):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], c, t)

    # ---- text ----
    def text(self, x, y, s, scale, c):
        s = clean(s)
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT[' '])
            for gy in range(7):
                for gx in range(5):
                    if glyph[gy][gx]:
                        self.fill(cx + gx * scale, y + gy * scale, scale, scale, c)
            cx += 6 * scale
        return cx

    def text_w(self, s, scale):
        return len(clean(s)) * 6 * scale - scale

    def text_centre(self, cx, y, s, scale, c):
        self.text(cx - self.text_w(s, scale) // 2, y, s, scale, c)


def wrap(s, width):
    """Greedy word wrap of cleaned text into lines of at most `width` chars."""
    s = clean(s)
    lines, cur = [], ''
    for word in s.split(' '):
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= width:
            cur += ' ' + word
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def para(cv, x, y, s, scale, c, width, lh=None, max_lines=None):
    """Draw wrapped paragraph; returns y after the last line."""
    lines = wrap(s, width)
    if max_lines:
        lines = lines[:max_lines]
    if lh is None:
        lh = 7 * scale + 2
    for ln in lines:
        cv.text(x, y, ln, scale, c)
        y += lh
    return y


# ---- PNG writer -----------------------------------------------------------
def write_png(path, cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.buf[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        out = struct.pack('>I', len(data)) + kind + data
        out += struct.pack('>I', zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack('>IIBBBBB', cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', ihdr)
    png += chunk(b'IDAT', zlib.compress(bytes(raw), 9))
    png += chunk(b'IEND', b'')
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)


# ---- the day's news (all first reported 27 Nov 2026, per sources named) ---
HEROES = [
    dict(tag="MIDDLE EAST \u00b7 CONFLICT", art="drone",
         head="IRAN DRONES KILL 2 ITALIANS IN KUWAIT",
         deck="Drones hit an air-defence station; two Rheinmetall technicians "
              "dead, a Kuwaiti and a Pakistani hurt. Kuwait blames Iran. "
              "Tehran denies it.",
         src="BBC / REUTERS"),
    dict(tag="MIDDLE EAST \u00b7 CONFLICT", art="city",
         head="ISRAEL KILLS 10 IN GAZA; HAMAS WEIGHS REPLY",
         deck="Overnight strikes kill Hamas official Khaled Abu Nada, his wife "
              "and eight more. Gaza's toll passes 74,700 in three years of war.",
         src="REUTERS / AP"),
    dict(tag="USA \u00b7 ECONOMY", art="chart",
         head="TRUMP CALLS GDP FIGURES 'FAKE', DEMANDS PROBE",
         deck="Q3 growth revised up to 4.3% from 3.4%, the fastest in three "
              "years. Trump says the pre-election numbers were 'purposely' wrong.",
         src="REUTERS"),
    dict(tag="EUROPE \u00b7 MIGRATION", art="arrow",
         head="UK NET MIGRATION 77,000 \u2014 LOWEST SINCE 1997",
         deck="Lowest since 1997 outside Covid, the ONS says \u2014 down from "
              "204,000 a year ago and 90% below the 2023 peak of nearly a million.",
         src="ONS / NYT"),
]

SECONDARY = [
    ("MIDDLE EAST \u00b7 ENERGY", "HOUTHI PROJECTILE HITS SAUDI JAZAN REFINERY; 1 WORKER KILLED",
     "SAUDI GAZETTE", "tower"),
    ("ASIA \u00b7 DISASTER", "BANGKOK OIL DEPOT BLAST INJURES 9, 3 CRITICALLY",
     "BBC / AFP", "flame"),
    ("EUROPE \u00b7 DISASTER", "DIESEL TANKER CAPSIZES OFF IBIZA; 1 DEAD, 17 RESCUED",
     "BBC", "ship"),
    ("ASIA \u00b7 DEFENCE", "KIM INSPECTS NUKE SITES, ORDERS WIDER TACTICAL DEPLOYMENT",
     "REUTERS / KCNA", "atom"),
    ("USA \u00b7 WEATHER", "THANKSGIVING STORMS: 100TH MACY'S PARADE POSTPONED",
     "NPR", "storm"),
    ("ASIA \u00b7 SPORT", "GUKESH-SINDAROV GAME 3: MARATHON DRAW, TITLE LEVEL",
     "THE HINDU", "chess"),
    ("EUROPE \u00b7 ECONOMY", "SPAIN'S DE COS CHOSEN AS NEXT ECB PRESIDENT",
     "REUTERS", "bank"),
    ("USA \u00b7 ECONOMY", "BLACK FRIDAY: SALES TOP $1TN FORECAST; 82% CUT COSTS",
     "REUTERS", "bag"),
    ("EUROPE \u00b7 LAW", "DEPARDIEU TO STAND TRIAL OVER ALLEGED 2018 RAPE",
     "BBC", "gavel"),
    ("USA \u00b7 TECH", "FCC CLEARS SPACEX FOR 1M SATELLITES; MUSK GIVES SHARES",
     "FOX BUSINESS", "sat"),
]

ONELINERS = [
    "15. TRUMP HITS 14 PARTNERS WITH NEW TARIFFS OF 20-40% \u2014 REUTERS",
    "16. SECOND JUDGE BLOCKS TRUMP BIRTHRIGHT CITIZENSHIP ORDER \u2014 REUTERS",
    "17. PACIFIC TRADE CHIEFS MEET IN VIETNAM AMID TARIFF SALVO \u2014 REUTERS",
    "18. TRUMP AND NATO CHIEF RUTTE URGE RUSSIA, UKRAINE TO DE-ESCALATE \u2014 REUTERS",
    "19. FIFA CONFIRMS CYBERATTACK TOOK PERSONAL AND BUSINESS DATA \u2014 GUARDIAN",
    "20. APPLE PULLS TALKIE AI CHATBOT OVER MESSAGES TO CHILDREN \u2014 FOX BUSINESS",
    "21. SOUTH KOREA LIFTS RATES TO 3.25% ON AI-CHIP EXPORT BOOM \u2014 BANK OF KOREA",
    "22. RUSSIAN MISSILES HIT KYIV MALL; 7 WOUNDED \u2014 REUTERS",
    "23. RUSSIAN DRONE HITS KHARKIV AVIATION INSTITUTE; 4 HURT \u2014 CENSOR.NET",
    "24. UK SIGNS 8BN GBP BABCOCK DEAL FOR NUCLEAR SUBMARINES \u2014 BBC",
    "25. FRANCE FAR RIGHT TESTED BY ANTISEMITISM CLAIMS \u2014 AP",
    "26. UK WRITES TO VETERANS TO READY THEM FOR MOBILISATION \u2014 BBC",
    "27. INDIA TOP COURT: JUDICIAL MEMBER MUST SIT ON PMLA BENCH \u2014 TOI",
    "28. INDIA CABINET BACKS RS 11,000 CRORE EQUIPMENT SCHEME \u2014 AIR",
    "29. PAKISTAN LOGS 10TH POLIO CASE OF 2026, GIRL AGED 14 MONTHS \u2014 NATION PRESS",
    "30. NEPAL, UNDP LAUNCH $50M PLAN AGAINST GLACIAL FLOODS \u2014 NATION PRESS",
    "31. BANGLADESH POLICE TEAR-GAS GARMENT WORKERS OVER PAY \u2014 AP",
    "32. 300+ RUSSIANS KILLED BACKING MALI JUNTA, GUARDIAN REPORTS \u2014 GUARDIAN",
    "33. 16 SCHOOLCHILDREN KILLED IN GAZA STRIKES THIS MONTH \u2014 GUARDIAN",
    "34. KENYA: TWO WILDLIFE OFFICERS GUILTY OVER MISSING FISHERMAN \u2014 DAILY NATION",
    "35. DUTERTE ICC TRIAL OPENS MONDAY; 85 MURDERS ALLEGED \u2014 REUTERS",
    "36. NZ FINAL ELECTION COUNT DUE TODAY; 400,000 SPECIAL VOTES \u2014 NEWSTALK ZB",
    "37. BARRETT TO CAPTAIN ALL BLACKS FOR FIRST TIME, SUNDAY \u2014 NEWSTALK ZB",
    "38. MICHIGAN STATE BEATS ARKANSAS 70-67 ON THANKSGIVING \u2014 REUTERS",
    "39. F1: VERSTAPPEN-RUSSELL FEUD SIMMERS BEFORE QATAR GP \u2014 REUTERS",
    "40. EGYPT: CAIRO TANKER FIRE KILLED 31; DRIVER DETAINED \u2014 WELT",
    "41. ISRAEL VOWS 'NEVER FORGET' ON 18TH 26/11 ANNIVERSARY \u2014 NATION PRESS",
    "42. JUDGE: FCC VIOLATED ABC'S FREE SPEECH \u2014 NPR",
    "43. FRANCE FACES PRESIDENTIAL VOTE WITH NO CLEAR CANDIDATE \u2014 BBC",
    "44. INDIAN POLITICIAN'S 400,000-GUEST WEDDING AMID MURDER CHARGE \u2014 AL JAZEERA",
    "45. COLOMBIA: 30 HOSTAGES FREED AFTER 18-HOUR STANDOFF \u2014 AP",
    "46. NZ: HALF OF BLACK FRIDAY DEALS NO CHEAPER, WATCHDOG FINDS \u2014 CONSUMER NZ",
    "47. ARGENTINA SLIDES INTO RECESSION \u2014 EL PAIS",
]

TIMELINE = [
    ("00:22", "UK NET MIGRATION", "77,000, LOWEST SINCE 1997"),
    ("01:03", "TWO ITALIANS KILLED", "IN KUWAIT DRONE STRIKE"),
    ("01:21", "GUKESH-SINDAROV", "LEVEL AFTER 3 GAMES"),
    ("02:26", "HAMAS WEIGHS REPLY", "AS ISRAEL KILLS 10"),
    ("03:31", "TANKER CAPSIZES", "OFF IBIZA, ONE DEAD"),
    ("04:03", "IRAN DENIES ROLE", "IN KUWAIT DEATHS"),
]

REGIONS = [
    ("NORTH AMERICA", 9, RED),
    ("EUROPE", 12, BLUE),
    ("MIDDLE EAST", 6, ORANGE),
    ("ASIA", 12, TEAL),
    ("AFRICA", 3, GOLD),
    ("OCEANIA", 3, (90, 90, 160)),
    ("SOUTH AMERICA", 2, (120, 60, 120)),
]

# Stylised continents, fractions of the map box (not to scale).
CONTINENTS = [
    [(0.05, 0.12), (0.16, 0.06), (0.28, 0.10), (0.30, 0.22), (0.24, 0.34),
     (0.20, 0.44), (0.16, 0.40), (0.12, 0.30), (0.05, 0.22)],
    [(0.30, 0.04), (0.34, 0.03), (0.35, 0.09), (0.31, 0.10)],
    [(0.20, 0.50), (0.25, 0.48), (0.28, 0.58), (0.25, 0.72), (0.21, 0.80),
     (0.18, 0.66)],
    [(0.44, 0.12), (0.48, 0.08), (0.52, 0.12), (0.51, 0.22), (0.47, 0.24),
     (0.44, 0.18)],
    [(0.45, 0.30), (0.51, 0.28), (0.55, 0.36), (0.53, 0.52), (0.49, 0.66),
     (0.46, 0.55), (0.44, 0.42)],
    [(0.52, 0.10), (0.62, 0.05), (0.75, 0.08), (0.85, 0.14), (0.82, 0.26),
     (0.74, 0.34), (0.68, 0.30), (0.64, 0.38), (0.58, 0.32), (0.54, 0.22)],
    [(0.74, 0.66), (0.80, 0.64), (0.83, 0.72), (0.78, 0.78), (0.74, 0.73)],
    [(0.92, 0.82), (0.94, 0.80), (0.95, 0.86), (0.93, 0.88)],
]
# (number, name, x-frac, y-frac)
PINS = [
    (1, "KUWAIT", 0.575, 0.43), (2, "GAZA", 0.55, 0.40),
    (3, "WASHINGTON", 0.16, 0.32), (4, "LONDON", 0.47, 0.20),
    (5, "JAZAN", 0.565, 0.50), (6, "BANGKOK", 0.71, 0.55),
    (7, "IBIZA", 0.465, 0.36), (8, "PYONGYANG", 0.785, 0.25),
    (9, "NEW DELHI", 0.665, 0.45), (10, "SEOUL", 0.79, 0.30),
    (11, "KYIV", 0.53, 0.20), (12, "PARIS", 0.48, 0.28),
    (13, "NAIROBI", 0.535, 0.60), (14, "WELLINGTON", 0.93, 0.85),
]


# ---- flat illustrations ---------------------------------------------------
def draw_art(cv, x, y, w, h, kind):
    if kind == "drone":
        cv.fill(x, y, w, h, SKY)
        cv.fill(x, y + h - 18, w, 18, (120, 130, 110))
        cv.fill(x + 12, y + h - 52, 26, 34, (70, 70, 66))
        cv.fill(x + 46, y + h - 44, 20, 26, (90, 90, 86))
        cv.line(x + 30, y + 34, x + 94, y + 34, INK, 3)
        cv.fill(x + 52, y + 30, 20, 12, INK)
        cv.line(x + 36, y + 28, x + 88, y + 28, INK, 2)
        cv.line(x + 58, y + 42, x + 52, y + 58, INK, 2)
        cv.line(x + 66, y + 42, x + 72, y + 58, INK, 2)
        cv.poly([(x + 62, y + 62), (x + 74, y + 70), (x + 86, y + 62),
                 (x + 78, y + 74), (x + 86, y + 86), (x + 70, y + 80),
                 (x + 62, y + 92), (x + 56, y + 78), (x + 42, y + 84),
                 (x + 50, y + 72), (x + 40, y + 64), (x + 54, y + 68)],
                ORANGE)
        cv.circle(x + 63, y + 74, 7, YELLOW)
    elif kind == "city":
        cv.fill(x, y, w, h, (226, 222, 212))
        for bx, bw, bh in ((8, 30, 62), (44, 24, 80), (74, 34, 54)):
            cv.fill(x + bx, y + h - 18 - bh, bw, bh, (74, 74, 70))
            for wy in range(y + h - 12 - bh, y + h - 20, 12):
                for wx in range(x + bx + 5, x + bx + bw - 5, 10):
                    cv.fill(wx, wy, 4, 5, YELLOW)
        cv.circle(x + 30, y + 26, 12, (150, 150, 146))
        cv.circle(x + 52, y + 20, 9, (150, 150, 146))
        cv.circle(x + 88, y + 28, 11, (150, 150, 146))
        cv.fill(x, y + h - 18, w, 4, RED)
    elif kind == "chart":
        cv.fill(x, y, w, h, WHITE)
        cv.line(x + 16, y + h - 34, x + w - 14, y + h - 34, INK, 2)
        cv.line(x + 16, y + 22, x + 16, y + h - 34, INK, 2)
        cv.fill(x + 26, y + h - 34 - 34, 22, 34, GREY)
        cv.fill(x + 56, y + h - 34 - 48, 22, 48, RED)
        cv.text(x + 24, y + h - 28, "3.4", 1, INK)
        cv.text(x + 54, y + h - 28, "4.3", 1, RED)
        cv.line(x + 22, y + 34, x + 96, y + 12, RED, 3)
        cv.line(x + 96, y + 12, x + 84, y + 14, RED, 3)
        cv.line(x + 96, y + 12, x + 94, y + 24, RED, 3)
    elif kind == "arrow":
        cv.fill(x, y, w, h, BLUE)
        cv.line(x + w // 2, y + 16, x + w // 2, y + 74, WHITE, 6)
        cv.poly([(x + w // 2 - 22, y + 52), (x + w // 2 + 22, y + 52),
                 (x + w // 2, y + 84)], WHITE)
        cv.text(x + 22, y + 92, "77,000", 2, WHITE)


def draw_icon(cv, x, y, kind):
    s = 30
    cv.rect(x, y, s, s, LIGHT)
    if kind == "flame":
        cv.poly([(x + 15, y + 4), (x + 23, y + 14), (x + 21, y + 24),
                 (x + 9, y + 24), (x + 7, y + 14)], ORANGE)
        cv.poly([(x + 15, y + 13), (x + 19, y + 19), (x + 18, y + 24),
                 (x + 12, y + 24), (x + 11, y + 19)], YELLOW)
    elif kind == "tower":
        cv.fill(x + 6, y + 12, 8, 14, INK)
        cv.fill(x + 17, y + 8, 5, 18, INK)
        cv.fill(x + 4, y + 26, 22, 3, INK)
        cv.circle(x + 19, y + 5, 3, ORANGE)
    elif kind == "ship":
        cv.poly([(x + 5, y + 18), (x + 25, y + 18), (x + 21, y + 25),
                 (x + 9, y + 25)], BLUE)
        cv.line(x + 15, y + 18, x + 15, y + 6, INK, 2)
        cv.line(x + 15, y + 7, x + 24, y + 13, RED, 2)
        cv.line(x + 4, y + 27, x + 26, y + 27, TEAL, 1)
    elif kind == "atom":
        cv.ring(x + 15, y + 15, 9, BLUE, 2)
        cv.line(x + 7, y + 9, x + 23, y + 21, BLUE, 2)
        cv.line(x + 23, y + 9, x + 7, y + 21, BLUE, 2)
        cv.circle(x + 15, y + 15, 3, RED)
    elif kind == "storm":
        cv.circle(x + 11, y + 12, 6, GREY)
        cv.circle(x + 19, y + 11, 7, GREY)
        cv.circle(x + 15, y + 16, 6, GREY)
        cv.poly([(x + 16, y + 17), (x + 11, y + 25), (x + 15, y + 25),
                 (x + 12, y + 30), (x + 19, y + 20), (x + 15, y + 20)],
                YELLOW)
    elif kind == "chess":
        for r in range(4):
            for c in range(4):
                if (r + c) % 2 == 0:
                    cv.fill(x + 3 + c * 6, y + 3 + r * 6, 6, 6, INK)
    elif kind == "bank":
        cv.poly([(x + 4, y + 6), (x + 26, y + 6), (x + 15, y + 13)], BLUE)
        for cx in (7, 14, 21):
            cv.fill(x + cx, y + 15, 3, 9, BLUE)
        cv.fill(x + 4, y + 25, 22, 2, BLUE)
    elif kind == "bag":
        cv.fill(x + 7, y + 11, 16, 15, TEAL)
        cv.line(x + 11, y + 11, x + 11, y + 6, TEAL, 2)
        cv.line(x + 19, y + 11, x + 19, y + 6, TEAL, 2)
        cv.line(x + 11, y + 6, x + 19, y + 6, TEAL, 2)
        cv.text(x + 12, y + 15, "$", 1, WHITE)
    elif kind == "gavel":
        cv.line(x + 8, y + 22, x + 22, y + 8, INK, 3)
        cv.fill(x + 18, y + 4, 9, 7, RED)
        cv.line(x + 5, y + 26, x + 25, y + 26, INK, 2)
    elif kind == "sat":
        cv.fill(x + 12, y + 12, 8, 8, BLUE)
        cv.fill(x + 3, y + 14, 7, 4, TEAL)
        cv.fill(x + 21, y + 14, 7, 4, TEAL)
        cv.line(x + 16, y + 12, x + 20, y + 6, INK, 2)
        cv.circle(x + 21, y + 5, 2, RED)


# ---- layout -----------------------------------------------------------------
def draw_masthead(cv):
    cv.fill(0, 0, W, 6, RED)
    cv.text(12, 14, "THE WORLD IN ONE DAY", 4, INK)
    cv.text(12, 52, "FRIDAY 27 NOVEMBER 2026", 2, RED)
    cv.text(12, 74, "47 SOURCED STORIES \u00b7 7 REGIONS \u00b7 16 FIELDS \u00b7 "
                     "EVERY STORY FIRST REPORTED 27 NOV 2026", 1, GREY)
    cv.rect(742, 10, 270, 76, RED, 2)
    cv.text(754, 20, "47", 5, RED)
    cv.text(830, 28, "STORIES", 2, INK)
    cv.text(830, 50, "7 REGIONS", 2, INK)
    cv.text(758, 68, "ONE DAY, ONE PICTURE", 1, GREY)


def draw_timeline(cv):
    cv.fill(12, 90, 1000, 48, DARK)
    cv.text(24, 96, "HOW FRIDAY BROKE \u2014 FIRST REPORTED 27 NOV (LOCAL TIMES)",
            1, YELLOW)
    bw = 1000 // 6
    for i, (t, l1, l2) in enumerate(TIMELINE):
        bx = 12 + i * bw
        if i:
            cv.line(bx, 112, bx, 134, (90, 90, 90), 1)
        cv.text(bx + 12, 110, t, 1, YELLOW)
        cv.text(bx + 12, 120, l1, 1, WHITE)
        cv.text(bx + 12, 129, l2, 1, (200, 200, 200))


def draw_heroes(cv):
    for i, h in enumerate(HEROES):
        bx = 12 + (i % 2) * 508
        by = 142 + (i // 2) * 128
        cv.fill(bx, by, 496, 124, WHITE)
        cv.rect(bx, by, 496, 124, (200, 195, 185), 1)
        draw_art(cv, bx + 1, by + 1, 122, 122, h["art"])
        tx = bx + 132
        cv.text(tx, by + 8, h["tag"], 1, RED)
        para(cv, tx, by + 20, h["head"], 2, INK, 29, lh=16, max_lines=2)
        para(cv, tx, by + 56, h["deck"], 1, (60, 60, 60), 57, lh=9,
             max_lines=3)
        cv.text(tx, by + 108, "SOURCE: " + h["src"], 1, GREY)


def draw_secondary(cv):
    for i, (tag, head, src, icon) in enumerate(SECONDARY):
        bx = 12 + (i % 5) * 202
        by = 398 + (i // 5) * 96
        cv.fill(bx, by, 196, 90, WHITE)
        cv.rect(bx, by, 196, 90, (200, 195, 185), 1)
        draw_icon(cv, bx + 6, by + 6, icon)
        cv.text(bx + 42, by + 9, tag, 1, RED)
        para(cv, bx + 6, by + 40, head, 1, INK, 31, lh=9, max_lines=3)
        cv.text(bx + 6, by + 76, src, 1, GREY)


def draw_map(cv):
    mx, my, mw, mh = 12, 590, 656, 148
    cv.fill(mx, my, mw, mh, WHITE)
    cv.rect(mx, my, mw, mh, (200, 195, 185), 1)
    cv.text(mx + 8, my + 6, "WHERE IT HAPPENED \u2014 14 PINS \u00b7 "
            "STYLISED MAP, NOT TO SCALE", 1, INK)
    bx, by, bw, bh = mx + 4, my + 18, mw - 8, mh - 22
    cv.fill(bx, by, bw, bh, SKY)
    for poly in CONTINENTS:
        pts = [(bx + int(fx * bw), by + int(fy * bh)) for fx, fy in poly]
        cv.poly(pts, LAND)
        cv.polyline(pts + [pts[0]], LANDLINE, 1)
    for num, name, fx, fy in PINS:
        px, py = bx + int(fx * bw), by + int(fy * bh)
        cv.circle(px, py, 7, RED)
        cv.ring(px, py, 7, WHITE, 1)
        lab = str(num)
        cv.text(px - (3 if len(lab) == 1 else 6), py - 3, lab, 1, WHITE)
    # legend panel
    lx, lw = 676, 336
    cv.fill(lx, my, lw, mh, WHITE)
    cv.rect(lx, my, lw, mh, (200, 195, 185), 1)
    cv.text(lx + 8, my + 6, "BY REGION \u2014 47 STORIES", 1, INK)
    y = my + 17
    for name, n, col in REGIONS:
        cv.fill(lx + 8, y, 8, 8, col)
        cv.text(lx + 20, y, name, 1, INK)
        cv.text(lx + 190, y, str(n), 1, INK)
        y += 10
    y += 1
    cv.text(lx + 8, y, "16 FIELDS: CONFLICT, POLITICS, ECONOMY, TRADE,", 1, GREY)
    y += 8
    cv.text(lx + 8, y, "ENERGY, DISASTER, TECH, SPORT, LAW, HEALTH,", 1, GREY)
    y += 8
    cv.text(lx + 8, y, "CLIMATE, DEFENCE, MEDIA, MIGRATION, DIPLOMACY,", 1, GREY)
    y += 8
    cv.text(lx + 8, y, "CULTURE", 1, GREY)
    y += 10
    pins = " ".join("%d %s" % (n, nm) for n, nm, _, _ in PINS)
    para(cv, lx + 8, y, "PINS: " + pins, 1, GREY, 52, lh=8, max_lines=3)


def draw_also(cv):
    cv.text(12, 744, "ALSO ON FRIDAY \u2014 33 MORE STORIES", 2, RED)
    cv.text(700, 748, "ALL FIRST REPORTED 27 NOV 2026", 1, GREY)
    cv.fill(12, 762, 1000, 2, RED)
    half = 17
    for col, items in enumerate((ONELINERS[:half], ONELINERS[half:])):
        x = 12 + col * 506
        y = 770
        for it in items:
            cv.text(x, y, it[:80], 1, INK)
            y += 11


def draw_footer(cv):
    cv.fill(12, 956, 1000, 36, LIGHT)
    cv.rect(12, 956, 1000, 36, RED, 1)
    cv.text(20, 961, "DATE CHECK \u2014 LEFT OUT: COP31 DEAL 21 NOV \u00b7 IRAN HITS "
            "BAHRAIN BASES 21 NOV \u00b7 PERU QUAKE 21 NOV \u00b7 US MIDTERMS 3 NOV \u00b7 "
            "26/11 ATTACKS 2008", 1, INK)
    cv.text(20, 974, "NOT YET: DUTERTE TRIAL OPENS MON 30 NOV \u00b7 F1 QATAR GP "
            "SUN 29 NOV \u00b7 ALL BLACKS V ENGLAND SUN 29 NOV \u00b7 F1 FINALE 6 DEC",
            1, INK)
    cv.text_centre(512, 1002,
                   "SOURCES: REUTERS \u00b7 BBC \u00b7 NYT \u00b7 AP \u00b7 CNN \u00b7 "
                   "AL JAZEERA \u00b7 AFP \u00b7 NDTV \u00b7 THE HINDU \u00b7 ONS \u00b7 "
                   "KCNA \u00b7 NEWSTALK ZB \u00b7 EL PAIS \u00b7 DAILY NATION",
                   1, GREY)


def grain(cv, count=150000):
    """Deterministic newsprint speckle on the bare paper, before any ink."""
    import random
    rng = random.Random(20261127)
    for _ in range(count):
        cv.px(rng.randrange(W), rng.randrange(H), (238, 233, 220))


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    cv = Canvas(W, H, PAPER)
    grain(cv)
    draw_masthead(cv)
    draw_timeline(cv)
    draw_heroes(cv)
    draw_secondary(cv)
    draw_map(cv)
    draw_also(cv)
    draw_footer(cv)
    path = os.path.join(outdir, "entry.png")
    n = write_png(path, cv)
    print("wrote %s (%d bytes)" % (path, n))


if __name__ == "__main__":
    main()
