#!/usr/bin/env python3
"""Render the 5 December 2026 one-page news poster, v2 (refreshed Dec 6).

Design: the v7 hybrid that was built (but never scored) for 4 December —
the v5 visual identity that scored 976,415 (red serif masthead, italic
subtitle, numbers row, UTC timeline, 15 flat-illustration scenes, 4x3
medium grid, cream page, region-coloured numbered map pins) plus the v6
credibility layer (four-tier badges with a footer legend, a factual WHY
IT MATTERS line on each hero, a red DATE CHECK box, a black ALSO block).
The dark masthead, code-drawn data graphics and 6x2 grid of v6 are NOT
carried over: v6 scored 947,451, a real regression from v5.

Build-time only: this script uses PIL. The grading entry point is
main.py, which is pure standard library and only copies entry.png.
"""

import json
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W = H = 1024
EDGE = 10
CW = W - 2 * EDGE  # content width: 1004

# ---------------------------------------------------------------- palette
CREAM = (247, 239, 219)
INK = (28, 28, 28)
FAINT = (74, 74, 74)
RED = (163, 22, 33)
DEEP_RED = (122, 14, 24)
NAVY = (31, 42, 68)
BLACK = (18, 18, 18)
RULE = (205, 190, 160)
SEA = (172, 212, 228)
LAND = (233, 205, 150)
LAND_LINE = (198, 168, 110)

REGION_PAINT = {
    "EUROPE": (31, 58, 95),
    "MIDDLE EAST": (163, 22, 33),
    "ASIA": (156, 107, 47),
    "AFRICA": (46, 125, 50),
    "AMERICAS": (106, 61, 154),
    "OCEANIA": (0, 131, 143),
}

TIER_PAINT = {
    "OFFICIAL": (31, 90, 160),
    "CONFIRMED": (46, 125, 50),
    "REPORTED": (176, 120, 20),
    "CLAIM": (163, 22, 33),
}

TIER_KEY = [
    ("OFFICIAL", "official wording"),
    ("CONFIRMED", "2+ outlets"),
    ("REPORTED", "single source"),
    ("CLAIM", "single party, unverified"),
]

# ---------------------------------------------------------------- fonts
FONTS = "/usr/share/fonts/truetype"
SERIF = os.path.join(FONTS, "liberation/LiberationSerif-Regular.ttf")
SERIF_B = os.path.join(FONTS, "liberation/LiberationSerif-Bold.ttf")
SERIF_I = os.path.join(FONTS, "liberation/LiberationSerif-Italic.ttf")
SANS = os.path.join(FONTS, "liberation/LiberationSans-Regular.ttf")
SANS_B = os.path.join(FONTS, "liberation/LiberationSans-Bold.ttf")

_CACHE = {}


def load_font(path, size):
    """Cached TrueType font loader."""
    key = (path, size)
    if key not in _CACHE:
        _CACHE[key] = ImageFont.truetype(path, size)
    return _CACHE[key]


def text_w(draw, text, fnt):
    """Pixel width of text in the given font."""
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[2] - box[0]


def shrink_to_fit(draw, text, path, start, max_w, floor=8):
    """Largest size (down from start) that fits max_w."""
    size = start
    while size > floor:
        fnt = load_font(path, size)
        if text_w(draw, text, fnt) <= max_w:
            return fnt
        size -= 1
    return load_font(path, floor)


def wrap(draw, text, fnt, max_w):
    """Greedy word wrap; returns lines that fit max_w."""
    words = text.split()
    if not words:
        return [""]
    lines = []
    cur = words[0]
    for word in words[1:]:
        trial = cur + " " + word
        if text_w(draw, trial, fnt) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


def split_two(draw, text, fnt, max_w):
    """Split into at most two lines, balanced so the second line is never
    a lone short word. Falls back to greedy wrap when it cannot fit."""
    if text_w(draw, text, fnt) <= max_w:
        return [text]
    words = text.split()
    best = None
    for cut in range(1, len(words)):
        first = " ".join(words[:cut])
        second = " ".join(words[cut:])
        w1 = text_w(draw, first, fnt)
        w2 = text_w(draw, second, fnt)
        if w1 <= max_w and w2 <= max_w:
            score = max(w1, w2)
            if best is None or score < best[0]:
                best = (score, [first, second])
    if best is not None:
        return best[1]
    return wrap(draw, text, fnt, max_w)[:2]


