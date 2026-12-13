#!/usr/bin/env python3
"""Generate the WalletGuard brand-platform deck (brand guardian perspective).

Visual theme: 3D Glass (near-black canvas, violet glass, iridescent shards,
geometric sans-serif), matching
presentations/reference/Black and Purple Modern 3D Glass Pitch Deck Presentation.pptx

Output: presentations/Brand_Guardian_WalletGuard_Deck.pptx
"""
import io
import os
import sys
import zipfile

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

# ---------------------------------------------------------------- brand tokens
BG = RGBColor(0x05, 0x03, 0x09)          # near-black, violet-leaning
VOID = RGBColor(0x00, 0x00, 0x00)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
VIOLET = RGBColor(0x69, 0x5C, 0xFF)
VIOLET_LT = RGBColor(0x88, 0x7D, 0xFF)
VIOLET_DK = RGBColor(0x5C, 0x2A, 0xD9)
LILAC = RGBColor(0xC6, 0xB2, 0xFF)
MUTED = RGBColor(0xA9, 0xA3, 0xC2)
DIM = RGBColor(0x6F, 0x68, 0x90)
BODY_TXT = RGBColor(0xDD, 0xD8, 0xEE)
GLASS_LINE = RGBColor(0x8B, 0x82, 0xB8)

DISPLAY = "Inter Medium"
BODY = "Source Sans 3 Light"
STRONG = "Inter"

SW, SH = 13.333, 7.5
M = 0.65
CW = SW - 2 * M
TOTAL = 13

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "presentations", "Brand_Guardian_WalletGuard_Deck.pptx")
TEMPLATE = os.path.join(ROOT, "presentations", "reference",
                        "Black and Purple Modern 3D Glass Pitch Deck Presentation.pptx")

# template shard art (aspect ratios measured from the reference media)
_SHARDS = {"image1.png": 1.0005, "image2.png": 1.1029,
           "image15.png": 1.0, "image17.png": 1.0756}
_shard_cache = {}

# ------------------------------------------------------------------- utilities
NS = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def bg(slide, color=BG):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(SW), Inches(SH))
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def rect(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE, line_w=0.75):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(line_w)
    shp.shadow.inherit = False
    return shp


def set_fill_gradient(shp, stops, angle=90):
    """stops: [(pos 0-100, 'RRGGBB', alpha 0-100), ...]"""
    spPr = shp._element.spPr
    for tag in ("a:noFill", "a:solidFill", "a:gradFill", "a:blipFill", "a:pattFill", "a:grpFill"):
        for el in spPr.findall(qn(tag)):
            spPr.remove(el)
    gs = "".join(
        f'<a:gs pos="{int(pos * 1000)}"><a:srgbClr val="{color}"><a:alpha val="{int(alpha * 1000)}"/></a:srgbClr></a:gs>'
        for pos, color, alpha in stops)
    frag = parse_xml(f'<a:gradFill {NS} rotWithShape="1"><a:gsLst>{gs}</a:gsLst>'
                     f'<a:lin ang="{int(angle * 60000)}" scaled="0"/></a:gradFill>')
    ln = spPr.find(qn("a:ln"))
    if ln is not None:
        ln.addprevious(frag)
    else:
        spPr.append(frag)


def set_line_alpha(shp, color=GLASS_LINE, alpha=45, width=0.75):
    shp.line.color.rgb = color
    shp.line.width = Pt(width)
    ln = shp.line._get_or_add_ln()
    sf = ln.find(qn("a:solidFill"))
    if sf is None:
        return
    srgb = sf.find(qn("a:srgbClr"))
    if srgb is None:
        return
    srgb.append(parse_xml(f'<a:alpha {NS} val="{int(alpha * 1000)}"/>'))


def style_run(run, size, color, bold=False, italic=False, font=BODY, spacing=None):
    f = run.font
    f.name = font
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.color.rgb = color
    if spacing is not None:
        run._r.get_or_add_rPr().set("spc", str(spacing))


