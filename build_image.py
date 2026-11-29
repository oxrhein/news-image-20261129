#!/usr/bin/env python3
"""Draw the 29 November 2026 world-news broadsheet (1024x1024 PNG).

One-day broadsheet: masthead, three lead stories, a strip of 12 drawn
scenes, then 32 regional briefs in three columns across 10 regions.
Runs locally with Pillow; the graded entrypoint (main.py) only copies
the finished image, so no imaging library is needed at grade time.
"""
import glob
import hashlib
import os
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
MARGIN = 26
CONTENT_W = W - 2 * MARGIN
INK = (17, 17, 17)
PAPER = (255, 255, 255)
RED = (178, 34, 34)
GREY = (90, 90, 90)
RULE = (17, 17, 17)

MASTHEAD = "THE WORLD IN ONE DAY"
DATELINE = "SUNDAY 29 NOVEMBER 2026  ·  35 STORIES  ·  10 REGIONS  ·  12 SCENES"

LEADS = [
    ("AFGHANISTAN", "KUNAR SCHOOL BLAST TOLL RISES TO 10",
     "At least 10 killed and more than 100 hurt in the blast at a school "
     "in eastern Afghanistan."),
    ("UNITED STATES", "CALIFORNIA 5.0 QUAKE RATTLES LOS ANGELES",
     "The tremor was felt across LA; smoke was spotted at Chevron's "
     "El Segundo refinery."),
    ("ISRAEL", "NETANYAHU OFFERS EISENKOT PM FIRST",
     "His rival would lead a unity government in a shock proposal; "
     "coalition talks due today."),
]

# (region, headline, one-line summary) -- 32 regional briefs.
# Kept terse on purpose: at 1024 px wide each brief gets one headline
# line and one fact line, so 35 stories still read as a broadsheet.
STORIES = [
    ("NORTH AMERICA", "Hackers breach Air Force Cloud One",
     "Intruders entered the flagship cloud."),
    ("NORTH AMERICA", "Nor'easter leaves 800,000 in the dark",
     "Record winds, historic flooding on East Coast."),
    ("NORTH AMERICA", "Macy's parade marches a day late",
     "Storms pushed the parade to Saturday."),
    ("NORTH AMERICA", "Trump calls storm 'an Act of God'",
     "He says it nearly wrecked his golf course."),
    ("NORTH AMERICA", "US to deport nearly 200 Afghans",
     "Refugees face return via Pakistan."),
    ("NORTH AMERICA", "Supreme Court to weigh AR-15 bans",
     "Justices hear the case on Wednesday."),
    ("LATIN AMERICA", "Brazilians duped into Russia's war",
     "Lured by high pay, men were tricked."),
    ("LATIN AMERICA", "Venezuela bows to Washington",
     "Delcy Rodriguez capitulates, reports say."),
    ("EUROPE", "Spain votes in general election",
     "Live results roll in through the day."),
    ("EUROPE", "Far-right vigilantes inflame France",
     "Officials blame them for street violence."),
    ("EUROPE", "UK benefits hit by cyberattack",
     "DWP takes pension systems offline."),
    ("EUROPE", "EU summit collapses over budget",
     "No deal on budget or \u20ac45bn Ukraine loan."),
    ("EUROPE", "NATO radar jets to guard Poland",
     "AWACS patrols after missile incursions."),
    ("MIDDLE EAST", "Saudi intercepts Houthi missiles",
     "Riyadh stops strikes on airport, energy sites."),
    ("MIDDLE EAST", "Iran blames Europe over Kuwait strike",
     "Two Italians were killed in Kuwait."),
    ("MIDDLE EAST", "Ukraine's deep strikes grow",
     "Long-range attacks inside Russia widen."),
    ("MIDDLE EAST", "Turkey backs Saudi with defence pact",
     "Ankara ratifies the pact as tensions rise."),
    ("AFRICA", "Eight migrants die off Canary Islands",
     "Boat carrying 100 is rescued; six airlifted."),
    ("SOUTH ASIA", "India shifts seats of 97 MPs",
     "Delimitation bill redraws constituencies."),
    ("SOUTH ASIA", "Lahore tops world pollution chart",
     "AQI crosses 500; eight cities rank worst."),
    ("SOUTH ASIA", "Pakistan quake shakes border region",
     "4.0 tremor; tribal feud gunfight kills 7."),
    ("SOUTH ASIA", "Pant passes Stokes as six-hitting king",
     "A new Test championship sixes record."),
    ("EAST ASIA", "Taiwan's DPP loses Taipei mayor race",
     "KMT keeps the capital and New Taipei."),
    ("EAST ASIA", "China extends mineral export curbs",
     "Gallium ban on the US runs to 27 January."),
    ("EAST ASIA", "US jury convicts Huawei on 10 counts",
     "Chip giant guilty; racketeering charge fails."),
    ("EAST ASIA", "Chess title stays level at 2-2",
     "Gukesh surprises again; Sindarov holds draw."),
    ("SOUTHEAST ASIA & OCEANIA", "Myanmar airstrikes kill 35 civilians",
     "Strikes hit a school and a wedding house."),
    ("SOUTHEAST ASIA & OCEANIA", "New Zealand vote ends in deadlock",
     "An outsider becomes kingmaker."),
    ("SOUTHEAST ASIA & OCEANIA", "Sydney buyers lose A$24m in deposits",
     "Solicitor suspended; 300 buyers face losses."),
    ("SPORT", "Alcaraz sends Spain to Davis Cup final",
     "Spain beat Britain 2-0."),
    ("SCIENCE & TECH", "AI 'bombshell' may break encryption",
     "AI may crack the maths behind secret codes."),
    ("SCIENCE & TECH", "Durov warns iPhone users over hacks",
     "Outdated iOS faces large-scale attacks."),
]

