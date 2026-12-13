#!/usr/bin/env python3
"""
WalletGuard presentation builder for ANNA UNIVERSITY HACKATHON.
Clean pure-python-pptx output (no zip surgery, no hand-injected XML).
Strict alignment grid: single margin, equal-width columns, consistent card padding.
"""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# ── Palette ────────────────────────────────────────────────────────────────
DARK   = RGBColor(0x0B, 0x0F, 0x1C)
PANEL  = RGBColor(0x16, 0x21, 0x36)
GLASS  = RGBColor(0x1F, 0x2A, 0x44)
ACCENT = RGBColor(0x7C, 0x3A, 0xED)
PINK   = RGBColor(0xEC, 0x48, 0x99)
GREEN  = RGBColor(0x4A, 0xDE, 0x80)
RED    = RGBColor(0xF8, 0x71, 0x71)
AMBER  = RGBColor(0xF5, 0x9E, 0x0B)
WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
MUTED  = RGBColor(0x94, 0xA3, 0xB8)

ASSETS = "/home/living_paradox/walletguard/assets"

# ── Geometry ───────────────────────────────────────────────────────────────
SW, SH = 13.333, 7.5          # inches
M = 0.7                       # single outer margin
CW = SW - 2 * M               # 11.933 content width
CONTENT_TOP = 2.05
CONTENT_BOTTOM = 6.95
PAD = 0.22                    # card internal padding

prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)
BLANK = prs.slide_layouts[6]


def In(v):
    return Inches(v)


def slide():
    return prs.slides.add_slide(BLANK)