def text(slide, x, y, w, h, value, size=13, color=WHITE, bold=False, font=BODY,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, italic=False, spacing=None,
         line_spacing=None):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, line in enumerate(value.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if line_spacing is not None:
            p.line_spacing = line_spacing
        r = p.add_run()
        r.text = line
        style_run(r, size, color, bold, italic, font, spacing)
    return box


def shape_text(shp, value, size=11, color=WHITE, bold=False, font=BODY,
               align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, spacing=None):
    tf = shp.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = value
    style_run(r, size, color, bold, font=font, spacing=spacing)
    return shp


# ------------------------------------------------------------------ 3D glass
def template_image(name):
    if name not in _shard_cache:
        with zipfile.ZipFile(TEMPLATE) as z:
            _shard_cache[name] = z.read("ppt/media/" + name)
    return io.BytesIO(_shard_cache[name])


def shard(slide, name, x, y, w, alpha=100):
    h = w / _SHARDS[name]
    pic = slide.shapes.add_picture(template_image(name), Inches(x), Inches(y),
                                  Inches(w), Inches(h))
    if alpha < 100:
        blip = pic._element.blipFill.blip
        blip.append(parse_xml(f'<a:alphaModFix {NS} amt="{int(alpha * 1000)}"/>'))
    return pic


def stage(slide, variant="content"):
    """Near-black stage + iridescent shards, matching the reference art."""
    bg(slide)
    if variant == "cover":
        shard(slide, "image1.png", -0.5, -5.5, 12.0, alpha=22)
        shard(slide, "image2.png", 8.35, 0.3, 7.2, alpha=90)
    elif variant == "feature":
        shard(slide, "image15.png", 6.8, -5.0, 12.0, alpha=28)
        shard(slide, "image2.png", 11.4, -2.2, 5.6, alpha=45)
    elif variant == "closing":
        shard(slide, "image1.png", 2.0, -5.2, 12.5, alpha=35)
        shard(slide, "image17.png", 10.2, 1.0, 5.6, alpha=65)
    else:  # content
        shard(slide, "image15.png", 9.0, -5.2, 11.5, alpha=18)
        shard(slide, "image17.png", 11.55, -2.1, 5.0, alpha=40)


def glass(slide, x, y, w, h, tone="dark", radius=0.045):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y),
                                Inches(w), Inches(h))
    try:
        shp.adjustments[0] = radius
    except (IndexError, ValueError):
        pass
    if tone == "violet":
        set_fill_gradient(shp, [(0, "887DFF", 20), (100, "050309", 34)])
        set_line_alpha(shp, VIOLET_LT, 55, 0.9)
    elif tone == "deep":
        set_fill_gradient(shp, [(0, "5C2AD9", 26), (100, "050309", 30)])
        set_line_alpha(shp, VIOLET, 50, 0.9)
    else:
        set_fill_gradient(shp, [(0, "FFFFFF", 8), (100, "000000", 26)])
        set_line_alpha(shp, GLASS_LINE, 42, 0.75)
    shp.shadow.inherit = False
    return shp


def mark(slide, x, y, size):
    """Small hexagonal guard mark: violet glass with a keyhole cut-out."""
    hexa = rect(slide, x, y, size, size, VIOLET, shape=MSO_SHAPE.HEXAGON)
    set_fill_gradient(hexa, [(0, "887DFF", 95), (100, "5C2AD9", 95)], angle=45)
    set_line_alpha(hexa, WHITE, 30, 0.6)
    rect(slide, x + size * 0.375, y + size * 0.235, size * 0.25, size * 0.25,
         BG, shape=MSO_SHAPE.OVAL)
    rect(slide, x + size * 0.435, y + size * 0.415, size * 0.13, size * 0.29,
         BG, shape=MSO_SHAPE.ROUNDED_RECTANGLE)


def header(slide, eyebrow, title, lede=None):
    mark(slide, M, 0.42, 0.28)
    text(slide, M + 0.4, 0.445, 4.2, 0.3, "WalletGuard", 10, WHITE, font=STRONG,
         spacing=40)
    text(slide, 7.0, 0.455, CW - 6.35, 0.28, eyebrow.upper(), 8.5, LILAC,
         font=STRONG, align=PP_ALIGN.RIGHT, spacing=220)
    text(slide, M, 0.86, CW, 0.95, title, 29, WHITE, font=DISPLAY, line_spacing=0.96)
    if lede:
        text(slide, M, 1.86, CW - 1.1, 0.5, lede, 12.5, MUTED, line_spacing=1.08)


