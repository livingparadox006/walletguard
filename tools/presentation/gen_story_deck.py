#!/usr/bin/env python3
"""Generate the Visual Storyteller WalletGuard deck in the 3D Glass theme.

Near-black ground, violet glow, iridescent cube shards, glass panels,
Inter / Source Sans 3 typography. 16:9 at 13.333 x 7.5 in (2/3 of the
20 x 11.25 in reference, same proportions).

Output: walletguard/presentations/Visual_Storyteller_WalletGuard_Deck.pptx
"""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.util import Inches, Pt

# --------------------------------------------------------------------------
# Design system
# --------------------------------------------------------------------------
W, H = 13.333, 7.5
M = 0.9
CW = W - 2 * M

BG = RGBColor(0x0A, 0x06, 0x02)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PURPLE = RGBColor(0xF5, 0xB7, 0x00)
PURPLE_DEEP = RGBColor(0xB4, 0x53, 0x09)
PURPLE_LIGHT = RGBColor(0xFF, 0xD5, 0x4D)
LAVENDER = RGBColor(0xFF, 0xE9, 0xA8)
SOFT = RGBColor(0xF2, 0xED, 0xDF)
MUTED = RGBColor(0xB8, 0xAF, 0x9A)
DIM = RGBColor(0x85, 0x7A, 0x66)

COIN_PNG = "/home/living_paradox/walletguard/assets/bitcoin_clean.png"

HEAD = "Inter"
BODY = "Source Sans 3"
TOTAL = 14

HEX_PURPLE = "F5B700"
HEX_DEEP = "B45309"
HEX_LIGHT = "FFD54D"
HEX_LAVENDER = "FFE9A8"
HEX_GLOW = "5E4200"
HEX_BG = "0A0602"


# --------------------------------------------------------------------------
# Morph transitions (OOXML order: after clrMapOvr, before </p:sld>)
def add_morph_transitions(path):
    import zipfile, shutil
    tmp = str(path) + ".tmp"
    with zipfile.ZipFile(path, "r") as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename.startswith("ppt/slides/slide") and item.filename.endswith(".xml"):
                xml = data.decode("utf-8")
                if "<p:transition" not in xml:
                    trans = '<p:transition spd="med"><p:morph option="byObject"/></p:transition>'
                    if "</p:clrMapOvr>" in xml:
                        xml = xml.replace("</p:clrMapOvr>", "</p:clrMapOvr>" + trans)
                    else:
                        xml = xml.replace("</p:sld>", trans + "</p:sld>")
                data = xml.encode("utf-8")
            zout.writestr(item, data)
    shutil.move(tmp, str(path))


# --------------------------------------------------------------------------
# XML / gradient helpers
# --------------------------------------------------------------------------
def _grad_xml(stops, kind="linear", angle=90):
    gs = "".join(
        f'<a:gs pos="{int(pos * 1000)}">'
        f'<a:srgbClr val="{color}"><a:alpha val="{int(alpha * 1000)}"/></a:srgbClr>'
        f"</a:gs>"
        for pos, color, alpha in stops
    )
    if kind == "linear":
        tail = f'<a:lin ang="{int(angle * 60000)}" scaled="1"/>'
    else:
        tail = ('<a:path path="circle">'
                '<a:fillToRect l="50000" t="50000" r="50000" b="50000"/>'
                "</a:path>")
    return parse_xml(
        f'<a:gradFill {nsdecls("a")} rotWithShape="1"><a:gsLst>{gs}</a:gsLst>{tail}</a:gradFill>'
    )


def gradient_fill(shape, stops, kind="linear", angle=90):
    spPr = shape._element.spPr
    for tag in ("a:noFill", "a:solidFill", "a:gradFill", "a:pattFill", "a:blipFill", "a:grpFill"):
        el = spPr.find(qn(tag))
        if el is not None:
            spPr.remove(el)
    grad = _grad_xml(stops, kind, angle)
    ln = spPr.find(qn("a:ln"))
    if ln is not None:
        ln.addprevious(grad)
    else:
        spPr.append(grad)


def set_alpha(shape, pct, which="fill"):
    spPr = shape._element.spPr
    if which == "fill":
        holder = spPr
    else:
        holder = spPr.find(qn("a:ln"))
        if holder is None:
            return
    solid = holder.find(qn("a:solidFill"))
    if solid is None:
        return
    clr = solid.find(qn("a:srgbClr"))
    if clr is None:
        return
    for a in clr.findall(qn("a:alpha")):
        clr.remove(a)
    clr.append(parse_xml(f'<a:alpha {nsdecls("a")} val="{int(pct * 1000)}"/>'))


# --------------------------------------------------------------------------
# Shape helpers
# --------------------------------------------------------------------------
def add_rect(slide, x, y, w, h, fill_color=None, line_color=None, line_w=1.0,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=None, rotation=None):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill_color is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill_color
    if line_color is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line_color
        shp.line.width = Pt(line_w)
    shp.shadow.inherit = False
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            shp.adjustments[0] = radius
        except Exception:
            pass
    if rotation is not None:
        shp.rotation = rotation
    return shp


def add_line(slide, x1, y1, x2, y2, color, width=1.0, dash=None, alpha=None):
    ln = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    ln.line.color.rgb = color
    ln.line.width = Pt(width)
    if dash is not None:
        ln.line.dash_style = dash
    ln.shadow.inherit = False
    if alpha is not None:
        set_alpha(ln, alpha, "line")
    return ln


def style_run(run, size, color, bold=False, font=BODY, italic=False, spacing=None):
    f = run.font
    f.name = font
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.color.rgb = color
    if spacing:
        try:
            f._rPr.set("spc", str(int(spacing)))
        except Exception:
            pass


def add_text(slide, x, y, w, h, text, size=16, color=SOFT, bold=False, font=BODY,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=None,
             line_spacing=None, space_after=0, italic=False):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        if line_spacing:
            p.line_spacing = line_spacing
        r = p.add_run()
        r.text = line
        style_run(r, size, color, bold, font, italic, spacing)
    return tb