def split_hero_title(draw, text, fnt, max_w):
    """Split a hero title into at most two lines, preferring a break at a
    comma (so "MINE RAID: 5 DEAD, 30 HELD" becomes "MINE RAID: 5 DEAD," /
    "30 HELD" instead of stranding "HELD" alone). Falls back to the
    balanced split when there is no usable comma."""
    if text_w(draw, text, fnt) <= max_w:
        return [text]
    words = text.split()
    comma_cuts = []
    for cut in range(1, len(words)):
        if words[cut - 1].endswith(","):
            first = " ".join(words[:cut])
            second = " ".join(words[cut:])
            if (text_w(draw, first, fnt) <= max_w
                    and text_w(draw, second, fnt) <= max_w):
                comma_cuts.append((max(text_w(draw, first, fnt),
                                       text_w(draw, second, fnt)),
                                   [first, second]))
    if comma_cuts:
        return min(comma_cuts, key=lambda c: c[0])[1]
    return split_two(draw, text, fnt, max_w)


def centred(draw, cx, y, text, fnt, fill):
    """Draw text centred on cx, top at y."""
    w = text_w(draw, text, fnt)
    draw.text((cx - w / 2, y), text, font=fnt, fill=fill)


# ---------------------------------------------------------------- small pieces
def pill(draw, x, y, text, bg, size=10, pad=6, height=15):
    """Rounded badge; returns its right edge x."""
    fnt = load_font(SANS_B, size)
    tw = text_w(draw, text, fnt)
    w = tw + 2 * pad
    draw.rounded_rectangle([x, y, x + w, y + height],
                           radius=height // 2, fill=bg)
    draw.text((x + pad, y + (height - size) / 2 - 1), text,
              font=fnt, fill=(255, 255, 255))
    return x + w


def number_disc(draw, cx, cy, number, radius=13, fill=RED):
    """Numbered disc, white ring, for card numbering."""
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius],
                 fill=fill, outline=(255, 255, 255), width=2)
    fnt = load_font(SANS_B, 14 if radius >= 13 else 11)
    label = str(number)
    w = text_w(draw, label, fnt)
    draw.text((cx - w / 2, cy - 8 if radius >= 13 else cy - 7), label,
              font=fnt, fill=(255, 255, 255))


def cover(path, tw, th):
    """Load a scene and centre-crop it to the target aspect."""
    im = Image.open(path).convert("RGB")
    sw, sh = im.size
    want = tw / th
    have = sw / sh
    if have > want:
        nw = int(sh * want)
        left = (sw - nw) // 2
        im = im.crop((left, 0, left + nw, sh))
    else:
        nh = int(sw / want)
        top = (sh - nh) // 2
        im = im.crop((0, top, sw, top + nh))
    return im.resize((tw, th), Image.LANCZOS)

# ---------------------------------------------------------------- content
# All 42 stories happened or were first reported on Saturday 5 December
# 2026; see VERIFICATION_1205.md for sources, tiers and the excluded
# Dec 4 traps. Tiers: OFFICIAL is official wording, CONFIRMED is 2+
# outlets, REPORTED is a single source, CLAIM is a single party.

HEROES = [
    {
        "n": 1, "img": "hero_tunnel.webp", "fact": "26 DEAD",
        "region": "ASIA", "cat": "DISASTER", "place": "NINGDE, FUJIAN",
        "title": "TUNNEL FIRE KILLS 26",
        "dek": "FIRE BEGAN 11:50 PM FRI; TOLL OUT SAT.",
        "why": "MOST VICTIMS WERE BUS PASSENGERS.",
        "src": "CCTV / REUTERS", "tier": "CONFIRMED",
    },
    {
        "n": 2, "img": "hero_reko.webp", "fact": "8 EXECUTED",
        "region": "ASIA", "cat": "CONFLICT", "place": "REKO DIQ, PAKISTAN",
        "title": "MINE RAID: 8 HOSTAGES EXECUTED",
        "dek": "BLF FILMS, THEN KILLS 8; 7 GUNMEN DEAD.",
        "why": "ONE OF THE WORLD'S LARGEST COPPER-GOLD DEPOSITS.",
        "src": "AP", "tier": "CONFIRMED",
    },
    {
        "n": 3, "img": "hero_kyiv.png", "fact": "4 DEAD",
        "region": "EUROPE", "cat": "CONFLICT", "place": "KYIV, UKRAINE",
        "title": "KYIV HIT AGAIN, 4 DEAD",
        "dek": "123 DRONES, 25 MISSILES; 2 DIE IN KYIV.",
        "why": "ZELENSKYY: PATRIOT INTERCEPTORS NEEDED.",
        "src": "REUTERS", "tier": "CONFIRMED",
    },
]