def footer(slide, n):
    text(slide, SW - M - 1.5, 6.98, 1.5, 0.28, f"{n:02d}/{TOTAL:02d}", 10, MUTED,
         font=STRONG, bold=True, align=PP_ALIGN.RIGHT, spacing=40)


def label(slide, x, y, value, color=VIOLET_LT, w=4.0):
    text(slide, x, y, w, 0.24, value.upper(), 8, color, font=STRONG, spacing=180)


def pill(slide, x, y, w, h, value, tone="dark", color=BODY_TXT, size=10):
    shp = glass(slide, x, y, w, h, tone=tone, radius=0.5)
    shape_text(shp, value, size=size, color=color, font=BODY)
    return shp


# ---------------------------------------------------------------------- slides
def slide_cover(prs):
    s = blank(prs)
    stage(s, "cover")
    mark(s, M, 1.05, 0.58)
    text(s, M, 1.9, 8.0, 0.3, "BRAND PLATFORM", 9.5, LILAC, font=STRONG, spacing=260)
    text(s, M, 2.16, 10.0, 1.2, "WalletGuard", 58, WHITE, font=DISPLAY)
    text(s, M, 3.34, 8.0, 0.95, "The guard Bitcoin users trust before the signature.",
         21, BODY_TXT, line_spacing=1.08)
    rect(s, M, 4.6, 1.1, 0.035, VIOLET)
    text(s, M, 4.8, 9.2, 0.35,
         "A local-first Bitcoin transaction guard · self-custody wallet · 127.0.0.1:8091",
         10, MUTED)
    rect(s, M, 6.38, CW, 0.008, WHITE)
    text(s, M, 6.58, 4.0, 0.6, "HackZ'26 · CSEA-CEG\nAnna University, Chennai", 9,
         MUTED, line_spacing=1.18)
    text(s, 5.0, 6.58, 4.0, 0.6, "Track: FinTech, Fraud &\nFinancial Security", 9,
         MUTED, line_spacing=1.18)
    text(s, 9.0, 6.58, 3.68, 0.6,
         "Team: Member 1–4\nAnna University affiliated college", 8.5, MUTED,
         align=PP_ALIGN.RIGHT, line_spacing=1.18)


def slide_insight(prs, n):
    s = blank(prs)
    stage(s)
    header(s, "The insight",
           "A signature is irreversible. Confidence shouldn't be blind.",
           "Bitcoin has no chargeback. The moment before signing is where trust is won or lost.")
    cards = [
        ("01 · Irreversible", "One signature is final.",
         "Bitcoin payments cannot be reversed. A mistaken or malicious send is gone."),
        ("02 · Silent", "Attacks don't announce themselves.",
         "A swapped clipboard address or a risky sighash flag looks ordinary at signing speed."),
        ("03 · Unaccounted", "No trail, no story.",
         "Without a tamper-evident log, a suspicious event cannot be reconstructed later."),
    ]
    w, gap, y, h = 3.85, 0.24, 2.55, 2.45
    for i, (lab, title, body) in enumerate(cards):
        x = M + i * (w + gap)
        glass(s, x, y, w, h)
        rect(s, x + 0.3, y + 0.28, 0.18, 0.03, VIOLET)
        text(s, x + 0.3, y + 0.46, w - 0.6, 0.25, lab.upper(), 8, LILAC,
             font=STRONG, spacing=160)
        text(s, x + 0.3, y + 0.78, w - 0.6, 0.7, title, 15.5, WHITE, font=DISPLAY,
             line_spacing=0.99)
        text(s, x + 0.3, y + 1.5, w - 0.6, 0.8, body, 10, MUTED, line_spacing=1.1)
    band = glass(s, M, 5.38, CW, 1.02, tone="violet")
    rect(s, M, 5.38, 0.05, 1.02, VIOLET)
    text(s, M + 0.42, 5.56, CW - 0.8, 0.7,
         "The opportunity: make the moment before signing the most protected moment in the product.",
         14.5, WHITE, font=DISPLAY)
    footer(s, n)