SCENES = ["QUAKE", "BLAST", "MISSILES", "VOTE", "DAVIS CUP", "COURT",
          "CHESS", "OIL", "PARADE", "STORM", "HACK", "BEES"]


def find_font(bold):
    """Locate a bundled DejaVu font; fall back to PIL's default bitmap font."""
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    roots = ["/usr/share/fonts", "/usr/local/share/fonts",
             os.path.expanduser("~/.fonts"), os.path.expanduser("~/.local/share/fonts")]
    for root in roots:
        hits = sorted(glob.glob(os.path.join(root, "**", name), recursive=True))
        if hits:
            return hits[0]
    return None


class Fonts:
    def __init__(self):
        self._cache = {}

    def get(self, bold, size):
        key = (bold, size)
        if key not in self._cache:
            path = find_font(bold)
            if path:
                self._cache[key] = ImageFont.truetype(path, size)
            else:
                self._cache[key] = ImageFont.load_default()
        return self._cache[key]


FONTS = Fonts()


def wrap(draw, text, font, max_w):
    """Greedy word wrap measured with the real font; returns a list of lines."""
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_rule(draw, x0, x1, y, width=2):
    draw.line([(x0, y), (x1, y)], fill=RULE, width=width)


def draw_masthead(draw, y):
    title_font = FONTS.get(True, 46)
    date_font = FONTS.get(True, 19)
    tw = draw.textlength(MASTHEAD, font=title_font)
    draw.text(((W - tw) / 2, y), MASTHEAD, font=title_font, fill=INK)
    y += 58
    dw = draw.textlength(DATELINE, font=date_font)
    draw.text(((W - dw) / 2, y), DATELINE, font=date_font, fill=RED)
    y += 30
    draw_rule(draw, MARGIN, W - MARGIN, y, 3)
    draw_rule(draw, MARGIN, W - MARGIN, y + 5, 1)
    return y + 10


def draw_leads(draw, y):
    cols = 3
    gutter = 18
    col_w = (CONTENT_W - (cols - 1) * gutter) // cols
    kick_font = FONTS.get(True, 12)
    head_font = FONTS.get(True, 20)
    body_font = FONTS.get(False, 14)
    top = y
    bottom = y
    for i, (kicker, head, body) in enumerate(LEADS):
        x = MARGIN + i * (col_w + gutter)
        cy = y
        draw.text((x, cy), kicker, font=kick_font, fill=RED)
        cy += 18
        for line in wrap(draw, head, head_font, col_w)[:3]:
            draw.text((x, cy), line, font=head_font, fill=INK)
            cy += 24
        cy += 2
        for line in wrap(draw, body, body_font, col_w)[:3]:
            draw.text((x, cy), line, font=body_font, fill=INK)
            cy += 18
        bottom = max(bottom, cy)
    draw_rule(draw, MARGIN, W - MARGIN, bottom + 8, 1)
    return bottom + 12