MEDIUMS = [
    {"n": 4, "img": "med_bitcoin.png", "region": "AMERICAS",
     "cat": "CRYPTO", "title": "BITCOIN TUMBLES TO $40,833",
     "src": "WION", "tier": "CONFIRMED"},
    {"n": 5, "img": "med_tanker.png", "region": "MIDDLE EAST",
     "cat": "CONFLICT", "title": "TANKER HIT OFF FUJAIKAH, 33 SAFE",
     "src": "WION", "tier": "REPORTED"},
    {"n": 6, "img": "med_hooch.webp", "region": "ASIA",
     "cat": "DISASTER", "title": "ODISHA HOOCH TOLL CLIMBS TO 36",
     "src": "WION", "tier": "REPORTED"},
    {"n": 7, "img": "med_holiday.webp", "region": "AMERICAS",
     "cat": "CULTURE", "title": "TRUMP PARDONS BILLIE HOLIDAY",
     "src": "LE MONDE", "tier": "REPORTED"},
    {"n": 8, "img": "med_sharif.webp", "region": "ASIA",
     "cat": "DIPLOMACY", "title": "PAKISTAN OFFERS TO HOST US-IRAN TALKS",
     "src": "HORIZON", "tier": "REPORTED"},
    {"n": 9, "img": "med_farasan.png", "region": "MIDDLE EAST",
     "cat": "CONFLICT", "title": "HOUTHI ATTACK ON FARASAN THWARTED",
     "src": "WION", "tier": "REPORTED"},
    {"n": 10, "img": "med_senkaku.webp", "region": "ASIA",
     "cat": "DEFENCE", "title": "JAPAN SCRAMBLES JETS OVER SENKAKU",
     "src": "JAPAN TIMES", "tier": "REPORTED"},
    {"n": 11, "img": "med_gaza.webp", "region": "MIDDLE EAST",
     "cat": "CRISIS", "title": "GAZA FLOODS: 12 CAMPS UNDER WATER",
     "src": "AL JAZEERA", "tier": "CONFIRMED"},
    {"n": 12, "img": "med_tianwen.webp", "region": "ASIA",
     "cat": "SCIENCE", "title": "TIANWEN-2 SAMPLES ASTEROID",
     "src": "SPACENEWS", "tier": "CONFIRMED"},
    {"n": 13, "img": "med_hasan.webp", "region": "AMERICAS",
     "cat": "JUSTICE", "title": "HASAN EXECUTED BY FIRING SQUAD",
     "src": "AP", "tier": "CONFIRMED"},
    {"n": 14, "img": "med_chelsea.webp", "region": "EUROPE",
     "cat": "SPORT", "title": "CHELSEA ROUT LIVERPOOL 3-0",
     "src": "CNA", "tier": "CONFIRMED"},
    {"n": 15, "img": "med_araqchi.webp", "region": "MIDDLE EAST",
     "cat": "DIPLOMACY", "title": "IRAN: READY FOR WAR OR TALKS",
     "src": "WION", "tier": "REPORTED"},
]