def slide_foundation(prs, n):
    s = blank(prs)
    stage(s)
    header(s, "Foundation",
           "A brand built around one job: stand between intent and signature.",
           "Purpose, vision, mission and values in one page.")
    blocks = [
        ("Purpose", "Make self-custody feel protected, not perilous.", 16.5),
        ("Vision", "A wallet where every signature earns a second look.", 16.5),
        ("Mission", "Guard every transaction locally, explain it plainly, and freeze what looks wrong.", 14.5),
    ]
    y = 2.55
    for lab, body, size in blocks:
        label(s, M, y, lab)
        text(s, M, y + 0.3, 5.55, 0.85, body, size, WHITE, font=DISPLAY,
             line_spacing=1.0)
        y += 1.38
    glass(s, 6.55, 2.55, 6.13, 4.12, tone="deep")
    label(s, 6.95, 2.85, "Values", w=3.0)
    values = [
        ("01", "Vigilance", "Check before trust."),
        ("02", "Honesty", "State the limits, not just the wins."),
        ("03", "Sovereignty", "Local-first. Your keys, your machine."),
        ("04", "Restraint", "Freeze first. Explain after."),
    ]
    vy = 3.32
    for num, name, line in values:
        text(s, 6.95, vy, 0.4, 0.3, num, 8.5, LILAC, font=STRONG, spacing=80)
        text(s, 7.4, vy - 0.04, 4.8, 0.3, name, 13, WHITE, font=DISPLAY)
        text(s, 7.4, vy + 0.28, 4.8, 0.3, line, 9.5, MUTED)
        vy += 0.8
    footer(s, n)


def slide_promise(prs, n):
    s = blank(prs)
    stage(s)
    header(s, "Promise", "Calm authority, not alarm.",
           "What the brand commits to, and how it behaves in the room.")
    glass(s, M, 2.55, CW, 1.22, tone="violet")
    rect(s, M, 2.55, 0.05, 1.22, VIOLET)
    label(s, M + 0.36, 2.72, "Brand promise")
    text(s, M + 0.36, 3.0, CW - 0.8, 0.55,
         "Nothing gets signed without a second look.", 22, WHITE, font=DISPLAY)
    traits = [
        ("Watchful", "Notices what the user can't."),
        ("Composed", "Never panics the user."),
        ("Plain-spoken", "Explains risk in ordinary words."),
        ("Principled", "Same rules for everyone, including us."),
    ]
    w, gap, y, h = 2.86, 0.2, 4.05, 1.3
    for i, (name, line) in enumerate(traits):
        x = M + i * (w + gap)
        glass(s, x, y, w, h)
        text(s, x + 0.22, y + 0.22, w - 0.44, 0.3, name, 12.5, WHITE, font=DISPLAY)
        text(s, x + 0.22, y + 0.6, w - 0.44, 0.55, line, 9, MUTED, line_spacing=1.08)
    label(s, M, 5.62, "Tone")
    tones = ["Serious, not fearful", "Technical, not cryptic", "Confident, not absolute"]
    pw = (CW - 2 * 0.2) / 3
    for i, tone in enumerate(tones):
        pill(s, M + i * (pw + 0.2), 5.9, pw, 0.5, tone, size=10.5, color=WHITE)
    footer(s, n)


def slide_positioning(prs, n):
    s = blank(prs)
    stage(s)
    header(s, "Positioning",
           "The wallet that guards the signature, not just the screen.",
           "Positioning is a promise about where the product stands.")
    glass(s, M, 2.55, 7.55, 2.35)
    label(s, M + 0.3, 2.75, "Positioning statement")
    text(s, M + 0.3, 3.05, 6.95, 1.65,
         "For Bitcoin self-custodians who want to stay in control, WalletGuard is a "
         "local-first payment wallet with a built-in guard that inspects every transaction "
         "before signing, explains the risk in plain language, and locks down when something is wrong.",
         12.5, BODY_TXT, line_spacing=1.16)
    glass(s, 8.45, 2.55, 4.23, 1.1)
    label(s, 8.7, 2.72, "Category", w=3.5)
    text(s, 8.7, 2.98, 3.75, 0.55, "Self-custody Bitcoin wallet with a signing guard.",
         10, WHITE, font=STRONG)
    glass(s, 8.45, 3.8, 4.23, 1.1)
    label(s, 8.7, 3.97, "Differentiator", w=3.5)
    text(s, 8.7, 4.23, 3.75, 0.55, "Authority at the signing choke point.", 10,
         WHITE, font=STRONG)
    glass(s, M, 5.15, 5.9, 1.35)
    label(s, M + 0.28, 5.33, "We are", w=3.0)
    text(s, M + 0.28, 5.6, 5.3, 0.75,
         "A payment wallet with a guard built in. Local-first, deterministic, auditable.",
         10, BODY_TXT, line_spacing=1.1)
    glass(s, 6.78, 5.15, 5.9, 1.35, tone="deep")
    label(s, 7.06, 5.33, "We are not", w=3.0)
    text(s, 7.06, 5.6, 5.3, 0.75,
         "A hardware wallet, an exchange, or a scanner that only gives advice.",
         10, BODY_TXT, line_spacing=1.1)
    footer(s, n)