def add_rich(slide, x, y, w, h, runs, size=40, font=HEAD, align=PP_ALIGN.LEFT,
             anchor=MSO_ANCHOR.TOP, spacing=None, line_spacing=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    if line_spacing:
        p.line_spacing = line_spacing
    for text, color, bold in runs:
        r = p.add_run()
        r.text = text
        style_run(r, size, color, bold, font, spacing=spacing)
    return tb


def shape_text(shp, text, size=12, color=WHITE, bold=False, font=BODY,
               align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, spacing=None,
               margin_x=0.05, margin_y=0.02):
    tf = shp.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(margin_x)
    tf.margin_top = tf.margin_bottom = Inches(margin_y)
    tf.vertical_anchor = anchor
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = line
        style_run(r, size, color, bold, font, spacing=spacing)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


# --------------------------------------------------------------------------
# 3D Glass theme elements
# --------------------------------------------------------------------------
def poly(slide, pts, stops, angle=120, line_alpha=16):
    fb = slide.shapes.build_freeform(pts[0][0], pts[0][1], scale=914400)
    fb.add_line_segments(pts[1:], close=True)
    shp = fb.convert_to_shape()
    gradient_fill(shp, stops, "linear", angle)
    shp.line.color.rgb = WHITE
    shp.line.width = Pt(0.5)
    set_alpha(shp, line_alpha, "line")
    shp.shadow.inherit = False
    return shp


def cube(slide, cx, cy, size, alpha=80):
    """Bitcoin image in place of the iridescent cube (same call signature)."""
    slide.shapes.add_picture(COIN_PNG, Inches(cx - size / 2), Inches(cy - size / 2),
                             width=Inches(size), height=Inches(size))


def shard(slide, cx, cy, length, angle, alpha=45):
    t = length * 0.13
    pts = [(cx, cy - t), (cx + length / 2, cy), (cx, cy + t), (cx - length / 2, cy)]
    shp = poly(slide, pts, [(0, HEX_LAVENDER, alpha), (55, HEX_PURPLE, alpha),
                            (100, HEX_DEEP, alpha)], 90, line_alpha=22)
    shp.rotation = angle
    return shp


VARIANTS = [
    # glow centre (x, y in slide fraction), cubes (cx, cy, size, alpha), shards (cx, cy, len, angle)
    dict(glow=(0.78, 0.40),
         cubes=[(12.45, 0.80, 0.80, 70)],
         shards=[(11.25, 2.15, 1.5, -28), (13.0, 6.55, 1.1, 18)]),
    dict(glow=(0.85, 0.75),
         cubes=[(12.45, 0.80, 0.80, 70)],
         shards=[(11.9, 1.25, 1.3, 32), (2.2, 6.9, 1.2, -20)]),
    dict(glow=(0.72, 0.12),
         cubes=[(12.45, 0.80, 0.80, 70)],
         shards=[(10.9, 6.55, 1.35, -24), (1.9, 0.95, 0.95, 30)]),
    dict(glow=(0.16, 0.80),
         cubes=[(12.45, 0.80, 0.80, 70)],
         shards=[(3.0, 0.8, 1.15, -32), (11.3, 6.6, 1.0, 22)]),
    dict(glow=(0.60, 0.55),
         cubes=[(12.45, 0.80, 0.80, 70)],
         shards=[(11.65, 1.15, 1.05, 25), (1.5, 6.6, 1.1, -18)]),
    dict(glow=(0.48, 0.28),
         cubes=[(12.45, 0.80, 0.80, 70)],
         shards=[(11.5, 1.55, 1.35, -22), (2.0, 0.7, 0.95, 30)]),
]


def new_slide(prs, variant=0):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    cfg = VARIANTS[variant % len(VARIANTS)]

    base = add_rect(slide, 0, 0, W, H, fill_color=BG, shape=MSO_SHAPE.RECTANGLE)
    gradient_fill(base, [(0, "140A02", 100), (100, HEX_BG, 100)], "linear", 115)

    gx, gy = cfg["glow"][0] * W, cfg["glow"][1] * H
    gw = 9.5
    glow = add_rect(slide, gx - gw / 2, gy - gw / 2, gw, gw, shape=MSO_SHAPE.OVAL)
    gradient_fill(glow, [(0, HEX_GLOW, 92), (52, "2A1804", 48), (100, HEX_BG, 0)], "radial")

    for cx, cy, size, alpha in cfg["cubes"]:
        cube(slide, cx, cy, size, alpha)
    for cx, cy, length, angle in cfg["shards"]:
        shard(slide, cx, cy, length, angle, 42)

    # rotating Bitcoin: same shape name on every slide, rotation grows per slide,
    # so a morph transition interpolates the rotation between slides.
    idx = len(prs.slides) - 1
    coin = slide.shapes.add_picture(COIN_PNG, Inches(12.55), Inches(6.15),
                                   width=Inches(0.7), height=Inches(0.7))
    coin.name = "BitcoinSpin"
    coin.rotation = (idx * 90) % 360

    return slide


def glass(slide, x, y, w, h, radius=0.06, strong=False):
    shp = add_rect(slide, x, y, w, h, fill_color=WHITE, line_color=WHITE,
                   line_w=0.75, radius=radius)
    gradient_fill(shp, [(0, "FFFFFF", 11 if strong else 7), (100, "FFFFFF", 1.5)],
                  "linear", 90)
    set_alpha(shp, 24, "line")
    return shp


def header(slide, kicker, title, accent=LAVENDER, title_size=38, title_w=10.9,
           title_color=WHITE):
    add_text(slide, M, 0.62, 10.5, 0.26, kicker, 10, accent, bold=True,
             font=HEAD, spacing=260)
    add_text(slide, M, 0.93, title_w, 1.4, title, title_size, title_color,
             bold=True, font=HEAD, line_spacing=0.96)


def page_num(slide, num):
    add_text(slide, W - M - 1.3, 7.08, 1.3, 0.22, f"{num:02d}/{TOTAL}", 10,
             MUTED, font=HEAD, align=PP_ALIGN.RIGHT)


def pill(slide, x, y, w, h, label, fill_color, text_color, size=8.5,
         bold=True, spacing=80, line_color=None):
    p = add_rect(slide, x, y, w, h, fill_color=fill_color,
                 line_color=line_color, radius=0.5)
    shape_text(p, label, size, text_color, bold=bold, font=HEAD, spacing=spacing)
    return p


def shield(slide, x, y, w, h, fill_color, hole_color):
    body_h = h * 0.62
    add_rect(slide, x, y, w, body_h, fill_color=fill_color, radius=0.16)
    add_rect(slide, x, y + body_h - 0.22, w, h - body_h + 0.22,
             fill_color=fill_color, shape=MSO_SHAPE.ISOSCELES_TRIANGLE, rotation=180)
    cx = x + w / 2
    cy = y + h * 0.38
    add_rect(slide, cx - 0.13, cy - 0.13, 0.26, 0.26, fill_color=hole_color, shape=MSO_SHAPE.OVAL)
    add_rect(slide, cx - 0.06, cy + 0.05, 0.12, 0.36, fill_color=hole_color, radius=0.4)


# --------------------------------------------------------------------------
# 01 - Title
# --------------------------------------------------------------------------
def s01_title(prs):
    s = new_slide(prs, 0)
    add_text(s, M, 1.18, 8.0, 0.26, "HACKZ'26  ·  FINTECH, FRAUD & FINANCIAL SECURITY",
             10, LAVENDER, bold=True, font=HEAD, spacing=240)
    add_rich(s, M - 0.04, 1.48, 8.6, 1.05,
             [("Wallet", WHITE, True), ("Guard", LAVENDER, True)],
             size=62, font=HEAD)
    add_rect(s, M + 0.02, 2.78, 1.15, 0.045, fill_color=PURPLE, shape=MSO_SHAPE.RECTANGLE)
    add_text(s, M, 3.0, 7.6, 0.45, "A local-first Bitcoin payment guard.",
             26, SOFT, font=BODY)
    add_text(s, M, 3.68, 6.7, 0.9,
             "Self-custody wallet. Built-in guard.\nYour keys, your machine, your rules.",
             15, MUTED, line_spacing=1.3)
    add_line(s, M, 5.62, 11.0, 5.62, WHITE, 0.6, alpha=16)
    add_text(s, M, 5.82, 7.8, 0.26, "CSEA-CEG  ·  Anna University  ·  Chennai",
             11.5, SOFT, font=HEAD)
    add_text(s, M, 6.18, 8.4, 0.26,
             "Team Member 1  ·  Team Member 2  ·  Team Member 3  ·  Team Member 4",
             10.5, MUTED)
    add_text(s, M, 6.54, 7.5, 0.24,
             "Python 3.11+  ·  stdlib-first  ·  offline", 9.5, DIM)
    notes(s, "Open on the name and the promise. The cube cluster carries the 3D Glass signature; the type does the talking.")
    return s


# --------------------------------------------------------------------------
# 02 - The stakes
# --------------------------------------------------------------------------
def s02_stakes(prs):
    s = new_slide(prs, 1)
    header(s, "THE STAKES", "One signature.\nNo undo.", title_size=42, title_w=6.3)

    add_rect(s, 0.92, 2.88, 0.035, 1.32, fill_color=LAVENDER, shape=MSO_SHAPE.RECTANGLE)
    add_text(s, 1.15, 2.84, 5.5, 1.4,
             "A message says the payment failed.\nA new address is pasted in.\nThe wallet asks one question: sign?",
             17, SOFT, line_spacing=1.35)
    add_text(s, 1.15, 4.56, 5.6, 0.9,
             "The transaction was valid.\nThe recipient was not.",
             22, LAVENDER, bold=True, font=HEAD, line_spacing=1.08)
    add_text(s, 1.15, 5.82, 5.4, 0.28,
             "No chargeback. No support line. No undo.", 12, MUTED)

    # transaction glass panel
    glass(s, 7.45, 1.35, 4.98, 4.95, strong=True)
    add_text(s, 7.8, 1.6, 2.2, 0.22, "SEND PAYMENT", 9, MUTED, bold=True,
             font=HEAD, spacing=200)
    stamp = add_rect(s, 9.9, 1.5, 2.2, 0.36, fill_color=None, line_color=LAVENDER,
                     line_w=1.1, radius=0.2, rotation=-7)
    shape_text(stamp, "IRREVERSIBLE", 9, LAVENDER, bold=True, font=HEAD, spacing=140)

    def row(label, value, y, value_color=SOFT, value_size=12.5):
        add_text(s, 7.8, y, 1.0, 0.2, label, 8.5, DIM, bold=True, font=HEAD, spacing=100)
        add_text(s, 8.85, y - 0.04, 3.2, 0.28, value, value_size, value_color)

    row("TO", "bc1q7x4k\u20269f2c", 2.14)
    row("CHANGE", "bc1q2m9p\u2026k8sd", 2.64)
    add_line(s, 7.8, 3.1, 12.05, 3.1, WHITE, 0.6, alpha=18)
    add_text(s, 7.8, 3.3, 1.0, 0.2, "AMOUNT", 8.5, DIM, bold=True, font=HEAD, spacing=100)
    bar = add_rect(s, 8.85, 3.35, 1.75, 0.14, fill_color=WHITE, radius=0.5)
    set_alpha(bar, 22)
    row("NETWORK FEE", "normal", 3.8)

    btn = add_rect(s, 7.8, 4.38, 4.28, 0.7, fill_color=PURPLE, radius=0.16)
    shape_text(btn, "SIGN TRANSACTION", 13, WHITE, bold=True, font=HEAD, spacing=80)
    add_text(s, 7.8, 5.24, 4.28, 0.24, "This cannot be undone.", 10.5, MUTED,
             align=PP_ALIGN.CENTER)

    page_num(s, 2)
    notes(s, "The emotional low point. One person, one prompt, one irreversible click. No statistics.")
    return s


# --------------------------------------------------------------------------
# 03 - Why it happens
# --------------------------------------------------------------------------
def s03_why(prs):
    s = new_slide(prs, 2)
    header(s, "WHY IT HAPPENS", "Signing is the last line of defence.", title_size=38)
    add_text(s, M, 2.0, 10.7, 0.3,
             "By the time the prompt appears, every earlier check has already been passed or bypassed.",
             15, MUTED)

    labels = ["LINK", "INVOICE", "APP", "SIGN"]
    x = M
    for i, label in enumerate(labels):
        active = i == 3
        if active:
            chip = add_rect(s, x, 2.6, 2.2, 0.6, fill_color=PURPLE, radius=0.18)
        else:
            chip = glass(s, x, 2.6, 2.2, 0.6, radius=0.18)
        shape_text(chip, label, 11, WHITE, bold=True, font=HEAD, spacing=160)
        if i < 3:
            add_rect(s, x + 2.31, 2.79, 0.28, 0.2, fill_color=LAVENDER,
                     shape=MSO_SHAPE.RIGHT_ARROW)
        x += 2.62

    cards = [
        ("Address swap", "You read one address.\nThe wallet signs another."),
        ("Blind signing", "The prompt shows less\nthan the transaction does."),
        ("Key on a networked machine", "The one secret that matters\nsits next to the internet."),
    ]
    for i, (title, body) in enumerate(cards):
        cx = M + i * 3.94
        glass(s, cx, 3.8, 3.65, 2.02)
        add_rect(s, cx + 0.3, 4.05, 0.3, 0.3, fill_color=PURPLE, radius=0.3)
        add_text(s, cx + 0.3, 4.52, 3.05, 0.55, title, 15, WHITE, bold=True, font=HEAD,
                 line_spacing=0.98)
        add_text(s, cx + 0.3, 5.12, 3.05, 0.6, body, 11.5, MUTED, line_spacing=1.2)

    strip = glass(s, M, 6.18, CW, 0.55, radius=0.28)
    shape_text(strip, "The wallet is the only component that can still say no.",
               14, LAVENDER, bold=True, font=HEAD, align=PP_ALIGN.LEFT, margin_x=0.3)

    page_num(s, 3)
    notes(s, "Zoom out from the person to the mechanism: signing is the last checkpoint, not the first.")
    return s


# --------------------------------------------------------------------------
# 04 - The guard appears
# --------------------------------------------------------------------------
def s04_guard(prs):
    s = new_slide(prs, 3)
    header(s, "THE GUARD APPEARS", "WalletGuard: a wallet that argues back.", title_size=38)

    add_text(s, M, 2.1, 4.75, 0.75,
             "A self-custody Bitcoin wallet with a guard built into the payment path.",
             15.5, MUTED, line_spacing=1.2)
    bullets = [
        "Self-custody: your keys stay on your machine.",
        "Local-first: offline, zero API keys.",
        "Local web server at 127.0.0.1:8091.",
        "Python 3.11+, stdlib-first.",
    ]
    y = 3.35
    for b in bullets:
        add_rect(s, 0.92, y + 0.1, 0.1, 0.1, fill_color=LAVENDER, shape=MSO_SHAPE.RECTANGLE)
        add_text(s, 1.2, y, 4.4, 0.5, b, 12.5, SOFT, line_spacing=1.12)
        y += 0.66

    # browser mock
    bx, by, bw, bh = 5.95, 1.6, 6.45, 4.6
    glass(s, bx, by, bw, bh, radius=0.04, strong=True)
    chrome = add_rect(s, bx, by, bw, 0.42, fill_color=WHITE, shape=MSO_SHAPE.RECTANGLE)
    set_alpha(chrome, 6)
    for i, c in enumerate([LAVENDER, PURPLE_LIGHT, PURPLE]):
        add_rect(s, bx + 0.18 + i * 0.16, by + 0.16, 0.1, 0.1, fill_color=c, shape=MSO_SHAPE.OVAL)
    url = add_rect(s, bx + 0.78, by + 0.1, 4.3, 0.22, fill_color=WHITE, radius=0.5)
    set_alpha(url, 8)
    add_text(s, bx + 0.9, by + 0.145, 4.0, 0.16, "127.0.0.1:8091", 7.5, MUTED, font=HEAD)

    tabs = [("Dashboard  /", 0.25, 1.5, True),
            ("Live Simulator  /sim", 1.87, 1.95, False),
            ("Wallet  /wallet", 3.94, 1.55, False)]
    for label, tx, tw, active in tabs:
        if active:
            t = add_rect(s, bx + tx, by + 0.56, tw, 0.3, fill_color=PURPLE, radius=0.3)
        else:
            t = add_rect(s, bx + tx, by + 0.56, tw, 0.3, fill_color=WHITE,
                         line_color=WHITE, line_w=0.6, radius=0.3)
            set_alpha(t, 5)
            set_alpha(t, 16, "line")
        shape_text(t, label, 7.5, WHITE if active else MUTED, bold=active,
                   font=HEAD)

    y0 = by + 1.18
    shield(s, bx + 0.35, y0 + 0.02, 0.6, 0.82, PURPLE, BG)
    add_text(s, bx + 1.15, y0, 2.4, 0.24, "Guard status", 13, WHITE, bold=True, font=HEAD)
    pill(s, bx + 1.15, y0 + 0.32, 1.0, 0.24, "PROTECTED", PURPLE, WHITE, 7)
    add_text(s, bx + 2.35, y0 + 0.36, 1.3, 0.2, "21 rules active", 8, MUTED)

    net = add_rect(s, bx + 3.8, y0 - 0.02, 2.35, 0.7, fill_color=WHITE, radius=0.08)
    set_alpha(net, 6)
    add_text(s, bx + 3.95, y0 + 0.07, 1.0, 0.16, "MAINNET", 6.5, DIM, bold=True, font=HEAD, spacing=140)
    add_text(s, bx + 3.95, y0 + 0.26, 1.9, 0.24, "REFUSED", 12, LAVENDER, bold=True, font=HEAD)
    add_line(s, bx + 0.35, y0 + 1.04, bx + bw - 0.35, y0 + 1.04, WHITE, 0.6, alpha=16)

    ry = y0 + 1.2
    for label in ["address", "amount", "counterparty"]:
        add_rect(s, bx + 0.35, ry + 0.03, 0.18, 0.18, fill_color=PURPLE, shape=MSO_SHAPE.OVAL)
        add_text(s, bx + 0.375, ry + 0.045, 0.12, 0.12, "\u2713", 6.5, WHITE, bold=True)
        bar = add_rect(s, bx + 0.68, ry + 0.08, 3.2, 0.09, fill_color=WHITE, radius=0.5)
        set_alpha(bar, 14)
        add_text(s, bx + 4.0, ry + 0.01, 0.55, 0.2, "PASS", 6.5, LAVENDER, bold=True,
                 font=HEAD, align=PP_ALIGN.RIGHT, spacing=80)
        ry += 0.44

    audit = add_rect(s, bx + 0.35, by + bh - 0.6, 2.9, 0.28, fill_color=PURPLE, radius=0.5)
    shape_text(audit, "audit log  ·  hash-chained", 7.5, WHITE, bold=True,
               font=HEAD, align=PP_ALIGN.LEFT, margin_x=0.2)

    page_num(s, 4)
    notes(s, "The turn: the same wallet, now with a guard. The browser mock shows the three real pages without becoming a feature list.")
    return s


# --------------------------------------------------------------------------
# 05 - How it works
# --------------------------------------------------------------------------
def s05_flow(prs):
    s = new_slide(prs, 4)
    header(s, "HOW IT WORKS", "Every payment walks through the same gate.", title_size=38)

    nodes = [
        ("01", "DRAFT", "you build the payment", "glass"),
        ("02", "21 RULES", "18 core + 3 post-quantum", "glass"),
        ("03", "VERDICT", "maximum severity", "purple"),
        ("04", "SIGN", "wallet/sign.py", "outline"),
        ("05", "AUDIT", "hash-chained", "glass"),
    ]
    nw, gap, x0, y = 1.9, 0.35, 1.2, 2.5
    for i, (num, title, sub, style) in enumerate(nodes):
        nx = x0 + i * (nw + gap)
        if style == "purple":
            box = add_rect(s, nx, y, nw, 1.28, fill_color=PURPLE, radius=0.08)
        elif style == "outline":
            box = add_rect(s, nx, y, nw, 1.28, fill_color=WHITE,
                           line_color=LAVENDER, line_w=1.6, radius=0.08)
            set_alpha(box, 5)
        else:
            box = glass(s, nx, y, nw, 1.28, radius=0.08)
        add_text(s, nx + 0.18, y + 0.13, 0.6, 0.18, num, 8, LAVENDER if style != "purple" else WHITE,
                 bold=True, font=HEAD, spacing=140)
        add_text(s, nx + 0.18, y + 0.36, nw - 0.3, 0.28, title, 14, WHITE, bold=True,
                 font=HEAD, spacing=50)
        add_text(s, nx + 0.18, y + 0.75, nw - 0.3, 0.32, sub, 8.5,
                 MUTED if style != "purple" else SOFT, line_spacing=1.05)
        if i < 4:
            add_rect(s, nx + nw + 0.06, y + 0.53, 0.22, 0.2, fill_color=LAVENDER,
                     shape=MSO_SHAPE.RIGHT_ARROW)

    strip = glass(s, M, 4.12, CW, 0.8, radius=0.12, strong=True)
    add_text(s, 1.15, 4.27, 3.9, 0.18, "THE VERDICT IS THE MAXIMUM SEVERITY", 9,
             LAVENDER, bold=True, font=HEAD, spacing=180)
    add_text(s, 1.15, 4.5, 10.9, 0.28,
             "One critical finding can stop the payment. Not an average. A ceiling.",
             13.5, WHITE, bold=True, font=HEAD)

    stats = [("21", "deterministic rules"),
             ("1", "signing choke point"),
             ("1", "hash-chained audit log")]
    for i, (num, label) in enumerate(stats):
        sx = M + i * 3.94
        add_rect(s, sx, 5.28, 0.55, 0.045, fill_color=PURPLE, shape=MSO_SHAPE.RECTANGLE)
        add_text(s, sx, 5.4, 1.0, 0.6, num, 34, LAVENDER, bold=True, font=HEAD)
        add_text(s, sx + 0.95, 5.58, 2.7, 0.28, label, 11.5, MUTED)

    page_num(s, 5)
    notes(s, "The mechanism in one line: draft, rules, verdict, sign, audit. The order is the protection.")
    return s


# --------------------------------------------------------------------------
# 06 - The rules
# --------------------------------------------------------------------------
def s06_rules(prs):
    s = new_slide(prs, 5)
    header(s, "THE RULES", "21 deterministic rules. No model. No cloud.", title_size=38)

    tile, tgap = 0.72, 0.13
    gx, gy = M, 2.5
    for i in range(21):
        r, c = divmod(i, 7)
        tx = gx + c * (tile + tgap)
        ty = gy + r * (tile + tgap)
        if i < 18:
            t = add_rect(s, tx, ty, tile, tile, fill_color=PURPLE, radius=0.18)
            set_alpha(t, 88)
        else:
            t = add_rect(s, tx, ty, tile, tile, fill_color=LAVENDER, radius=0.18)
        shape_text(t, f"{i + 1:02d}", 7.5, BG if i >= 18 else WHITE, bold=True,
                   font=HEAD, spacing=50)

    grid_w = 7 * tile + 6 * tgap
    grid_h = 3 * tile + 2 * tgap
    add_rect(s, gx - 0.12, gy - 0.12, grid_w + 0.24, grid_h + 0.24,
             fill_color=None, line_color=LAVENDER, line_w=1.6, radius=0.06)
    add_text(s, 7.35, 1.98, 4.5, 0.3, "THE RULE SET: 21 CHECKS", 12,
             LAVENDER, bold=True, font=HEAD)

    for i, (label, color) in enumerate([("18 core", PURPLE), ("3 post-quantum", LAVENDER)]):
        lx = M + i * 2.7
        add_rect(s, lx, 5.32, 0.15, 0.15, fill_color=color, radius=0.2)
        add_text(s, lx + 0.27, 5.28, 2.2, 0.24, label, 11.5, SOFT, bold=True, font=HEAD)
    add_text(s, M, 5.8, 5.9, 0.5,
             "Each rule is deterministic: same input, same verdict.\nNo model, no cloud, no API keys.",
             11.5, MUTED, line_spacing=1.25)

    add_text(s, 7.35, 2.3, 2.0, 1.0, "21", 80, LAVENDER, bold=True, font=HEAD)
    add_text(s, 7.35, 3.58, 3.0, 0.28, "deterministic rules", 13.5, MUTED)
    add_line(s, 7.35, 3.9, 12.35, 3.9, WHITE, 0.6, alpha=16)
    lines = ["18 core + 3 post-quantum", "Verdict = maximum severity", "Same input, same verdict"]
    ly = 4.12
    for line in lines:
        add_rect(s, 7.37, ly + 0.08, 0.1, 0.1, fill_color=LAVENDER, shape=MSO_SHAPE.RECTANGLE)
        add_text(s, 7.63, ly, 4.6, 0.28, line, 13, SOFT, font=HEAD)
        ly += 0.55
    add_text(s, 7.35, 5.9, 4.9, 0.36, "The guard never guesses.", 16, LAVENDER,
             bold=True, font=HEAD, italic=True)

    page_num(s, 6)
    notes(s, "The rule count made physical: 21 tiles, 18 core and 3 post-quantum.")
    return s


# --------------------------------------------------------------------------
# 07 - Panic lock
# --------------------------------------------------------------------------
def s07_panic(prs):
    s = new_slide(prs, 2)
    header(s, "THE PANIC LOCK", "When it matters, speed is the enemy.", title_size=38)

    add_rect(s, M, 2.3, 3.8, 3.8, fill_color=None, line_color=PURPLE, line_w=13,
             shape=MSO_SHAPE.OVAL)
    add_text(s, 1.0, 3.2, 3.6, 0.95, "24h", 62, WHITE, bold=True, font=HEAD,
             align=PP_ALIGN.CENTER)
    add_text(s, 1.0, 4.48, 3.6, 0.24, "PANIC LOCK", 11, LAVENDER, bold=True,
             font=HEAD, spacing=240, align=PP_ALIGN.CENTER)
    add_text(s, 1.0, 4.76, 3.6, 0.24, "on critical findings", 10.5, MUTED,
             align=PP_ALIGN.CENTER)

    add_text(s, 5.35, 2.12, 7.0, 0.75,
             "A critical finding does not ask for a second confirmation. It stops the payment for 24 hours.",
             16, SOFT, line_spacing=1.22)
    add_text(s, 5.35, 3.2, 3.0, 0.2, "EARLY CLEARANCE", 9.5, LAVENDER, bold=True,
             font=HEAD, spacing=220)

    steps = [
        ("Recovery code", "Prove you are the owner."),
        ("A written reason", "Say why the lock should lift."),
        ("15-minute cool-down", "Time to change your mind."),
    ]
    sy = 3.6
    for i, (title, sub) in enumerate(steps):
        circ = add_rect(s, 5.35, sy, 0.38, 0.38, fill_color=PURPLE, shape=MSO_SHAPE.OVAL)
        shape_text(circ, str(i + 1), 11, WHITE, bold=True, font=HEAD)
        add_text(s, 5.95, sy - 0.02, 5.9, 0.24, title, 14.5, WHITE, bold=True, font=HEAD)
        add_text(s, 5.95, sy + 0.26, 5.9, 0.22, sub, 11, MUTED)
        if i < 2:
            add_line(s, 5.54, sy + 0.42, 5.54, sy + 0.66, WHITE, 0.8, alpha=22)
        sy += 0.78

    pill(s, 5.95, 5.98, 1.1, 0.28, "CLEARED", PURPLE, WHITE, 7.5)
    add_text(s, 5.35, 6.4, 7.0, 0.28, "The lock is the default. The way out is deliberate.",
             13, LAVENDER, bold=True, font=HEAD)

    page_num(s, 7)
    notes(s, "The dial is the whole slide: 24 hours. Early clearance exists, but it is three deliberate steps and a cool-down.")
    return s


# --------------------------------------------------------------------------
# 08 - Audit log
# --------------------------------------------------------------------------
def s08_audit(prs):
    s = new_slide(prs, 4)
    header(s, "THE AUDIT LOG", "A story that cannot be edited quietly.", title_size=38)
    add_text(s, M, 2.02, 10.5, 0.3, "Every entry is hash-chained to the entry before it.",
             15, MUTED)

    bw, bh, gap, by = 2.1, 1.42, 0.62, 3.0
    xs = [M + i * (bw + gap) for i in range(4)]
    hashes = ["7c2e\u2026a1", "b40d\u2026f7", "a91f\u2026c2", "e6b8\u20264d"]
    for i, bx in enumerate(xs):
        edited = i == 2
        glass(s, bx, by, bw, bh, radius=0.06, strong=edited)
        if edited:
            edge = add_rect(s, bx, by, bw, bh, fill_color=None, line_color=LAVENDER,
                            line_w=2.0, radius=0.06)
        add_text(s, bx + 0.2, by + 0.15, 1.5, 0.18, f"BLOCK 0{i + 1}", 7.5,
                 LAVENDER if edited else DIM, bold=True, font=HEAD, spacing=160)
        add_text(s, bx + 0.2, by + 0.46, bw - 0.35, 0.3, hashes[i], 14, WHITE,
                 bold=True, font=HEAD)
        add_text(s, bx + 0.2, by + 0.95, bw - 0.35, 0.18,
                 "prev " + (hashes[i - 1] if i else "genesis"), 7.5, MUTED)
        if i < 3:
            dashed = i >= 2
            add_line(s, bx + bw + 0.06, by + bh / 2, xs[i + 1] - 0.06, by + bh / 2,
                     LAVENDER if dashed else WHITE, 1.25,
                     MSO_LINE_DASH_STYLE.DASH if dashed else None,
                     alpha=None if dashed else 25)
            add_rect(s, bx + bw + 0.17, by + bh / 2 - 0.08, 0.16, 0.16,
                     fill_color=BG, line_color=LAVENDER if dashed else WHITE,
                     line_w=1.0, shape=MSO_SHAPE.OVAL)

    tag = add_rect(s, xs[2] + 0.35, by - 0.4, 1.4, 0.28, fill_color=LAVENDER, radius=0.3)
    shape_text(tag, "EDITED", 7.5, BG, bold=True, font=HEAD, spacing=160)

    add_text(s, 11.3, 3.55, 1.2, 0.3, "hash\nmismatch", 8, LAVENDER, bold=True,
             font=HEAD, line_spacing=1.0)

    chips = [("Edit one record", 0.9, 2.5), ("Its hash changes", 3.75, 2.5),
             ("Every later link breaks", 6.6, 3.6)]
    for label, cx, cw in chips:
        c = glass(s, cx, 5.05, cw, 0.52, radius=0.25)
        shape_text(c, label, 10.5, WHITE, bold=True, font=HEAD)
    for ax in [3.5, 6.35]:
        add_rect(s, ax, 5.2, 0.14, 0.2, fill_color=LAVENDER, shape=MSO_SHAPE.RIGHT_ARROW)

    add_text(s, M, 5.95, 11.0, 0.32,
             "Tamper-evident: the log does not hide the change. It exposes it.",
             15, LAVENDER, bold=True, font=HEAD)

    page_num(s, 8)
    notes(s, "A chain read left to right. The third block is edited; from there the links go dashed. The audience should feel the break before the caption explains it.")
    return s


# --------------------------------------------------------------------------
# 09 - Choke point
# --------------------------------------------------------------------------
def s09_choke(prs):
    s = new_slide(prs, 3)
    header(s, "THE CHOKE POINT", "One door. One key. One use.", title_size=38)

    for i, label in enumerate(["WEB UI", "RULES", "SIMULATOR"]):
        cy = 2.95 + i * 0.75
        c = glass(s, M, cy, 1.55, 0.52, radius=0.25)
        shape_text(c, label, 9, WHITE, bold=True, font=HEAD, spacing=120)
        add_rect(s, 2.55, cy + 0.16, 0.45, 0.2, fill_color=LAVENDER, shape=MSO_SHAPE.RIGHT_ARROW)

    gate = add_rect(s, 3.15, 2.7, 0.95, 2.85, fill_color=PURPLE, radius=0.3)
    gradient_fill(gate, [(0, HEX_LIGHT, 100), (55, HEX_PURPLE, 100), (100, HEX_DEEP, 100)],
                  "linear", 120)
    add_rect(s, 3.48, 3.42, 0.3, 0.3, fill_color=WHITE, shape=MSO_SHAPE.OVAL)
    add_rect(s, 3.56, 3.64, 0.14, 0.44, fill_color=WHITE, radius=0.4)
    add_text(s, 2.7, 5.65, 1.85, 0.22, "wallet/sign.py", 9.5, LAVENDER, bold=True,
             font=HEAD, align=PP_ALIGN.CENTER)

    add_rect(s, 4.18, 4.02, 0.42, 0.2, fill_color=LAVENDER, shape=MSO_SHAPE.RIGHT_ARROW)
    sig = add_rect(s, 4.7, 3.42, 2.55, 1.2, fill_color=WHITE, radius=0.1)
    gradient_fill(sig, [(0, HEX_PURPLE, 30), (100, HEX_LAVENDER, 10)], "linear", 90)
    sig.line.color.rgb = LAVENDER
    sig.line.width = Pt(1.0)
    add_text(s, 4.92, 3.58, 2.1, 0.22, "SIGNATURE", 11.5, WHITE, bold=True,
             font=HEAD, spacing=100)
    add_text(s, 4.92, 3.9, 2.1, 0.2, "capability checked", 8.5, SOFT)
    add_text(s, 4.92, 4.12, 2.1, 0.2, "nonce spent", 8.5, SOFT)

    cards = [
        ("Capability-gated", "No capability, no signature. The path is explicit, not implied."),
        ("Single-use nonce", "Every signature spends a ticket that cannot be spent twice."),
    ]
    for i, (title, body) in enumerate(cards):
        cy = 2.55 + i * 1.75
        glass(s, 7.55, cy, 4.85, 1.55, strong=True)
        add_rect(s, 7.8, cy + 0.25, 0.3, 0.3, fill_color=LAVENDER, radius=0.3)
        add_text(s, 8.3, cy + 0.22, 3.9, 0.28, title, 15.5, WHITE, bold=True, font=HEAD)
        add_text(s, 7.8, cy + 0.7, 4.3, 0.6, body, 11.5, MUTED, line_spacing=1.2)

    add_text(s, M, 6.32, 11.4, 0.28,
             "There is exactly one place in the codebase that can produce a signature.",
             14.5, WHITE, bold=True, font=HEAD)

    page_num(s, 9)
    notes(s, "Everything on the left wants a signature. Only one gate can give it, and the gate spends a single-use ticket.")
    return s


# --------------------------------------------------------------------------
# 10 - Post-quantum
# --------------------------------------------------------------------------
def s10_pq(prs):
    s = new_slide(prs, 5)
    header(s, "POST-QUANTUM", "Prepared for the day the maths changes.", title_size=38)

    glass(s, M, 2.3, 5.5, 3.76, radius=0.05, strong=True)
    add_text(s, 1.2, 2.55, 4.9, 0.2, "WINTERNITZ ONE-TIME SIGNATURES", 8.5,
             LAVENDER, bold=True, font=HEAD, spacing=180)
    add_text(s, 1.2, 2.85, 4.9, 0.42, "w = 8  ·  SHA-256", 22, WHITE, bold=True,
             font=HEAD)
    for i in range(34):
        add_rect(s, 1.2 + i * 0.145, 3.62, 0.07, 0.4, fill_color=LAVENDER,
                 shape=MSO_SHAPE.RECTANGLE)
    add_text(s, 1.2, 4.1, 4.9, 0.22, "34 chains", 11, MUTED, bold=True,
             font=HEAD, spacing=100)
    add_text(s, 1.2, 4.55, 4.9, 0.28, "1088-byte public key and signature",
             13, SOFT)
    add_text(s, 1.2, 5.35, 4.9, 0.28, "A one-time key signs once.", 11, MUTED,
             italic=True)

    add_text(s, 6.75, 2.28, 4.0, 0.2, "THE STANDARDIZED FAMILIES", 9, MUTED,
             bold=True, font=HEAD, spacing=180)
    families = [
        ("FIPS 205", "SLH-DSA", "NIST hash-based signatures."),
        ("FIPS 203", "ML-KEM", "Module-lattice key encapsulation."),
        ("FIPS 204", "ML-DSA", "Module-lattice signatures."),
    ]
    for i, (fips, name, sub) in enumerate(families):
        fy = 2.65 + i * 1.15
        glass(s, 6.75, fy, 5.65, 1.0, radius=0.05)
        add_rect(s, 6.75, fy + 0.08, 0.05, 0.84, fill_color=LAVENDER,
                 shape=MSO_SHAPE.RECTANGLE)
        b = add_rect(s, 7.0, fy + 0.18, 0.95, 0.24, fill_color=PURPLE, radius=0.4)
        shape_text(b, fips, 7, WHITE, bold=True, font=HEAD, spacing=60)
        add_text(s, 8.1, fy + 0.14, 3.6, 0.28, name, 17, WHITE, bold=True, font=HEAD)
        add_text(s, 7.0, fy + 0.56, 5.0, 0.24, sub, 10.5, MUTED)

    add_text(s, M, 6.32, 11.4, 0.28,
             "Hash-based today: the guard's post-quantum layer leans on SHA-256.",
             11.5, MUTED)

    page_num(s, 10)
    notes(s, "The most technical slide gets the most air. Left: what is implemented, including 34 chains. Right: where the standardized families sit.")
    return s


# --------------------------------------------------------------------------
# 11 - Mock chain
# --------------------------------------------------------------------------
def s11_mock(prs):
    s = new_slide(prs, 1)
    header(s, "SAFE BY DEFAULT", "Mainnet is not a setting.", title_size=38)

    glass(s, M, 2.35, 5.6, 3.66, strong=True)
    pill(s, 1.2, 2.6, 1.2, 0.26, "MOCK CHAIN", PURPLE, WHITE, 7.5, spacing=120)
    add_text(s, 1.2, 3.0, 4.9, 0.4, "Regtest-style chain", 22, WHITE, bold=True, font=HEAD)
    add_text(s, 1.2, 3.52, 4.9, 0.28, "A faucet drips 10 tBTC per call.", 13, MUTED)

    coin = add_rect(s, 1.2, 4.1, 0.52, 0.52, fill_color=PURPLE, shape=MSO_SHAPE.OVAL)
    shape_text(coin, "t", 16, WHITE, bold=True, font=HEAD)
    coin2 = add_rect(s, 1.52, 4.42, 0.52, 0.52, fill_color=PURPLE_LIGHT, shape=MSO_SHAPE.OVAL)
    shape_text(coin2, "t", 16, BG, bold=True, font=HEAD)
    coin3 = add_rect(s, 1.84, 4.74, 0.52, 0.52, fill_color=LAVENDER, shape=MSO_SHAPE.OVAL)
    shape_text(coin3, "t", 16, BG, bold=True, font=HEAD)

    drip = add_rect(s, 2.75, 4.4, 2.3, 0.54, fill_color=PURPLE, radius=0.25)
    shape_text(drip, "Drip 10 tBTC", 11.5, WHITE, bold=True, font=HEAD, spacing=50)
    add_text(s, 1.2, 5.45, 4.6, 0.28, "Practice payments. Real guard behaviour.",
             10.5, MUTED)

    glass(s, 6.8, 2.35, 5.6, 3.66, strong=True)
    pill(s, 7.1, 2.6, 1.05, 0.26, "MAINNET", LAVENDER, BG, 7.5, spacing=120)
    add_text(s, 7.1, 3.0, 4.9, 0.48, "Hard-refused.", 27, WHITE, bold=True, font=HEAD)
    add_text(s, 7.1, 3.64, 4.85, 0.55,
             "You cannot point this build at real Bitcoin by accident.",
             12.5, MUTED, line_spacing=1.2)
    stamp = add_rect(s, 8.55, 4.55, 2.6, 0.62, fill_color=None, line_color=LAVENDER,
                     line_w=1.6, radius=0.2, rotation=-6)
    shape_text(stamp, "REFUSED", 14, LAVENDER, bold=True, font=HEAD, spacing=240)

    add_text(s, M, 6.3, 11.4, 0.28,
             "Fake coins. Same rules, same lock, same audit.", 15, WHITE,
             bold=True, font=HEAD)

    page_num(s, 11)
    notes(s, "A deliberate contrast: a friendly faucet on the left, a hard refusal on the right.")
    return s


# --------------------------------------------------------------------------
# 12 - Proof
# --------------------------------------------------------------------------
def s12_proof(prs):
    s = new_slide(prs, 5)
    header(s, "PROOF", "169 out of 169.", title_size=48, title_w=7.0)
    add_text(s, M, 2.06, 7.2, 0.28,
             "Automated tests, all passing, across 18 test files.", 14, MUTED)

    for r in range(13):
        for c in range(13):
            d = add_rect(s, M + c * 0.2, 2.68 + r * 0.2, 0.1, 0.1,
                         fill_color=LAVENDER, shape=MSO_SHAPE.OVAL)
            set_alpha(d, 82)
    add_text(s, M, 5.55, 3.2, 0.22, "Every dot is a passing test.", 10, MUTED)

    stats = [("18", "test files"), ("8", "attack scenarios"), ("3", "web pages")]
    for i, (num, label) in enumerate(stats):
        sy = 2.62 + i * 1.02
        add_text(s, 4.55, sy, 1.3, 0.52, num, 40, LAVENDER, bold=True, font=HEAD)
        add_text(s, 5.85, sy + 0.14, 3.4, 0.28, label, 13, SOFT)
        if i < 2:
            add_line(s, 4.55, sy + 0.72, 9.3, sy + 0.72, WHITE, 0.6, alpha=16)

    add_text(s, 4.55, 5.8, 7.6, 0.3, "The guard has been attacked on purpose.",
             16, WHITE, bold=True, font=HEAD)

    page_num(s, 12)
    notes(s, "The anchor of the middle act. 169 dots is a lot of evidence made calm.")
    return s


# --------------------------------------------------------------------------
# 13 - The future
# --------------------------------------------------------------------------
def s13_future(prs):
    s = new_slide(prs, 3)
    header(s, "WHERE THIS GOES", "Guarded by default.", title_size=38)
    add_text(s, M, 2.02, 8.0, 0.26, "A direction, not a shipped promise.", 11.5,
             MUTED, italic=True)

    cards = [
        ("01", "Real coins, same guard", "Mainnet only when the guard is ready for it."),
        ("02", "A guard for any signer", "Rules and audit as a layer, not a walled garden."),
        ("03", "Post-quantum by default", "The hash-based migration is already in the tree."),
    ]
    for i, (num, title, body) in enumerate(cards):
        cx = M + i * 3.94
        glass(s, cx, 2.55, 3.65, 3.05, strong=True)
        add_text(s, cx + 0.32, 2.8, 0.8, 0.22, num, 9, LAVENDER, bold=True,
                 font=HEAD, spacing=180)
        add_text(s, cx + 0.32, 3.18, 3.0, 0.7, title, 19, WHITE, bold=True,
                 font=HEAD, line_spacing=1.0)
        add_text(s, cx + 0.32, 4.15, 3.0, 0.85, body, 11.5, MUTED, line_spacing=1.22)
        add_rect(s, cx + 0.32, 5.12, 0.55, 0.045, fill_color=PURPLE,
                 shape=MSO_SHAPE.RECTANGLE)

    add_line(s, M, 6.12, W - M, 6.12, WHITE, 0.6, alpha=16)
    add_text(s, M, 6.3, 11.2, 0.3,
             "The goal is not more features. It is fewer ways to lose money.",
             16, WHITE, bold=True, font=HEAD)

    page_num(s, 13)
    notes(s, "Keep the horizon honest: these are directions, labelled as such. Ambition as subtraction.")
    return s


# --------------------------------------------------------------------------
# 14 - Closing
# --------------------------------------------------------------------------
def s14_close(prs):
    s = new_slide(prs, 0)
    add_text(s, M, 1.2, 6.0, 0.26, "THANK YOU", 10, LAVENDER, bold=True,
             font=HEAD, spacing=280)
    add_text(s, M, 1.55, 7.4, 1.55,
             "The last line of defence\nshouldn't be the only one.",
             40, WHITE, bold=True, font=HEAD, line_spacing=1.0)
    add_rect(s, M, 3.55, 1.1, 0.045, fill_color=PURPLE, shape=MSO_SHAPE.RECTANGLE)
    add_rich(s, M - 0.04, 3.8, 6.0, 0.45,
             [("Wallet", WHITE, True), ("Guard", LAVENDER, True)], size=24, font=HEAD)
    add_text(s, M, 4.32, 6.6, 0.26,
             "Self-custody  ·  local-first  ·  post-quantum ready", 11.5, MUTED)

    add_line(s, M, 5.7, 11.0, 5.7, WHITE, 0.6, alpha=16)
    add_text(s, M, 5.9, 8.6, 0.26,
             "HackZ'26  ·  CSEA-CEG  ·  Anna University  ·  Chennai", 11.5, SOFT,
             font=HEAD)
    add_text(s, M, 6.25, 8.6, 0.26, "FinTech, Fraud & Financial Security", 10.5, MUTED)
    add_text(s, M, 6.60, 8.6, 0.26, "Team Member 1  ·  2  ·  3  ·  4", 10.5,
             MUTED, align=PP_ALIGN.RIGHT)

    notes(s, "Close by returning to the opening image. The line is the thesis: the guard should not be the only defence, but it should be the one that never blinks.")
    return s


# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------
def build():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    prs.core_properties.title = "WalletGuard - Visual Storyteller Deck"
    prs.core_properties.author = "Visual Storyteller"
    prs.core_properties.subject = "HackZ'26 - FinTech, Fraud & Financial Security"

    s01_title(prs)
    s02_stakes(prs)
    s03_why(prs)
    s04_guard(prs)
    s05_flow(prs)
    s06_rules(prs)
    s07_panic(prs)
    s08_audit(prs)
    s09_choke(prs)
    s10_pq(prs)
    s11_mock(prs)
    s12_proof(prs)
    s13_future(prs)
    s14_close(prs)

    out = Path("/home/living_paradox/walletguard/presentations/Visual_Storyteller_WalletGuard_Deck.pptx")
    out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(out)
    add_morph_transitions(out)
    print(f"saved {out} ({len(prs.slides)} slides) with morph transitions")


if __name__ == "__main__":
    build()