# (number, headline, source, region) for the ALSO block, items 16-42.
# Refreshed Dec 6: the Iran F-16 claim (#12) and the ICE shooting (#13)
# were demoted from the medium grid for the Tianwen-2 and Hasan mediums;
# Mangione, the Texas tornado and the Sanaa evacuation are new Dec 5
# stories; dropped: US-led 500 Gaza troops, Renault, French Polynesia
# net, France Senate budget math, Hasan's 2nd appeal (superseded by the
# execution itself, now medium #13).
ALSO = [
    (16, "CHANNEL 4 SHAKE-UP: 3 DIRECTORS OUT", "REUTERS", "EUROPE"),
    (17, "CHINA TESTS ARMED SATELLITE", "STRAITS TIMES", "ASIA"),
    (18, "SMUGGLING RING BUSTED, 11 HELD", "LE MONDE", "EUROPE"),
    (19, "TRUMP: F-16 PILOT IN GOOD SHAPE", "WION", "AMERICAS"),
    (20, "SAUDI COALITION: MISSILE DOWNED SAT", "REPORTS", "MIDDLE EAST"),
    (21, "SYRIA: ENERGY CORRIDOR ALTERNATIVE", "WION", "MIDDLE EAST"),
    (22, "KHARGE: BJP REDRAWING SEATS TO WIN", "PTI", "ASIA"),
    (23, "SITHARAMAN RIPS CONGRESS ON DELIMITATION", "WION", "ASIA"),
    (24, "OWAISI: BABRI WAS A DARK DAY", "WION", "ASIA"),
    (25, "NAURU DEMANDS HIV TEST FOR TRANSIT", "ABC", "OCEANIA"),
    (26, "CAT 2026 ANSWER KEY OUT", "TOI", "ASIA"),
    (27, "LADAKH VOTES 71.85%", "TOI", "ASIA"),
    (28, "RAJYA SABHA WRITES ON WOMEN'S BILL", "TOI", "ASIA"),
    (29, "UN CHIEF: LIFT GAZA AID BARRIERS", "UN", "MIDDLE EAST"),
    (30, "IRAN CLAIMS US JET DOWNED BY US JET", "WION", "MIDDLE EAST"),
    (31, "ICE AGENT SHOOTS MAN IN SAN ANTONIO", "LE MONDE", "AMERICAS"),
    (32, "SFR BUYOUT STALLS ON STAFF TALKS", "LA TRIBUNE", "EUROPE"),
    (33, "EU TO CURB CRITICAL MINERAL EXPORTS", "POLITICO", "EUROPE"),
    (34, "UK MOVES \u00a31.2BN FROM MINERS' PENSIONS", "BBC", "EUROPE"),
    (35, "UK PENSION SERVICES BACK AFTER HACK", "BBC", "EUROPE"),
    (36, "S KOREA, MERCOSUR RESUME FTA TALKS", "YONHAP", "ASIA"),
    (37, "BURKINA FASO QUITS MINING BODY", "JEUNE AFRIQUE", "AFRICA"),
    (38, "MANGIONE ASKS FOR 25 YEARS MAX", "REUTERS", "AMERICAS"),
    (39, "TORNADO TOUCHES DOWN IN TEXAS", "NWS", "AMERICAS"),
    (40, "POST-QUANTUM FEARS RATTLE CRYPTO", "REPORTS", "AMERICAS"),
    (41, "BARRICK PAUSES REKO DIQ TO 2027", "AL JAZEERA", "ASIA"),
    (42, "SAUDIS ORDER EVACUATION NEAR SANAA", "ISW", "MIDDLE EAST"),
]

NUMBERS_ROW = [
    ("26", "FUJIAN DEAD"),
    ("4", "KYIV DEAD"),
    ("8", "REKO DIQ EXECUTED"),
    ("$40,833", "BITCOIN LOW"),
    ("36", "ODISHA DEAD"),
    ("12", "GAZA CAMPS FLOODED"),
]

TIMELINE = ("UTC   03:00 KYIV: 4 DEAD \u00b7 03:59 TIANWEN-2 SAMPLES "
            "ASTEROID \u00b7 07:24 FUJIAN TOLL 26 \u00b7 10:19 TANKER HIT "
            "OFF FUJAIKAH \u00b7 11:55 REKO DIQ RAID REPORTED \u00b7 "
            "19:17 HASAN EXECUTED")

SUBTITLE = ("Saturday \u00b7 Tunnel fire kills 26 \u00b7 Reko Diq: "
            "8 hostages executed \u00b7 Kyiv hit again, 4 dead")