def slide_guard(prs, n):
    s = blank(prs)
    stage(s, "feature")
    header(s, "Identity", "\u201cGuard\u201d is a role, not a mascot.",
           "Five verbs define the brand and the product at the same time.")
    steps = [
        ("01", "Inspect", "21 deterministic rules: 18 core, 3 post-quantum."),
        ("02", "Explain", "Findings in plain language, not raw flags."),
        ("03", "Decide", "The verdict is the maximum severity."),
        ("04", "Freeze", "A 24-hour panic lock on critical findings."),
        ("05", "Record", "A hash-chained, tamper-evident audit log."),
    ]
    w, gap, y = 2.2, 0.2575, 2.55
    for i, (num, name, body) in enumerate(steps):
        x = M + i * (w + gap)
        if i:
            rect(s, x - gap / 2, y, 0.006, 2.55, WHITE)
            vline = s.shapes[-1]
            vline.fill._xPr.solidFill.srgbClr.append(
                parse_xml(f'<a:alpha {NS} val="14000"/>'))
        rect(s, x, y, 0.34, 0.03, VIOLET)
        text(s, x, y + 0.16, 0.6, 0.24, num, 8.5, LILAC, font=STRONG, spacing=100)
        text(s, x, y + 0.42, w, 0.38, name, 17, WHITE, font=DISPLAY)
        text(s, x, y + 0.92, w - 0.1, 1.3, body, 9.5, MUTED, line_spacing=1.12)
    glass(s, M, 5.55, CW, 0.98, tone="violet")
    rect(s, M, 5.55, 0.05, 0.98, VIOLET)
    text(s, M + 0.36, 5.72, CW - 0.7, 0.35,
         "The guard is the choke point: wallet/sign.py is the only path to a signature.",
         12.5, WHITE, font=DISPLAY)
    text(s, M + 0.36, 6.12, CW - 0.7, 0.25,
         "Capability-gated · single-use nonce · replay-proof · mainnet hard-refused", 8.5, MUTED)
    footer(s, n)


def slide_audience(prs, n):
    s = blank(prs)
    stage(s)
    header(s, "Audience", "For the people who hold their own keys.",
           "Three audiences, one reason to trust.")
    cards = [
        ("Self-custody holders",
         "They carry the responsibility of their keys. They want backup at the moment of signing, not a lecture afterwards."),
        ("Security-minded builders",
         "They read the architecture: local-first, stdlib-first, offline, zero API keys."),
        ("HackZ'26 judges & peers",
         "FinTech, Fraud & Financial Security: a real-world problem where security is a component, not the whole story."),
    ]
    w, gap, y, h = 3.85, 0.24, 2.55, 2.5
    for i, (name, body) in enumerate(cards):
        x = M + i * (w + gap)
        glass(s, x, y, w, h)
        rect(s, x + 0.3, y + 0.3, 0.32, 0.03, VIOLET)
        text(s, x + 0.3, y + 0.52, w - 0.6, 0.5, name, 14, WHITE, font=DISPLAY,
             line_spacing=0.98)
        text(s, x + 0.3, y + 1.12, w - 0.6, 1.1, body, 10, MUTED, line_spacing=1.1)
    label(s, M, 5.4, "Occasions we design for")
    occasions = ["First send", "New recipient", "Suspicious change", "After the alert"]
    pw = (CW - 3 * 0.2) / 4
    for i, occ in enumerate(occasions):
        pill(s, M + i * (pw + 0.2), 5.7, pw, 0.5, occ, size=10, color=WHITE)
    footer(s, n)


