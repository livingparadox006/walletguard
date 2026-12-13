#!/usr/bin/env python3
"""
WalletGuard - NEW deck built from scratch for HackZ'26.
Cyber theme with REAL template imagery + real project numbers.
Pure python-pptx output; strict alignment grid.
"""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# ── Palette ───────────────────────────────────────────────────────────────
BG      = RGBColor(0x07, 0x0D, 0x1A)
GRID    = RGBColor(0x0D, 0x16, 0x26)
PANEL   = RGBColor(0x0F, 0x1B, 0x2D)
PANEL2  = RGBColor(0x13, 0x22, 0x3A)
CODE_BG = RGBColor(0x05, 0x0A, 0x14)
TEAL    = RGBColor(0x2E, 0xE6, 0xA8)
CYAN    = RGBColor(0x22, 0xD3, 0xEE)
VIOLET  = RGBColor(0x8B, 0x5C, 0xF6)
BTC     = RGBColor(0xF7, 0x93, 0x1A)
TEXT    = RGBColor(0xE8, 0xEE, 0xF7)
MUTED   = RGBColor(0x8F, 0xA0, 0xB8)
DIM     = RGBColor(0x5A, 0x6B, 0x82)
LINE    = RGBColor(0x1E, 0x2E, 0x45)
RED     = RGBColor(0xF8, 0x71, 0x71)
AMBER   = RGBColor(0xFB, 0xBF, 0x24)
GREEN   = RGBColor(0x4A, 0xDE, 0x80)
WHITE   = RGBColor(0xFF, 0xFF, 0xFF)

IMG = "/tmp/opencode/deck_images"
ASSETS = "/home/living_paradox/walletguard/assets"

SW, SH = 13.333, 7.5
M = 0.8
CW = SW - 2 * M
FONT = "Segoe UI"
MONO = "Consolas"

prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)
BLANK = prs.slide_layouts[6]


def In(v):
    return Inches(v)


def slide(with_grid=True, fill=BG):
    s = prs.slides.add_slide(BLANK)
    if fill is not None:
        bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, In(SW), In(SH))
        bg.fill.solid(); bg.fill.fore_color.rgb = fill
        bg.line.fill.background(); bg.shadow.inherit = False
    if with_grid:
        x = 1.2
        while x < SW - 0.1:
            g = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, In(x), 0, In(0.008), In(SH))
            g.fill.solid(); g.fill.fore_color.rgb = GRID
            g.line.fill.background(); g.shadow.inherit = False
            x += 1.55
        y = 1.0
        while y < SH - 0.1:
            g = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, In(y), In(SW), In(0.008))
            g.fill.solid(); g.fill.fore_color.rgb = GRID
            g.line.fill.background(); g.shadow.inherit = False
            y += 1.3
    return s


def rect(s, x, y, w, h, fill, line=None, lw=1.0):
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, In(x), In(y), In(w), In(h))
    r.fill.solid(); r.fill.fore_color.rgb = fill
    if line is None:
        r.line.fill.background()
    else:
        r.line.color.rgb = line; r.line.width = Pt(lw)
    r.shadow.inherit = False
    return r


def oval(s, x, y, w, h, fill, line=None):
    o = s.shapes.add_shape(MSO_SHAPE.OVAL, In(x), In(y), In(w), In(h))
    o.fill.solid(); o.fill.fore_color.rgb = fill
    if line is None:
        o.line.fill.background()
    else:
        o.line.color.rgb = line; o.line.width = Pt(1)
    o.shadow.inherit = False
    return o


def brackets(s, x, y, w, h, color=TEAL, ln=0.18, th=0.02):
    rect(s, x, y, ln, th, color)
    rect(s, x, y, th, ln, color)
    rect(s, x + w - ln, y, ln, th, color)
    rect(s, x + w - th, y, th, ln, color)
    rect(s, x, y + h - th, ln, th, color)
    rect(s, x, y + h - ln, th, ln, color)
    rect(s, x + w - ln, y + h - th, ln, th, color)
    rect(s, x + w - th, y + h - ln, th, ln, color)


