#!/usr/bin/env python3
"""
WalletGuard UI/UX deck generator (UI Designer).
Builds a 13-slide product/UX deck on the 3D Glass template:
black canvas, iridescent glass shards, violet accents, Inter / Source Sans.

The template file is only read; output goes to
/home/living_paradox/walletguard/presentations/UI_Designer_WalletGuard_Deck.pptx
"""

import zipfile
from xml.etree import ElementTree as ET

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement

# ── Paths ────────────────────────────────────────────────────────────────
BASE = "/home/living_paradox/walletguard/presentations"
TEMPLATE = (BASE + "/reference/"
            "Black and Purple Modern 3D Glass Pitch Deck Presentation.pptx")
OUT = BASE + "/UI_Designer_WalletGuard_Deck.pptx"

# ── Design tokens (sampled from the 3D Glass template) ──────────────────
TOK = {
    "bg":      "000000",
    "ink":     "FFFFFF",
    "ink2":    "C6B2FF",   # template light violet
    "ink3":    "887DFF",   # template violet
    "purple":  "887DFF",   # template violet (light stop)
    "violet":  "685AE5",   # template violet (deep stop)
    "iris":    "695CFF",
    "indigo":  "5C2AD9",
    "grey":    "5D5D5D",
    "blue":    "C6B2FF",
    "green":   "FFFFFF",
    "amber":   "C6B2FF",
    "red":     "887DFF",
    "white":   "FFFFFF",
}

# Canvas is the template's 20 x 11.25 in. The layout below is authored on a
# 13.333 x 7.5 grid and scaled by 1.5, so every proportion matches the deck.
SCALE = 1.5
W, H = 13.333, 7.5
M = 1.12 / SCALE          # template's 1.12 in margin
GUT = 1 / 9
COL = (W - 2 * M - 11 * GUT) / 12
TOTAL = 13

FONT_UI = "Inter"
FONT_BODY = "Source Sans 3"

T_DISPLAY, T_H1, T_H2, T_H3 = 46, 33, 18, 14
T_BODY, T_SMALL, T_MICRO = 12, 10.5, 9


# ── Low-level helpers ────────────────────────────────────────────────────
def rgb(h):
    return RGBColor.from_string(h)


def E(v):
    return Inches(v * SCALE)


def gx(i):
    return M + i * (COL + GUT)


def gw(n):
    return n * COL + (n - 1) * GUT


def _set_alpha(shape, pct, part="fill"):
    spPr = shape._element.spPr
    if part == "fill":
        holder = spPr.find(qn("a:solidFill"))
    else:
        ln = spPr.find(qn("a:ln"))
        holder = ln.find(qn("a:solidFill")) if ln is not None else None
    if holder is None:
        return
    srgb = holder.find(qn("a:srgbClr"))
    if srgb is None:
        return
    for a in srgb.findall(qn("a:alpha")):
        srgb.remove(a)
    alpha = OxmlElement("a:alpha")
    alpha.set("val", str(int(round(pct * 1000))))
    srgb.append(alpha)


def _no_shadow(shape):
    shape.shadow.inherit = False


def _soft_shadow(shape, blur=22, dist=6, alpha=24):
    shape.shadow.inherit = False
    spPr = shape._element.spPr
    eff = spPr.find(qn("a:effectLst"))
    if eff is None:
        eff = OxmlElement("a:effectLst")
        spPr.append(eff)
    outer = OxmlElement("a:outerShdw")
    outer.set("blurRad", str(int(blur * SCALE * 12700)))
    outer.set("dist", str(int(dist * SCALE * 12700)))
    outer.set("dir", "5400000")
    outer.set("algn", "ctr")
    outer.set("rotWithShape", "0")
    clr = OxmlElement("a:srgbClr")
    clr.set("val", "000000")
    a = OxmlElement("a:alpha")
    a.set("val", str(int(alpha * 1000)))
    clr.append(a)
    outer.append(clr)
    eff.append(outer)


def _set_gradient(shape, stops, angle):
    """stops: [(pos, hex, alpha_permille)] · replaces the shape fill."""
    spPr = shape._element.spPr
    for tag in ("a:solidFill", "a:noFill", "a:gradFill", "a:pattFill",
                "a:blipFill"):
        el = spPr.find(qn(tag))
        if el is not None:
            spPr.remove(el)
    grad = OxmlElement("a:gradFill")
    gsLst = OxmlElement("a:gsLst")
    for pos, color, alpha in stops:
        gs = OxmlElement("a:gs")
        gs.set("pos", str(pos))
        clr = OxmlElement("a:srgbClr")
        clr.set("val", color)
        a = OxmlElement("a:alpha")
        a.set("val", str(alpha))
        clr.append(a)
        gs.append(clr)
        gsLst.append(gs)
    lin = OxmlElement("a:lin")
    lin.set("ang", str(angle))
    grad.append(gsLst)
    grad.append(lin)
    ln = spPr.find(qn("a:ln"))
    if ln is not None:
        ln.addprevious(grad)
    else:
        spPr.append(grad)


GLASS_STOPS = [(0, "FFFFFF", 22200), (33333, "000000", 37000),
               (66667, "000000", 36630), (100000, "FFFFFF", 22570)]