def rect(s, x, y, w, h, fill, rounded=False):
    shp = s.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
        In(x), In(y), In(w), In(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def pic(s, name, x, y, w, h):
    return s.shapes.add_picture(f"{ASSETS}/{name}", In(x), In(y), width=In(w), height=In(h))


def textbox(s, x, y, w, h, runs, size=14, color=WHITE, bold=False,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.0):
    tb = s.shapes.add_textbox(In(x), In(y), In(w), In(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = In(0.05)
    tf.margin_top = tf.margin_bottom = In(0.02)
    if isinstance(runs, str):
        runs = [(runs, {})]
    first = True
    for content, opts in runs:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = opts.get("align", align)
        p.line_spacing = opts.get("spacing", spacing)
        r = p.add_run()
        r.text = content
        f = r.font
        f.size = Pt(opts.get("size", size))
        f.bold = opts.get("bold", bold)
        f.color.rgb = opts.get("color", color)
        f.name = "Segoe UI"
    return tb


def header(s, kicker, title, subtitle=None, page=None):
    rect(s, 0, 0, SW, 0.16, ACCENT)
    textbox(s, M, 0.40, CW - 2.6, 0.35, kicker.upper(), size=12, color=PINK, bold=True)
    textbox(s, M, 0.76, CW, 0.70, title, size=26, color=WHITE, bold=True)
    if subtitle:
        textbox(s, M, 1.48, CW, 0.38, subtitle, size=13.5, color=MUTED)
    if page:
        textbox(s, SW - M - 2.4, 0.46, 2.4, 0.30, page, size=10.5, color=MUTED,
                align=PP_ALIGN.RIGHT)


def footer(s, n):
    rect(s, 0, SH - 0.30, SW, 0.30, PANEL)
    textbox(s, M, SH - 0.285, 8, 0.24, "ANNA UNIVERSITY HACKATHON 2026  ·  WalletGuard",
            size=9, color=MUTED)
    textbox(s, SW - M - 0.8, SH - 0.285, 0.8, 0.24, str(n), size=9, color=MUTED,
            align=PP_ALIGN.RIGHT)


def cols(n, gap=0.25, left=M, width=CW):
    w = (width - gap * (n - 1)) / n
    return [(left + i * (w + gap), w) for i in range(n)]


def card(s, x, y, w, h, title, body, accent=ACCENT,
         title_size=13.5, body_size=10.5):
    rect(s, x, y, w, h, PANEL, rounded=True)
    rect(s, x, y, 0.08, h, accent)
    textbox(s, x + PAD, y + 0.10, w - 2 * PAD, 0.34, title, size=title_size,
            color=WHITE, bold=True)
    textbox(s, x + PAD, y + 0.48, w - 2 * PAD, h - 0.58, body, size=body_size,
            color=MUTED, spacing=1.04)


def table(s, data, x, y, w, row_h=0.42, col_widths=None, header_fill=ACCENT,
          highlight_row=None, font_size=10, header_size=10):
    rows, ncols = len(data), len(data[0])
    shape = s.shapes.add_table(rows, ncols, In(x), In(y), In(w), In(row_h * rows))
    tbl = shape.table
    if col_widths:
        total = sum(col_widths)
        for i, cwv in enumerate(col_widths):
            tbl.columns[i].width = In(w * cwv / total)
    for ri, row in enumerate(data):
        tbl.rows[ri].height = In(row_h)
        for ci, cell_text in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.margin_left = cell.margin_right = In(0.08)
            cell.margin_top = cell.margin_bottom = In(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            if ri == 0:
                cell.fill.solid(); cell.fill.fore_color.rgb = header_fill
            elif highlight_row is not None and ri == highlight_row:
                cell.fill.solid(); cell.fill.fore_color.rgb = GLASS
            else:
                cell.fill.solid(); cell.fill.fore_color.rgb = PANEL if ri % 2 else GLASS
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if ri == 0 else PP_ALIGN.LEFT
            r = p.add_run(); r.text = cell_text
            r.font.size = Pt(header_size if ri == 0 else font_size)
            r.font.bold = ri == 0 or (highlight_row is not None and ri == highlight_row)
            r.font.color.rgb = WHITE
            r.font.name = "Segoe UI"
    return tbl


# ═══════════════════════════════════════════════════════════════════════════
# 1 · TITLE
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
rect(s, 0, 0, SW, SH, DARK)
pic(s, "bg.png", 0, 0, SW, SH)
rect(s, 0, 0, SW, 0.16, ACCENT)

LOGO = 2.6
pic(s, "logo.png", (SW - LOGO) / 2, 0.55, LOGO, LOGO)

textbox(s, M, 3.45, CW, 0.4,
        "ANNA UNIVERSITY  ·  HACKATHON 2026  ·  PROJECT PRESENTATION",
        size=13, color=PINK, bold=True, align=PP_ALIGN.CENTER)
textbox(s, M, 3.95, CW, 0.9, "WalletGuard", size=54, color=WHITE, bold=True,
        align=PP_ALIGN.CENTER)
textbox(s, M, 4.85, CW, 0.45,
        "A Local-First, Deterministic Bitcoin Transaction Guard",
        size=18, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
textbox(s, M, 5.35, CW, 0.35,
        "18 deterministic rules  ·  24-hour panic lock  ·  Live attack simulator  ·  Hash-chained audit",
        size=11.5, color=MUTED, align=PP_ALIGN.CENTER)

# chips: 4 equal, centered group
CHIP_W, CHIP_GAP = 2.55, 0.18
group_w = CHIP_W * 4 + CHIP_GAP * 3
chip_x0 = (SW - group_w) / 2
for i, (label, color) in enumerate([("Zero API Keys", ACCENT),
                                   ("Python Stdlib", GREEN),
                                   ("Mainnet Refused", RED),
                                   ("Post-Quantum Layer", PINK)]):
    cx = chip_x0 + i * (CHIP_W + CHIP_GAP)
    c = rect(s, cx, 5.95, CHIP_W, 0.42, color, rounded=True)
    tf = c.text_frame
    tf.margin_left = tf.margin_right = In(0.04)
    tf.margin_top = tf.margin_bottom = In(0.01)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = label
    r.font.size = Pt(10.5); r.font.bold = True; r.font.color.rgb = WHITE
    r.font.name = "Segoe UI"

textbox(s, M, 6.62, CW, 0.3,
        "Team:  Member 1  ·  Member 2  ·  Member 3  ·  Member 4      |      Anna University affiliated college",
        size=10.5, color=MUTED, align=PP_ALIGN.CENTER)
footer(s, 1)

# ═══════════════════════════════════════════════════════════════════════════
# 2 · PROBLEM STATEMENT
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
rect(s, 0, 0, SW, SH, DARK)
header(s, "Problem Statement", "Bitcoin Transactions Are Final",
       "One wrong address, one hijacked signing step, and funds are gone forever.",
       "02 · PROBLEM")

LEFT_W = 7.15
probs = [
    ("Irreversible by design",
     "No chargeback, no undo. A wrong address or compromised key drains the wallet permanently.", RED),
    ("No pre-sign safety net",
     "Wallets sign whatever is requested: no rules, no simulation, no guard before broadcast.", RED),
    ("Silent supply-chain attacks",
     "Clipboard swaps, debugger attach, library injection, rapid signing: malware hijacks signing silently.", AMBER),
    ("No audit trail",
     "Few wallets keep a tamper-evident log of what was signed and why, so disputes are unresolvable.", AMBER),
]
gap = 0.14
card_h = (4.9 - gap * 3) / 4
y = CONTENT_TOP
for title, body, color in probs:
    card(s, M, y, LEFT_W, card_h, title, body, accent=color)
    y += card_h + gap

RX = M + LEFT_W + 0.25
RW = CW - LEFT_W - 0.25
rect(s, RX, CONTENT_TOP, RW, 4.9, PANEL, rounded=True)
ICON = 1.1
pic(s, "alert.png", RX + (RW - ICON) / 2, CONTENT_TOP + 0.28, ICON, ICON)
textbox(s, RX + 0.2, CONTENT_TOP + 1.55, RW - 0.4, 0.35,
        "THE COST OF GETTING IT WRONG", size=11, color=PINK, bold=True,
        align=PP_ALIGN.CENTER)
textbox(s, RX + 0.2, CONTENT_TOP + 1.95, RW - 0.4, 0.95,
        [("$0", {"size": 44, "color": WHITE, "bold": True}),
         (" recovered", {"size": 16, "color": MUTED})],
        align=PP_ALIGN.CENTER)
textbox(s, RX + 0.25, CONTENT_TOP + 3.0, RW - 0.5, 0.8,
        "of stolen or misdirected Bitcoin is ever recovered: transactions are final by design.",
        size=10.5, color=MUTED, align=PP_ALIGN.CENTER, spacing=1.05)
textbox(s, RX + 0.25, CONTENT_TOP + 3.95, RW - 0.5, 0.75,
        [("WalletGuard prevents the mistake ", {"color": WHITE}),
         ("before it happens", {"color": GREEN, "bold": True}),
         (" at the sole signing choke point.", {"color": WHITE})],
        size=10.5, align=PP_ALIGN.CENTER, spacing=1.05)
footer(s, 2)

# ═══════════════════════════════════════════════════════════════════════════
# 3 · PROPOSED SOLUTION
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
rect(s, 0, 0, SW, SH, DARK)
header(s, "Proposed Solution", "A Guard Between the User and the Signature",
       "Deterministic policy checks around the single signing choke point.",
       "03 · SOLUTION")

pillars = [
    ("Deterministic rules",
     "18 core rules (WG-001…018) plus 3 post-quantum rules score every transaction. Verdict = max severity, fully explainable.", GREEN),
    ("24-hour panic lock",
     "Any CRITICAL finding freezes all signing for 24 hours. Early clearance needs a recovery code, a reason, and a 15-minute cool-down.", RED),
    ("Hash-chained audit",
     "Every verdict, finding, signature and state change is appended to a tamper-evident chain, verifiable at any time.", ACCENT),
    ("AI explains, rules decide",
     "Plain-language commentary is generated for findings, but the model has zero authority over verdicts or state.", AMBER),
]
gap = 0.25
card_w = (CW - gap) / 2
card_h = (4.9 - gap) / 2
for i, (title, body, color) in enumerate(pillars):
    x = M + (i % 2) * (card_w + gap)
    y = CONTENT_TOP + (i // 2) * (card_h + gap)
    card(s, x, y, card_w, card_h, title, body, accent=color,
         title_size=15, body_size=12)
footer(s, 3)

# ═══════════════════════════════════════════════════════════════════════════
# 4 · INNOVATION & GAP
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
rect(s, 0, 0, SW, SH, DARK)
header(s, "Innovation & Gap", "Why Existing Tools Fall Short",
       "ML detectors are probabilistic and post-hoc; wallet builders have no guard at all.",
       "04 · GAP")

data = [
    ["Solution", "Detects fraud?", "Pre-sign guard?", "Audit trail?", "Offline?", "AI decides?"],
    ["ML fraud detectors", "Probabilistic", "No", "No", "No", "Yes (black box)"],
    ["Testnet wallet builders", "No", "No", "No", "No", "No"],
    ["Hardware wallets", "Partial", "Manual only", "Limited", "Yes", "No"],
    ["WalletGuard", "Deterministic (18+3 rules)", "Yes (sole choke point)", "Yes (hash-chained)", "Yes (mock chain)", "No (explains only)"],
]
table(s, data, M, CONTENT_TOP + 0.15, CW, row_h=0.62,
      col_widths=[2.5, 2.4, 2.2, 1.9, 1.6, 1.6], highlight_row=4,
      font_size=10.5, header_size=10.5)

textbox(s, M, CONTENT_TOP + 3.5, CW, 0.5,
        [("Differentiator: ", {"bold": True, "color": GREEN}),
         ("deterministic, explainable, offline-first pre-sign guard with a panic lock, not a black-box model.",
          {"color": WHITE})],
        size=13)
footer(s, 4)

# ═══════════════════════════════════════════════════════════════════════════
# 5 · SYSTEM ARCHITECTURE
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
rect(s, 0, 0, SW, SH, DARK)
header(s, "System Architecture", "Local-First Flow: No Network, No API Keys",
       "Every stage runs on the user's machine against a mock chain.",
       "05 · ARCHITECTURE")

steps = [
    ("1", "USER INPUT", "Recipient, amount, fee", GREEN),
    ("2", "WALLET BUILD", "PSBT at the signing choke point", ACCENT),
    ("3", "GUARD ENGINE", "18+3 rules evaluate the tx", RED),
    ("4", "VERDICT", "Max severity: allow / block / lock", AMBER),
    ("5", "RESULT", "Sign & broadcast, or freeze", GREEN),
]
gap = 0.18
w = (CW - gap * 4) / 5
h = 3.15
for i, (num, label, body, color) in enumerate(steps):
    x = M + i * (w + gap)
    rect(s, x, CONTENT_TOP, w, h, PANEL, rounded=True)
    rect(s, x, CONTENT_TOP, w, 0.52, color, rounded=True)
    textbox(s, x, CONTENT_TOP + 0.08, w, 0.36, num, size=20, color=WHITE,
            bold=True, align=PP_ALIGN.CENTER)
    textbox(s, x + 0.08, CONTENT_TOP + 0.62, w - 0.16, 0.55, label, size=11.5,
            color=WHITE, bold=True, align=PP_ALIGN.CENTER, spacing=1.0)
    textbox(s, x + 0.14, CONTENT_TOP + 1.25, w - 0.28, h - 1.35, body,
            size=10, color=MUTED, align=PP_ALIGN.CENTER, spacing=1.05)

rect(s, M, CONTENT_TOP + 3.35, CW, 1.35, PANEL, rounded=True)
rect(s, M, CONTENT_TOP + 3.35, 0.08, 1.35, PINK)
textbox(s, M + PAD, CONTENT_TOP + 3.45, CW - 2 * PAD, 0.32,
        "MOCK CHAIN + FAUCET", size=11.5, color=PINK, bold=True)
textbox(s, M + PAD, CONTENT_TOP + 3.78, CW - 2 * PAD, 0.75,
        "Regtest-style mock chain only: the faucet mints 10 tBTC per call, no blockchain download, and mainnet is hard-refused at every derivation and broadcast boundary.",
        size=11, color=WHITE, spacing=1.05)
footer(s, 5)

# ═══════════════════════════════════════════════════════════════════════════
# 6 · DETERMINISTIC RULES
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
rect(s, 0, 0, SW, SH, DARK)
header(s, "Core Engine", "18 Deterministic Rules + 3 Post-Quantum Rules",
       "Verdict = max severity across all triggered rules. No probability, no guesswork.",
       "06 · RULES")

rules = [
    ("WG-001", "Absent human"), ("WG-002", "Address reuse"), ("WG-003", "App tamper"),
    ("WG-004", "Foreign change"), ("WG-005", "Debugger attach"), ("WG-006", "Dust output"),
    ("WG-007", "Fee spike"), ("WG-008", "Change redirection"), ("WG-009", "Large outflow"),
    ("WG-010", "Library injection"), ("WG-011", "Nonstandard script"), ("WG-012", "Opaque payload"),
    ("WG-013", "Out-of-band signing"), ("WG-014", "Recipient mismatch"), ("WG-015", "Replaceable"),
    ("WG-016", "Risky sighash"), ("WG-017", "Signing velocity"), ("WG-018", "Unknown counterparty"),
]
left = [("WG", "RULE")] + rules[:9]
right = [("WG", "RULE")] + rules[9:]
data = [[a, b, c, d] for (a, b), (c, d) in zip(left, right)]
table(s, data, M, CONTENT_TOP + 0.1, CW, row_h=0.42,
      col_widths=[1, 4.9, 1, 5.03], font_size=9.5, header_size=9.5)

# PQ strip
PQ_Y = CONTENT_TOP + 0.1 + 0.42 * 10 + 0.2
rect(s, M, PQ_Y, CW, 0.85, PANEL, rounded=True)
rect(s, M, PQ_Y, 0.08, 0.85, PINK)
textbox(s, M + PAD, PQ_Y + 0.08, 2.4, 0.3, "POST-QUANTUM", size=10.5, color=PINK, bold=True)
textbox(s, M + PAD + 2.0, PQ_Y + 0.08, CW - PAD - 2.0, 0.6,
        "WG-019 PQ one-time key reuse (CRITICAL)  ·  WG-020 legacy exposed-pubkey address (MEDIUM)  ·  WG-021 missing PQ witness (LOW)",
        size=10.5, color=WHITE)

textbox(s, M, CONTENT_BOTTOM - 0.3, CW, 0.3,
        "Severity:  CRITICAL (red)  ·  HIGH (amber)  ·  MEDIUM / LOW (green)    |    a rule that crashes fails closed as HIGH, never INFO",
        size=9.5, color=MUTED)
footer(s, 6)

# ═══════════════════════════════════════════════════════════════════════════
# 7 · POST-QUANTUM LAYER
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
rect(s, 0, 0, SW, SH, DARK)
header(s, "Post-Quantum Readiness", "Hash-Based PQ Witness Behind the Same Choke Point",
       "Winternitz one-time signatures (w=8, SHA-256): security that does not rest on discrete logs.",
       "07 · PQ")

# Left: process steps (vertical)
PROC_W = 6.9
steps = [
    ("1", "Message → digits", "sha256(message) = 32 bytes → 32 digits; checksum adds 2 → 34 digits."),
    ("2", "Key generation", "sk_i = HMAC(seed,'sk'+i);  pk_i = H^255(sk_i).  Public key = 34 × 32 B = 1088 B."),
    ("3", "Signing", "Reveal sig_i = H^digit(sk_i) per chain. Signature = 1088 B."),
    ("4", "Verification", "Check H^(255−digit)(sig_i) == pk_i for all 34 chains."),
    ("5", "One-time enforcement", "Index reserved and committed before signing; reuse raises OTSReuseError."),
]
gap = 0.10
ch = (4.9 - gap * 4) / 5
y = CONTENT_TOP
for num, title, body in steps:
    rect(s, M, y, PROC_W, ch, PANEL, rounded=True)
    rect(s, M, y, 0.08, ch, PINK)
    textbox(s, M + PAD, y + 0.06, 0.4, 0.3, num, size=13, color=PINK, bold=True)
    textbox(s, M + PAD + 0.35, y + 0.06, PROC_W - PAD - 0.45, 0.28, title,
            size=11, color=WHITE, bold=True)
    textbox(s, M + PAD + 0.35, y + 0.33, PROC_W - PAD - 0.45, ch - 0.38, body,
            size=9, color=MUTED, spacing=1.0)
    y += ch + gap

# Right: honest limits
RX = M + PROC_W + 0.25
RW = CW - PROC_W - 0.25
rect(s, RX, CONTENT_TOP, RW, 4.9, PANEL, rounded=True)
textbox(s, RX + PAD, CONTENT_TOP + 0.12, RW - 2 * PAD, 0.3,
        "HONEST LIMITS", size=11, color=AMBER, bold=True)
textbox(s, RX + PAD, CONTENT_TOP + 0.5, RW - 2 * PAD, 4.2,
        [("One-time only: a WOTS key must never sign twice (reuse leaks chains and allows forgery).",
          {"size": 9.5, "color": MUTED}),
         ("No Merkle tree yet: each index is an independent key. Production path is XMSS/LMS.",
          {"size": 9.5, "color": MUTED}),
         ("Index durability equals database durability: a restored backup can roll the counter back.",
          {"size": 9.5, "color": MUTED}),
         ("Pure Python and not constant-time: demo-grade, not a production HSM.",
          {"size": 9.5, "color": MUTED}),
         ("pq1… is a demo identity format, not a Bitcoin address and not BIP-360.",
          {"size": 9.5, "color": MUTED})],
        spacing=1.15)
footer(s, 7)

# ═══════════════════════════════════════════════════════════════════════════
# 8 · LIVE SIMULATOR
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
rect(s, 0, 0, SW, SH, DARK)
header(s, "Live Simulator", "8 Attack Scenarios, Tested Before Real Funds",
       "Every scenario runs end-to-end against the rules engine and the state machine.",
       "08 · DEMO")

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
gap = 0.2
w = (CW - gap * 3) / 4
h = (4.9 - gap) / 2
for i, (name, body, color) in enumerate(scenarios):
    x = M + (i % 4) * (w + gap)
    y = CONTENT_TOP + (i // 4) * (h + gap)
    rect(s, x, y, w, h, PANEL, rounded=True)
    rect(s, x, y, w, 0.08, color)
    textbox(s, x + 0.18, y + 0.22, w - 0.36, 0.35, name, size=13,
            color=PINK, bold=True)
    textbox(s, x + 0.18, y + 0.62, w - 0.36, h - 0.8, body, size=10,
            color=MUTED, spacing=1.05)

textbox(s, M, CONTENT_BOTTOM - 0.25, CW, 0.3,
        "The live simulator also runs the full test suite, the audit verification and host checks, and streams results to the web UI.",
        size=10, color=MUTED)
footer(s, 8)

# ═══════════════════════════════════════════════════════════════════════════
# 9 · USER INTERFACE
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
rect(s, 0, 0, SW, SH, DARK)
header(s, "User Interface", "Liquid Glass Web UI, Live on Every Page",
       "Dashboard, Live Simulator and Wallet all poll the API and react in real time.",
       "09 · UI")

ui = [
    ("DASHBOARD", "/", "Live stats, host checks, audit chain, alerts and an activity feed.", GREEN),
    ("SIMULATOR", "/sim", "Run tests, scenarios and demo; live log, progress bar, wallet panel, faucet.", ACCENT),
    ("WALLET", "/wallet", "Balance, addresses, send form, paste capture, findings, clearance, lockdown banner.", RED),
]
gap = 0.25
w = (CW - gap * 2) / 3
h = 3.4
for i, (title, url, body, color) in enumerate(ui):
    x = M + i * (w + gap)
    rect(s, x, CONTENT_TOP, w, h, PANEL, rounded=True)
    rect(s, x, CONTENT_TOP, w, 0.08, color)
    textbox(s, x + 0.2, CONTENT_TOP + 0.2, w - 0.4, 0.35, title, size=14,
            color=WHITE, bold=True)
    textbox(s, x + 0.2, CONTENT_TOP + 0.6, w - 0.4, 0.3, url, size=11,
            color=PINK, bold=True)
    textbox(s, x + 0.2, CONTENT_TOP + 0.98, w - 0.4, h - 1.1, body, size=10.5,
            color=MUTED, spacing=1.08)

rect(s, M, CONTENT_TOP + 3.6, CW, 1.15, PANEL, rounded=True)
textbox(s, M + PAD, CONTENT_TOP + 3.7, CW - 2 * PAD, 0.3, "GLASS FEATURES",
        size=10.5, color=PINK, bold=True)
textbox(s, M + PAD, CONTENT_TOP + 4.02, CW - 2 * PAD, 0.6,
        "Backdrop blur  ·  translucent panels  ·  hover lift + glow  ·  active scale-down  ·  sticky header  ·  dynamic viewport (100dvh)  ·  Safari 26 safe-area support",
        size=10.5, color=WHITE, spacing=1.05)
footer(s, 9)

# ═══════════════════════════════════════════════════════════════════════════
# 10 · VALIDATION
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
rect(s, 0, 0, SW, SH, DARK)
header(s, "Validation", "Fully Tested: 169/169 Passing",
       "Every security fix is backed by a test, and every claim was verified live.",
       "10 · VALIDATION")

stats = [
    ("169/169", "unit tests passing", GREEN),
    ("8/8", "attack scenarios", ACCENT),
    ("0", "API keys required", GREEN),
    ("24h", "panic lock enforced", AMBER),
    ("0600", "keys, DB and logs", RED),
]
gap = 0.2
w = (CW - gap * 4) / 5
for i, (value, label, color) in enumerate(stats):
    x = M + i * (w + gap)
    rect(s, x, CONTENT_TOP, w, 1.45, PANEL, rounded=True)
    rect(s, x, CONTENT_TOP, w, 0.08, color)
    textbox(s, x, CONTENT_TOP + 0.25, w, 0.55, value, size=24, color=WHITE,
            bold=True, align=PP_ALIGN.CENTER)
    textbox(s, x + 0.08, CONTENT_TOP + 0.85, w - 0.16, 0.45, label, size=9.5,
            color=MUTED, align=PP_ALIGN.CENTER, spacing=1.0)

rect(s, M, CONTENT_TOP + 1.7, CW, 3.05, PANEL, rounded=True)
textbox(s, M + PAD, CONTENT_TOP + 1.82, CW - 2 * PAD, 0.3,
        "VERIFIED LIVE (server on 127.0.0.1:8091)", size=10.5, color=PINK, bold=True)
checks = [
    ("Traversal", "/static/../data/keys/*.key → 404"),
    ("CORS", "no Access-Control-Allow-Origin header"),
    ("Host", "evil Host header → 400"),
    ("CSRF", "POST /api/db/reset without token → 403"),
    ("Dev gating", "/api/sim/* blocked without DEV_MODE"),
    ("Lockdown", "cannot be reset or shortened from the HTTP surface"),
    ("Key storage", "tampering, truncation, wrong passphrase → rejected"),
    ("Decoders", "malformed PSBT/tx → ValueError, never a crash"),
]
col_w = (CW - 2 * PAD) / 2
for i, (name, detail) in enumerate(checks):
    x = M + PAD + (i % 2) * col_w
    y = CONTENT_TOP + 2.2 + (i // 2) * 0.42
    textbox(s, x, y, col_w, 0.35,
            [("✔  ", {"color": GREEN, "bold": True}),
             (name + ": ", {"color": WHITE, "bold": True}),
             (detail, {"color": MUTED})], size=10)
footer(s, 10)

# ═══════════════════════════════════════════════════════════════════════════
# 11 · IMPACT
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
rect(s, 0, 0, SW, SH, DARK)
header(s, "Impact", "Why This Matters",
       "Bitcoin security for everyday users, with a path to post-quantum readiness.",
       "11 · IMPACT")

reasons = [
    ("Solves a real problem",
     "Irreversible Bitcoin losses cost users billions. A pre-sign guard is the missing safety layer.", RED),
    ("Deterministic, not ML",
     "No black-box probability: 18+3 explainable rules with a max-severity verdict, auditable by regulators.", GREEN),
    ("Working prototype",
     "169 tests, 8 attack scenarios, live server, full web UI: not vaporware.", ACCENT),
    ("Crypto-agile by design",
     "The guard sits above the signing primitive, so it protects classical and post-quantum schemes alike.", PINK),
]
gap = 0.16
h = (4.9 - gap * 3) / 4
y = CONTENT_TOP
for title, body, color in reasons:
    rect(s, M, y, CW, h, PANEL, rounded=True)
    rect(s, M, y, 0.08, h, color)
    textbox(s, M + PAD, y + 0.10, 3.5, 0.35, title, size=13, color=WHITE, bold=True)
    textbox(s, M + PAD + 3.4, y + 0.12, CW - PAD - 3.6, h - 0.22, body,
            size=10.5, color=MUTED, spacing=1.05)
    y += h + gap
footer(s, 11)

# ═══════════════════════════════════════════════════════════════════════════
# 12 · ROADMAP
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
rect(s, 0, 0, SW, SH, DARK)
header(s, "Roadmap", "From Hackathon Demo to Production",
       "Short-term hardening, then signet and hardware wallets, then real-money readiness.",
       "12 · ROADMAP")

miles = [
    ("NOW", "Hardened demo, 169 tests, PQ witness, liquid-glass UI, mock chain.", GREEN),
    ("NEXT", "Signet integration, hardware wallet support, real PSBT storage, UI sign/broadcast routes.", ACCENT),
    ("LATER", "OS-keyring key storage, anchored audit chain, authenticated local API, Merkle-tree PQ (XMSS/LMS).", RED),
    ("VISION", "The default pre-sign safety layer for every Bitcoin wallet.", PINK),
]
gap = 0.16
h = (4.9 - gap * 3) / 4
y = CONTENT_TOP
for label, body, color in miles:
    rect(s, M, y, CW, h, PANEL, rounded=True)
    rect(s, M, y, 0.08, h, color)
    textbox(s, M + PAD, y + 0.10, 2.2, 0.35, label, size=13, color=color, bold=True)
    textbox(s, M + PAD + 2.1, y + 0.12, CW - PAD - 2.3, h - 0.22, body,
            size=10.5, color=MUTED, spacing=1.05)
    y += h + gap
footer(s, 12)

# ═══════════════════════════════════════════════════════════════════════════
# 13 · TEAM
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
rect(s, 0, 0, SW, SH, DARK)
header(s, "Team", "The Builders Behind WalletGuard",
       "Anna University affiliated college.", "13 · TEAM")

members = [
    ("Team Lead", "Full-stack, architecture, presentation", ACCENT),
    ("Backend Lead", "Python engine, rules, audit, state", GREEN),
    ("Security Lead", "PSBT, signing choke point, threat model, PQ", RED),
    ("Frontend Lead", "Liquid glass UI, live simulator, web pages", PINK),
]
gap = 0.25
w = (CW - gap) / 2
h = (4.9 - gap) / 2
for i, (role, body, color) in enumerate(members):
    x = M + (i % 2) * (w + gap)
    y = CONTENT_TOP + (i // 2) * (h + gap)
    rect(s, x, y, w, h, PANEL, rounded=True)
    rect(s, x, y, 0.08, h, color)
    textbox(s, x + PAD, y + 0.18, w - 2 * PAD, 0.35, role, size=14,
            color=WHITE, bold=True)
    textbox(s, x + PAD, y + 0.62, w - 2 * PAD, 0.35,
            [("Name:  ", {"bold": True, "color": color}), ("Member Name", {"color": WHITE})],
            size=11.5)
    textbox(s, x + PAD, y + 1.05, w - 2 * PAD, h - 1.2, body, size=10.5,
            color=MUTED, spacing=1.05)
footer(s, 13)

# ═══════════════════════════════════════════════════════════════════════════
# 14 · THANK YOU
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
rect(s, 0, 0, SW, SH, DARK)
pic(s, "bg.png", 0, 0, SW, SH)

PANEL_W = 9.6
PX = (SW - PANEL_W) / 2
PY = 2.15
PH = 3.3
rect(s, PX, PY, PANEL_W, PH, PANEL, rounded=True)
rect(s, PX, PY, PANEL_W, 0.10, ACCENT)

LOGO2 = 1.25
pic(s, "logo.png", PX + 0.45, PY + 0.55, LOGO2, LOGO2)

TX = PX + 0.45 + LOGO2 + 0.4
TW = PANEL_W - (TX - PX) - 0.45
textbox(s, TX, PY + 0.45, TW, 0.7, "WALLETGUARD", size=38, color=WHITE, bold=True)
textbox(s, TX, PY + 1.15, TW, 0.4, "The Local-First Bitcoin Transaction Guard",
        size=15, color=PINK, bold=True)
textbox(s, TX, PY + 1.65, TW, 0.7,
        "18 deterministic rules  ·  24-hour panic lock  ·  Live attack simulator  ·  Hash-chained audit  ·  PQ witness",
        size=11, color=WHITE, spacing=1.1)
textbox(s, TX, PY + 2.45, TW, 0.35,
        "Live at http://127.0.0.1:8091   |   Dashboard · Simulator · Wallet",
        size=11, color=MUTED)

textbox(s, M, PY + PH + 0.35, CW, 0.4,
        "Thank you: let's build the default safety layer for Bitcoin, together.",
        size=15, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
footer(s, 14)

# ── Save: pure python-pptx, no post-processing ────────────────────────────
out = "/home/living_paradox/walletguard/WalletGuard_Anna_University_Hackathon.pptx"
prs.save(out)
print("Saved:", out)
print("Slides:", len(prs.slides._sldIdLst))