def textbox(s, x, y, w, h, runs, size=14, color=TEXT, bold=False,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.0, font=FONT):
    tb = s.shapes.add_textbox(In(x), In(y), In(w), In(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = In(0.02)
    tf.margin_top = tf.margin_bottom = In(0.01)
    if isinstance(runs, str):
        runs = [(runs, {})]
    first = True
    for content, opts in runs:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = opts.get("align", align)
        p.line_spacing = opts.get("spacing", spacing)
        r = p.add_run(); r.text = content
        f = r.font
        f.size = Pt(opts.get("size", size))
        f.bold = opts.get("bold", bold)
        f.color.rgb = opts.get("color", color)
        f.name = opts.get("font", font)
    return tb


def bitcoin_coin(s, x, y, d):
    """Simple Bitcoin coin motif drawn with shapes (no font glyph needed)."""
    oval(s, x, y, d, d, BTC)
    textbox(s, x, y + d * 0.16, d, d * 0.6, "B", size=int(d * 40), color=WHITE,
            bold=True, align=PP_ALIGN.CENTER, font="Arial")
    bar_w = d * 0.045
    bx = x + d * 0.53
    rect(s, bx, y + d * 0.14, bar_w, d * 0.18, WHITE)
    rect(s, bx, y + d * 0.68, bar_w, d * 0.18, WHITE)


def pic(s, name, x, y, w, h):
    return s.shapes.add_picture(f"{IMG}/{name}", In(x), In(y), width=In(w), height=In(h))


def header(s, kicker, title, subtitle=None, page=None):
    rect(s, M, 0.50, 0.5, 0.05, TEAL)
    textbox(s, M + 0.6, 0.38, 8.5, 0.28, kicker.upper(), size=10.5, color=TEAL, bold=True, font=MONO)
    textbox(s, M, 0.73, CW, 0.6, title, size=23, color=TEXT, bold=True)
    if subtitle:
        textbox(s, M, 1.30, CW, 0.32, subtitle, size=11.5, color=MUTED)
    if page:
        textbox(s, SW - M - 1.0, 0.40, 1.0, 0.26, page, size=9.5, color=DIM,
                align=PP_ALIGN.RIGHT, font=MONO)


def footer(s, n):
    rect(s, M, SH - 0.45, CW, 0.012, LINE)
    textbox(s, M, SH - 0.38, 9, 0.22, "WalletGuard  ·  HackZ'26  ·  CSEA-CEG, Anna University",
            size=8.5, color=DIM)
    textbox(s, SW - M - 0.5, SH - 0.38, 0.5, 0.22, str(n), size=8.5, color=DIM, align=PP_ALIGN.RIGHT)


def panel(s, x, y, w, h, num, title, body, accent=TEAL, body_size=9.5, hud=False):
    rect(s, x, y, w, h, PANEL)
    rect(s, x, y, w, 0.05, accent)
    if hud:
        brackets(s, x, y, w, h, color=accent, ln=0.14, th=0.015)
    textbox(s, x + 0.2, y + 0.15, 0.5, 0.35, num, size=16, color=accent, bold=True, font=MONO)
    textbox(s, x + 0.68, y + 0.17, w - 0.85, 0.3, title, size=12, color=TEXT, bold=True)
    textbox(s, x + 0.2, y + 0.55, w - 0.4, h - 0.65, body, size=body_size, color=MUTED, spacing=1.06)


def panels3(s, y, h, items, body_size=9.5):
    gap = 0.28
    w = (CW - gap * (len(items) - 1)) / len(items)
    for i, (num, title, body, accent) in enumerate(items):
        panel(s, M + i * (w + gap), y, w, h, num, title, body, accent, body_size)


def code_block(s, x, y, w, h, lines, size=9):
    rect(s, x, y, w, h, CODE_BG, line=LINE, lw=0.5)
    rect(s, x, y, 0.05, h, TEAL)
    textbox(s, x + 0.18, y + 0.08, w - 0.36, h - 0.16,
            [(ln, {"font": MONO, "size": size, "color": TEXT}) for ln in lines],
            spacing=1.2)


def table(s, data, x, y, w, row_h, widths, highlight=None, font_size=9.5, header_size=9.5):
    ncols = len(data[0])
    scale = w / sum(widths)
    xs = []
    cx = x
    for cwv in widths:
        xs.append((cx, cwv * scale))
        cx += cwv * scale
    for ri, row in enumerate(data):
        yy = y + row_h * ri
        for ci, cell in enumerate(row):
            fill = PANEL2 if ri == 0 else (
                PANEL2 if (highlight is not None and ri == highlight) else
                (PANEL if ri % 2 else BG))
            rect(s, xs[ci][0], yy, xs[ci][1], row_h, fill, line=LINE, lw=0.4)
            color = TEAL if ri == 0 else TEXT
            bold = ri == 0 or (highlight is not None and ri == highlight)
            textbox(s, xs[ci][0] + 0.08, yy + 0.02, xs[ci][1] - 0.16, row_h - 0.04,
                    cell, size=header_size if ri == 0 else font_size,
                    color=color, bold=bold, anchor=MSO_ANCHOR.MIDDLE, spacing=1.0)


# ═══════════════════════════════════════════════════════════════════════════
# 1 · COVER  (navy shield hero image + real numbers)
# ═══════════════════════════════════════════════════════════════════════════
s = slide(with_grid=False)
pic(s, "shield_hero.jpg", 0, 0, SW, SH)

textbox(s, M, 4.42, 7.6, 0.3, "> HACKZ'26 · CSEA-CEG · ANNA UNIVERSITY, CHENNAI",
        size=11, color=TEAL, bold=True, font=MONO)
textbox(s, M, 4.78, 7.9, 1.0, "WalletGuard", size=52, color=WHITE, bold=True)
textbox(s, M, 5.78, 7.6, 0.4,
        "A self-custody Bitcoin payment wallet with a built-in transaction guard.",
        size=14.5, color=RGBColor(0xD8, 0xE2, 0xF5))
textbox(s, M, 6.22, 7.6, 0.3,
        "FinTech, Fraud & Financial Security  ·  Local-first  ·  Deterministic  ·  Post-quantum ready",
        size=10, color=TEAL, font=MONO)
textbox(s, M, 6.85, 7.6, 0.3,
        "Team: Member 1 · Member 2 · Member 3 · Member 4   |   Anna University affiliated college",
        size=9, color=RGBColor(0xB9, 0xC6, 0xDB))

# right: real numbers
NX = 8.85
rect(s, NX - 0.25, 4.4, SW - NX + 0.05, 2.7, RGBColor(0x05, 0x0A, 0x14), line=LINE, lw=0.5)
brackets(s, NX - 0.25, 4.4, SW - NX + 0.05, 2.7, color=TEAL, ln=0.14, th=0.015)
bitcoin_coin(s, SW - M - 0.45, 4.52, 0.34)
textbox(s, NX, 4.52, 3.0, 0.25, "AT A GLANCE", size=8.5, color=TEAL, bold=True, font=MONO)
numbers = [("169/169", "tests passing"), ("21", "deterministic rules"),
           ("8", "attack scenarios"), ("24h", "panic lock"), ("0", "API keys")]
ny = 4.85
for i, (value, label) in enumerate(numbers):
    col = i % 2
    row = i // 2
    x = NX + col * 1.75
    y = ny + row * 0.72
    textbox(s, x, y, 1.7, 0.32, value, size=15, color=WHITE, bold=True)
    textbox(s, x, y + 0.3, 1.7, 0.2, label, size=7.5, color=MUTED)

# ═══════════════════════════════════════════════════════════════════════════
# 2 · PROBLEM (with the teal cyber image as a real panel)
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Problem statement",
       "Bitcoin payments are final, and signing is the last line of defence.",
       "One wrong address or one hijacked signing step and the funds are gone permanently.", "02")

LEFT_W = 7.3
problems = [
    ("01", "Irreversible loss",
     "No chargeback, no undo. A wrong address or a compromised key drains the wallet forever.", RED),
    ("02", "Silent signing attacks",
     "Clipboard swaps, debugger attach, library injection and rapid signing hijack the signing step undetected.", RED),
    ("03", "No audit trail",
     "Few wallets keep a tamper-evident record of what was signed and why, so disputes cannot be resolved.", AMBER),
    ("04", "No pre-sign defence", "Nothing checks the transaction before it is signed and broadcast.", AMBER),
]
y = 1.9
row_h = 1.12
for num, title, body, color in problems:
    rect(s, M, y, LEFT_W, row_h - 0.1, PANEL)
    rect(s, M, y, 0.06, row_h - 0.1, color)
    textbox(s, M + 0.2, y + 0.1, 0.45, 0.3, num, size=13, color=color, bold=True, font=MONO)
    textbox(s, M + 0.72, y + 0.1, LEFT_W - 0.9, 0.28, title, size=11, color=TEXT, bold=True)
    textbox(s, M + 0.72, y + 0.4, LEFT_W - 0.9, row_h - 0.55, body, size=8.5, color=MUTED, spacing=1.02)
    y += row_h

RX = M + LEFT_W + 0.3
RW = CW - LEFT_W - 0.3
pic(s, "hacker_teal.jpg", RX, 1.9, RW, RW * 0.5625)
rect(s, RX, 1.9 + RW * 0.5625, RW, 0.025, TEAL)
rect(s, RX, 3.9, RW, 1.85, PANEL)
textbox(s, RX + 0.25, 4.02, RW - 0.5, 0.6, "$0", size=30, color=AMBER, bold=True)
textbox(s, RX + 0.25, 4.55, RW - 0.5, 0.45, "recovered",
        size=12, color=MUTED)
textbox(s, RX + 0.25, 4.95, RW - 0.5, 0.7,
        "of stolen or misdirected Bitcoin is ever recovered - transactions are final.",
        size=9, color=MUTED, spacing=1.05)
footer(s, 2)

# ═══════════════════════════════════════════════════════════════════════════
# 3 · SOLUTION
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Proposed solution",
       "A payment wallet people can actually use, with a guard they cannot talk past.",
       "Security is part of the product experience, not the whole product.", "03")