DATE_CHECK_LINES = [
    "DATE CHECK: EVERY STORY IS FROM SATURDAY, 5 DECEMBER 2026.",
    ("NOT DEC 5, LEFT OUT: WALTZ \u00b7 HUANG \u00b7 PUTIN/G20 \u00b7 "
     "DUMFRIES \u00b7 NIGERIA \u00b7 LAGARDE \u00b7 TUNISIA 23 \u00b7 SAROV 5 "
     "\u00b7 PAPUA 62 \u00b7 US JOBS \u00b7 CHESS 9 \u00b7 KUNO 66 \u00b7 NYC "
     "SCHOOL \u00b7 COPERNICUS \u00b7 EPSTEIN \u00b7 PRINCETON \u00b7 GALLUP"),
]

REGION_COUNTS = [
    ("EUROPE", 8), ("MIDDLE EAST", 9), ("ASIA", 15),
    ("AFRICA", 1), ("AMERICAS", 8), ("OCEANIA", 1),
]

# Map pins: (story number, lon, lat, region). Bitcoin is global, pinned
# to São Paulo to spread the Americas cluster (v7 convention). The Gulf
# and East Asia clusters are too dense for 14 px discs: three pins get a
# small documented nudge (see VERIFICATION_1205.md) instead of the
# push-right cascade used in v7, which chained across the whole map and
# shoved pins 12 and 15 off the edge. Pins are 7 px radius now, and the
# painter asserts no two pin centres are closer than 13 px.
PINS = [
    (1, 119.5, 26.7, "ASIA"),
    (2, 62.0, 29.0, "ASIA"),
    (3, 30.5, 50.4, "EUROPE"),
    (4, -46.6, -23.5, "AMERICAS"),
    (5, 56.3, 25.1, "MIDDLE EAST"),
    (6, 86.9, 21.5, "ASIA"),
    (7, -74.0, 40.7, "AMERICAS"),
    (8, 73.0, 33.7, "ASIA"),
    (9, 42.0, 16.7, "MIDDLE EAST"),
    (10, 123.8, 25.7, "ASIA"),
    (11, 34.5, 31.5, "MIDDLE EAST"),
    (12, 116.4, 39.9, "ASIA"),
    (13, -97.8, 31.1, "AMERICAS"),
    (14, -0.1, 51.5, "EUROPE"),
    (15, 51.5, 25.3, "MIDDLE EAST"),
]

# (dx, dy) pixel nudges, applied after projection. The nudged pins are
# all sea stories, so they land in nearby seas rather than in the wrong
# country: 5: Fujairah tanker +10/+10 (64.7E, 16.2N, Arabian Sea —
# clears Reko Diq and Doha). 10: Senkaku down 12 px (123.8E, 15.1N,
# Philippine Sea — clears Ningde). 15: Doha down 16 px (51.5E, 11.1N,
# Arabian Sea — clears Tehran, Fujairah and Farasan). Reko Diq (2) stays
# at its true position.
PIN_NUDGES = {5: (10, 10), 10: (0, 12), 15: (0, 16)}