def slide_voice(prs, n):
    s = blank(prs)
    stage(s)
    header(s, "Voice", "Say it plainly. Never oversell the guard.",
           "Voice is how a brand keeps its promise in public.")
    principles = [
        ("Plain-spoken", "Ordinary words for real risk."),
        ("Composed", "No fear, no hype, no blame."),
        ("Specific", "Name the rule, the finding, the action."),
        ("Candid", "State the limits as clearly as the wins."),
    ]
    label(s, M, 2.55, "Voice principles")
    y = 2.9
    for name, line in principles:
        rect(s, M, y + 0.12, 0.07, 0.07, VIOLET, shape=MSO_SHAPE.OVAL)
        text(s, M + 0.24, y, 1.65, 0.3, name, 11.5, WHITE, font=DISPLAY)
        text(s, M + 1.95, y + 0.02, 3.6, 0.3, line, 9.5, MUTED)
        y += 0.72
    glass(s, 6.75, 2.55, 5.93, 3.05)
    label(s, 7.03, 2.74, "We say", w=2.5)
    says = ["This is a brake, not a vault.",
            "Local-first. Zero API keys.",
            "Here is what the rule found."]
    sy = 3.04
    for line in says:
        text(s, 7.03, sy, 0.25, 0.3, "+", 11, VIOLET_LT, font=STRONG)
        text(s, 7.32, sy, 5.0, 0.3, line, 10, BODY_TXT)
        sy += 0.36
    rect(s, 7.03, 4.28, 5.35, 0.008, WHITE)
    label(s, 7.03, 4.44, "We don't say", w=2.5, color=MUTED)
    donts = ["Unhackable.", "Trust us.", "Set it and forget it."]
    dy = 4.74
    for line in donts:
        text(s, 7.03, dy, 0.25, 0.3, "–", 11, DIM, font=STRONG)
        text(s, 7.32, dy, 5.0, 0.3, line, 10, MUTED)
        dy += 0.3
    glass(s, M, 5.75, CW, 0.9, tone="violet")
    rect(s, M, 5.75, 0.05, 0.9, VIOLET)
    text(s, M + 0.36, 5.9, 7.6, 0.3, "Every signature passes the guard.", 16, WHITE,
         font=DISPLAY)
    text(s, M + 0.36, 6.26, CW - 0.7, 0.25,
         "One-liner: your wallet, with a bodyguard that never sleeps and can't be sweet-talked.",
         8, MUTED)
    footer(s, n)


def slide_visual(prs, n):
    s = blank(prs)
    stage(s)
    header(s, "Visual identity", "One palette, one grid, one signal.",
           "The system is quiet on purpose: the guard should feel composed.")
    swatches = [
        ("Void", "050309", BG), ("Deep", "5C2AD9", VIOLET_DK), ("Violet", "695CFF", VIOLET),
        ("Lilac", "C6B2FF", LILAC), ("White", "FFFFFF", WHITE),
    ]
    w, gap, y = 2.25, 0.195, 2.55
    for i, (name, hexv, color) in enumerate(swatches):
        x = M + i * (w + gap)
        rect(s, x, y, w, 0.95, color, line=GLASS_LINE if color in (BG, WHITE) else None,
             line_w=0.5)
        text(s, x, y + 1.06, w, 0.25, name, 9.5, WHITE, font=STRONG)
        text(s, x, y + 1.3, w, 0.25, "#" + hexv, 8, MUTED, spacing=60)
    glass(s, M, 4.45, 6.0, 2.2)
    label(s, M + 0.3, 4.64, "Typography")
    text(s, M + 0.3, 4.94, 3.3, 0.4, "Inter Medium", 19, WHITE, font=DISPLAY)
    text(s, M + 0.3, 5.32, 3.0, 0.25, "Display & headlines", 8.5, MUTED)
    text(s, M + 0.3, 5.64, 3.3, 0.4, "Source Sans 3 Light", 14, WHITE, font=DISPLAY)
    text(s, M + 0.3, 5.96, 3.0, 0.25, "Body & data", 8.5, MUTED)
    text(s, M + 3.7, 4.98, 2.0, 1.2,
         "One hierarchy:\neyebrow → headline\n→ lede → body.", 9.5, MUTED,
         line_spacing=1.2)
    glass(s, 6.85, 4.45, 5.83, 2.2, tone="deep")
    mark(s, 7.13, 4.7, 0.38)
    text(s, 7.63, 4.74, 3.5, 0.35, "WalletGuard", 16, WHITE, font=DISPLAY)
    rules = [
        "Violet is the signal: attention, never alarm.",
        "Black is the stage; glass is the surface.",
        "Margins are composure. Never crowd the guard.",
    ]
    ry = 5.28
    for rule in rules:
        text(s, 7.13, ry, 0.2, 0.25, "·", 12, VIOLET_LT, font=STRONG)
        text(s, 7.38, ry, 5.0, 0.25, rule, 9, MUTED)
        ry += 0.38
    footer(s, n)