panels3(s, 1.95, 3.4, [
    ("A", "Deterministic rules",
     "21 rules (18 core + 3 post-quantum) score every transaction. Verdict = maximum severity. Fully explainable, no ML black box.", TEAL),
    ("B", "24-hour panic lock",
     "A critical finding freezes all signing for 24 hours. Early clearance needs a recovery code, a reason and a 15-minute cool-down.", RED),
    ("C", "Hash-chained audit",
     "Every verdict, finding, signature and state change is appended to a tamper-evident chain, verifiable at any time.", CYAN),
], body_size=10)
rect(s, M, 5.6, CW, 1.0, PANEL)
rect(s, M, 5.6, 0.06, 1.0, VIOLET)
textbox(s, M + 0.3, 5.7, CW - 0.6, 0.3, "AI EXPLAINS, RULES DECIDE",
        size=10.5, color=VIOLET, bold=True, font=MONO)
textbox(s, M + 0.3, 6.03, CW - 0.6, 0.5,
        "Plain-language commentary is generated for findings, but the model has zero authority over verdicts or state.",
        size=11, color=MUTED)
footer(s, 3)

# ═══════════════════════════════════════════════════════════════════════════
# 4 · INNOVATION & GAP
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Innovation and gap",
       "Existing tools are detectors or builders. None is a guard inside a wallet.",
       "ML tools score risk after the fact; wallet tools have no protection layer at all.", "04")