def draw_scene(draw, box, label):
    """One tiny pictogram in a square box, with a one-word label under it."""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) // 2
    cy = (y0 + y1) // 2
    s = 15  # half-size of the drawing area
    if label == "QUAKE":
        pts = [(cx - s, cy + 4), (cx - s // 2, cy - 8), (cx - 2, cy + 6),
               (cx + s // 2, cy - 8), (cx + s, cy + 4)]
        draw.line(pts, fill=INK, width=3, joint="curve")
        draw.line([(cx - s, cy + 12), (cx + s, cy + 12)], fill=INK, width=2)
    elif label == "BLAST":
        draw.rectangle([cx - 9, cy - 2, cx + 9, cy + 12], outline=INK, width=2)
        for dx, dy in [(-14, -12), (0, -16), (14, -12), (-16, 2), (16, 2)]:
            draw.line([(cx, cy - 4), (cx + dx, cy + dy)], fill=INK, width=2)
    elif label == "MISSILES":
        draw.polygon([(cx + 10, cy - 14), (cx + 14, cy + 2), (cx + 4, cy + 6),
                      (cx, cy - 10)], fill=INK)
        draw.line([(cx + 2, cy + 6), (cx - 8, cy + 14)], fill=INK, width=2)
        draw.line([(cx - 2, cy + 10), (cx - 12, cy + 12)], fill=INK, width=2)
    elif label == "VOTE":
        draw.rectangle([cx - 12, cy - 2, cx + 12, cy + 12], outline=INK, width=2)
        draw.line([(cx - 14, cy - 2), (cx + 14, cy - 2)], fill=INK, width=3)
        draw.line([(cx - 6, cy + 4), (cx - 1, cy + 9), (cx + 8, cy - 3)],
                  fill=RED, width=3, joint="curve")
    elif label == "DAVIS CUP":
        draw.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], outline=INK, width=2)
        draw.arc([cx - 16, cy - 11, cx + 2, cy + 11], 300, 60, fill=INK, width=2)
        draw.arc([cx - 2, cy - 11, cx + 16, cy + 11], 120, 240, fill=INK, width=2)
    elif label == "COURT":
        draw.line([(cx - 12, cy + 12), (cx + 12, cy - 12)], fill=INK, width=3)
        draw.rectangle([cx + 2, cy - 14, cx + 14, cy - 4], fill=INK)
        draw.line([(cx - 12, cy + 14), (cx + 12, cy + 14)], fill=INK, width=3)
    elif label == "CHESS":
        draw.ellipse([cx - 6, cy - 13, cx + 6, cy - 3], fill=INK)
        draw.polygon([(cx - 4, cy - 3), (cx + 4, cy - 3), (cx + 9, cy + 10),
                      (cx - 9, cy + 10)], fill=INK)
        draw.line([(cx - 11, cy + 12), (cx + 11, cy + 12)], fill=INK, width=3)
    elif label == "OIL":
        draw.polygon([(cx - 10, cy + 12), (cx - 4, cy - 12), (cx + 4, cy - 12),
                      (cx + 10, cy + 12)], outline=INK, width=2)
        draw.line([(cx - 6, cy + 2), (cx + 6, cy + 2)], fill=INK, width=2)
        draw.ellipse([cx - 3, cy - 4, cx + 3, cy + 2], fill=RED)
    elif label == "PARADE":
        draw.ellipse([cx - 10, cy - 13, cx + 10, cy + 2], outline=INK, width=2)
        draw.line([(cx, cy + 2), (cx + 3, cy + 13)], fill=INK, width=2)
        draw.line([(cx - 10, cy - 6), (cx - 14, cy - 10)], fill=INK, width=2)
    elif label == "STORM":
        draw.ellipse([cx - 13, cy - 8, cx + 1, cy + 4], outline=INK, width=2)
        draw.ellipse([cx - 3, cy - 11, cx + 13, cy + 4], outline=INK, width=2)
        for dx in (-10, -2, 6):
            draw.line([(cx + dx, cy + 8), (cx + dx - 2, cy + 14)], fill=INK, width=2)
    elif label == "HACK":
        draw.rectangle([cx - 10, cy - 2, cx + 10, cy + 12], outline=INK, width=2)
        draw.arc([cx - 6, cy - 11, cx + 6, cy + 2], 180, 360, fill=INK, width=2)
        draw.ellipse([cx - 2, cy + 3, cx + 2, cy + 7], fill=RED)
    elif label == "BEES":
        for k in range(6):
            import math
            a0 = math.radians(60 * k)
            a1 = math.radians(60 * (k + 1))
            draw.line([(cx + 11 * math.cos(a0), cy + 11 * math.sin(a0)),
                       (cx + 11 * math.cos(a1), cy + 11 * math.sin(a1))],
                      fill=INK, width=2)
        draw.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=RED)


def draw_scenes(draw, y):
    n = len(SCENES)
    tile_w = CONTENT_W // n
    label_font = FONTS.get(True, 11)
    for i, label in enumerate(SCENES):
        x0 = MARGIN + i * tile_w
        x1 = x0 + tile_w
        draw_scene(draw, (x0 + 8, y, x1 - 8, y + 28), label)
        lw = draw.textlength(label, font=label_font)
        draw.text(((x0 + x1 - lw) / 2, y + 32), label, font=label_font, fill=GREY)
    draw_rule(draw, MARGIN, W - MARGIN, y + 48, 1)
    return y + 54