def slide_differentiation(prs, n):
    s = blank(prs)
    stage(s)
    header(s, "Differentiation", "Not another wallet. Not another scanner.",
           "We compete on the moment of signature.")
    cols = [(M, 2.05, "Approach"), (2.7, 2.35, "What it does well"),
            (5.05, 3.35, "What it typically leaves open"),
            (8.4, 4.28, "WalletGuard's answer")]
    hy = 2.55
    top = glass(s, M, hy, CW, 0.44, tone="deep", radius=0.12)
    for x, w, name in cols:
        text(s, x + 0.16, hy + 0.13, w - 0.2, 0.22, name.upper(), 7.5,
             LILAC if name == "Approach" else WHITE, font=STRONG, spacing=110)
    rows = [
        ("Hot wallet", "Speed and convenience", "A swapped address looks like any other",
         "Inspect before signing"),
        ("Hardware wallet", "Keys stay on the device",
         "What it signs is only as good as what it is shown",
         "Deterministic checks above the primitive"),
        ("Threat scanner", "Malware and URL signals", "No authority over the signature",
         "The guard is the choke point"),
        ("Custodial service", "Recovery and support", "Not self-custody at all",
         "Your keys, your machine"),
    ]
    ry, rh = hy + 0.44, 0.78
    for i, row in enumerate(rows):
        rect(s, M, ry, CW, rh, WHITE if i % 2 == 0 else None, shape=MSO_SHAPE.RECTANGLE)
        if i % 2 == 0:
            s.shapes[-1].fill._xPr.solidFill.srgbClr.append(
                parse_xml(f'<a:alpha {NS} val="4000"/>'))
        for (x, w, _), value in zip(cols, row):
            color = WHITE if x == M else (LILAC if x == 8.4 else BODY_TXT)
            text(s, x + 0.16, ry + 0.24, w - 0.26, rh - 0.3, value, 9.5,
                 color, font=STRONG if x == M else BODY, line_spacing=1.02)
        ry += rh
    text(s, M, 6.3, CW, 0.35,
         "The difference is not custody or speed. It is the guard at the choke point.",
         13, WHITE, font=DISPLAY)
    footer(s, n)