data = [
    ["Solution", "Detects fraud?", "Pre-sign guard?", "Audit trail?", "Offline?", "AI decides?"],
    ["ML fraud detectors", "Probabilistic", "No", "No", "No", "Yes (black box)"],
    ["Testnet wallet builders", "No", "No", "No", "No", "No"],
    ["Hardware wallets", "Partial", "Manual only", "Limited", "Yes", "No"],
    ["WalletGuard", "Deterministic (21 rules)", "Yes (choke point)", "Yes (hash-chained)", "Yes (mock chain)", "No (explains only)"],
]
table(s, data, M, 1.95, CW, 0.62, [2.5, 2.2, 2.0, 1.9, 1.6, 1.7], highlight=4)
textbox(s, M, 5.55, CW, 0.5,
        [("Differentiator: ", {"bold": True, "color": TEAL}),
         ("deterministic, explainable, offline-first, post-quantum ready - not a black-box model.", {"color": MUTED})],
        size=11.5)
footer(s, 4)

# ═══════════════════════════════════════════════════════════════════════════
# 5 · ARCHITECTURE
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "System architecture",
       "Local-first: every stage runs on the user's machine.",
       "No network, no API keys, no blockchain download; mainnet is hard-refused.", "05")
steps = [("1", "User input", "Recipient, amount, fee"),
         ("2", "Wallet build", "PSBT at the signing choke point"),
         ("3", "Guard engine", "21 rules evaluate the transaction"),
         ("4", "Verdict", "Max severity: allow, block or lock"),
         ("5", "Result", "Sign and broadcast, or freeze")]
gap = 0.3
w = (CW - gap * 4) / 5
NODE = 0.46
line_y = 2.35
rect(s, M + NODE / 2, line_y + NODE / 2 - 0.01, CW - NODE, 0.02, LINE)
for i, (num, label, body) in enumerate(steps):
    x = M + i * (w + gap)
    oval(s, x + (w - NODE) / 2, line_y, NODE, NODE, PANEL2, line=TEAL)
    textbox(s, x + (w - NODE) / 2, line_y + 0.08, NODE, 0.3, num, size=14, color=TEAL,
            bold=True, align=PP_ALIGN.CENTER, font=MONO)
    textbox(s, x, line_y + 0.62, w, 0.3, label, size=10.5, color=TEXT, bold=True,
            align=PP_ALIGN.CENTER)
    textbox(s, x + 0.1, line_y + 0.94, w - 0.2, 0.85, body, size=8.5, color=MUTED,
            align=PP_ALIGN.CENTER, spacing=1.05)

code_block(s, M, 3.95, CW, 1.5, [
    "wallet UI  ->  build PSBT  ->  decode  ->  21 rules  ->  verdict  ->  state machine",
    "                                                        |                 (NORMAL / SUSPICIOUS / LOCKDOWN)",
    "                                                        v",
    "                     wallet/sign.py  <- assert_signing_allowed()  <- state",
    "                     (the ONLY signature path; capability-gated, single-use nonce)",
])
rect(s, M, 5.65, CW, 0.95, PANEL)
rect(s, M, 5.65, 0.06, 0.95, CYAN)
textbox(s, M + 0.3, 5.75, CW - 0.6, 0.3, "MOCK CHAIN + FAUCET", size=10.5, color=CYAN, bold=True, font=MONO)
textbox(s, M + 0.3, 6.07, CW - 0.6, 0.45,
        "Regtest-style mock chain: faucet mints 10 tBTC per call, no download, mainnet refused at every boundary.",
        size=10.5, color=MUTED)
footer(s, 5)

# ═══════════════════════════════════════════════════════════════════════════
# 6 · RULES
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Core engine",
       "21 deterministic rules, one verdict: maximum severity.",
       "No probability, no guesswork. A rule that crashes fails closed as HIGH, never INFO.", "06")
