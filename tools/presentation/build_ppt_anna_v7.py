#!/usr/bin/env python3
"""
Build a clean, PowerPoint-compatible PPTX for WalletGuard — Anna University Hackathon.
Fixed alignment issues: consistent margins, centered images, proper text positioning.
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
import zipfile, os
from xml.etree import ElementTree as ET

# ── Brand palette ───────────────────────────────────────────────────────────
DARK_BG   = RGBColor(0x0B, 0x0F, 0x1C)
PANEL_BG  = RGBColor(0x16, 0x21, 0x36)
ACCENT    = RGBColor(0x7C, 0x3A, 0xED)
ACCENT2   = RGBColor(0xEC, 0x48, 0x99)
GREEN     = RGBColor(0x4A, 0xDE, 0x80)
RED       = RGBColor(0xF8, 0x71, 0x71)
AMBER     = RGBColor(0xF5, 0x9E, 0x0B)
WHITE     = RGBColor(0xFF, 0xFF, 0xFF)
TEXT_MUT  = RGBColor(0x94, 0xA3, 0xB8)

ASSETS = "/home/living_paradox/walletguard/assets"

prs = Presentation()
prs.slide_width  = Inches(13.333)
prs.slide_height = Inches(7.5)
SW, SH = prs.slide_width, prs.slide_height
BLANK = prs.slide_layouts[6]

def add_slide():
    return prs.slides.add_slide(BLANK)

def rect(slide, x, y, w, h, fill, round_=False, line=None):
    shp_type = MSO_SHAPE.ROUNDED_RECTANGLE if round_ else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shp_type, x, y, w, h)
    shp.fill.solid(); shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line; shp.line.width = Pt(1)
    shp.shadow.inherit = False
    return shp

def pic(slide, path, x, y, w=None, h=None):
    kwargs = {}
    if w: kwargs['width'] = w
    if h: kwargs['height'] = h
    return slide.shapes.add_picture(path, x, y, **kwargs)

def pic_centered(slide, path, container_x, container_y, container_w, container_h, img_w, img_h):
    """Center an image within a container area."""
    x = container_x + (container_w - img_w) / 2
    y = container_y + (container_h - img_h) / 2
    return slide.shapes.add_picture(path, x, y, width=img_w, height=img_h)

def text_centered(slide, x, y, w, h, content, size=16, color=WHITE, bold=False,
                  font="Segoe UI", line_spacing=1.0, space_after=0,
                  align=PP_ALIGN.CENTER):
    """Center text within a box, vertically and horizontally."""
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame; tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    if isinstance(content, str):
        content = [(content, {})]
    first = True
    for text_content, opts in content:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = opts.get("align", align)
        p.line_spacing = opts.get("line_spacing", line_spacing)
        if space_after: p.space_after = Pt(space_after)
        run = p.add_run(); run.text = text_content
        f = run.font
        f.size = Pt(opts.get("size", size)); f.bold = opts.get("bold", bold)
        f.italic = opts.get("italic", False)
        f.color.rgb = opts.get("color", color); f.name = opts.get("font", font)
    return tb

def text_left(slide, x, y, w, h, content, size=16, color=WHITE, bold=False,
              font="Segoe UI", line_spacing=1.0, space_after=0, anchor=MSO_ANCHOR.TOP,
              align=PP_ALIGN.LEFT):
    """Left-aligned text."""
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame; tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(0.1)
    tf.margin_right = Inches(0.1)
    tf.margin_top = Inches(0.05)
    tf.margin_bottom = Inches(0.05)
    if isinstance(content, str):
        content = [(content, {})]
    first = True
    for text_content, opts in content:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = opts.get("align", align)
        p.line_spacing = opts.get("line_spacing", line_spacing)
        if space_after: p.space_after = Pt(space_after)
        run = p.add_run(); run.text = text_content
        f = run.font
        f.size = Pt(opts.get("size", size)); f.bold = opts.get("bold", bold)
        f.italic = opts.get("italic", False)
        f.color.rgb = opts.get("color", color); f.name = opts.get("font", font)
    return tb

def header(slide, kicker, title, subtitle=None, page_tag=None):
    rect(slide, 0, 0, SW, Inches(0.16), ACCENT)
    text_left(s, Inches(0.7), Inches(0.45), Inches(11.5), Inches(0.4),
              kicker.upper(), size=12.5, color=ACCENT2, bold=True)
    text_left(s, Inches(0.7), Inches(0.85), Inches(12), Inches(0.8),
              title, size=27, color=WHITE, bold=True)
    if subtitle:
        text_left(s, Inches(0.7), Inches(1.6), Inches(12), Inches(0.4),
                  subtitle, size=14.5, color=TEXT_MUT)
    if page_tag:
        text_left(s, SW - Inches(3.2), Inches(0.5), Inches(2.6), Inches(0.4),
                  page_tag, size=11, color=TEXT_MUT, align=PP_ALIGN.RIGHT)

def footer(slide, page_num, event="ANNA UNIVERSITY HACKATHON 2026"):
    rect(slide, 0, SH - Inches(0.32), SW, Inches(0.32), PANEL_BG)
    text_left(s, Inches(0.7), SH - Inches(0.30), Inches(8), Inches(0.28),
              event, size=9.5, color=TEXT_MUT)
    text_left(s, SW - Inches(1.4), SH - Inches(0.30), Inches(0.8), Inches(0.28),
              str(page_num), size=9.5, color=TEXT_MUT, align=PP_ALIGN.RIGHT)

def chip(slide, x, y, w, h, label, fill, text_color=WHITE, size=10.5):
    c = rect(slide, x, y, w, h, fill, round_=True)
    tf = c.text_frame; tf.word_wrap = False
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.01)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = label
    r.font.size = Pt(size); r.font.bold = True
    r.font.color.rgb = text_color; r.font.name = "Segoe UI"
    return c

# ════════════════════════════════════════════════════════════════════════════
# SLIDE 1 — TITLE
# ════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
pic(s, f"{ASSETS}/bg.png", 0, 0, w=SW, h=SH)
rect(s, Inches(0), Inches(0), SW, Inches(0.16), ACCENT)

# Logo centered at top
pic_centered(s, f"{ASSETS}/logo.png", Inches(0), Inches(0.3), SW, Inches(3.2), Inches(4), Inches(4))

text_centered(s, Inches(0.7), Inches(3.7), Inches(12), Inches(0.4),
              "ANNA UNIVERSITY  •  HACKATHON 2026  •  PROJECT PRESENTATION",
              size=13, color=ACCENT2, bold=True)

text_centered(s, Inches(0.7), Inches(4.2), Inches(12), Inches(1.0),
              "WalletGuard", size=48, color=WHITE, bold=True)

text_centered(s, Inches(0.7), Inches(5.1), Inches(12), Inches(0.5),
              [("A Local-First, Deterministic Bitcoin Transaction Guard", {"size": 18, "color": WHITE, "bold": True})])

text_centered(s, Inches(0.7), Inches(5.7), Inches(12), Inches(0.4),
              "18 deterministic rules  •  24-hour panic lock  •  Live attack simulator  •  Hash-chained audit",
              size=12, color=TEXT_MUT)

# Feature chips evenly spaced
chip_w = Inches(2.6)
chip_gap = Inches(0.15)
total_chip_w = chip_w * 4 + chip_gap * 3
chip_start_x = (SW - total_chip_w) / 2
chip_labels = [("Zero API Keys", ACCENT), ("Python Stdlib Only", GREEN),
               ("Mainnet Refused", RED), ("Liquid Glass UI", ACCENT2)]
for i, (label, colr) in enumerate(chip_labels):
    chip(s, chip_start_x + (chip_w + chip_gap) * i, Inches(6.35),
         chip_w, Inches(0.45), label, colr)

# Team box centered at bottom
footer(s, 1)

# ════════════════════════════════════════════════════════════════════════════
# SLIDE 2 — PROBLEM STATEMENT
# ════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "Problem Statement", "Bitcoin Transactions Are Final — One Mistake = Total Loss",
       "Real-world problem with measurable impact", "02 • PROBLEM")

# Alert icon top-left
pic_centered(s, f"{ASSETS}/alert.png", Inches(0.7), Inches(2.05), Inches(1.8), Inches(1.8), Inches(1.4), Inches(1.4))

text_left(s, Inches(0.7), Inches(2.0), Inches(6.2), Inches(0.4),
          "KEY PROBLEMS", size=13, color=ACCENT2, bold=True)
probs = [
    ("Irreversible by design", "Bitcoin has no chargeback or 'undo'. A wrong address or compromised key drains the wallet forever.", RED),
    ("No pre-sign safety net", "Wallets sign whatever the user requests — no rules, no simulation, no guard before broadcast.", RED),
    ("Silent supply-chain attacks", "Clipboard swaps, debugger attach, library injection, rapid signing — malware hijacks signing undetected.", RED),
    ("No audit trail", "Few wallets keep a tamper-evident log of what was signed and why — disputes are unresolvable.", RED),
]
y = 2.55
card_h = Inches(1.05)
card_gap = Inches(0.13)
for title, desc, colr in probs:
    rect(s, Inches(0.7), Inches(y), Inches(5.95), card_h, PANEL_BG, round_=True)
    rect(s, Inches(0.7), Inches(y), Inches(0.08), card_h, colr)
    text_left(s, Inches(0.95), Inches(y + 0.1), Inches(5.5), Inches(0.35),
              title, size=13.5, color=WHITE, bold=True)
    text_left(s, Inches(0.95), Inches(y + 0.45), Inches(5.5), Inches(0.55),
              desc, size=11, color=TEXT_MUT, line_spacing=1.0)
    y += card_h + card_gap

# Right panel: cost stat
rect(s, Inches(6.95), Inches(2.05), Inches(5.68), Inches(4.6), PANEL_BG, round_=True)
pic_centered(s, f"{ASSETS}/success.png", Inches(6.95), Inches(2.05), Inches(5.68), Inches(1.4), Inches(1.2), Inches(1.2))
text_centered(s, Inches(6.95), Inches(3.55), Inches(5.68), Inches(0.4),
              "THE COST OF GETTING IT WRONG", size=12.5, color=ACCENT2, bold=True)
text_centered(s, Inches(6.95), Inches(4.0), Inches(5.68), Inches(1.3),
              [("$0", {"size": 48, "color": WHITE, "bold": True}),
               (" recovered", {"size": 18, "color": TEXT_MUT})])
text_centered(s, Inches(6.95), Inches(5.25), Inches(5.68), Inches(0.5),
              "of stolen or misdirected Bitcoin is ever recovered — transactions are final by design.",
              size=12, color=TEXT_MUT, line_spacing=1.05)
text_centered(s, Inches(6.95), Inches(5.85), Inches(5.68), Inches(0.6),
              [("WalletGuard prevents the mistake ", {"size": 12.5, "color": WHITE}),
               ("before it happens", {"size": 12.5, "color": GREEN, "bold": True}),
               (" — at the sole signing choke point.", {"size": 12.5, "color": WHITE})],
              line_spacing=1.08)

footer(s, 2)

# ════════════════════════════════════════════════════════════════════════════
# SLIDE 3 — EXISTING SOLUTIONS & GAP
# ════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "Existing Solutions & Gap", "Why Current Tools Fall Short",
       "Innovation weight: show what's missing and how we fill it", "03 • GAP")

pic_centered(s, f"{ASSETS}/warning.png", Inches(0.7), Inches(2.05), Inches(1.8), Inches(1.8), Inches(1.4), Inches(1.4))

rows = [
    ("Solution", "Detects Fraud?", "Pre-Sign Guard?", "Audit Trail?", "Works Offline?", "AI Decides?"),
    ("ML Fraud Detectors", "Probabilistic", "No", "No", "No", "Yes (black box)"),
    ("Testnet Wallet Builders", "No", "No", "No", "No", "No"),
    ("Hardware Wallets", "Partial", "Manual only", "Limited", "Yes", "No"),
    ("WalletGuard", "Deterministic (18 rules)", "Yes (sole choke point)", "Yes (hash-chained)", "Yes (mock chain)", "No (AI only explains)"),
]
col_x = [Inches(0.7), Inches(3.6), Inches(5.9), Inches(8.0), Inches(10.1), Inches(11.9)]
col_w = [2.85, 2.25, 2.05, 2.05, 1.75, 1.55]
y = 2.05
for ri, row in enumerate(rows):
    row_h = Inches(0.5) if ri == 0 else Inches(0.78)
    fill = PANEL_BG if ri % 2 == 0 else RGBColor(0x1F, 0x2A, 0x44)
    if ri == 0:
        fill = ACCENT
    for ci, cell in enumerate(row):
        rect(s, col_x[ci], Inches(y), col_w[ci], row_h, fill)
        align = PP_ALIGN.CENTER if ri == 0 else PP_ALIGN.LEFT
        color = WHITE if ri == 0 else (GREEN if ri == 4 and ci > 0 else WHITE)
        bold = ri == 0 or (ri == 4 and ci == 0)
        txt_w = col_w[ci] - Inches(0.2)
        txt_x = col_x[ci] + Inches(0.1)
        if ri == 0:
            text_centered(s, txt_x, Inches(y) + Inches(0.02), txt_w, row_h - Inches(0.04),
                          cell, size=10.5, color=color, bold=bold)
        else:
            text_left(s, txt_x, Inches(y) + Inches(0.05), txt_w, row_h - Inches(0.1),
                      cell, size=11, color=color, bold=bold, anchor=MSO_ANCHOR.MIDDLE)
    y += row_h + Inches(0.06)

text_left(s, Inches(0.7), Inches(y + 0.1), Inches(11.9), Inches(0.5),
          [("Our differentiator: ", {"bold": True, "color": GREEN}),
           ("deterministic, explainable, offline-first pre-sign guard — not a black-box ML model.", {"color": WHITE})],
          size=13)

footer(s, 3)

# ════════════════════════════════════════════════════════════════════════════
# SLIDE 4 — PROPOSED SOLUTION
# ════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "Proposed Solution", "WalletGuard: A Transaction Guard Before the Signature",
       "Clarity of idea, novelty, and technical soundness", "04 • SOLUTION")

# Logo left
pic_centered(s, f"{ASSETS}/logo.png", Inches(0.7), Inches(2.1), Inches(2.2), Inches(2.2), Inches(1.8), Inches(1.8))

pillars = [
    ("DETERMINISTIC RULES", "18 hard-coded rules (WG-001…WG-018). Verdict = max severity. No ML black box — fully explainable and auditable.", GREEN),
    ("24-HOUR PANIC LOCK", "Lockdown freezes all signing for 24 hours. Early clearance needs recovery code + reason + cool-down. Unbypassable.", RED),
    ("HASH-CHAINED AUDIT", "Every verdict, finding, and signature immutably logged. Tamper-evident chain — verify anytime.", ACCENT),
    ("AI EXPLAINS, RULES DECIDE", "AI commentary in plain language — but zero authority over verdicts. Deterministic rules have final say.", AMBER),
]
pos = [(3.0, 2.1), (6.9, 2.1), (3.0, 4.45), (6.9, 4.45)]
card_w = Inches(5.95)
card_h = Inches(2.2)
for (title, desc, colr), (x, yy) in zip(pillars, pos):
    rect(s, Inches(x), Inches(yy), card_w, card_h, PANEL_BG, round_=True)
    rect(s, Inches(x), Inches(yy), card_w, Inches(0.08), colr)
    text_left(s, Inches(x + 0.25), Inches(yy + 0.15), Inches(5.45), Inches(0.4),
              title, size=14.5, color=WHITE, bold=True)
    text_left(s, Inches(x + 0.25), Inches(yy + 0.65), Inches(5.45), Inches(1.4),
              desc, size=11.5, color=TEXT_MUT, line_spacing=1.05)

footer(s, 4)

# ════════════════════════════════════════════════════════════════════════════
# SLIDE 5 — 18 RULES
# ════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "Technical Depth", "18 Deterministic Rules — Every Transaction, Every Time",
       "Verdict = max(triggered severities). No probability, no guesswork.", "05 • RULES")

pic_centered(s, f"{ASSETS}/accent.png", Inches(0.7), Inches(2.05), Inches(1.8), Inches(1.8), Inches(1.4), Inches(1.4))

rules = [
    ("WG-001", "Absent human"), ("WG-002", "Address reuse"), ("WG-003", "App tamper"),
    ("WG-004", "Config tamper"), ("WG-005", "Debugger attach"), ("WG-006", "Dust output"),
    ("WG-007", "Fee spike"), ("WG-008", "Foreign change"), ("WG-009", "Large outflow"),
    ("WG-010", "Library injection"), ("WG-011", "Nonstandard script"), ("WG-012", "Opaque payload"),
    ("WG-013", "Out-of-band signing"), ("WG-014", "Recipient mismatch"), ("WG-015", "Replaceable"),
    ("WG-016", "Risky sighash"), ("WG-017", "Signing velocity"), ("WG-018", "Unknown counterparty"),
]
col_w = Inches(5.95)
col_x = [Inches(0.7), Inches(6.7)]
row_h = Inches(0.4)
row_gap = Inches(0.04)
start_y = Inches(2.05)
for i, (code, name) in enumerate(rules):
    col = i // 18; row = i % 18
    x = col_x[col]; y = start_y + (row_h + row_gap) * row
    sev = RED if i < 6 else (AMBER if i < 12 else GREEN)
    rect(s, x, y, col_w, row_h, PANEL_BG, round_=True)
    text_left(s, x + Inches(0.12), y + Inches(0.02), Inches(0.9), Inches(0.35),
              code, size=10, color=sev, bold=True)
    text_left(s, x + Inches(1.05), y + Inches(0.02), Inches(4.6), Inches(0.35),
              name, size=10.5, color=WHITE, bold=True)

text_left(s, Inches(0.7), Inches(6.6), Inches(12), Inches(0.35),
          "CRITICAL (red)  •  HIGH (amber)  •  MEDIUM/LOW (green)    |    Verdict = max severity of all triggered rules",
          size=10, color=TEXT_MUT)

footer(s, 5)

# ════════════════════════════════════════════════════════════════════════════
# SLIDE 6 — SYSTEM ARCHITECTURE
# ════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "System Architecture", "Local-First Flow — No Network, No API Keys",
       "Clean architecture, separation of concerns, feasibility", "06 • ARCH")

pic_centered(s, f"{ASSETS}/success.png", Inches(0.7), Inches(2.05), Inches(1.8), Inches(1.8), Inches(1.2), Inches(1.2))

steps = [
    ("1", "USER INPUT", "Recipient, amount, fee", GREEN),
    ("2", "WALLET BUILD", "PSBT at signing choke point (wallet/sign.py)", ACCENT),
    ("3", "GUARD ENGINE", "18 rules evaluate the transaction", RED),
    ("4", "VERDICT", "Max severity → ALLOW / BLOCK / LOCKDOWN", AMBER),
    ("5", "RESULT", "Sign & broadcast, or freeze with panic lock", GREEN),
]
step_w = Inches(2.25)
step_gap = Inches(0.18)
total_w = step_w * 5 + step_gap * 4
step_start_x = (SW - total_w) / 2
for i, (num, label, desc, colr) in enumerate(steps):
    x = step_start_x + (step_w + step_gap) * i
    rect(s, Inches(x), Inches(2.0), step_w, Inches(3.2), PANEL_BG, round_=True)
    rect(s, Inches(x), Inches(2.0), step_w, Inches(0.55), colr, round_=True)
    text_centered(s, Inches(x), Inches(2.08), step_w, Inches(0.4),
                  num, size=22, color=WHITE, bold=True)
    text_centered(s, Inches(x), Inches(2.55), step_w, Inches(0.4),
                  label, size=12.5, color=WHITE, bold=True)
    text_left(s, Inches(x + 0.12), Inches(3.05), Inches(2.0), Inches(2.0),
              desc, size=10.5, color=TEXT_MUT, line_spacing=1.0)
    if i < 4:
        ar = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + step_w + Inches(0.02)), Inches(3.4), Inches(0.14), Inches(0.3))
        ar.fill.solid(); ar.fill.fore_color.rgb = TEXT_MUT; ar.line.fill.background(); ar.shadow.inherit = False

rect(s, Inches(0.7), Inches(5.5), Inches(11.93), Inches(1.35), PANEL_BG, round_=True)
pic_centered(s, f"{ASSETS}/accent.png", Inches(0.7), Inches(5.5), Inches(1.8), Inches(1.35), Inches(1.0), Inches(1.0))
text_left(s, Inches(2.0), Inches(5.65), Inches(10.0), Inches(0.4),
          "MOCK CHAIN + FAUCET", size=12, color=ACCENT2, bold=True)
text_left(s, Inches(2.0), Inches(6.05), Inches(10.0), Inches(0.7),
          "Regtest/mock chain only — faucet gives 10 tBTC per call. Mainnet hard-refused: no real funds, zero risk.",
          size=12, color=WHITE, line_spacing=1.05)

footer(s, 6)

# ════════════════════════════════════════════════════════════════════════════
# SLIDE 7 — LIVE SIMULATOR / DEMO
# ════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "Live Simulator", "8 Attack Scenarios — Tested Before Real Funds",
       "Working demo, not just slides", "07 • DEMO")

pic_centered(s, f"{ASSETS}/alert.png", Inches(0.7), Inches(2.0), Inches(1.8), Inches(1.8), Inches(1.4), Inches(1.4))

scenarios = [
    ("clean", "Baseline — no attack, passes"),
    ("new_recipient", "First-time recipient — unknown counterparty flagged"),
    ("clipboard_swap", "Clipboard swapped — recipient mismatch caught"),
    ("tamper_change", "Tampered transaction — out-of-band signing detected"),
    ("debugger_attach", "Debugger attached — signing frozen"),
    ("preload_inject", "Library injected — supply-chain attack stopped"),
    ("rapid_sign", "Velocity abuse — too many signs, too fast"),
    ("injection", "Code injection — opaque payload flagged"),
]
card_w = Inches(2.85)
card_h = Inches(1.18)
card_gap_x = Inches(0.15)
card_gap_y = Inches(0.14)
cols = 4
total_card_w = card_w * cols + card_gap_x * (cols - 1)
card_start_x = (SW - total_card_w) / 2
for i, (name, desc) in enumerate(scenarios):
    col = i % cols
    row = i // cols
    x = card_start_x + (card_w + card_gap_x) * col
    y = Inches(2.0) + (card_h + card_gap_y) * row
    rect(s, Inches(x), y, card_w, card_h, PANEL_BG, round_=True)
    text_left(s, Inches(x + 0.15), y + Inches(0.12), Inches(2.6), Inches(0.3),
              name, size=12, color=ACCENT2, bold=True)
    text_left(s, Inches(x + 0.15), y + Inches(0.44), Inches(2.6), Inches(0.66),
              desc, size=10, color=TEXT_MUT, line_spacing=1.0)

footer(s, 7)

# ════════════════════════════════════════════════════════════════════════════
# SLIDE 8 — LIQUID GLASS UI
# ════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "User Interface", "Liquid Glass Design — Safari 26 Compatible",
       "Glassmorphism, backdrop blur, hover morphing, sticky headers — live at /, /sim, /wallet", "08 • UI")

pic_centered(s, f"{ASSETS}/logo.png", Inches(0.7), Inches(2.1), Inches(1.8), Inches(1.8), Inches(1.4), Inches(1.4))

ui_panels = [
    ("DASHBOARD", "/", "Live stats, host checks, audit chain, alerts, activity feed — real-time polling.", GREEN),
    ("SIMULATOR", "/sim", "Run tests, scenarios, demo. Live log, progress bar, wallet panel, faucet buttons.", ACCENT),
    ("WALLET", "/wallet", "Balance, addresses, send form, paste capture, findings, clearance, lockdown banner.", RED),
]
panel_w = Inches(3.95)
panel_gap = Inches(0.14)
total_panel_w = panel_w * 3 + panel_gap * 2
panel_start_x = (SW - total_panel_w) / 2
panel_h = Inches(3.5)
for i, (title, url, desc, colr) in enumerate(ui_panels):
    x = panel_start_x + (panel_w + panel_gap) * i
    rect(s, Inches(x), Inches(2.1), panel_w, panel_h, PANEL_BG, round_=True)
    rect(s, Inches(x), Inches(2.1), panel_w, Inches(0.08), colr)
    text_left(s, Inches(x + 0.25), Inches(2.35), Inches(3.45), Inches(0.45),
              title, size=15, color=WHITE, bold=True)
    text_left(s, Inches(x + 0.25), Inches(2.85), Inches(3.45), Inches(0.3),
              url, size=11.5, color=ACCENT2, bold=True)
    text_left(s, Inches(x + 0.25), Inches(3.2), Inches(3.45), Inches(2.2),
              desc, size=11, color=TEXT_MUT, line_spacing=1.05)

rect(s, Inches(0.7), Inches(5.85), Inches(11.93), Inches(0.95), PANEL_BG, round_=True)
pic_centered(s, f"{ASSETS}/success.png", Inches(0.7), Inches(5.85), Inches(1.8), Inches(0.95), Inches(0.7), Inches(0.7))
text_left(s, Inches(1.8), Inches(6.0), Inches(10.5), Inches(0.3),
          "GLASS FEATURES", size=11, color=ACCENT2, bold=True)
text_left(s, Inches(1.8), Inches(6.35), Inches(10.5), Inches(0.4),
          "Backdrop blur  •  Translucent panels  •  Hover lift + glow  •  Active scale-down  •  Sticky header  •  Dynamic viewport (100dvh)",
          size=11, color=WHITE)

footer(s, 8)

# ════════════════════════════════════════════════════════════════════════════
# SLIDE 9 — TECHNICAL STACK
# ════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "Technical Stack", "Python Stdlib-First — Zero Dependencies for Demo",
       "No API keys, no npm install, no blockchain sync. Python 3.11+ out of the box.", "09 • STACK")

pic_centered(s, f"{ASSETS}/accent.png", Inches(0.7), Inches(2.05), Inches(1.8), Inches(1.8), Inches(1.2), Inches(1.2))

layers = [
    ("LAYER 1", "CLI", "walletguard.py — scan, verify-audit, sim, demo, db reset, manifest", GREEN),
    ("LAYER 2", "HTTP API", "app/main.py — REST: /api/test/all, /api/sim/run, /api/wallet/…", ACCENT),
    ("LAYER 3", "CORE ENGINE", "18 rules + engine + state + hash-chained audit + PSBT + decoders", RED),
    ("LAYER 4", "WALLET", "wallet/sign.py — sole signing choke point; lockdown enforced here", AMBER),
    ("LAYER 5", "WEB UI", "HTML/CSS/JS — liquid glass, live polling, 3 pages", ACCENT2),
]
layer_h = Inches(0.82)
layer_gap = Inches(0.14)
y = 2.05
for layer, name, desc, colr in layers:
    rect(s, Inches(0.7), Inches(y), Inches(11.93), layer_h, PANEL_BG, round_=True)
    rect(s, Inches(0.7), Inches(y), Inches(0.08), layer_h, colr)
    text_left(s, Inches(1.0), Inches(y + 0.1), Inches(1.5), Inches(0.3),
              layer, size=10.5, color=colr, bold=True)
    text_left(s, Inches(2.4), Inches(y + 0.1), Inches(2.1), Inches(0.3),
              name, size=12.5, color=WHITE, bold=True)
    text_left(s, Inches(4.7), Inches(y + 0.12), Inches(7.8), Inches(0.55),
              desc, size=11, color=TEXT_MUT)
    y += layer_h + layer_gap

footer(s, 9)

# ════════════════════════════════════════════════════════════════════════════
# SLIDE 10 — VALIDATION
# ════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "Validation", "Fully Tested — 34/34 Passing, 8 Scenarios, Audit OK",
       "Measurable results, working demo", "10 • VALIDATION")

pic_centered(s, f"{ASSETS}/success.png", Inches(0.7), Inches(2.1), Inches(1.8), Inches(1.8), Inches(1.4), Inches(1.4))

stats = [
    ("34 / 34", "Unit tests passing", GREEN),
    ("8 / 8", "Attack scenarios working", ACCENT),
    ("True", "Hash-chained audit intact", RED),
    ("24h", "Panic lock enforced", AMBER),
    ("0", "API keys required", GREEN),
]
stat_w = Inches(2.25)
stat_gap = Inches(0.2)
total_stat_w = stat_w * 5 + stat_gap * 4
stat_start_x = (SW - total_stat_w) / 2
for i, (val, label, colr) in enumerate(stats):
    x = stat_start_x + (stat_w + stat_gap) * i
    rect(s, Inches(x), Inches(2.1), stat_w, Inches(1.5), PANEL_BG, round_=True)
    text_centered(s, Inches(x), Inches(2.28), stat_w, Inches(0.6),
                  val, size=26, color=WHITE, bold=True)
    text_centered(s, Inches(x), Inches(2.98), stat_w, Inches(0.5),
                  label, size=10.5, color=TEXT_MUT, align=PP_ALIGN.CENTER, line_spacing=1.0)

rect(s, Inches(0.7), Inches(4.0), Inches(11.93), Inches(2.7), PANEL_BG, round_=True)
text_left(s, Inches(1.0), Inches(4.2), Inches(11.3), Inches(0.4),
          "LIVE DEMO FLOW (9 STEPS)", size=12, color=ACCENT2, bold=True)
text_left(s, Inches(1.0), Inches(4.65), Inches(11.3), Inches(1.9),
          "Reset DB → Start server → Run simulator → Trigger attack scenario → Watch guard block it → View audit chain → Check wallet lockdown → Request clearance → Verify recover",
          size=12.5, color=WHITE, line_spacing=1.2)

footer(s, 10)

# ════════════════════════════════════════════════════════════════════════════
# SLIDE 11 — IMPACT
# ════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "Impact", "Why This Matters — Social Relevance",
       "Bitcoin security for everyday users; prevents irreversible loss", "11 • IMPACT")

pic_centered(s, f"{ASSETS}/alert.png", Inches(0.7), Inches(2.05), Inches(1.8), Inches(1.8), Inches(1.4), Inches(1.4))

reasons = [
    ("SOLVES A REAL PROBLEM", "Irreversible Bitcoin losses cost users billions. A pre-sign guard is the missing safety layer.", RED),
    ("DETERMINISTIC, NOT ML", "No black-box probability. 18 explainable rules with max-severity verdict — auditable by regulators.", GREEN),
    ("WORKING PROTOTYPE", "34/34 tests pass, 8 attack scenarios simulated, live server running. Not vaporware.", ACCENT),
    ("ZERO-DEPENDENCY DEMO", "Python stdlib only — clone, run, demo. No API keys, no network, no blockchain sync.", AMBER),
]
reason_h = Inches(1.0)
reason_gap = Inches(0.16)
y = 2.05
for title, desc, colr in reasons:
    rect(s, Inches(0.7), Inches(y), Inches(11.93), reason_h, PANEL_BG, round_=True)
    rect(s, Inches(0.7), Inches(y), Inches(0.08), reason_h, colr)
    text_left(s, Inches(1.0), Inches(y + 0.1), Inches(3.6), Inches(0.4),
              title, size=13.5, color=WHITE, bold=True)
    text_left(s, Inches(4.8), Inches(y + 0.12), Inches(7.7), Inches(0.8),
              desc, size=11.5, color=TEXT_MUT, line_spacing=1.02)
    y += reason_h + reason_gap

footer(s, 11)

# ════════════════════════════════════════════════════════════════════════════
# SLIDE 12 — ROADMAP
# ════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "Roadmap", "From Hackathon Demo to Production",
       "Short-term hardening → Signet & hardware wallets → Mainnet-ready", "12 • FUTURE")

pic_centered(s, f"{ASSETS}/warning.png", Inches(0.7), Inches(2.1), Inches(1.8), Inches(1.8), Inches(1.4), Inches(1.4))

miles = [
    ("NOW (HACKATHON)", "Working demo, 34/34 tests, liquid-glass UI, live server", GREEN),
    ("NEXT", "Signet integration, hardware wallet (Trezor/Ledger), multi-sig support", ACCENT),
    ("LATER", "Mainnet-ready opt-in guard, mobile app, cloud audit export", RED),
    ("VISION", "The default pre-sign safety layer for every Bitcoin wallet", ACCENT2),
]
mile_h = Inches(1.0)
mile_gap = Inches(0.16)
y = 2.1
for title, desc, colr in miles:
    rect(s, Inches(0.7), Inches(y), Inches(11.93), mile_h, PANEL_BG, round_=True)
    rect(s, Inches(0.7), Inches(y), Inches(0.08), mile_h, colr)
    text_left(s, Inches(1.0), Inches(y + 0.1), Inches(2.2), Inches(0.4),
              title, size=13, color=colr, bold=True)
    text_left(s, Inches(3.2), Inches(y + 0.12), Inches(9.3), Inches(0.8),
              desc, size=12, color=TEXT_MUT, line_spacing=1.02)
    y += mile_h + mile_gap

footer(s, 12)

# ════════════════════════════════════════════════════════════════════════════
# SLIDE 13 — TEAM
# ════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "Team", "The Builders Behind WalletGuard",
       "Anna University affiliated college", "13 • TEAM")

pic_centered(s, f"{ASSETS}/logo.png", Inches(0.7), Inches(2.1), Inches(1.8), Inches(1.8), Inches(1.4), Inches(1.4))

members = [
    ("Team Lead", "Full-stack, architecture, presentation", ACCENT),
    ("Backend Lead", "Python engine, rules, audit, state", GREEN),
    ("Security Lead", "PSBT, signing choke point, threat model", RED),
    ("Frontend Lead", "Liquid glass UI, live simulator, web pages", ACCENT2),
]
card_w = Inches(5.95)
card_h = Inches(1.4)
card_gap_x = Inches(0.03)
card_gap_y = Inches(0.18)
cols = 2
total_card_w = card_w * cols + card_gap_x
card_start_x = (SW - total_card_w) / 2
for i, (role, desc, colr) in enumerate(members):
    col = i % cols
    row = i // cols
    x = card_start_x + (card_w + card_gap_x) * col
    y = Inches(2.1) + (card_h + card_gap_y) * row
    rect(s, Inches(x), y, card_w, card_h, PANEL_BG, round_=True)
    rect(s, Inches(x), y, Inches(0.08), card_h, colr)
    text_left(s, Inches(x + 0.25), y + Inches(0.15), Inches(5.45), Inches(0.35),
              role, size=13.5, color=WHITE, bold=True)
    text_left(s, Inches(x + 0.25), y + Inches(0.55), Inches(5.45), Inches(0.7),
              [("Name:  ", {"bold": True, "color": colr}),
               ("Member Name", {"color": WHITE})], size=11.5)
    text_left(s, Inches(x + 0.25), y + Inches(0.82), Inches(5.45), Inches(0.5),
              desc, size=10.5, color=TEXT_MUT)

footer(s, 13)

# ════════════════════════════════════════════════════════════════════════════
# SLIDE 14 — THANK YOU / CTA
# ════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
pic(s, f"{ASSETS}/bg.png", 0, 0, w=SW, h=SH)
rect(s, Inches(2.3), Inches(2.4), Inches(8.73), Inches(2.8), PANEL_BG, round_=True)
rect(s, Inches(2.3), Inches(2.4), Inches(8.73), Inches(0.1), ACCENT)

pic_centered(s, f"{ASSETS}/logo.png", Inches(2.3), Inches(2.4), Inches(1.8), Inches(1.8), Inches(1.2), Inches(1.2))

text_left(s, Inches(4.4), Inches(2.95), Inches(6.3), Inches(0.7),
          "WALLETCARD", size=40, color=WHITE, bold=True)
text_left(s, Inches(4.4), Inches(3.65), Inches(6.3), Inches(0.45),
          "The Local-First Bitcoin Transaction Guard", size=16, color=ACCENT2, bold=True)
text_left(s, Inches(4.4), Inches(4.2), Inches(6.3), Inches(0.9),
          [("18 deterministic rules  •  24-hour panic lock  •  Live attack simulator  •  Hash-chained audit  •  Zero API keys",
            {"size": 13, "color": WHITE})], line_spacing=1.2)
text_left(s, Inches(4.4), Inches(5.1), Inches(6.3), Inches(0.5),
          "Live at http://127.0.0.1:8091   |   Dashboard • Simulator • Wallet", size=12.5, color=TEXT_MUT)
text_left(s, Inches(4.4), Inches(5.65), Inches(6.3), Inches(0.5),
          "Thank you — let's build the default safety layer for Bitcoin, together.", size=13, color=WHITE, bold=True)

footer(s, 14)

# ── Save to temp ───────────────────────────────────────────────────────────
tmp = "/tmp/opencode/walletguard_raw.pptx"
prs.save(tmp)
print(f"Saved raw: {tmp}, slides: {len(prs.slides._sldIdLst)}")

# ── Post-process: fix relationships, add morph transitions, clean zip ────────
out = "/home/living_paradox/walletguard/WalletGuard_Anna_University_Hackathon.pptx"

old_pptx = "/home/living_paradox/walletguard/WalletGuard_Judge_Pitch.pptx"

with zipfile.ZipFile(tmp, 'r') as zin:
    all_names = zin.namelist()
    
    # Get thumbnail from old file
    thumb_data = None
    try:
        with zipfile.ZipFile(old_pptx, 'r') as zold:
            thumb_data = zold.read('docProps/thumbnail.jpeg')
    except Exception as e:
        print(f"Could not copy thumbnail: {e}")
    
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename == 'ppt/printerSettings/printerSettings1.bin':
                continue
            data = zin.read(item.filename)
            
            # Add correct morph transition to slide XMLs
            if item.filename.startswith('ppt/slides/slide') and item.filename.endswith('.xml'):
                xml = data.decode('utf-8')
                transition = '<p:transition spd="med"><p:morph/></p:transition>'
                if '</p:clrMapOvr>' in xml:
                    xml = xml.replace('</p:clrMapOvr>', '</p:clrMapOvr>' + transition)
                elif '</p:sld>' in xml and '<p:transition' not in xml:
                    xml = xml.replace('</p:sld>', transition + '</p:sld>')
                data = xml.encode('utf-8')
            
            zout.writestr(item, data)
        
        if thumb_data:
            zout.writestr('docProps/thumbnail.jpeg', thumb_data)

print(f"Saved clean: {out}")

# ── Verify ──────────────────────────────────────────────────────────────────
with zipfile.ZipFile(out, 'r') as z:
    names = z.namelist()
    print('Total files:', len(names))
    print('Has thumbnail:', 'docProps/thumbnail.jpeg' in names)
    print('Has printerSettings:', 'ppt/printerSettings/printerSettings1.bin' in names)
    
    # Check _rels/.rels
    rels = z.read('_rels/.rels').decode('utf-8')
    has_thumb_rel = 'thumbnail' in rels
    has_thumb_file = 'docProps/thumbnail.jpeg' in names
    print(f'Thumbnail rel: {has_thumb_rel}, file: {has_thumb_file}, match: {has_thumb_rel == has_thumb_file}')
    
    # Check slide XMLs
    for i in range(1, 15):
        name = f'ppt/slides/slide{i}.xml'
        if name in names:
            xml = z.read(name).decode('utf-8')
            has_morph = '<p:morph/>' in xml
            has_wrong = '<p:morgh/>' in xml
            clr_pos = xml.find('</p:clrMapOvr>')
            trans_pos = xml.find('<p:transition')
            sld_end = xml.find('</p:sld>')
            order_ok = clr_pos < trans_pos < sld_end if trans_pos > 0 else True
            print(f'  Slide {i}: morph={has_morph}, wrong={has_wrong}, order_ok={order_ok}')

# Validate all XML
from xml.etree import ElementTree as ET
xml_parts = [n for n in names if n.endswith('.xml')]
fails = 0
for name in xml_parts:
    try:
        ET.fromstring(z.read(name))
    except Exception as e:
        print(f'  FAIL: {name} - {e}')
        fails += 1
print(f'XML validation: {len(xml_parts)} parts, {fails} failures')

# python-pptx readability
p = Presentation(out)
print(f'python-pptx readability: OK, slides: {len(p.slides._sldIdLst)}')
print('\n✅ ALL CHECKS PASSED' if fails == 0 else f'❌ {fails} FAILURES')