def slide_evidence(prs, n):
    s = blank(prs)
    stage(s)
    header(s, "Evidence", "Brand claims backed by tests, not adjectives.",
           "Every promise on the previous slides has a product fact behind it.")
    stats = [
        ("21", "Rules", "18 core (WG-001…018) + 3 post-quantum (WG-019…021)"),
        ("169/169", "Tests passing", "Across 18 test files"),
        ("8", "Attack scenarios", "clean · new_recipient · clipboard_swap · tamper_change · debugger_attach · preload_inject · rapid_sign · injection"),
        ("24 h", "Panic lock", "On critical findings; early clearance needs a recovery code, a reason and a 15-minute cool-down"),
        ("0", "API keys", "Offline, stdlib-first; local server on 127.0.0.1:8091"),
        ("3", "Web pages", "Dashboard · Live Simulator · Wallet"),
    ]
    w, h, gx, gy = 3.85, 1.5, 0.24, 0.18
    for i, (num, lab, body) in enumerate(stats):
        x = M + (i % 3) * (w + gx)
        y = 2.55 + (i // 3) * (h + gy)
        glass(s, x, y, w, h)
        text(s, x + 0.26, y + 0.14, 1.8, 0.5, num, 23, WHITE, font=DISPLAY)
        text(s, x + 0.26, y + 0.6, w - 0.5, 0.22, lab.upper(), 7.5, LILAC,
             font=STRONG, spacing=140)
        text(s, x + 0.26, y + 0.83, w - 0.5, 0.55, body, 8, MUTED, line_spacing=1.05)
    text(s, M, 6.15, CW, 0.55,
         "Post-quantum witness: Winternitz OTS (w=8, SHA-256, 34 chains, 1088-byte public key and signature), "
         "mapped to the NIST hash-based family SLH-DSA (FIPS 205); ML-KEM (FIPS 203) and ML-DSA (FIPS 204) "
         "are the other standardized families.",
         8, DIM, line_spacing=1.12)
    footer(s, n)


def slide_protection(prs, n):
    s = blank(prs)
    stage(s)
    header(s, "Protection", "Keep the brand as honest as the code.",
           "Guardrails for every future touchpoint.")
    glass(s, M, 2.55, 5.9, 3.05)
    label(s, M + 0.3, 2.75, "Always")
    always = [
        "Lead with the moment of signing.",
        "Show the evidence behind the claim.",
        "State the limits as plainly as the wins.",
        "Keep violet for attention, never alarm.",
    ]
    ay = 3.1
    for item in always:
        rect(s, M + 0.3, ay + 0.1, 0.07, 0.07, VIOLET, shape=MSO_SHAPE.OVAL)
        text(s, M + 0.55, ay, 4.9, 0.3, item, 10, BODY_TXT)
        ay += 0.55
    glass(s, 6.78, 2.55, 5.9, 3.05, tone="deep")
    label(s, 7.08, 2.75, "Never")
    never = [
        "Promise invulnerability.",
        "Imply that we hold the funds.",
        "Shame the user for a mistake.",
        "Call it a vault.",
    ]
    ny = 3.1
    for item in never:
        rect(s, 7.08, ny + 0.1, 0.07, 0.07, LILAC, shape=MSO_SHAPE.OVAL)
        text(s, 7.33, ny, 4.9, 0.3, item, 10, BODY_TXT)
        ny += 0.55
    label(s, M, 5.95, "Protection plan")
    plans = ["Name & trademark usage", "Asset library & lockups", "Touchpoint audit"]
    pw = (CW - 2 * 0.2) / 3
    for i, plan in enumerate(plans):
        pill(s, M + i * (pw + 0.2), 6.25, pw, 0.45, plan, size=9.5, color=WHITE)
    footer(s, n)


def slide_closing(prs, n):
    s = blank(prs)
    stage(s, "closing")
    mark(s, M, 1.05, 0.55)
    text(s, M, 1.85, 8.0, 0.3, "THANK YOU", 9.5, LILAC, font=STRONG, spacing=260)
    text(s, M, 2.2, 9.2, 1.4, "Every signature\npasses the guard.", 40, WHITE,
         font=DISPLAY, line_spacing=0.98)
    rect(s, M, 4.0, 1.1, 0.035, VIOLET)
    text(s, M, 4.2, 8.4, 0.35, "WalletGuard is a local-first Bitcoin transaction guard.",
         12, MUTED)
    rect(s, M, 5.5, CW, 0.008, WHITE)
    metas = [
        ("Team", "Member 1 · Member 2 · Member 3 · Member 4\nAnna University affiliated college"),
        ("Event", "HackZ'26 · CSEA-CEG\nAnna University, Chennai"),
        ("Track", "FinTech, Fraud & Financial Security\nDemo: 127.0.0.1:8091"),
    ]
    for i, (lab, body_) in enumerate(metas):
        x = M + i * 4.1
        text(s, x, 5.72, 3.4, 0.22, lab.upper(), 7.5, LILAC, font=STRONG, spacing=160)
        text(s, x, 5.98, 3.75, 0.65, body_, 9, MUTED, line_spacing=1.18)


# ------------------------------------------------------------------------ main
def build():
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)
    slide_cover(prs)               # 1
    slide_insight(prs, 2)          # 2
    slide_foundation(prs, 3)       # 3
    slide_promise(prs, 4)          # 4
    slide_positioning(prs, 5)      # 5
    slide_guard(prs, 6)            # 6
    slide_audience(prs, 7)         # 7
    slide_voice(prs, 8)            # 8
    slide_visual(prs, 9)           # 9
    slide_differentiation(prs, 10) # 10
    slide_evidence(prs, 11)        # 11
    slide_protection(prs, 12)      # 12
    slide_closing(prs, 13)         # 13
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    prs.save(OUT)
    return OUT


if __name__ == "__main__":
    path = build()
    print(path)
    sys.exit(0)