rules = [
    ("WG-001", "Absent human"), ("WG-002", "Address reuse"), ("WG-003", "App tamper"),
    ("WG-004", "Foreign change"), ("WG-005", "Debugger attach"), ("WG-006", "Dust output"),
    ("WG-007", "Fee spike"), ("WG-008", "Change redirection"), ("WG-009", "Large outflow"),
    ("WG-010", "Library injection"), ("WG-011", "Nonstandard script"), ("WG-012", "Opaque payload"),
    ("WG-013", "Out-of-band signing"), ("WG-014", "Recipient mismatch"), ("WG-015", "Replaceable"),
    ("WG-016", "Risky sighash"), ("WG-017", "Signing velocity"), ("WG-018", "Unknown counterparty"),
]
col_gap = 0.5
col_w = (CW - col_gap) / 2
row_h = 0.33
for i, (code, name) in enumerate(rules):
    x = M + (i // 9) * (col_w + col_gap)
    y = 1.9 + (i % 9) * row_h
    sev = RED if i < 6 else (AMBER if i < 12 else GREEN)
    oval(s, x, y + 0.08, 0.09, 0.09, sev)
    textbox(s, x + 0.18, y, 0.8, 0.26, code, size=8.5, color=TEAL, bold=True, font=MONO)
    textbox(s, x + 0.98, y, col_w - 0.98, 0.26, name, size=9.5, color=TEXT)
rect(s, M, 5.0, CW, 0.75, PANEL)
rect(s, M, 5.0, 0.06, 0.75, VIOLET)
textbox(s, M + 0.3, 5.1, CW - 0.6, 0.25, "POST-QUANTUM RULES", size=9.5, color=VIOLET, bold=True, font=MONO)
textbox(s, M + 0.3, 5.38, CW - 0.6, 0.3,
        [("WG-019 ", {"bold": True, "color": VIOLET}), ("one-time key reuse (CRITICAL)    ", {"color": MUTED}),
         ("WG-020 ", {"bold": True, "color": VIOLET}), ("legacy exposed-pubkey address (MEDIUM)    ", {"color": MUTED}),
         ("WG-021 ", {"bold": True, "color": VIOLET}), ("missing PQ witness (LOW)", {"color": MUTED})],
        size=9.5)
code_block(s, M, 5.95, CW, 0.65, [
    "verdict = max(severity of every triggered rule)    severity: CRITICAL > HIGH > MEDIUM > LOW > INFO",
])
footer(s, 6)

# ═══════════════════════════════════════════════════════════════════════════
# 7 · POST-QUANTUM LAYER (real parameters)
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Post-quantum layer",
       "Hash-based signatures, behind the same choke point.",
       "Winternitz one-time signatures: security that does not rest on discrete logs.", "07")
panels3(s, 1.95, 3.1, [
    ("Q1", "Why it matters",
     "Shor's algorithm breaks RSA and ECC; Grover weakens hashes. A guard must stay useful after the transition, so we added a PQ witness.", TEAL),
    ("Q2", "How it works (WOTS)",
     "w=8, n=32, 34 SHA-256 chains. sk_i = HMAC(seed,'sk'+i); pk_i = H^255(sk_i); sig_i = H^digit(sk_i). Verify: H^(255-digit)(sig_i) == pk_i.", CYAN),
    ("Q3", "One-time enforcement",
     "The index is committed before signing; reuse raises OTSReuseError. WOTS keys must never sign twice - reuse leaks chains.", RED),
], body_size=9.5)
# parameter strip
params = [("w", "8"), ("n", "32 B"), ("chains", "34"), ("pk", "1088 B"), ("sig", "1088 B")]
pw = CW / 5
for i, (k, v) in enumerate(params):
    x = M + i * pw
    rect(s, x, 5.25, pw - 0.08, 0.62, PANEL)
    textbox(s, x + 0.15, 5.31, pw - 0.4, 0.22, k, size=8, color=DIM, font=MONO)
    textbox(s, x + 0.15, 5.52, pw - 0.4, 0.28, v, size=12, color=TEAL, bold=True)
code_block(s, M, 6.02, CW, 0.6, [
    "# wallet/pq.py  -  Winternitz OTS: digits = sha256(message) 32 B + checksum 2 B = 34 chains",
])
footer(s, 7)

# ═══════════════════════════════════════════════════════════════════════════
# 8 · NIST STANDARDS
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Post-quantum standards",
       "NIST standardized three PQ families. WalletGuard uses the hash-based one.",
       "The 2024 FIPS standards every PQ migration maps to.", "08")
data = [
    ["Scheme", "Standard", "What it is", "Role"],
    ["ML-KEM", "FIPS 203", "Key encapsulation (from CRYSTALS-Kyber)", "Replaces RSA / ECDH key exchange"],
    ["ML-DSA", "FIPS 204", "Digital signatures (from CRYSTALS-Dilithium)", "Replaces ECDSA primary signing"],
    ["SLH-DSA", "FIPS 205", "Hash-based signatures (from SPHINCS+)", "Stateless, conservative security"],
    ["WalletGuard", "WOTS-SHA256", "Hash-based one-time witness (demo-grade)", "Same family as SLH-DSA; XMSS/LMS for production"],
]
table(s, data, M, 1.95, CW, 0.75, [1.6, 1.4, 4.0, 4.2], highlight=4)
textbox(s, M, 5.85, CW, 0.85,
        [("Migration guidance: ", {"bold": True, "color": TEAL}),
         ("run PQ in hybrid mode alongside classical crypto, validate interoperability and performance, then migrate. "
          "Bitcoin's PQ output path is still a proposal (BIP-360/P2QRH); pq1 is not BIP-360.",
          {"color": MUTED})],
        size=10.5, spacing=1.1)
