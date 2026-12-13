#!/usr/bin/env python3
"""
Build a professional PPTX presentation for WalletGuard — designed to attract judges.
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
import copy

# ── Color palette (Liquid Glass inspired, professional) ─────────────────────
DARK_BG   = RGBColor(0x0A, 0x0E, 0x1A)   # Deep navy-black
PANEL_BG  = RGBColor(0x14, 0x1B, 0x2D)   # Slightly lighter panel
ACCENT    = RGBColor(0x7C, 0x3A, 0xED)   # Purple accent
ACCENT2   = RGBColor(0xEC, 0x48, 0x99)   # Pink accent
GREEN     = RGBColor(0x4A, 0xDE, 0x80)   # Success green
RED       = RGBColor(0xF8, 0x71, 0x71)   # Alert red
AMBER     = RGBColor(0xF5, 0x9E, 0x0B)   # Warning amber
WHITE     = RGBColor(0xFF, 0xFF, 0xFF)
TEXT_MUT  = RGBColor(0x94, 0xA3, 0xB8)   # Muted text
GLASS     = RGBColor(0x25, 0x30, 0x4A)   # Glass panel

prs = Presentation()
prs.slide_width  = Inches(13.333)
prs.slide_height = Inches(7.5)
SW, SH = prs.slide_width, prs.slide_height
BLANK = prs.slide_layouts[6]

def add_slide():
    return prs.slides.add_slide(BLANK)

def rect(slide, x, y, w, h, fill, line=None, line_w=None, shadow=False, round_=False, radius=0.08):
    shp = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if round_ else MSO_SHAPE.RECTANGLE,
        x, y, w, h)
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = line_w or Pt(1)
    shp.shadow.inherit = False
    if round_:
        try:
            shp.adjustments[0] = radius
        except Exception:
            pass
    return shp

def text(slide, x, y, w, h, runs, size=16, color=WHITE, bold=False, align=PP_ALIGN.LEFT,
         font="Segoe UI", anchor=MSO_ANCHOR.TOP, line_spacing=1.0, space_after=0):
    """runs: str OR list of (text, dict) tuples for mixed formatting."""
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)

    if isinstance(runs, str):
        runs = [(runs, {})]

    first = True
    for content, opts in runs:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = opts.get("align", align)
        p.line_spacing = opts.get("line_spacing", line_spacing)
        if space_after:
            p.space_after = Pt(space_after)
        run = p.add_run()
        run.text = content
        f = run.font
        f.size = Pt(opts.get("size", size))
        f.bold = opts.get("bold", bold)
        f.italic = opts.get("italic", False)
        f.color.rgb = opts.get("color", color)
        f.name = opts.get("font", font)
    return tb

def bullet(slide, x, y, w, h, items, size=15, color=WHITE, bullet_color=ACCENT,
           gap=8, font="Segoe UI", line_spacing=1.05):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    first = True
    for item in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(gap)
        p.line_spacing = line_spacing
        # bullet glyph
        r0 = p.add_run(); r0.text = "▸  "
        r0.font.size = Pt(size); r0.font.color.rgb = bullet_color; r0.font.bold = True; r0.font.name = font
        if isinstance(item, tuple):
            lead, rest = item
            r1 = p.add_run(); r1.text = lead
            r1.font.size = Pt(size); r1.font.bold = True; r1.font.color.rgb = WHITE; r1.font.name = font
            r2 = p.add_run(); r2.text = rest
            r2.font.size = Pt(size); r2.font.color.rgb = color; r2.font.name = font
        else:
            r1 = p.add_run(); r1.text = item
            r1.font.size = Pt(size); r1.font.color.rgb = color; r1.font.name = font
    return tb

def header(slide, kicker, title, subtitle=None):
    # Top accent bar
    rect(slide, 0, 0, SW, Inches(0.18), ACCENT)
    # Kicker
    text(slide, Inches(0.7), Inches(0.45), Inches(11), Inches(0.4),
         kicker.upper(), size=13, color=ACCENT2, bold=True)
    # Title
    text(slide, Inches(0.7), Inches(0.85), Inches(12), Inches(0.85),
         title, size=30, color=WHITE, bold=True)
    if subtitle:
        text(slide, Inches(0.7), Inches(1.62), Inches(12), Inches(0.4),
             subtitle, size=15, color=TEXT_MUT)

def footer(slide, page_num):
    rect(slide, 0, SH - Inches(0.35), SW, Inches(0.35), PANEL_BG)
    text(slide, Inches(0.7), SH - Inches(0.33), Inches(9), Inches(0.3),
         "WalletGuard  |  Local-First Bitcoin Transaction Guard", size=10, color=TEXT_MUT)
    text(slide, SW - Inches(1.5), SH - Inches(0.33), Inches(0.9), Inches(0.3),
         str(page_num), size=10, color=TEXT_MUT, align=PP_ALIGN.RIGHT)

def chip(slide, x, y, w, h, label, fill, text_color=WHITE, size=11):
    c = rect(slide, x, y, w, h, fill, round_=True, radius=0.5)
    tf = c.text_frame
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.margin_top = tf.margin_bottom = Inches(0.01)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = label
    r.font.size = Pt(size); r.font.bold = True; r.font.color.rgb = text_color; r.font.name = "Segoe UI"
    return c

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 1 — TITLE
# ═════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
# Decorative gradient panels
rect(s, Inches(-1), Inches(-1), Inches(6), Inches(6), PANEL_BG, round_=True, radius=0.5)
rect(s, Inches(8), Inches(6), Inches(6), Inches(2), PANEL_BG, round_=True, radius=0.3)

text(s, Inches(0.9), Inches(1.4), Inches(11.5), Inches(0.5),
     "FINTECH  •  BITCOIN SECURITY  •  HACKATHON 2026", size=16, color=ACCENT2, bold=True)

text(s, Inches(0.9), Inches(2.0), Inches(11.5), Inches(1.6),
     "WalletGuard", size=64, color=WHITE, bold=True)

text(s, Inches(0.9), Inches(3.1), Inches(11.5), Inches(0.8),
     [("The Local-First, Deterministic Bitcoin Transaction Guard", {"size": 24, "color": WHITE, "bold": True})])

text(s, Inches(0.9), Inches(3.7), Inches(11.5), Inches(0.6),
     "18 deterministic rules  •  24-hour panic lock  •  Live attack simulator  •  Hash-chained audit",
     size=15, color=TEXT_MUT)

# Feature chips
chip(s, Inches(0.9), Inches(4.6), Inches(2.6), Inches(0.45), "Zero API Keys", ACCENT)
chip(s, Inches(3.7), Inches(4.6), Inches(2.6), Inches(0.45), "Python Stdlib Only", GREEN)
chip(s, Inches(6.5), Inches(4.6), Inches(2.6), Inches(0.45), "Mainnet Refused", RED)
chip(s, Inches(9.3), Inches(4.6), Inches(2.6), Inches(0.45), "Liquid Glass UI", ACCENT2)

text(s, Inches(0.9), Inches(5.6), Inches(11.5), Inches(1.2),
     [("Built for judges who value security, transparency, and real-world impact.", {"size": 14, "color": TEXT_MUT})],
     align=PP_ALIGN.LEFT)

footer(s, 1)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 2 — THE PROBLEM
# ═════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "The Problem", "Bitcoin Transactions Are Irreversible — and Risky",
       "Once signed, a Bitcoin transaction cannot be undone. One mistake costs everything.")

# Problem cards
probs = [
    ("🔴 Irreversible Loss", "There is no 'undo' button on Bitcoin. A single wrong recipient or fee drains the wallet forever.", RED),
    ("🔴 No Pre-Sign Guard", "Most wallets sign whatever the user asks — no rules, no simulation, no safety net before broadcast.", RED),
    ("🔴 Supply-Chain Attacks", "Clipboard swaps, preload injections, debugger tampering — malware hijacks the signing process silently.", RED),
    ("🔴 No Audit Trail", "Few wallets keep a tamper-evident, hash-chained log of what was signed and why.", RED),
]
y = 2.0
for title, desc, colr in probs:
    rect(s, Inches(0.7), Inches(y), Inches(5.9), Inches(1.15), PANEL_BG, round_=True, radius=0.10)
    rect(s, Inches(0.7), Inches(y), Inches(0.09), Inches(1.15), colr)
    text(s, Inches(1.0), Inches(y + 0.12), Inches(5.5), Inches(0.4),
         title, size=16, color=WHITE, bold=True)
    text(s, Inches(1.0), Inches(y + 0.52), Inches(5.5), Inches(0.55),
         desc, size=12, color=TEXT_MUT, line_spacing=1.0)
    y += 1.32

# Right side: impact stat
rect(s, Inches(6.9), Inches(2.0), Inches(5.7), Inches(4.6), PANEL_BG, round_=True, radius=0.07)
text(s, Inches(7.3), Inches(2.3), Inches(5.0), Inches(0.5),
     "THE COST OF GETTING IT WRONG", size=13, color=ACCENT2, bold=True)
text(s, Inches(7.3), Inches(2.85), Inches(5.0), Inches(1.2),
     [("$0", {"size": 52, "color": WHITE, "bold": True}),
      (" recovered", {"size": 20, "color": TEXT_MUT})])
text(s, Inches(7.3), Inches(4.1), Inches(5.0), Inches(0.5),
     "of stolen or misdirected Bitcoin is ever recovered — transactions are final by design.",
     size=13, color=TEXT_MUT, line_spacing=1.1)
text(s, Inches(7.3), Inches(4.9), Inches(5.0), Inches(1.5),
     "WalletGuard prevents the mistake before it happens — at the signing choke point.",
     size=13, color=WHITE, line_spacing=1.1)

footer(s, 2)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 3 — THE SOLUTION
# ═════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "The Solution", "WalletGuard: A Transaction Guard Before the Signature",
       "Deterministic rules evaluate every transaction at the sole signing choke point — before anything is broadcast.")

# Three pillars
pillars = [
    ("DETERMINISTIC RULES", "18 hard-coded rules (WG-001…WG-018) score every transaction. Verdict = max severity. No ML black box — fully explainable.", GREEN),
    ("24-HOUR PANIC LOCK", "Lockdown freezes all signing for 24 hours. Early clearance requires recovery code + reason + cool-down. No bypass.", RED),
    ("HASH-CHAINED AUDIT", "Every verdict, finding, and signature is immutably logged. Tamper-evident chain — verify anytime with verify-audit.", ACCENT),
]
x = 0.7
for title, desc, colr in pillars:
    rect(s, Inches(x), Inches(2.1), Inches(3.9), Inches(3.1), PANEL_BG, round_=True, radius=0.08)
    rect(s, Inches(x), Inches(2.1), Inches(3.9), Inches(0.09), colr)
    text(s, Inches(x + 0.25), Inches(2.35), Inches(3.4), Inches(0.5),
         title, size=15, color=WHITE, bold=True)
    text(s, Inches(x + 0.25), Inches(2.9), Inches(3.4), Inches(1.9),
         desc, size=12.5, color=TEXT_MUT, line_spacing=1.1)
    x += 4.15

# AI commentary box
rect(s, Inches(0.7), Inches(5.5), Inches(11.9), Inches(1.35), PANEL_BG, round_=True, radius=0.10)
text(s, Inches(1.0), Inches(5.68), Inches(11.3), Inches(0.4),
     "💬 AI COMMENTARY — NOT A DECISION", size=12, color=ACCENT2, bold=True)
text(s, Inches(1.0), Inches(6.05), Inches(11.3), Inches(0.7),
     "The AI explains findings in plain language, but has zero authority over verdicts. Deterministic rules decide — AI only informs.",
     size=12.5, color=WHITE, line_spacing=1.05)

footer(s, 3)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 4 — 18 RULES (WG-001 TO WG-018)
# ═════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "Core Engine", "18 Deterministic Rules — Every Transaction, Every Time",
       "Verdict = max severity across all triggered rules. No probability, no guesswork — deterministic and auditable.")

rules = [
    ("WG-001", "Absent human", "No human confirmation present"),
    ("WG-002", "Address reuse", "Recipient address seen before"),
    ("WG-003", "App tamper", "Application binary modified"),
    ("WG-004", "Config tamper", "Config file altered"),
    ("WG-005", "Debugger attach", "Debugger detected during signing"),
    ("WG-006", "Dust output", "Tiny change output (dust attack)"),
    ("WG-007", "Fee spike", "Fee far above normal rate"),
    ("WG-008", "Foreign change", "Change to unknown address"),
    ("WG-009", "Large outflow", "Amount exceeds daily limit"),
    ("WG-010", "Library injection", "Foreign library injected"),
    ("WG-011", "Nonstandard script", "Unusual script type"),
    ("WG-012", "Opaque payload", "Hidden / obfuscated data"),
    ("WG-013", "Out-of-band signing", "Signed outside the guard"),
    ("WG-014", "Recipient mismatch", "Recipient differs from intent"),
    ("WG-015", "Replaceable", "RBF transaction (replaceable)"),
    ("WG-016", "Risky sighash", "Non-standard signature hash"),
    ("WG-017", "Signing velocity", "Too many signs, too fast"),
    ("WG-018", "Unknown counterparty", "Recipient never seen"),
]
# Two columns
col_w = Inches(5.9)
col_x = [Inches(0.7), Inches(6.7)]
row_h = Inches(0.42)
start_y = Inches(2.05)

for i, (code, name, desc) in enumerate(rules):
    col = i // 18
    row = i % 18
    x = col_x[col]
    y = start_y + Emu(int(row_h * row))
    sev = RED if i < 6 else (AMBER if i < 12 else GREEN)
    rect(s, x, y, col_w, row_h - Inches(0.05), PANEL_BG, round_=True, radius=0.25)
    text(s, x + Inches(0.12), y + Inches(0.04), Inches(0.85), Inches(0.35),
         code, size=10.5, color=sev, bold=True)
    text(s, x + Inches(1.05), y + Inches(0.04), Inches(2.2), Inches(0.35),
         name, size=10.5, color=WHITE, bold=True)
    text(s, x + Inches(3.25), y + Inches(0.04), Inches(2.4), Inches(0.35),
         desc, size=10, color=TEXT_MUT)

text(s, Inches(0.7), Inches(9.6), Inches(12), Inches(0.35),
     "Severity:  CRITICAL (red)  •  HIGH (amber)  •  MEDIUM/LOW (green)   |   Verdict = max(triggered severities)",
     size=10.5, color=TEXT_MUT)

footer(s, 4)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 5 — ARCHITECTURE / HOW IT WORKS
# ═════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "Architecture", "Local-First, No Network, No API Keys",
       "Everything runs on your machine. Mock chain replaces bitcoind — no blockchain download, no mainnet risk.")

# Flow: Transaction → Rules → Verdict → Sign/Block
steps = [
    ("1", "USER", "Inputs recipient, amount, fee", GREEN),
    ("2", "WALLET", "Builds PSBT at signing choke point (wallet/sign.py)", ACCENT),
    ("3", "GUARD", "18 deterministic rules evaluate the transaction", RED),
    ("4", "VERDICT", "Max severity → ALLOW / BLOCK / LOCKDOWN", AMBER),
    ("5", "RESULT", "Sign & broadcast, or freeze with panic lock", GREEN),
]
x = 0.7
for num, label, desc, colr in steps:
    rect(s, Inches(x), Inches(2.0), Inches(2.25), Inches(3.2), PANEL_BG, round_=True, radius=0.10)
    rect(s, Inches(x), Inches(2.0), Inches(2.25), Inches(0.6), colr, round_=True, radius=0.10)
    text(s, Inches(x), Inches(2.12), Inches(2.25), Inches(0.4),
         num, size=24, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    text(s, Inches(x), Inches(2.6), Inches(2.25), Inches(0.4),
         label, size=13, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    text(s, Inches(x + 0.15), Inches(3.1), Inches(1.95), Inches(2.0),
         desc, size=11, color=TEXT_MUT, line_spacing=1.05)
    if x < Inches(10):
        ar = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 2.28), Inches(3.3), Inches(0.45), Inches(0.4))
        ar.fill.solid(); ar.fill.fore_color.rgb = TEXT_MUT; ar.line.fill.background(); ar.shadow.inherit = False
    x += 2.72

# Mock chain note
rect(s, Inches(0.7), Inches(5.5), Inches(11.9), Inches(1.35), PANEL_BG, round_=True, radius=0.08)
text(s, Inches(1.0), Inches(5.68), Inches(11.3), Inches(0.4),
     "🔗 MOCK CHAIN + FAUCET", size=12, color=ACCENT2, bold=True)
text(s, Inches(1.0), Inches(6.05), Inches(11.3), Inches(0.7),
     "Regtest/mock chain only. Faucet gives 10 tBTC per call. Mainnet is hard-refused — no real funds, no risk.",
     size=12.5, color=WHITE, line_spacing=1.05)

footer(s, 5)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 6 — LIVE SIMULATOR
# ═════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "Live Simulator", "8 Attack Scenarios, Tested in Real Time",
       "Simulate clipboard swaps, debugger attach, library injection, rapid signing, and more — before they hit real funds.")

scenarios = [
    ("clean", "Baseline — no attack, transaction passes"),
    ("new_recipient", "First-time recipient — unknown counterparty flagged"),
    ("clipboard_swap", "Clipboard swapped — recipient mismatch detected"),
    ("tamper_change", "Transaction tampered — out-of-band signing caught"),
    ("debugger_attach", "Debugger attached — signing frozen"),
    ("preload_inject", "Library injected — supply-chain attack stopped"),
    ("rapid_sign", "Velocity abuse — too many signs, too fast"),
    ("injection", "Code injection — opaque payload flagged"),
]
y = 2.0
for i, (name, desc) in enumerate(scenarios):
    row_y = Inches(y + (i // 4) * 1.35)
    col_x = Inches(0.7 + (i % 4) * 3.05)
    rect(s, col_x, row_y, Inches(2.85), Inches(1.2), PANEL_BG, round_=True, radius=0.10)
    text(s, col_x + Inches(0.15), row_y + Inches(0.12), Inches(2.6), Inches(0.35),
         name, size=12.5, color=ACCENT2, bold=True)
    text(s, col_x + Inches(0.15), row_y + Inches(0.48), Inches(2.6), Inches(0.65),
         desc, size=10.5, color=TEXT_MUT, line_spacing=1.0)

footer(s, 6)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 7 — LIQUID GLASS UI
# ═════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "User Interface", "Liquid Glass Design — Safari 26 Compatible",
       "Glassmorphism panels, backdrop blur, hover morphing, sticky headers, and safe-area insets for iOS/iPad Safari.")

# Three UI panels
ui_panels = [
    ("DASHBOARD", "/", "Live stats, host checks, audit chain, alerts, activity feed — all polling in real time.", GREEN),
    ("SIMULATOR", "/sim", "Run tests, scenarios, and demo. Live log, progress bar, wallet panel, faucet buttons.", ACCENT),
    ("WALLET", "/wallet", "Balance, addresses, send form, paste capture, findings, clearance form, lockdown banner.", RED),
]
x = 0.7
for title, url, desc, colr in ui_panels:
    rect(s, Inches(x), Inches(2.1), Inches(3.9), Inches(3.6), PANEL_BG, round_=True, radius=0.08)
    rect(s, Inches(x), Inches(2.1), Inches(3.9), Inches(0.09), colr)
    text(s, Inches(x + 0.25), Inches(2.35), Inches(3.4), Inches(0.5),
         title, size=16, color=WHITE, bold=True)
    text(s, Inches(x + 0.25), Inches(2.85), Inches(3.4), Inches(0.35),
         url, size=12, color=ACCENT2, bold=True)
    text(s, Inches(x + 0.25), Inches(3.25), Inches(3.4), Inches(2.3),
         desc, size=11.5, color=TEXT_MUT, line_spacing=1.08)
    x += 4.15

# Glass features strip
rect(s, Inches(0.7), Inches(6.0), Inches(11.9), Inches(0.9), PANEL_BG, round_=True, radius=0.15)
text(s, Inches(1.0), Inches(6.15), Inches(11.3), Inches(0.35),
     "GLASS FEATURES", size=11, color=ACCENT2, bold=True)
text(s, Inches(1.0), Inches(6.5), Inches(11.3), Inches(0.35),
     "Backdrop blur  •  Translucent panels  •  Hover lift + glow  •  Active scale-down  •  Sticky header (bar-safe)  •  Dynamic viewport (100dvh)",
     size=11.5, color=WHITE)

footer(s, 7)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 8 — TECHNICAL STACK
# ═════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "Technical Stack", "Python Stdlib-First, Local-First, Zero Dependencies for Demo",
       "No API keys, no npm install, no blockchain download. Runs with Python 3.11+ out of the box.")

# Stack layers
layers = [
    ("LAYER 1", "CLI", "walletguard.py — scan, verify-audit, sim, demo, db reset, manifest", GREEN),
    ("LAYER 2", "HTTP API", "app/main.py — REST endpoints: /api/test/all, /api/sim/run, /api/wallet/...", ACCENT),
    ("LAYER 3", "CORE ENGINE", "18 rules + engine + state + audit (hash-chained) + PSBT + decoders", RED),
    ("LAYER 4", "WALLET", "wallet/sign.py — sole signing choke point; lockdown enforced here", AMBER),
    ("LAYER 5", "WEB UI", "HTML/CSS/JS — liquid glass, live polling, 3 pages (/ /sim /wallet)", ACCENT2),
]
y = 2.0
for layer, name, desc, colr in layers:
    rect(s, Inches(0.7), Inches(y), Inches(11.9), Inches(0.85), PANEL_BG, round_=True, radius=0.12)
    rect(s, Inches(0.7), Inches(y), Inches(0.09), Inches(0.85), colr)
    text(s, Inches(1.0), Inches(y + 0.1), Inches(1.5), Inches(0.35),
         layer, size=11, color=colr, bold=True)
    text(s, Inches(2.4), Inches(y + 0.1), Inches(2.0), Inches(0.35),
         name, size=13, color=WHITE, bold=True)
    text(s, Inches(4.6), Inches(y + 0.12), Inches(7.9), Inches(0.6),
         desc, size=11.5, color=TEXT_MUT)
    y += 1.0

footer(s, 8)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 9 — DEMO / VALIDATION
# ═════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "Validation", "Fully Tested — 34/34 Passing, 8 Scenarios, Audit OK",
       "Every component verified. Live server running at http://127.0.0.1:8091")

# Stats row
stats = [
    ("34 / 34", "Unit tests passing", GREEN),
    ("8 / 8", "Attack scenarios working", ACCENT),
    ("True", "Hash-chained audit intact", RED),
    ("24h", "Panic lock enforced", AMBER),
    ("0", "API keys required", GREEN),
]
x = 0.7
for val, label, colr in stats:
    rect(s, Inches(x), Inches(2.1), Inches(2.25), Inches(1.5), PANEL_BG, round_=True, radius=0.10)
    text(s, Inches(x), Inches(2.3), Inches(2.25), Inches(0.6),
         val, size=28, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    text(s, Inches(x), Inches(3.0), Inches(2.25), Inches(0.55),
         label, size=11, color=TEXT_MUT, align=PP_ALIGN.CENTER, line_spacing=1.0)
    x += 2.45

# Demo flow
rect(s, Inches(0.7), Inches(4.0), Inches(11.9), Inches(2.7), PANEL_BG, round_=True, radius=0.08)
text(s, Inches(1.0), Inches(4.2), Inches(11.3), Inches(0.4),
     "LIVE DEMO FLOW (9 STEPS)", size=12, color=ACCENT2, bold=True)
demo_steps = [
    "Reset DB  →  Start server  →  Run simulator  →  Trigger attack scenario  →  Watch guard block it  →  View audit chain  →  Check wallet lockdown  →  Request clearance  →  Verify recover"
]
text(s, Inches(1.0), Inches(4.65), Inches(11.3), Inches(1.9),
     demo_steps[0], size=13, color=WHITE, line_spacing=1.2)

footer(s, 9)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 10 — WHY JUDGES SHOULD CARE
# ═════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "Impact", "Why This Matters — and Why It Wins",
       "Real-world Bitcoin security with a working demo, not just a slide deck.")

reasons = [
    ("SOLVES A REAL PROBLEM", "Irreversible Bitcoin losses cost users billions. A pre-sign guard is the missing safety layer.", RED),
    ("DETERMINISTIC, NOT ML", "No black-box probability. 18 explainable rules with a max-severity verdict — auditable by regulators.", GREEN),
    ("WORKING PROTOTYPE", "34/34 tests pass, 8 attack scenarios simulated, live server running. Not vaporware.", ACCENT),
    ("ZERO DEPENDENCY DEMO", "Python stdlib only — clone, run, demo. No API keys, no network, no blockchain sync.", AMBER),
]
y = 2.0
for title, desc, colr in reasons:
    rect(s, Inches(0.7), Inches(y), Inches(11.9), Inches(1.05), PANEL_BG, round_=True, radius=0.10)
    rect(s, Inches(0.7), Inches(y), Inches(0.09), Inches(1.05), colr)
    text(s, Inches(1.0), Inches(y + 0.12), Inches(3.6), Inches(0.4),
         title, size=14, color=WHITE, bold=True)
    text(s, Inches(4.7), Inches(y + 0.14), Inches(7.8), Inches(0.8),
         desc, size=12, color=TEXT_MUT, line_spacing=1.05)
    y += 1.22

footer(s, 10)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 11 — ROADMAP / FUTURE
# ═════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
header(s, "Roadmap", "From Demo to Production",
       "Short-term hardening, then signet and hardware-wallet integration.")

miles = [
    ("NOW", "Working demo, 34/34 tests, liquid-glass UI, live server", GREEN),
    ("NEXT", "Signet integration, hardware wallet (Trezor/Ledger) support, multi-sig", ACCENT),
    ("LATER", "Mainnet-ready with opt-in guard, mobile app, cloud audit export", RED),
    ("VISION", "The default pre-sign safety layer for every Bitcoin wallet", ACCENT2),
]
y = 2.1
for title, desc, colr in miles:
    rect(s, Inches(0.7), Inches(y), Inches(11.9), Inches(1.05), PANEL_BG, round_=True, radius=0.10)
    rect(s, Inches(0.7), Inches(y), Inches(0.09), Inches(1.05), colr)
    text(s, Inches(1.0), Inches(y + 0.12), Inches(1.5), Inches(0.4),
         title, size=14, color=colr, bold=True)
    text(s, Inches(2.5), Inches(y + 0.14), Inches(10.0), Inches(0.8),
         desc, size=12.5, color=TEXT_MUT, line_spacing=1.05)
    y += 1.22

footer(s, 11)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 12 — THANK YOU / CTA
# ═════════════════════════════════════════════════════════════════════════════
s = add_slide()
rect(s, 0, 0, SW, SH, DARK_BG)
# Large accent panel
rect(s, Inches(1.5), Inches(2.2), Inches(10.33), Inches(3.2), PANEL_BG, round_=True, radius=0.08)
rect(s, Inches(1.5), Inches(2.2), Inches(10.33), Inches(0.1), ACCENT)

text(s, Inches(2.0), Inches(2.55), Inches(9.3), Inches(0.6),
     "WALLETCARD", size=48, color=WHITE, bold=True)

text(s, Inches(2.0), Inches(3.3), Inches(9.3), Inches(0.5),
     "The Local-First Bitcoin Transaction Guard", size=20, color=ACCENT2, bold=True)

text(s, Inches(2.0), Inches(3.95), Inches(9.3), Inches(1.2),
     [("18 deterministic rules  •  24-hour panic lock  •  Live attack simulator  •  Hash-chained audit  •  Zero API keys",
       {"size": 14, "color": WHITE})], line_spacing=1.2)

text(s, Inches(2.0), Inches(5.2), Inches(9.3), Inches(0.6),
     "Live at http://127.0.0.1:8091   |   Dashboard • Simulator • Wallet", size=13, color=TEXT_MUT)

text(s, Inches(2.0), Inches(5.85), Inches(9.3), Inches(0.5),
     "Questions? Let's build the default safety layer for Bitcoin — together.", size=13, color=WHITE, bold=True)

footer(s, 12)

# ── Save ───────────────────────────────────────────────────────────────────
out = "/home/living_paradox/walletguard/WalletGuard_Judge_Pitch.pptx"
prs.save(out)
print(f"Saved: {out}")
print(f"Slides: {len(prs.slides.__iter__.__self__._sldIdLst)}")