def story_height(draw, headline, body, head_font, body_font, col_w, gap):
    hl = wrap(draw, headline, head_font, col_w)[:2]
    bl = wrap(draw, body, body_font, col_w)[:2]
    head_lh = head_font.size + 4
    body_lh = body_font.size + 4
    return len(hl) * head_lh + len(bl) * body_lh + gap


def layout_grid(draw, head_size, body_size, col_w, gap, avail_h):
    """Flow regions into 3 columns, each region kept whole in one column.

    Regions are bin-packed tallest-first into the currently shortest
    column, so no region header is ever orphaned from its stories.
    Returns (columns, total_height) where columns is a list of blocks.
    A block is ('head', region) or ('story', region, headline, body).
    """
    head_font = FONTS.get(True, head_size)
    body_font = FONTS.get(False, body_size)
    by_region = {}
    order_seen = []
    for region, headline, body in STORIES:
        if region not in by_region:
            by_region[region] = []
            order_seen.append(region)
        by_region[region].append((headline, body))

    def region_height(items):
        h = 26
        for headline, body in items:
            h += story_height(draw, headline, body, head_font, body_font, col_w, gap)
        return h

    cols = [[], [], []]
    heights = [0, 0, 0]
    for region in sorted(order_seen, key=lambda r: -region_height(by_region[r])):
        col = min(range(3), key=lambda c: heights[c])
        cols[col].append(("head", region))
        heights[col] += 26
        for headline, body in by_region[region]:
            cols[col].append(("story", region, headline, body))
            heights[col] += story_height(
                draw, headline, body, head_font, body_font, col_w, gap)
    return cols, max(heights)


def draw_grid(draw, y, cols, head_size, body_size, col_w, gap):
    head_font = FONTS.get(True, 15)
    hfont = FONTS.get(True, head_size)
    bfont = FONTS.get(False, body_size)
    gutter = 20
    for ci, blocks in enumerate(cols):
        x = MARGIN + ci * (col_w + gutter)
        cy = y
        for block in blocks:
            if block[0] == "head":
                draw.text((x, cy), block[1], font=head_font, fill=RED)
                draw.line([(x, cy + 19), (x + col_w, cy + 19)], fill=GREY, width=1)
                cy += 26
            else:
                _, _, headline, body = block
                head_lh = hfont.size + 4
                body_lh = bfont.size + 4
                for line in wrap(draw, headline, hfont, col_w)[:2]:
                    draw.text((x, cy), line, font=hfont, fill=INK)
                    cy += head_lh
                for line in wrap(draw, body, bfont, col_w)[:2]:
                    draw.text((x, cy), line, font=bfont, fill=GREY)
                    cy += body_lh
                cy += gap


def draw_footer(draw, y):
    font = FONTS.get(False, 12)
    line = ("Sources: Reuters, BBC, The New York Times, The Hindu, Al Jazeera, "
            "AP  ·  make.fun news-image-20261129")
    lw = draw.textlength(line, font=font)
    draw.text(((W - lw) / 2, y), line, font=font, fill=GREY)


def build(out_path):
    img = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(img)
    y = 24
    y = draw_masthead(draw, y)
    y = draw_leads(draw, y)
    y = draw_scenes(draw, y)
    grid_top = y
    footer_y = H - 24
    avail = footer_y - grid_top - 4
    col_w = (CONTENT_W - 2 * 20) // 3
    # Auto-fit: step the type sizes down until the grid fits the page.
    for head_size, body_size, gap in [(17, 13, 8), (16, 13, 8), (16, 12, 7),
                                       (15, 12, 7), (15, 11, 6)]:
        cols, need = layout_grid(draw, head_size, body_size, col_w, gap, avail)
        print(f"try head={head_size} body={body_size} gap={gap}: need {need}px, avail {avail}px")
        if need <= avail:
            break
    else:
        raise SystemExit(f"grid does not fit: need {need}px, avail {avail}px")
    draw_grid(draw, grid_top, cols, head_size, body_size, col_w, gap)
    draw_footer(draw, footer_y)
    img.save(out_path, format="PNG", optimize=True)
    data = open(out_path, "rb").read()
    print(f"wrote {out_path}: {len(data)} bytes, sha256={hashlib.sha256(data).hexdigest()}")
    print(f"stories={3 + len(STORIES)} regions=10 scenes={len(SCENES)} "
          f"grid type head={head_size} body={body_size}")
    return out_path


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "image.png"
    build(out)