footer(s, 8)

# ═══════════════════════════════════════════════════════════════════════════
# 9 · LIVE SIMULATOR
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Live simulator",
       "Eight attack scenarios, tested before real funds.",
       "Each scenario runs end-to-end through the rules engine and the state machine.", "09")
scenarios = [
    ("clean", "Baseline: no attack, passes", GREEN),
    ("new_recipient", "First-time recipient: unknown counterparty", AMBER),
    ("clipboard_swap", "Clipboard swapped: recipient mismatch", RED),
    ("tamper_change", "Tampered tx: out-of-band signing", RED),
    ("debugger_attach", "Debugger attached: signing frozen", RED),
    ("preload_inject", "Library injected: supply chain", RED),
    ("rapid_sign", "Velocity abuse: signs too fast", AMBER),
    ("injection", "Code injection: opaque payload", RED),
]
gap = 0.25
w = (CW - gap * 3) / 4
h = 1.25
for i, (name, body, color) in enumerate(scenarios):
    x = M + (i % 4) * (w + gap)
    y = 1.95 + (i // 4) * (h + 0.25)
    rect(s, x, y, w, h, PANEL)
    rect(s, x, y, w, 0.05, color)
    oval(s, x + 0.15, y + 0.22, 0.1, 0.1, color)
    textbox(s, x + 0.33, y + 0.15, w - 0.45, 0.28, name, size=10.5, color=CYAN, bold=True, font=MONO)
    textbox(s, x + 0.15, y + 0.5, w - 0.3, h - 0.58, body, size=8.5, color=MUTED, spacing=1.02)
textbox(s, M, 5.1, CW, 0.35,
        [("Also in the simulator: ", {"bold": True, "color": TEAL}),
         ("the full test suite, audit verification and host checks, streamed live to the web UI.", {"color": MUTED})],
        size=10)
code_block(s, M, 5.55, CW, 1.05, [
    "$ python3 walletguard.py sim clipboard_swap",
    "  [CRITICAL] WG-014 recipient mismatch   -> state LOCKDOWN   -> signing frozen 24h",
    "$ python3 walletguard.py sim clean",
    "  [ok] no critical findings              -> state NORMAL     -> transaction signs",
])
footer(s, 9)

# ═══════════════════════════════════════════════════════════════════════════
# 10 · UI
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "User interface",
       "Liquid-glass web UI, live on every page.",
       "Three pages: Dashboard, Live Simulator and Wallet, all polling the API in real time.", "10")
panels3(s, 1.95, 3.2, [
    ("D", "Dashboard  /",
     "State banner, 24h countdown, test/scenario/alert stats, host checks, audit chain, alert feed, activity feed.", GREEN),
    ("S", "Simulator  /sim",
     "Run tests, scenarios, demo or live loop; progress bar, test and scenario lists, live log, wallet panel, faucet.", TEAL),
    ("W", "Wallet  /wallet",
     "Balance, addresses, receive, send form with paste capture, preview, findings, ack, sign, history, clearance, lockdown banner.", RED),
], body_size=9.5)
rect(s, M, 5.4, CW, 1.0, PANEL)
textbox(s, M + 0.3, 5.5, CW - 0.6, 0.25, "GLASS DESIGN", size=9.5, color=CYAN, bold=True, font=MONO)
textbox(s, M + 0.3, 5.8, CW - 0.6, 0.5,
        "Backdrop blur · translucent panels · hover lift + glow · active scale-down · sticky header · dynamic viewport (100dvh) · Safari 26 safe-area support.",
        size=10, color=MUTED, spacing=1.05)
footer(s, 10)

# ═══════════════════════════════════════════════════════════════════════════
# 11 · SECURITY POSTURE (4 reviews)
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Security posture",
       "Four independent reviews, then every finding fixed and verified.",
       "Threat model · code review · SAST · test coverage, followed by a fix-and-verify pass.", "11")
posture = [
    ("Path traversal", "keys/DB readable over HTTP", "realpath containment -> 404"),
    ("Lockdown bypass", "reset over HTTP", "dev-gated, token + origin checked"),
    ("CORS / CSRF", "wildcard ACAO", "no wildcard, Host/Origin checks, token"),
    ("Key storage", "XOR, hardcoded passphrase, 0644", "authenticated AEAD-style, 0600/0700"),
    ("Signing choke", "unenforced, always blocked", "capability-gated, replay-proof"),
    ("Decoders", "IndexError crashes", "bounds-checked ValueError"),
    ("Clearance", "failed open, static salt", "fails closed, salted, lockout"),
    ("Rule errors", "fail open as INFO", "fail closed as HIGH"),
]
y = 1.9
row_h = 0.47
for i, (label, before, after) in enumerate(posture):
    if i % 2 == 0:
        rect(s, M, y, CW, row_h, PANEL)
    textbox(s, M + 0.15, y + 0.1, 2.2, 0.28, label, size=9.5, color=TEXT, bold=True)
    textbox(s, M + 2.45, y + 0.1, 3.6, 0.28, before, size=9, color=MUTED)
    textbox(s, M + 6.0, y + 0.1, 0.45, 0.28, "->", size=9, color=AMBER, bold=True, font=MONO)
    textbox(s, M + 6.5, y + 0.1, CW - 6.65, 0.28, after, size=9, color=TEAL)
    y += row_h