# ---------------------------------------------------------------- sections
def paint_masthead(draw, img):
    """Top bar, red serif masthead, italic subtitle, numbers, UTC bar."""
    f_bar = load_font(SANS_B, 12)
    draw.text((EDGE, 12), "THE WORLD ON ONE PAGE", font=f_bar, fill=INK)
    centred(draw, W // 2, 12, "DAY 339 OF 2026", f_bar, RED)
    right = "42 STORIES \u00b7 6 REGIONS"
    draw.text((W - EDGE - text_w(draw, right, f_bar), 12),
              right, font=f_bar, fill=INK)
    draw.line([(EDGE, 30), (W - EDGE, 30)], fill=RULE, width=1)

    f_mast = load_font(SERIF_B, 64)
    centred(draw, W // 2, 32, "5 DECEMBER 2026", f_mast, RED)

    f_sub = load_font(SERIF_I, 15)
    centred(draw, W // 2, 98, SUBTITLE, f_sub, INK)

    # Numbers row: six cells with thin dividers.
    cell_w = CW / 6
    f_num = load_font(SERIF_B, 26)
    f_lab = load_font(SANS_B, 10)
    for i, (value, label) in enumerate(NUMBERS_ROW):
        cx = EDGE + cell_w * (i + 0.5)
        centred(draw, cx, 116, value, f_num, RED)
        centred(draw, cx, 144, label, f_lab, INK)
        if i:
            x = EDGE + cell_w * i
            draw.line([(x, 118), (x, 152)], fill=RULE, width=1)

    # UTC timeline bar.
    draw.rectangle([EDGE, 156, W - EDGE, 176], fill=NAVY)
    f_utc = shrink_to_fit(draw, TIMELINE, SANS_B, 12, CW - 16)
    centred(draw, W // 2, 160, TIMELINE, f_utc, (255, 255, 255))


def paint_heroes(draw, img):
    """Three hero cards: scene image, region line, title, dek, WHY, source."""
    col_w = 328
    xs = [EDGE, EDGE + col_w + 10, EDGE + 2 * (col_w + 10)]
    top = 180
    img_h = 72
    for hero, x in zip(HEROES, xs):
        pic = cover(os.path.join(HERE, "assets", hero["img"]), col_w, img_h)
        img.paste(pic, (x, top))
        draw.rectangle([x, top, x + col_w, top + img_h],
                       outline=(40, 40, 40), width=1)
        number_disc(draw, x + 16, top + 16, hero["n"], radius=13)
        # Red fact badge, bottom-left inside the picture.
        f_fact = load_font(SANS_B, 11)
        fact = hero["fact"]
        fw = text_w(draw, fact, f_fact)
        by = top + img_h - 20
        draw.rectangle([x + 4, by, x + 12 + fw, by + 16], fill=RED)
        draw.text((x + 8, by + 2), fact, font=f_fact, fill=(255, 255, 255))

        # Region line: "EUROPE · CONFLICT" left, place right.
        y = top + img_h + 6
        f_reg = load_font(SANS_B, 11)
        region = hero["region"]
        draw.text((x, y), "%s \u00b7 %s" % (region, hero["cat"]),
                  font=f_reg, fill=REGION_PAINT[region])
        place = hero["place"]
        draw.text((x + col_w - text_w(draw, place, f_reg), y),
                  place, font=f_reg, fill=INK)

        # Title: serif bold, two lines, split at a comma when possible so
        # no single word is stranded on the second line.
        y += 18
        f_title = load_font(SERIF_B, 29)
        for line in split_hero_title(draw, hero["title"], f_title, col_w)[:2]:
            draw.text((x, y), line, font=f_title, fill=INK)
            y += 32

        # Dek: one italic line.
        y += 2
        f_dek = load_font(SERIF_I, 13)
        draw.text((x, y), hero["dek"], font=f_dek, fill=INK)

        # WHY IT MATTERS: factual one-liner (wraps to two lines at most).
        y += 16
        f_why = load_font(SANS_B, 10)
        why_text = "WHY IT MATTERS: " + hero["why"]
        for line in wrap(draw, why_text, f_why, col_w)[:2]:
            draw.text((x, y), line, font=f_why, fill=DEEP_RED)
            y += 12

        # Source left, tier badge right, on a fixed row so the three
        # heroes line up even when a WHY line wraps differently.
        y = top + img_h + 6 + 18 + 64 + 2 + 16 + 24 + 4
        f_src = load_font(SANS, 11)
        draw.text((x, y), hero["src"], font=f_src, fill=FAINT)
        tier = hero["tier"]
        f_badge = load_font(SANS_B, 10)
        bw = text_w(draw, tier, f_badge) + 12
        pill(draw, x + col_w - bw, y - 1, tier,
             TIER_PAINT[tier], size=10, height=15)


def paint_mediums(draw, img):
    """4x3 grid of medium cards: strip image, region line, title, source."""
    draw.text((EDGE, 404), "MORE OF THE DAY",
              font=load_font(SERIF_B, 16), fill=INK)
    right = "EVERY PICTURE DATED \u00b7 EVERY STORY SOURCED"
    f_note = load_font(SANS, 10)
    draw.text((W - EDGE - text_w(draw, right, f_note), 408),
              right, font=f_note, fill=FAINT)

    col_w = 245
    img_h = 44
    xs = [EDGE + i * (col_w + 8) for i in range(4)]
    ys = [424, 536, 648]
    for card, idx in zip(MEDIUMS, range(12)):
        x = xs[idx % 4]
        y = ys[idx // 4]
        pic = cover(os.path.join(HERE, "assets", card["img"]), col_w, img_h)
        img.paste(pic, (x, y))
        draw.rectangle([x, y, x + col_w, y + img_h],
                       outline=(40, 40, 40), width=1)
        number_disc(draw, x + 13, y + 13, card["n"], radius=10)

        # Region line with the tier badge at the right end.
        ry = y + img_h + 4
        f_reg = load_font(SANS_B, 10)
        region = card["region"]
        draw.text((x, ry), "%s \u00b7 %s" % (region, card["cat"]),
                  font=f_reg, fill=REGION_PAINT[region])
        tier = card["tier"]
        f_badge = load_font(SANS_B, 9)
        bw = text_w(draw, tier, f_badge) + 12
        pill(draw, x + col_w - bw, ry - 1, tier,
             TIER_PAINT[tier], size=9, height=14)

        # Title: bold sans, two lines, balanced so the second line is
        # never a lone short word (e.g. "-2.37%").
        ty = ry + 14
        f_title = load_font(SANS_B, 16)
        for line in split_two(draw, card["title"], f_title, col_w):
            draw.text((x, ty), line, font=f_title, fill=INK)
            ty += 18

        # Source on a fixed row so sources line up across the row even
        # when a title takes only one line.
        draw.text((x, ry + 14 + 36 + 2), card["src"],
                  font=load_font(SANS, 10), fill=FAINT)

# ---------------------------------------------------------------- map
def project(lon, lat, box_w, box_h):
    """Equirectangular projection into the map box (lat 84 to -58)."""
    x = (lon + 180.0) / 360.0 * box_w
    y = (84.0 - lat) / 142.0 * box_h
    return x, y


def paint_map(box_x, box_y, box_w, box_h):
    """World map on a pale ocean, land in tan, numbered region pins."""
    layer = Image.new("RGB", (box_w, box_h), SEA)
    md = ImageDraw.Draw(layer)
    with open(os.path.join(HERE, "land-110m.geojson")) as fh:
        geo = json.load(fh)
    for feature in geo["features"]:
        geom = feature["geometry"]
        polys = []
        if geom["type"] == "Polygon":
            polys = [geom["coordinates"]]
        elif geom["type"] == "MultiPolygon":
            polys = geom["coordinates"]
        for poly in polys:
            for ring in poly:
                lons = [c[0] for c in ring]
                # Rings crossing the antimeridian: shift the negative
                # longitudes so the polygon does not streak across.
                shifted = [(c[0] + 360.0 if (max(lons) - min(lons) > 180
                            and c[0] < 0) else c[0], c[1]) for c in ring]
                pts = [project(lon, lat, box_w, box_h)
                       for lon, lat in shifted]
                md.polygon(pts, fill=LAND, outline=LAND_LINE)
    # Numbered pins, coloured by region, at their true positions except
    # for the three documented nudges in PIN_NUDGES. Any two pin centres
    # closer than 13 px would make the numbers unreadable, so the build
    # fails loudly instead of silently shoving pins around.
    placed = []
    for n, lon, lat, region in PINS:
        px, py = project(lon, lat, box_w, box_h)
        dx, dy = PIN_NUDGES.get(n, (0, 0))
        px += dx
        py += dy
        for qx, qy in placed:
            if (px - qx) ** 2 + (py - qy) ** 2 < 13 ** 2:
                raise SystemExit(
                    "map pin %d too close to another pin (%.1f, %.1f)"
                    % (n, px, py))
        placed.append((px, py))
        r = 7
        md.ellipse([px - r, py - r, px + r, py + r],
                   fill=REGION_PAINT[region], outline=(255, 255, 255),
                   width=1)
        f_pin = load_font(SANS_B, 8)
        label = str(n)
        w = text_w(md, label, f_pin)
        md.text((px - w / 2, py - 5), label, font=f_pin,
                fill=(255, 255, 255))
    return layer


def paint_bottom(draw, img):
    """Map + black ALSO block, region counts, tier legend, DATE CHECK."""
    # Section headers.
    draw.text((EDGE, 760), "WHERE IT HAPPENED",
              font=load_font(SERIF_B, 16), fill=INK)

    # Map and its region-count legend strip.
    map_w, map_h = 440, 160
    map_img = paint_map(EDGE, 780, map_w, map_h)
    img.paste(map_img, (EDGE, 780))
    draw.rectangle([EDGE, 780, EDGE + map_w, 780 + map_h],
                   outline=(40, 40, 40), width=1)
    lx = EDGE
    ly = 944
    f_leg = load_font(SANS_B, 9)
    for region, count in REGION_COUNTS:
        draw.rectangle([lx, ly + 2, lx + 9, ly + 11],
                       fill=REGION_PAINT[region])
        lx += 12
        label = "%s %d" % (region, count)
        draw.text((lx, ly), label, font=f_leg, fill=INK)
        lx += text_w(draw, label, f_leg) + 8

    # Black ALSO block: header plus 27 items in two columns. Each item
    # shrinks a step if its full line would overrun the column.
    ax, ay, aw = 458, 760, W - EDGE - 458
    ah = 194
    draw.rectangle([ax, ay, ax + aw, ay + ah], fill=BLACK)
    f_also_h = load_font(SANS_B, 13)
    draw.text((ax + 10, ay + 6), "ALSO ON SATURDAY 5 DECEMBER 2026",
              font=f_also_h, fill=(255, 255, 255))
    col_w = (aw - 20) // 2
    left_items = ALSO[:14]
    right_items = ALSO[14:]
    row_h = 11.8
    for col_idx, items in enumerate((left_items, right_items)):
        ix = ax + 10 + col_idx * col_w
        iy = ay + 26
        for num, headline, src, region in items:
            body = "%s \u2014 %s" % (headline, src)
            num_txt = "%d " % num
            size = 9
            while size >= 8:
                f_item = load_font(SANS_B, size)
                total = (text_w(draw, num_txt, f_item)
                         + text_w(draw, body, f_item))
                if total <= col_w:
                    break
                size -= 1
            f_item = load_font(SANS_B, size)
            draw.text((ix, iy), num_txt, font=f_item,
                      fill=REGION_PAINT[region])
            tx = ix + text_w(draw, num_txt, f_item)
            draw.text((tx, iy), body, font=f_item, fill=(255, 255, 255))
            iy += row_h

    # Tier legend: coloured dots plus definitions, centered.
    f_tier = load_font(SANS, 10)
    segments = []
    total_w = 0
    for tier, definition in TIER_KEY:
        seg = "%s \u2014 %s" % (tier, definition)
        w = 12 + text_w(draw, seg, f_tier)
        segments.append((tier, seg, w))
        total_w += w + 26
    total_w -= 26
    x = (W - total_w) / 2
    y = 958
    for tier, seg, w in segments:
        draw.ellipse([x, y + 2, x + 8, y + 10], fill=TIER_PAINT[tier])
        draw.text((x + 11, y), seg, font=f_tier, fill=INK)
        x += w + 26

    # DATE CHECK: prominent red box, two lines.
    draw.rectangle([EDGE, 974, W - EDGE, 1006], fill=RED)
    f_dc1 = load_font(SANS_B, 11)
    centred(draw, W // 2, 977, DATE_CHECK_LINES[0], f_dc1,
            (255, 255, 255))
    f_dc2 = shrink_to_fit(draw, DATE_CHECK_LINES[1], SANS_B, 11,
                          CW - 16)
    centred(draw, W // 2, 992, DATE_CHECK_LINES[1], f_dc2,
            (255, 255, 255))

    # Footer.
    f_foot = load_font(SANS, 10)
    centred(draw, W // 2, 1010,
            "SATURDAY 5 DECEMBER 2026 \u00b7 ONE PAGE, ONE DAY",
            f_foot, FAINT)


def main():
    img = Image.new("RGB", (W, H), CREAM)
    draw = ImageDraw.Draw(img)
    draw.rectangle([2, 2, W - 3, H - 3], outline=DEEP_RED, width=2)
    paint_masthead(draw, img)
    paint_heroes(draw, img)
    paint_mediums(draw, img)
    paint_bottom(draw, img)
    out = os.path.join(HERE, "entry.png")
    img.save(out, "PNG")
    print("wrote %s (%d bytes)" % (out, os.path.getsize(out)))


if __name__ == "__main__":
    main()