PURPLE_STOPS = [(0, "685AE5", 100000), (100000, "887DFF", 100000)]


def rect(slide, x, y, w, h, color, alpha=100, line=None, line_alpha=100,
         radius=None, shadow=False, gradient=None):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(kind, E(x), E(y), E(w), E(h))
    if radius:
        sh.adjustments[0] = min(0.5, radius / min(w, h))
    if gradient:
        _set_gradient(sh, gradient, 2700000)
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = rgb(color)
        if alpha < 100:
            _set_alpha(sh, alpha, "fill")
    if line:
        sh.line.color.rgb = rgb(line)
        sh.line.width = Pt(0.75 * SCALE)
        if line_alpha < 100:
            _set_alpha(sh, line_alpha, "line")
    else:
        sh.line.fill.background()
    if shadow:
        _soft_shadow(sh)
    else:
        _no_shadow(sh)
    return sh


def glass(slide, x, y, w, h, radius=0.16, fill=None, border=None,
          shadow=True):
    """The template's glass material: iridescent gradient, no hard border."""
    return rect(slide, x, y, w, h, TOK["white"], radius=radius,
                shadow=shadow, gradient=GLASS_STOPS)


def text(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, absolute=False):
    box = slide.shapes.add_textbox(E(x), E(y), E(w), E(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    first = True
    for pd in paras:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = pd.get("align", PP_ALIGN.LEFT)
        p.line_spacing = pd.get("line_spacing", 1.0)
        if "space_before" in pd:
            p.space_before = Pt(pd["space_before"])
        if "space_after" in pd:
            p.space_after = Pt(pd["space_after"])
        for rd in pd["runs"]:
            r = p.add_run()
            r.text = rd["t"]
            f = r.font
            size = rd.get("size", T_BODY)
            f.size = Pt(size if absolute else size * SCALE)
            f.bold = rd.get("bold", False)
            f.italic = rd.get("italic", False)
            f.name = rd.get("font", FONT_BODY)
            f.color.rgb = rgb(TOK[rd.get("color", "ink")])
            if rd.get("spc"):
                f._rPr.set("spc", str(rd["spc"]))
    return box


def T(slide, x, y, w, h, s, size=T_BODY, color="ink", bold=False,
      font=None, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, italic=False,
      spc=None, line=1.0):
    return text(slide, x, y, w, h, [{
        "runs": [{"t": s, "size": size, "color": color, "bold": bold,
                  "font": font or FONT_BODY, "italic": italic, "spc": spc}],
        "align": align, "line_spacing": line,
    }], anchor=anchor)


def Tabs(slide, x, y, w, h, s, size=14, color="ink", bold=False,
         font=None, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         italic=False, line=1.0):
    """Absolute text for the 20 x 11.25 template slides (inches / points)."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line
    r = p.add_run()
    r.text = s
    f = r.font
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.name = font or FONT_BODY
    f.color.rgb = rgb(TOK[color])
    return box


def chip(slide, x, y, w, h, label, color, fill=14, border=36, size=T_MICRO,
         bold=True):
    sh = rect(slide, x, y, w, h, color, alpha=fill,
              line=color, line_alpha=border, radius=h / 2)
    tf = sh.text_frame
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.size = Pt(size * SCALE)
    r.font.bold = bold
    r.font.name = FONT_UI
    r.font.color.rgb = rgb(color)
    return sh


def header(slide, eyebrow, title, lead=None):
    T(slide, M, 0.42, 10, 0.24, eyebrow, size=T_MICRO + 0.5,
      color="purple", bold=True, font=FONT_UI, spc=180)
    T(slide, M, 0.66, 11.9, 0.72, title, size=T_H1,
      color="ink", bold=True, font=FONT_UI)
    rule = rect(slide, M, 1.30, 0.52, 0.028, TOK["purple"], alpha=85,
                radius=0.014)
    rule.line.fill.background()
    if lead:
        T(slide, M, 1.44, 10.6, 0.36, lead, size=T_BODY, color="ink2")


def footer(slide, n):
    T(slide, M, 7.10, 6, 0.2, "WalletGuard", size=9, color="ink2",
      font=FONT_UI)
    T(slide, W - M - 1.6, 7.10, 1.6, 0.2, f"{n:02d}/{TOTAL:02d}",
      size=9, color="ink2", font=FONT_UI, align=PP_ALIGN.RIGHT)


# ── Template handling ───────────────────────────────────────────────────
def load_deck():
    prs = Presentation(TEMPLATE)
    # Drop template slides 13 and 14 (0-based 12, 13); keep 15 as closing.
    sldIdLst = prs.slides._sldIdLst
    ids = list(sldIdLst)
    for idx in (13, 12):
        rId = ids[idx].get(qn("r:id"))
        prs.part.drop_rel(rId)
        sldIdLst.remove(ids[idx])
    return prs


def strip_to_shards(slide):
    """Keep only the template's top-level freeform shard artwork."""
    for sh in list(slide.shapes):
        if sh.shape_type != MSO_SHAPE_TYPE.FREEFORM:
            sh._element.getparent().remove(sh._element)


def walk_shapes(shapes):
    for sh in shapes:
        if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from walk_shapes(sh.shapes)
        else:
            yield sh


def replace_text(slide, mapping):
    """Replace whole paragraphs by their joined text (runs may be split)."""
    for sh in walk_shapes(slide.shapes):
        if not sh.has_text_frame:
            continue
        for p in sh.text_frame.paragraphs:
            runs = p.runs
            if not runs:
                continue
            joined = "".join(r.text for r in runs).strip()
            if joined in mapping:
                runs[0].text = mapping[joined]
                for r in runs[1:]:
                    r.text = ""


# ── Slide 1 · Title (template design, text replaced) ───────────────────
def s_title(prs):
    s = prs.slides[0]
    replace_text(s, {
        "Presentation": "WalletGuard",
        "Pitch Deck": "Guard UX",
        "Jonathan Patterson": "Team Member 1–4",
        "Presented By": "Presented by",
        "Studio Shodwe": "HackZ'26",
        "Website:": "Local:",
        "reallygreatsite.com": "127.0.0.1:8091",
        "Email :": "Event:",
        "hello@reallygreatsite.com": "CSEA-CEG · Chennai",
    })
    # Subtitle under the two title lines
    Tabs(s, 1.12, 6.05, 8.2, 0.4,
         "Designing trust before the signature · product & UX design system",
         size=15, color="ink2", font=FONT_BODY)


# ── Slide 2 · Design problem ───────────────────────────────────────────
def s_problem(prs, n):
    s = prs.slides[1]
    strip_to_shards(s)
    header(s, "THE DESIGN PROBLEM", "Irreversible money needs a visible guard")
    T(s, M, 1.62, 10.8, 0.6,
      "A Bitcoin payment cannot be undone. So the interface has one job "
      "above all: make the risk readable before the signature.",
      size=14.5, color="ink2", line=1.15)

    cards = [
        ("01", "red", "No undo",
         "A broadcast payment is final. The confirm control carries the "
         "weight of the entire flow."),
        ("02", "amber", "Opaque signing",
         "Risk hides in decoded fields: change outputs, sighash flags, fee "
         "rate. Most wallets show none of it."),
        ("03", "purple", "Silent attacks",
         "Clipboard swaps and automated signing can happen before the user "
         "notices anything at all."),
    ]
    cw = (W - 2 * M - 2 * GUT) / 3
    for i, (num, color, title, body) in enumerate(cards):
        x = M + i * (cw + GUT)
        glass(s, x, 2.44, cw, 2.55, radius=0.18)
        T(s, x + 0.28, 2.66, 1, 0.3, num, size=11, color=color, bold=True,
          font=FONT_UI, spc=120)
        T(s, x + 0.28, 3.0, cw - 0.56, 0.35, title, size=17, color="ink",
          bold=True, font=FONT_UI)
        T(s, x + 0.28, 3.42, cw - 0.56, 1.3, body, size=11, color="ink2",
          line=1.2)

    glass(s, M, 5.46, W - 2 * M, 1.02, radius=0.16)
    rect(s, M, 5.46, 0.06, 1.02, TOK["purple"], alpha=90, radius=0.03)
    T(s, M + 0.32, 5.64, 3, 0.22, "DESIGN THESIS", size=8.5,
      color="purple", bold=True, font=FONT_UI, spc=160)
    T(s, M + 0.32, 5.88, W - 2 * M - 0.7, 0.4,
      "The guard must explain itself in plain language at the exact moment "
      "the user is about to commit.", size=15, color="ink")
    footer(s, n)


# ── Slide 3 · Principles ─────────────────────────────────────────────────
def s_principles(prs, n):
    s = prs.slides[2]
    strip_to_shards(s)
    header(s, "DESIGN PRINCIPLES", "Five rules the interface never breaks")

    rows = [
        ("01", "Verdict first",
         "The guard's state and the 24-hour countdown stay visible while "
         "the user decides."),
        ("02", "Explain, then ask",
         "Plain-language findings come before acknowledgement or any sign "
         "control."),
        ("03", "Friction scales with risk",
         "Critical findings trigger a 24-hour panic lock. Early clearance "
         "needs a recovery code, a reason and a 15-minute cool-down."),
        ("04", "The guard never hides",
         "Lockdown is a banner with a countdown, not a toast. Every "
         "decision lands in a hash-chained audit log."),
        ("05", "Local by default",
         "Offline, stdlib-first, zero API keys, served only on "
         "127.0.0.1:8091."),
    ]
    y = 1.62
    for num, title, body in rows:
        glass(s, M, y, W - 2 * M, 0.94, radius=0.14)
        T(s, M + 0.3, y + 0.27, 0.5, 0.3, num, size=12, color="purple",
          bold=True, font=FONT_UI)
        T(s, M + 0.85, y + 0.26, 2.55, 0.3, title, size=14.5, color="ink",
          bold=True, font=FONT_UI)
        T(s, M + 3.55, y + 0.24, W - 2 * M - 3.9, 0.52, body, size=11,
          color="ink2", line=1.12, anchor=MSO_ANCHOR.MIDDLE)
        y += 1.06
    footer(s, n)


# ── Slide 4 · Three pages ────────────────────────────────────────────────
def s_pages(prs, n):
    s = prs.slides[3]
    strip_to_shards(s)
    header(s, "PRODUCT SURFACES", "Three pages, one loop: observe, rehearse, act")

    pages = [
        ("/", "Dashboard", "The state of the guard", "blue", [
            "State banner", "24-hour countdown", "Stats", "Host checks",
            "Audit chain", "Alert feed", "Activity feed"]),
        ("/sim", "Live Simulator", "Rehearse the attack", "purple", [
            "Run tests, scenarios, demo or live loop", "Progress bar",
            "Test list", "Scenario list", "Live log", "Wallet panel",
            "Faucet"]),
        ("/wallet", "Wallet", "The guarded send", "green", [
            "Balance", "Addresses", "Receive", "Send form with paste capture",
            "Preview", "Findings", "Acknowledgement", "Sign",
            "Transaction history", "Commentary panel", "Clearance form",
            "Lockdown banner with countdown"]),
    ]
    cw = (W - 2 * M - 2 * GUT) / 3
    for i, (route, name, sub, color, items) in enumerate(pages):
        x = M + i * (cw + GUT)
        glass(s, x, 1.62, cw, 4.75, radius=0.18)
        chip(s, x + 0.26, 1.84, 0.78, 0.3, route, TOK[color], fill=14,
             border=40, size=9.5)
        T(s, x + 0.26, 2.26, cw - 0.5, 0.32, name, size=18, color="ink",
          bold=True, font=FONT_UI)
        T(s, x + 0.26, 2.6, cw - 0.5, 0.24, sub, size=10, color="ink3")
        y = 2.98
        for item in items:
            T(s, x + 0.26, y, 0.16, 0.2, "·", size=12, color=color, bold=True)
            T(s, x + 0.46, y, cw - 0.72, 0.2, item, size=9.8, color="ink2")
            y += 0.235

    T(s, M, 6.54, W - 2 * M, 0.24,
      "All three pages are served locally on 127.0.0.1:8091. The simulator "
      "is where we rehearse; the wallet is where it counts.",
      size=10, color="ink3", font=FONT_UI)
    footer(s, n)


# ── Slide 5 · Wallet anatomy ────────────────────────────────────────────
def s_wallet(prs, n):
    s = prs.slides[4]
    strip_to_shards(s)
    header(s, "WALLET PAGE  ·  /WALLET", "Anatomy of a guarded send")

    steps = [
        ("1", "Compose",
         "Send form with paste capture: the clipboard address is captured, "
         "not trusted."),
        ("2", "Preview",
         "Amount, destination, fee and change, decoded and shown in context."),
        ("3", "Findings",
         "What the 21 deterministic rules saw, ranked by severity."),
        ("4", "Acknowledge",
         "A deliberate human confirmation. The nonce is single-use."),
        ("5", "Sign",
         "wallet/sign.py: the sole signing choke point, capability-gated."),
    ]
    line = rect(s, M + 0.24, 1.97, 0.022, 3.7, TOK["purple"], alpha=30)
    line.line.fill.background()
    y = 1.62
    for num, title, body in steps:
        badge = rect(s, M, y + 0.1, 0.5, 0.5, TOK["purple"], alpha=18,
                     line=TOK["purple"], line_alpha=50, radius=0.25)
        tf = badge.text_frame
        tf.margin_left = tf.margin_right = 0
        tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = num
        r.font.size = Pt(11 * SCALE)
        r.font.bold = True
        r.font.name = FONT_UI
        r.font.color.rgb = rgb(TOK["purple"])
        T(s, M + 0.78, y + 0.08, 2.4, 0.3, title, size=14, color="ink",
          bold=True, font=FONT_UI)
        T(s, M + 0.78, y + 0.4, 6.0, 0.44, body, size=10.5, color="ink2",
          line=1.12)
        y += 0.92

    glass(s, 7.65, 1.62, W - M - 7.65, 4.75, radius=0.18)
    T(s, 7.93, 1.82, 4.4, 0.24, "ALWAYS-ON RAILS", size=8.5, color="purple",
      bold=True, font=FONT_UI, spc=160)
    rails = [
        ("Balance & addresses", "What you can spend, where it lives."),
        ("Receive", "A fresh address request."),
        ("Transaction history", "What already happened."),
        ("Commentary panel", "The guard's explanation, in context."),
        ("Clearance form", "Recovery code · reason · 15-minute cool-down."),
        ("Lockdown banner", "24-hour countdown, always in view."),
    ]
    y = 2.2
    for title, sub in rails:
        rect(s, 7.93, y + 0.07, 0.12, 0.12, TOK["purple"], alpha=90,
             radius=0.06)
        T(s, 8.18, y, 4.2, 0.24, title, size=11, color="ink", bold=True,
          font=FONT_UI)
        T(s, 8.18, y + 0.23, 4.2, 0.24, sub, size=9.3, color="ink3")
        y += 0.64
    T(s, M, 6.56, 6.8, 0.24,
      "One page holds both the happy path and the worst day.",
      size=10, color="ink3", font=FONT_UI)
    footer(s, n)


# ── Slide 6 · Safety loop ────────────────────────────────────────────────
def s_safety(prs, n):
    s = prs.slides[5]
    strip_to_shards(s)
    header(s, "SAFETY UX", "Verdict → findings → acknowledgement → sign")

    steps = [
        ("1", "Verdict", "violet",
         "The maximum severity across 21 deterministic rules."),
        ("2", "Findings", "purple",
         "Every rule that fired, explained in plain language."),
        ("3", "Acknowledge", "blue",
         "A deliberate human confirmation; the nonce is single-use."),
        ("4", "Sign", "green",
         "wallet/sign.py: capability-gated, the only signing path."),
    ]
    cw = (W - 2 * M - 3 * 0.34) / 4
    y = 1.82
    for i, (num, title, color, body) in enumerate(steps):
        x = M + i * (cw + 0.34)
        glass(s, x, y, cw, 2.25, radius=0.18)
        rect(s, x, y, cw, 0.055, TOK[color], alpha=90, radius=0.02)
        T(s, x + 0.24, y + 0.24, 0.5, 0.3, num, size=11, color=color,
          bold=True, font=FONT_UI, spc=100)
        T(s, x + 0.24, y + 0.56, cw - 0.48, 0.34, title, size=15,
          color="ink", bold=True, font=FONT_UI)
        T(s, x + 0.24, y + 0.98, cw - 0.48, 1.0, body, size=10.3,
          color="ink2", line=1.18)
        if i < 3:
            T(s, x + cw + 0.06, y + 0.9, 0.24, 0.3, "→", size=15,
              color="ink3", font=FONT_UI, align=PP_ALIGN.CENTER)

    rect(s, M, 4.54, W - 2 * M, 1.12, TOK["red"], alpha=10,
         line=TOK["red"], line_alpha=36, radius=0.16)
    T(s, M + 0.3, 4.72, 5.4, 0.24, "IF THE VERDICT IS CRITICAL",
      size=8.5, color="red", bold=True, font=FONT_UI, spc=150)
    T(s, M + 0.3, 4.96, 6.2, 0.4, "24-hour panic lock", size=17,
      color="red", bold=True, font=FONT_UI)
    T(s, 6.9, 4.74, 5.85, 0.72,
      "The sign path closes. It is not a disabled button; it is a state. "
      "Early clearance needs a recovery code, a reason and a 15-minute "
      "cool-down.", size=10.5, color="ink2", line=1.18,
      anchor=MSO_ANCHOR.MIDDLE)

    T(s, M, 6.04, 8.6, 0.5,
      "The guard is re-evaluated at the choke point, not just painted in "
      "the UI.", size=12.5, color="ink2")
    chip(s, 9.5, 6.06, 2.4, 0.34, "wallet/sign.py", TOK["purple"], fill=12,
         border=36, size=9)
    footer(s, n)


# ── Slide 7 · Risk states ───────────────────────────────────────────────
def s_states(prs, n):
    s = prs.slides[6]
    strip_to_shards(s)
    header(s, "RISK STATES", "Friction that scales with risk")

    states = [
        ("NORMAL", "green", "Guard clear.",
         ["No findings to explain", "Acknowledge, then sign",
          "Single-use nonce"]),
        ("SUSPICIOUS", "amber", "Something is off.",
         ["Findings raised", "Severity sets the verdict",
          "Preview and acknowledgement required"]),
        ("LOCKDOWN", "red", "Evidence of compromise.",
         ["Critical findings", "Signing frozen for 24 hours",
          "Banner with a live countdown"]),
    ]
    cw = (W - 2 * M - 2 * GUT) / 3
    for i, (name, color, sub, items) in enumerate(states):
        x = M + i * (cw + GUT)
        glass(s, x, 1.62, cw, 3.55, radius=0.18)
        rect(s, x, 1.62, cw, 0.055, TOK[color], alpha=90, radius=0.02)
        T(s, x + 0.28, 1.88, cw - 0.56, 0.42, name, size=21, color=color,
          bold=True, font=FONT_UI)
        T(s, x + 0.28, 2.32, cw - 0.56, 0.24, sub, size=10, color="ink3")
        y = 2.78
        for item in items:
            T(s, x + 0.28, y, 0.16, 0.2, "·", size=12, color=color, bold=True)
            T(s, x + 0.48, y, cw - 0.74, 0.22, item, size=10, color="ink2")
            y += 0.32

    glass(s, M, 5.47, W - 2 * M, 1.05, radius=0.16)
    T(s, M + 0.3, 5.68, 2.0, 0.24, "EARLY CLEARANCE", size=8.5,
      color="purple", bold=True, font=FONT_UI, spc=150)
    labels = ["Recovery code", "Reason", "15-minute cool-down"]
    cx = 3.1
    for i, label in enumerate(labels):
        w = 1.35 if i < 2 else 1.75
        chip(s, cx, 5.82, w, 0.36, label, TOK["purple"], fill=13, border=38,
             size=9.5)
        cx += w + 0.1
        if i < 2:
            T(s, cx, 5.84, 0.24, 0.3, "→", size=11, color="ink3",
              font=FONT_UI)
            cx += 0.3

    T(s, M, 6.68, W - 2 * M, 0.24,
      "Network note: mock regtest-style chain with a faucet (10 tBTC per "
      "call). Mainnet is hard-refused.", size=9.5, color="ink3",
      font=FONT_UI)
    footer(s, n)


# ── Slide 8 · Glass system ──────────────────────────────────────────────
def s_glass(prs, n):
    s = prs.slides[7]
    strip_to_shards(s)
    header(s, "DESIGN SYSTEM · MATERIAL", "Liquid glass, with rules")

    glass(s, M, 1.62, 6.0, 4.7, radius=0.18)
    T(s, M + 0.3, 1.84, 5.4, 0.24, "THE MATERIAL", size=8.5,
      color="purple", bold=True, font=FONT_UI, spc=160)
    rules = [
        ("Iridescent glass panels over a near-black canvas: layered "
         "depth, hairline edges, violet light."),
        ("Hover lifts and glows; active scales down. Motion is feedback, "
         "never decoration."),
        ("Glass is a container, never a text surface: body copy sits on a "
         "solid scrim."),
        ("Sticky header, 100dvh layout, Safari 26 safe areas: the guard "
         "stays in view."),
    ]
    y = 2.24
    for i, rule in enumerate(rules):
        T(s, M + 0.3, y, 0.3, 0.24, f"0{i + 1}", size=9, color="purple",
          bold=True, font=FONT_UI)
        T(s, M + 0.75, y - 0.02, 4.9, 0.62, rule, size=11, color="ink2",
          line=1.18)
        y += 0.84

    glass(s, 6.95, 1.62, W - M - 6.95, 4.06, radius=0.18)
    T(s, 7.2, 1.84, 5.2, 0.24, "MATERIAL TOKENS", size=8.5,
      color="purple", bold=True, font=FONT_UI, spc=160)
    spec = [
        ("fill", "white 22% ↔ black 37%"),
        ("edge", "hairline · white"),
        ("blur", "backdrop blur"),
        ("radius", "16 / 12 / 8"),
        ("shadow", "0 8 32 · 30%"),
        ("hover", "lift + glow · 300ms"),
        ("active", "scale 0.98 · 150ms"),
    ]
    y = 2.22
    for label, value in spec:
        T(s, 7.2, y, 1.4, 0.22, label, size=9.5, color="ink3")
        T(s, 8.65, y, 3.9, 0.22, value, size=9.5, color="ink",
          font=FONT_UI)
        rect(s, 7.2, y + 0.28, 5.3, 0.006, TOK["white"], alpha=7)
        y += 0.42

    glass(s, 6.95, 5.9, W - M - 6.95, 0.9, radius=0.14)
    T(s, 7.2, 6.08, 5.0, 0.22, "SAMPLED FROM THE TEMPLATE", size=8,
      color="ink3", font=FONT_UI, spc=120)
    cx = 7.2
    for color in ["violet", "purple", "blue", "green"]:
        rect(s, cx, 6.36, 0.34, 0.24, TOK[color], alpha=90, radius=0.06)
        cx += 0.44
    footer(s, n)


# ── Slide 9 · Tokens ────────────────────────────────────────────────────
def s_tokens(prs, n):
    s = prs.slides[8]
    strip_to_shards(s)
    header(s, "DESIGN SYSTEM · TOKENS", "Color, type and an 8-point rhythm")

    T(s, M, 1.64, 5.6, 0.24, "COLOR", size=8.5, color="purple", bold=True,
      font=FONT_UI, spc=160)
    swatches = [
        ("Background", "bg", "000000"), ("Ink", "ink", "FFFFFF"),
        ("Light", "ink2", "C6B2FF"), ("Violet", "purple", "887DFF"),
        ("Deep", "violet", "685AE5"), ("Iris", "iris", "695CFF"),
        ("Indigo", "indigo", "5C2AD9"), ("Grey", "grey", "5D5D5D"),
    ]
    for i, (name, key, hexv) in enumerate(swatches):
        col = i % 4
        row = i // 4
        x = M + col * 1.5
        y = 1.98 + row * 1.02
        rect(s, x, y, 0.56, 0.56, TOK[key], alpha=100, radius=0.1,
             line=TOK["white"], line_alpha=14)
        T(s, x + 0.7, y + 0.04, 0.9, 0.2, name, size=8.5, color="ink")
        T(s, x + 0.7, y + 0.26, 0.9, 0.2, "#" + hexv, size=7.5, color="ink3",
          font=FONT_UI)

    T(s, 6.9, 1.64, 5.4, 0.24, "TYPE SCALE", size=8.5, color="purple",
      bold=True, font=FONT_UI, spc=160)
    scale = [("Display", 30), ("H1", 22), ("H2", 16), ("Body", 12),
             ("Caption", 9.5)]
    y = 1.98
    for name, size in scale:
        T(s, 6.9, y, 1.5, 0.32, name, size=9, color="ink3", font=FONT_UI)
        T(s, 8.3, y - 0.04, 3.8, 0.4, "Aa  Guard the moment",
          size=size, color="ink", font=FONT_UI)
        y += 0.56

    T(s, M, 4.74, 5.6, 0.24, "SPACING · 8-POINT GRID", size=8.5,
      color="purple", bold=True, font=FONT_UI, spc=160)
    for i, units in enumerate([1, 2, 3, 4, 5]):
        x = M + i * 1.16
        hgt = 0.08 * units
        rect(s, x, 5.47 - hgt, 0.72, hgt, TOK["purple"], alpha=55,
             radius=0.03)
        T(s, x, 5.57, 0.8, 0.2, f"{units * 8}pt", size=8, color="ink3",
          font=FONT_UI)

    T(s, 6.9, 4.74, 5.4, 0.24, "CONTRAST PAIRS", size=8.5, color="purple",
      bold=True, font=FONT_UI, spc=160)
    pairs = [
        ("ink on bg", "ink", "bg"),
        ("light on bg", "ink2", "bg"),
        ("violet on bg", "purple", "bg"),
        ("deep on bg", "violet", "bg"),
    ]
    for i, (label, fg, bgg) in enumerate(pairs):
        x = 6.9 + (i % 2) * 2.75
        y = 5.06 + (i // 2) * 0.62
        rect(s, x, y, 2.5, 0.46, TOK[bgg], alpha=100, radius=0.1,
             line=TOK["white"], line_alpha=16)
        T(s, x + 0.16, y + 0.12, 2.2, 0.22, label, size=9, color=fg,
          font=FONT_UI)

    T(s, M, 6.42, W - 2 * M, 0.24,
      "Every margin, gap and padding is a multiple of 8. The grid is why "
      "the screen stays calm under bad news.", size=10, color="ink3",
      font=FONT_UI)
    footer(s, n)


# ── Slide 10 · Accessibility ────────────────────────────────────────────
def s_a11y(prs, n):
    s = prs.slides[9]
    strip_to_shards(s)
    header(s, "ACCESSIBILITY & LEGIBILITY", "Readable at the worst possible moment")

    cards = [
        ("Contrast over glass",
         "Text gets a solid scrim. Blur is never the only thing between "
         "text and background."),
        ("Never color alone",
         "Severity is icon + label + color: CRITICAL, HIGH, MEDIUM, LOW."),
        ("Keyboard & focus",
         "Visible focus ring, logical order, no hover-only action."),
        ("Touch & safe area",
         "Sticky header and 100dvh keep the countdown in view; Safari 26 "
         "safe-area padding."),
        ("Reduced motion",
         "Lift and glow collapse to static states when motion is reduced."),
        ("Money is scannable",
         "Addresses and amounts align for character-by-character "
         "comparison."),
    ]
    cw = (W - 2 * M - 2 * GUT) / 3
    for i, (title, body) in enumerate(cards):
        x = M + (i % 3) * (cw + GUT)
        y = 1.62 + (i // 3) * 2.12
        glass(s, x, y, cw, 1.92, radius=0.16)
        rect(s, x + 0.26, y + 0.26, 0.3, 0.08, TOK["purple"], alpha=80,
             radius=0.04)
        T(s, x + 0.26, y + 0.46, cw - 0.52, 0.3, title, size=13,
          color="ink", bold=True, font=FONT_UI)
        T(s, x + 0.26, y + 0.82, cw - 0.52, 0.9, body, size=9.8,
          color="ink2", line=1.18)

    T(s, M, 6.07, W - 2 * M, 0.5,
      "Target: WCAG AA contrast. This interface is read under stress, "
      "often once.", size=11.5, color="ink2")
    footer(s, n)


# ── Slide 11 · Before / after ───────────────────────────────────────────
def s_compare(prs, n):
    s = prs.slides[10]
    strip_to_shards(s)
    header(s, "SCENARIO", "Same screen, two outcomes")

    def panel(x, color, tag, chip_label, rows, action, action_note):
        glass(s, x, 1.62, 5.77, 4.7, radius=0.18)
        rect(s, x, 1.62, 5.77, 0.055, TOK[color], alpha=90, radius=0.02)
        T(s, x + 0.3, 1.86, 2.6, 0.22, tag, size=8.5, color="ink3",
          bold=True, font=FONT_UI, spc=150)
        chip(s, x + 0.3, 2.12, 1.5 if chip_label != "NO FINDINGS" else 1.6,
             0.32, chip_label, TOK[color], fill=14, border=40, size=9)
        y = 2.68
        for row in rows:
            rect(s, x + 0.32, y + 0.07, 0.1, 0.1, TOK[color], alpha=90,
                 radius=0.05)
            T(s, x + 0.56, y, 4.86, 0.24, row, size=10.2, color="ink2")
            y += 0.42
        rect(s, x + 0.3, 4.36, 5.17, 0.008, TOK["white"], alpha=9)
        T(s, x + 0.3, 4.56, 3.0, 0.3, action, size=13, color=color,
          bold=True, font=FONT_UI)
        T(s, x + 0.3, 4.9, 5.2, 0.24, action_note, size=9.5, color="ink3")

    panel(
        M, "red", "RISKY TRANSACTION", "CRITICAL",
        ["Clipboard address substituted or lookalike detected",
         "Change output redirected outside the wallet key chain",
         "Fee rate spike against the rolling median"],
        "LOCKDOWN", "24-hour panic lock · the sign path is closed")

    panel(
        M + 5.77 + 0.3, "green", "CLEAN TRANSACTION", "NO FINDINGS",
        ["No clipboard substitution or lookalike",
         "Change derives from this wallet's key chain",
         "Fee rate within the rolling median"],
        "ACKNOWLEDGE → SIGN", "One deliberate signature · single-use nonce")

    T(s, M, 6.56, W - 2 * M, 0.24,
      "The difference is not tone of voice. It is whether the sign control "
      "exists at all.", size=10, color="ink3", font=FONT_UI)
    footer(s, n)


# ── Slide 12 · Evidence ────────────────────────────────────────────────
def s_evidence(prs, n):
    s = prs.slides[11]
    strip_to_shards(s)
    header(s, "EVIDENCE", "Designed against a tested guard")

    stats = [
        ("169/169", "green", "automated tests passing across 18 test files"),
        ("21", "purple", "deterministic rules: 18 core + 3 post-quantum"),
        ("8", "amber", "attack scenarios rehearsed in the simulator"),
        ("3", "blue", "web pages: dashboard, simulator, wallet"),
    ]
    cw = (W - 2 * M - 3 * GUT) / 4
    for i, (num, color, label) in enumerate(stats):
        x = M + i * (cw + GUT)
        glass(s, x, 1.62, cw, 2.05, radius=0.18)
        T(s, x + 0.26, 1.84, cw - 0.5, 0.6, num, size=32, color=color,
          bold=True, font=FONT_UI)
        T(s, x + 0.26, 2.54, cw - 0.5, 0.8, label, size=9.8, color="ink2",
          line=1.15)

    chips = ["0 API keys", "Offline", "24-hour panic lock",
             "Hash-chained audit", "Sole signing choke point",
             "10 tBTC faucet", "Mainnet hard-refused"]
    cx, cy = M, 4.07
    widths = [0.95, 0.8, 1.45, 1.5, 1.95, 1.25, 1.65]
    for label, width in zip(chips, widths):
        if cx + width > W - M:
            cx, cy = M, cy + 0.46
        chip(s, cx, cy, width, 0.34, label, TOK["purple"], fill=11,
             border=32, size=8.8)
        cx += width + 0.12

    T(s, M, 5.47, 10.5, 0.6,
      "A guard is only as trustworthy as the tests that try to break it. "
      "169 of them do.", size=16, color="ink", font=FONT_UI)

    glass(s, M, 6.17, W - 2 * M, 0.62, radius=0.12)
    T(s, M + 0.24, 6.34, W - 2 * M - 0.5, 0.24,
      "Post-quantum witness: Winternitz one-time signatures (w=8, SHA-256) · "
      "34 chains · NIST hash-based family SLH-DSA (FIPS 205).",
      size=9.2, color="ink3", font=FONT_UI)
    footer(s, n)


# ── Slide 13 · Closing (template design) ───────────────────────────────
def s_closing(prs, n):
    s = prs.slides[12]
    replace_text(s, {
        "+123-456-7890": "127.0.0.1:8091",
        "hello@reallygreatsite.com": "offline · zero API keys",
        "Curious about what we can create together?": "Questions are welcome.",
        "Studio Shodwe": "WalletGuard",
    })
    Tabs(s, 3.5, 6.15, 13, 0.35,
         "WalletGuard · a local-first Bitcoin transaction guard",
         size=16, color="ink2", align=PP_ALIGN.CENTER)
    Tabs(s, 3.5, 6.58, 13, 0.3,
         "127.0.0.1:8091 · HackZ'26 · CSEA-CEG, Anna University, Chennai · "
         "Team Member 1–4",
         size=12, color="ink3", align=PP_ALIGN.CENTER)


# ── Build ────────────────────────────────────────────────────────────────
def build():
    prs = load_deck()
    s_title(prs)
    s_problem(prs, 2)
    s_principles(prs, 3)
    s_pages(prs, 4)
    s_wallet(prs, 5)
    s_safety(prs, 6)
    s_states(prs, 7)
    s_glass(prs, 8)
    s_tokens(prs, 9)
    s_a11y(prs, 10)
    s_compare(prs, 11)
    s_evidence(prs, 12)
    s_closing(prs, 13)
    prs.save(OUT)
    return prs


def validate():
    assert zipfile.ZipFile(OUT).testzip() is None, "zip integrity failed"
    with zipfile.ZipFile(OUT) as z:
        parts = [n for n in z.namelist() if n.endswith((".xml", ".rels"))]
        for name in parts:
            ET.fromstring(z.read(name))
    prs = Presentation(OUT)
    assert len(prs.slides) == TOTAL, f"expected {TOTAL} slides"
    print(f"OK  {OUT}")
    print(f"OK  zip integrity · {len(parts)} XML parts parse · "
          f"{len(prs.slides)} slides load in python-pptx")


if __name__ == "__main__":
    build()
    validate()