textbox(s, M, y + 0.1, CW, 0.4,
        "8 review areas · 4 independent reviewers · remaining risks are architectural (platform trust, external anchoring), not implementation bugs.",
        size=10, color=MUTED)
footer(s, 11)

# ═══════════════════════════════════════════════════════════════════════════
# 12 · VALIDATION (real numbers)
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Validation",
       "169/169 tests passing, and every claim verified live.",
       "Each security fix is backed by a test; each demo claim was checked against the running server.", "12")
stats = [("169/169", "unit tests"), ("18", "test files"), ("8/8", "attack scenarios"),
         ("24h", "panic lock"), ("0600", "keys, DB, logs")]
gap = 0.25
w = (CW - gap * 4) / 5
for i, (value, label) in enumerate(stats):
    x = M + i * (w + gap)
    rect(s, x, 1.95, w, 1.1, PANEL)
    rect(s, x, 1.95, w, 0.04, TEAL)
    textbox(s, x, 2.08, w, 0.45, value, size=21, color=TEAL, bold=True, align=PP_ALIGN.CENTER)
    textbox(s, x, 2.55, w, 0.25, label, size=8.5, color=MUTED, align=PP_ALIGN.CENTER)
checks = [
    ("Traversal", "/static/../data/keys/*.key returns 404"),
    ("CORS", "no Access-Control-Allow-Origin header"),
    ("Host validation", "foreign Host header returns 400"),
    ("CSRF", "reset without a token returns 403"),
    ("Dev gating", "/api/sim/* blocked without DEV_MODE"),
    ("Lockdown", "cannot be reset or shortened over HTTP"),
    ("Key storage", "tampering and wrong passphrase rejected"),
    ("Decoders", "malformed PSBT/tx raises ValueError, never crashes"),
]
col_gap = 0.5
col_w = (CW - col_gap) / 2
for i, (name, detail) in enumerate(checks):
    x = M + (i % 2) * (col_w + col_gap)
    y = 3.45 + (i // 2) * 0.62
    textbox(s, x, y, col_w, 0.5,
            [("OK  ", {"color": GREEN, "bold": True, "font": MONO}),
             (name + ": ", {"color": TEXT, "bold": True}),
             (detail, {"color": MUTED})], size=9.5, spacing=1.05)
footer(s, 12)

# ═══════════════════════════════════════════════════════════════════════════
# 13 · TECHNICAL STACK
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Technical stack",
       "Python stdlib-first: zero dependencies for the demo.",
       "No API keys, no npm install, no blockchain sync. Python 3.11+ out of the box.", "13")
layers = [
    ("Layer 1", "CLI", "walletguard.py: scan, verify-audit, sim, demo, db reset, manifest", GREEN),
    ("Layer 2", "HTTP API", "app/main.py: token-gated local server, static pages, REST endpoints", CYAN),
    ("Layer 3", "Core engine", "21 rules, engine, state machine, hash-chained audit, decoders", RED),
    ("Layer 4", "Wallet", "keys, PSBT building, capability-gated signing, PQ witness", AMBER),
    ("Layer 5", "Web UI", "HTML/CSS/JS: liquid glass, live polling, three pages", TEAL),
]
y = 1.95
for layer, name, desc, color in layers:
    rect(s, M, y, CW, 0.78, PANEL)
    rect(s, M, y, 0.06, 0.78, color)
    textbox(s, M + 0.25, y + 0.25, 1.1, 0.28, layer, size=9, color=color, bold=True, font=MONO)
    textbox(s, M + 1.5, y + 0.22, 1.8, 0.3, name, size=11.5, color=TEXT, bold=True)
    textbox(s, M + 3.4, y + 0.24, CW - 3.6, 0.35, desc, size=10, color=MUTED)
    y += 0.9
footer(s, 13)

# ═══════════════════════════════════════════════════════════════════════════
# 14 · IMPACT
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Impact", "Real-world Bitcoin safety, ready for the quantum transition.", "", "14")
impacts = [
    ("Real problem", "Irreversible Bitcoin losses cost users billions; a pre-sign guard is the missing safety layer.", RED),
    ("Explainable, not ML", "Deterministic rules with a max-severity verdict: auditable by users, developers and regulators.", GREEN),
    ("Working prototype", "169 tests, eight attack scenarios, a live server and a full web UI. Not vaporware.", TEAL),
    ("Crypto-agile", "The guard sits above the signing primitive, so it protects classical and post-quantum schemes alike.", CYAN),
]
y = 1.95
for label, body, color in impacts:
    rect(s, M, y, CW, 0.95, PANEL)
    rect(s, M, y, 0.06, 0.95, color)
    textbox(s, M + 0.3, y + 0.32, 2.8, 0.3, label, size=12, color=TEXT, bold=True)
    textbox(s, M + 3.3, y + 0.2, CW - 3.5, 0.6, body, size=10.5, color=MUTED,
            anchor=MSO_ANCHOR.MIDDLE, spacing=1.05)
    y += 1.08
footer(s, 14)

# ═══════════════════════════════════════════════════════════════════════════
# 15 · ROADMAP (timeline)
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Roadmap", "From hackathon demo to production.", "", "15")
miles = [
    ("Now", "Hardened demo: 169 tests, PQ witness, liquid-glass UI, mock chain.", GREEN),
    ("Next", "Signet integration, hardware wallets, real PSBT storage, UI sign/broadcast routes.", CYAN),
    ("Later", "OS-keyring key storage, anchored audit chain, authenticated local API, Merkle-tree PQ (XMSS/LMS).", AMBER),
    ("Vision", "The default pre-sign safety layer for Bitcoin wallets.", TEAL),
]
tl_x = M + 1.6
y0 = 2.15
step = 1.15
rect(s, tl_x, y0, 0.02, step * (len(miles) - 1) + 0.2, LINE)
for i, (label, body, color) in enumerate(miles):
    y = y0 + i * step
    oval(s, tl_x - 0.07, y - 0.05, 0.16, 0.16, color)
    textbox(s, M, y - 0.1, 1.4, 0.3, label, size=12, color=color, bold=True, font=MONO)
    textbox(s, tl_x + 0.35, y - 0.12, CW - (tl_x - M) - 0.35, 0.7, body, size=11, color=MUTED,
            spacing=1.08)
footer(s, 15)

# ═══════════════════════════════════════════════════════════════════════════
# 16 · TEAM
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Team", "The builders behind WalletGuard.", "Anna University affiliated college.", "16")
members = [
    ("Team Lead", "Full-stack, architecture and presentation", TEAL),
    ("Backend Lead", "Python engine, rules, audit and state", GREEN),
    ("Security Lead", "PSBT, signing choke point, threat model, PQ", RED),
    ("Frontend Lead", "Liquid-glass UI, live simulator, web pages", CYAN),
]
gap = 0.3
w = (CW - gap) / 2
h = 1.55
for i, (role, body, color) in enumerate(members):
    x = M + (i % 2) * (w + gap)
    y = 1.95 + (i // 2) * (h + 0.25)
    rect(s, x, y, w, h, PANEL)
    rect(s, x, y, 0.06, h, color)
    textbox(s, x + 0.25, y + 0.15, w - 0.5, 0.3, role, size=12.5, color=TEXT, bold=True)
    textbox(s, x + 0.25, y + 0.5, w - 0.5, 0.3,
            [("Name:  ", {"color": color, "bold": True}), ("Member Name", {"color": TEXT})],
            size=10.5)
    textbox(s, x + 0.25, y + 0.85, w - 0.5, 0.5, body, size=9.5, color=MUTED)
footer(s, 16)

# ═══════════════════════════════════════════════════════════════════════════
# 17 · THANK YOU (shield image, open right side)
# ═══════════════════════════════════════════════════════════════════════════
s = slide(with_grid=False)
pic(s, "shield_left.jpg", 0, 0, SW, SH)
# text on the open right side
TX = 5.4
TW = SW - TX - M
rect(s, TX, 2.0, TW, 3.4, RGBColor(0x05, 0x0A, 0x14), line=LINE, lw=0.5)
brackets(s, TX, 2.0, TW, 3.4, color=TEAL, ln=0.18, th=0.02)
bitcoin_coin(s, TX + 0.4, 2.3, 0.55)
textbox(s, TX + 1.15, 2.32, TW - 1.5, 0.3, "THANK YOU", size=10.5, color=TEAL, bold=True, font=MONO)
textbox(s, TX + 0.4, 3.0, TW - 0.8, 0.7, "WalletGuard", size=34, color=WHITE, bold=True)
textbox(s, TX + 0.4, 3.72, TW - 0.8, 0.4,
        "Deterministic, auditable, post-quantum ready.", size=11, color=MUTED)
textbox(s, TX + 0.4, 4.2, TW - 0.8, 0.3,
        "Live at http://127.0.0.1:8091", size=9.5, color=CYAN, font=MONO)
textbox(s, TX + 0.4, 4.7, TW - 0.8, 0.5,
        "Team: Member 1 · Member 2 · Member 3 · Member 4",
        size=9, color=MUTED, spacing=1.1)

# ── Save ──────────────────────────────────────────────────────────────────
out = "/home/living_paradox/walletguard/WalletGuard_HackZ26_Presentation_FINAL.pptx"
prs.save(out)
print("Saved:", out)
print("Slides:", len(prs.slides._sldIdLst))
