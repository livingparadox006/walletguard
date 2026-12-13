#!/usr/bin/env python3
"""
WalletGuard deck for ANNA UNIVERSITY HACKATHON: minimal, typography-led design.
Pure python-pptx output (no zip surgery, no hand-injected XML).
Grid: single 0.8in margin, equal columns, hairline dividers instead of cards.
"""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# ── Palette: dark, one accent, no rainbow ──────────────────────────────────
BG     = RGBColor(0x0B, 0x0F, 0x1C)
TEXT   = RGBColor(0xF8, 0xFA, 0xFC)
MUTED  = RGBColor(0x94, 0xA3, 0xB8)
DIM    = RGBColor(0x64, 0x74, 0x8B)
ACCENT = RGBColor(0x8B, 0x5C, 0xF6)
LINE   = RGBColor(0x2A, 0x35, 0x4D)
POS    = RGBColor(0x4A, 0xDE, 0x80)

ASSETS = "/home/living_paradox/walletguard/assets"

SW, SH = 13.333, 7.5
M = 0.8
CW = SW - 2 * M

prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)
BLANK = prs.slide_layouts[6]


def In(v):
    return Inches(v)


def slide():
    s = prs.slides.add_slide(BLANK)
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, In(SW), In(SH))
    bg.fill.solid(); bg.fill.fore_color.rgb = BG
    bg.line.fill.background(); bg.shadow.inherit = False
    return s


def hairline(s, x, y, w, color=LINE, h=0.014):
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, In(x), In(y), In(w), In(h))
    r.fill.solid(); r.fill.fore_color.rgb = color
    r.line.fill.background(); r.shadow.inherit = False
    return r


def textbox(s, x, y, w, h, runs, size=14, color=TEXT, bold=False,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.0):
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
        p.space_after = Pt(opts.get("after", 0))
        r = p.add_run()
        r.text = content
        f = r.font
        f.size = Pt(opts.get("size", size))
        f.bold = opts.get("bold", bold)
        f.color.rgb = opts.get("color", color)
        f.name = "Segoe UI"
    return tb


def header(s, kicker, title, subtitle=None, page=None):
    textbox(s, M, 0.55, CW, 0.3, kicker.upper(), size=11, color=ACCENT, bold=True)
    textbox(s, M, 0.88, CW, 0.65, title, size=29, color=TEXT, bold=True)
    hairline(s, M, 1.62, 0.65, color=ACCENT, h=0.03)
    if subtitle:
        textbox(s, M, 1.78, CW, 0.35, subtitle, size=13, color=MUTED)
    if page:
        textbox(s, SW - M - 1.2, 0.58, 1.2, 0.25, page, size=10, color=DIM,
                align=PP_ALIGN.RIGHT)


def footer(s, n):
    hairline(s, M, SH - 0.48, CW)
    textbox(s, M, SH - 0.40, 8, 0.22, "WalletGuard  ·  Anna University Hackathon 2026",
            size=9, color=DIM)
    textbox(s, SW - M - 0.6, SH - 0.40, 0.6, 0.22, str(n), size=9, color=DIM,
            align=PP_ALIGN.RIGHT)


def cols(n, gap=0.35):
    w = (CW - gap * (n - 1)) / n
    return [(M + i * (w + gap), w) for i in range(n)]


def numbered_item(s, x, y, w, num, title, body, body_size=10.5, h=1.0):
    textbox(s, x, y, 0.6, 0.4, num, size=20, color=ACCENT, bold=True)
    textbox(s, x + 0.55, y + 0.02, w - 0.55, 0.32, title, size=12.5,
            color=TEXT, bold=True)
    textbox(s, x + 0.55, y + 0.36, w - 0.55, h - 0.4, body, size=body_size,
            color=MUTED, spacing=1.06)


# ═══════════════════════════════════════════════════════════════════════════
# 1 · TITLE
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
hairline(s, M, 0.9, 0.65, color=ACCENT, h=0.03)
textbox(s, M, 1.0, CW, 0.3, "ANNA UNIVERSITY HACKATHON 2026", size=11,
        color=ACCENT, bold=True)
textbox(s, M, 1.55, CW, 1.1, "WalletGuard", size=64, color=TEXT, bold=True)
textbox(s, M, 2.75, CW, 0.5, "A local-first, deterministic Bitcoin transaction guard.",
        size=18, color=TEXT)
textbox(s, M, 3.35, CW, 0.4,
        "Pre-sign rule evaluation · 24-hour panic lock · hash-chained audit · post-quantum witness",
        size=12, color=MUTED)
hairline(s, M, 4.35, CW)
textbox(s, M, 4.55, CW, 0.3, "WHAT IT IS", size=10, color=DIM, bold=True)
textbox(s, M, 4.9, CW * 0.62, 1.2,
        "Every Bitcoin transaction is decoded and checked against 21 deterministic rules before it "
        "can be signed. The AI only explains findings; rules decide. If a critical risk appears, signing "
        "freezes for 24 hours.",
        size=12, color=MUTED, spacing=1.15)
textbox(s, SW - M - 3.4, 4.55, 3.4, 0.3, "NOTES", size=10, color=DIM, bold=True)
textbox(s, SW - M - 3.4, 4.9, 3.4, 1.2,
        [("Zero API keys", {"color": TEXT}), (" · runs fully offline", {"color": MUTED})],
        size=11, spacing=1.3)
textbox(s, SW - M - 3.4, 5.35, 3.4, 0.3, "169/169 tests passing", size=11, color=POS)
hairline(s, M, 6.35, CW)
textbox(s, M, 6.5, CW, 0.3,
        "Team: Member 1 · Member 2 · Member 3 · Member 4        |        Anna University affiliated college",
        size=10.5, color=MUTED)
footer(s, 1)

# ═══════════════════════════════════════════════════════════════════════════
# 2 · PROBLEM
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Problem statement", "Bitcoin payments are final, and signing is the last line of defence.",
       "One wrong address or one hijacked signing step and the funds are gone permanently.", "02")

problems = [
    ("01", "Irreversible by design",
     "No chargeback, no undo. A wrong address or a compromised key drains the wallet forever."),
    ("02", "No pre-sign safety net",
     "Wallets sign whatever is requested: no rules, no simulation, no guard before broadcast."),
    ("03", "Silent supply-chain attacks",
     "Clipboard swaps, debugger attach, library injection and rapid signing hijack the signing step undetected."),
    ("04", "No audit trail",
     "Few wallets keep a tamper-evident record of what was signed and why, so disputes are unresolvable."),
]
col_gap, row_gap = 0.5, 0.55
col_w = (CW - col_gap) / 2
item_h = 1.45
for i, (num, title, body) in enumerate(problems):
    x = M + (i % 2) * (col_w + col_gap)
    y = 2.4 + (i // 2) * (item_h + row_gap)
    numbered_item(s, x, y, col_w, num, title, body, h=item_h)
footer(s, 2)

# ═══════════════════════════════════════════════════════════════════════════
# 3 · SOLUTION
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Proposed solution", "A guard between the user and the signature.",
       "Deterministic policy around a single signing choke point, with an auditable panic lock.", "03")

principles = [
    ("Deterministic rules",
     "21 rules (18 core + 3 post-quantum) score every transaction. Verdict = maximum severity. Fully explainable, no ML black box."),
    ("24-hour panic lock",
     "A critical finding freezes all signing for 24 hours. Early clearance needs a recovery code, a reason and a 15-minute cool-down."),
    ("Hash-chained audit",
     "Every verdict, finding, signature and state change is appended to a tamper-evident chain that can be verified at any time."),
    ("AI explains, rules decide",
     "Plain-language commentary is generated for findings, but the model has zero authority over verdicts or state."),
]
row_h = 1.02
y = 2.35
for i, (title, body) in enumerate(principles):
    textbox(s, M, y + 0.04, 3.1, 0.35, title, size=13.5, color=TEXT, bold=True)
    textbox(s, M + 3.3, y, CW - 3.3, row_h - 0.1, body, size=11.5, color=MUTED, spacing=1.1)
    if i < len(principles) - 1:
        hairline(s, M, y + row_h - 0.06, CW)
    y += row_h
footer(s, 3)

# ═══════════════════════════════════════════════════════════════════════════
# 4 · GAP
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Innovation and gap", "Existing tools are detectors or builders. None is a guard.",
       "ML tools score risk after the fact; wallet tools have no protection layer at all.", "04")

gap_rows = [
    ("ML fraud detectors", "Probabilistic scores · post-hoc · no pre-sign guard · no audit trail · not offline"),
    ("Testnet wallet builders", "No guard · no audit · requires a live network and API access"),
    ("Hardware wallets", "Partial detection · manual confirmation only · limited audit · vendor crypto"),
    ("WalletGuard", "Deterministic 21 rules · pre-sign choke point · hash-chained audit · offline · AI explains only"),
]
y = 2.4
row_h = 0.9
for i, (name, desc) in enumerate(gap_rows):
    is_us = name == "WalletGuard"
    textbox(s, M, y + 0.05, 3.1, 0.35, name, size=13, color=POS if is_us else TEXT, bold=True)
    textbox(s, M + 3.3, y + 0.03, CW - 3.3, 0.6, desc, size=11.5,
            color=TEXT if is_us else MUTED, spacing=1.1)
    hairline(s, M, y + row_h - 0.12, CW)
    y += row_h
textbox(s, M, y + 0.1, CW, 0.4,
        [("Differentiator: ", {"bold": True, "color": POS}),
         ("deterministic, explainable, offline-first, post-quantum ready.", {"color": MUTED})],
        size=12)
footer(s, 4)

# ═════════════��═════════════════════════════════════════════════════════════
# 5 · ARCHITECTURE
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "System architecture", "Local-first: every stage runs on the user's machine.",
       "No network, no API keys, no blockchain download; mainnet is hard-refused.", "05")

steps = [
    ("1", "User input", "Recipient, amount, fee"),
    ("2", "Wallet build", "PSBT at the signing choke point"),
    ("3", "Guard engine", "21 rules evaluate the transaction"),
    ("4", "Verdict", "Max severity: allow, block or lock"),
    ("5", "Result", "Sign and broadcast, or freeze"),
]
gap = 0.4
w = (CW - gap * 4) / 5
for i, (num, label, body) in enumerate(steps):
    x = M + i * (w + gap)
    textbox(s, x, 2.45, w, 0.55, num, size=34, color=ACCENT, bold=True)
    textbox(s, x, 3.15, w, 0.3, label, size=12.5, color=TEXT, bold=True)
    textbox(s, x, 3.5, w, 0.8, body, size=10.5, color=MUTED, spacing=1.1)
    if i < 4:
        textbox(s, x + w + 0.02, 2.5, gap - 0.04, 0.4, "→", size=16, color=DIM,
                align=PP_ALIGN.CENTER)

hairline(s, M, 4.75, CW)
textbox(s, M, 4.95, CW, 0.3, "MOCK CHAIN + FAUCET", size=10, color=DIM, bold=True)
textbox(s, M, 5.3, CW * 0.62, 0.9,
        "A regtest-style mock chain: the faucet mints 10 tBTC per call, no blockchain download, "
        "and mainnet is refused at every derivation and broadcast boundary.",
        size=11.5, color=MUTED, spacing=1.12)
textbox(s, SW - M - 3.4, 4.95, 3.4, 0.3, "SIGNING BOUNDARY", size=10, color=DIM, bold=True)
textbox(s, SW - M - 3.4, 5.3, 3.4, 0.9,
        "wallet/sign.py is the only public signing entry point; the primitive is private and capability-gated.",
        size=11, color=MUTED, spacing=1.12)
footer(s, 5)

# ═══════════════════════════════════════════════════════════════════════════
# 6 · RULES
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Core engine", "21 deterministic rules, one verdict: maximum severity.",
       "No probability, no guesswork. A rule that crashes fails closed as HIGH, never INFO.", "06")

rules = [
    ("WG-001", "Absent human"), ("WG-002", "Address reuse"), ("WG-003", "App tamper"),
    ("WG-004", "Foreign change"), ("WG-005", "Debugger attach"), ("WG-006", "Dust output"),
    ("WG-007", "Fee spike"), ("WG-008", "Change redirection"), ("WG-009", "Large outflow"),
    ("WG-010", "Library injection"), ("WG-011", "Nonstandard script"), ("WG-012", "Opaque payload"),
    ("WG-013", "Out-of-band signing"), ("WG-014", "Recipient mismatch"), ("WG-015", "Replaceable"),
    ("WG-016", "Risky sighash"), ("WG-017", "Signing velocity"), ("WG-018", "Unknown counterparty"),
]
half = 9
col_gap = 0.6
col_w = (CW - col_gap) / 2
row_h = 0.35
for i, (code, name) in enumerate(rules):
    x = M + (i // half) * (col_w + col_gap)
    y = 2.35 + (i % half) * row_h
    textbox(s, x, y, 0.9, 0.3, code, size=9.5, color=ACCENT, bold=True)
    textbox(s, x + 0.9, y, col_w - 0.9, 0.3, name, size=10.5, color=TEXT)

hairline(s, M, 5.6, CW)
textbox(s, M, 5.75, CW, 0.3, "POST-QUANTUM RULES", size=10, color=DIM, bold=True)
textbox(s, M, 6.08, CW, 0.55,
        [("WG-019 ", {"color": ACCENT, "bold": True}), ("one-time key reuse (CRITICAL)    ", {"color": MUTED}),
         ("WG-020 ", {"color": ACCENT, "bold": True}), ("legacy exposed-pubkey address (MEDIUM)    ", {"color": MUTED}),
         ("WG-021 ", {"color": ACCENT, "bold": True}), ("missing PQ witness (LOW)", {"color": MUTED})],
        size=10.5)
footer(s, 6)

# ═══════════════════════════════════════════════════════════════════════════
# 7 · POST-QUANTUM
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Post-quantum readiness", "Hash-based signatures, behind the same choke point.",
       "Winternitz one-time signatures (w=8, SHA-256): security that does not rest on discrete logs.", "07")

left_w = 6.9
steps = [
    ("1", "Message to digits", "sha256(message) gives 32 bytes; a checksum adds 2 digits, 34 in total."),
    ("2", "Key generation", "sk_i = HMAC(seed, 'sk'+i);  pk_i = H^255(sk_i).  Public key = 1088 B."),
    ("3", "Signing", "Reveal sig_i = H^digit(sk_i) per chain. Signature = 1088 B."),
    ("4", "Verification", "Check H^(255-digit)(sig_i) == pk_i on all 34 chains."),
    ("5", "One-time enforcement", "The index is committed before signing; reuse raises OTSReuseError."),
]
row_h = 0.82
y = 2.35
for i, (num, title, body) in enumerate(steps):
    textbox(s, M, y + 0.02, 0.4, 0.3, num, size=13, color=ACCENT, bold=True)
    textbox(s, M + 0.4, y + 0.02, left_w - 0.4, 0.28, title, size=11.5, color=TEXT, bold=True)
    textbox(s, M + 0.4, y + 0.3, left_w - 0.4, row_h - 0.32, body, size=9.5, color=MUTED, spacing=1.05)
    y += row_h

RX = M + left_w + 0.35
RW = CW - left_w - 0.35
hairline(s, RX, 2.4, RW, color=ACCENT, h=0.03)
textbox(s, RX, 2.55, RW, 0.3, "HONEST LIMITS", size=10, color=DIM, bold=True)
textbox(s, RX, 2.95, RW, 3.9,
        [("One-time only. ", {"bold": True, "color": TEXT}),
         ("A WOTS key must never sign twice; reuse leaks chains and allows forgery.", {"color": MUTED})],
        size=10, spacing=1.15)
textbox(s, RX, 3.75, RW, 3.1,
        [("No Merkle tree yet. ", {"bold": True, "color": TEXT}),
         ("Each index is an independent key; the production path is XMSS/LMS.", {"color": MUTED})],
        size=10, spacing=1.15)
textbox(s, RX, 4.55, RW, 2.3,
        [("Counter durability. ", {"bold": True, "color": TEXT}),
         ("Index bookkeeping is only as durable as the wallet database.", {"color": MUTED})],
        size=10, spacing=1.15)
textbox(s, RX, 5.35, RW, 1.5,
        [("Demo-grade. ", {"bold": True, "color": TEXT}),
         ("Pure Python, not constant-time; pq1… is a demo format, not BIP-360.", {"color": MUTED})],
        size=10, spacing=1.15)
footer(s, 7)

# ═══════════════════════════════════════════════════════════════════════════
# 8 · SIMULATOR
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Live simulator", "Eight attack scenarios, tested before real funds.",
       "Each scenario runs end-to-end through the rules engine and the state machine.", "08")

scenarios = [
    ("clean", "Baseline: no attack, passes"),
    ("new_recipient", "First-time recipient: unknown counterparty"),
    ("clipboard_swap", "Clipboard swapped: recipient mismatch"),
    ("tamper_change", "Tampered transaction: out-of-band signing"),
    ("debugger_attach", "Debugger attached: signing frozen"),
    ("preload_inject", "Library injected: supply-chain attack"),
    ("rapid_sign", "Velocity abuse: too many signs, too fast"),
    ("injection", "Code injection: opaque payload"),
]
col_gap = 0.6
col_w = (CW - col_gap) / 2
row_h = 0.52
for i, (name, desc) in enumerate(scenarios):
    x = M + (i // 4) * (col_w + col_gap)
    y = 2.4 + (i % 4) * row_h
    textbox(s, x, y, 1.7, 0.3, name, size=11, color=TEXT, bold=True)
    textbox(s, x + 1.8, y, col_w - 1.8, 0.3, desc, size=10.5, color=MUTED)
    hairline(s, x, y + row_h - 0.12, col_w)

hairline(s, M, 4.75, CW)
textbox(s, M, 4.95, CW, 0.3, "ALSO IN THE SIMULATOR", size=10, color=DIM, bold=True)
textbox(s, M, 5.3, CW, 0.9,
        "The full test suite, audit-chain verification and host-integrity checks, streamed live to the web UI.",
        size=11.5, color=MUTED)
footer(s, 8)

# ═══════════════════════════════════════════════════════════════════════════
# 9 · UI
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "User interface", "Liquid-glass web UI, live on every page.",
       "Dashboard, Live Simulator and Wallet all poll the API and react in real time.", "09")

panels = [
    ("Dashboard", "/", "Live stats, host checks, audit chain, alerts and an activity feed."),
    ("Simulator", "/sim", "Run tests, scenarios and demo; live log, progress bar, wallet panel, faucet."),
    ("Wallet", "/wallet", "Balance, addresses, send form, paste capture, findings, clearance and lockdown banner."),
]
gap = 0.6
w = (CW - gap * 2) / 3
for i, (title, url, body) in enumerate(panels):
    x = M + i * (w + gap)
    textbox(s, x, 2.5, w, 0.3, title, size=14, color=TEXT, bold=True)
    textbox(s, x, 2.88, w, 0.25, url, size=10.5, color=ACCENT, bold=True)
    textbox(s, x, 3.25, w, 1.3, body, size=10.5, color=MUTED, spacing=1.12)
    hairline(s, x, 3.05, w)

hairline(s, M, 4.75, CW)
textbox(s, M, 4.95, CW, 0.3, "GLASS DESIGN", size=10, color=DIM, bold=True)
textbox(s, M, 5.3, CW, 0.9,
        "Backdrop blur · translucent panels · hover lift and glow · active scale-down · sticky header · "
        "dynamic viewport (100dvh) · Safari 26 safe-area support.",
        size=11.5, color=MUTED, spacing=1.1)
footer(s, 9)

# ═══════════════════════════════════════════════════════════════════════════
# 10 · VALIDATION
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Validation", "169/169 tests passing, and every claim verified live.",
       "Each security fix is backed by a test; each demo claim was checked against the running server.", "10")

stats = [("169/169", "unit tests"), ("8/8", "attack scenarios"), ("0", "API keys"),
         ("24h", "panic lock"), ("0600", "keys, DB, logs")]
gap = 0.3
w = (CW - gap * 4) / 5
for i, (value, label) in enumerate(stats):
    x = M + i * (w + gap)
    textbox(s, x, 2.4, w, 0.6, value, size=26, color=TEXT, bold=True)
    textbox(s, x, 3.05, w, 0.3, label, size=9.5, color=MUTED)
hairline(s, M, 3.6, CW)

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
    y = 3.9 + (i // 2) * 0.62
    textbox(s, x, y, col_w, 0.5,
            [("✓  ", {"color": POS, "bold": True}),
             (name + ": ", {"color": TEXT, "bold": True}),
             (detail, {"color": MUTED})], size=10.5, spacing=1.05)
footer(s, 10)

# ═══════════════════════════════════════════════════════════════════════════
# 11 · IMPACT
# ════════���══════════════════════════════════════════════════════════════════
s = slide()
header(s, "Impact", "Real-world Bitcoin safety, ready for the quantum transition.",
       "", "11")

impacts = [
    ("Real problem", "Irreversible Bitcoin losses cost users billions; a pre-sign guard is the missing safety layer."),
    ("Explainable, not ML", "Deterministic rules with a max-severity verdict: auditable by users, developers and regulators."),
    ("Working prototype", "169 tests, eight attack scenarios, live server and a full web UI. Not vaporware."),
    ("Crypto-agile", "The guard sits above the signing primitive, so it protects classical and post-quantum schemes alike."),
]
row_h = 1.02
y = 2.35
for i, (title, body) in enumerate(impacts):
    textbox(s, M, y + 0.04, 3.1, 0.35, title, size=13.5, color=TEXT, bold=True)
    textbox(s, M + 3.3, y, CW - 3.3, row_h - 0.1, body, size=11.5, color=MUTED, spacing=1.1)
    if i < len(impacts) - 1:
        hairline(s, M, y + row_h - 0.06, CW)
    y += row_h
footer(s, 11)

# ═══════════════════════════════════════════════════════════════════════════
# 12 · ROADMAP
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Roadmap", "From hackathon demo to production.", "", "12")

miles = [
    ("Now", "Hardened demo: 169 tests, PQ witness, liquid-glass UI, mock chain."),
    ("Next", "Signet integration, hardware wallets, real PSBT storage, UI sign/broadcast routes."),
    ("Later", "OS-keyring key storage, anchored audit chain, authenticated local API, Merkle-tree PQ (XMSS/LMS)."),
    ("Vision", "The default pre-sign safety layer for every Bitcoin wallet."),
]
row_h = 1.02
y = 2.35
for i, (label, body) in enumerate(miles):
    textbox(s, M, y + 0.04, 2.0, 0.35, label, size=13.5, color=ACCENT, bold=True)
    textbox(s, M + 2.2, y, CW - 2.2, row_h - 0.1, body, size=11.5, color=MUTED, spacing=1.1)
    if i < len(miles) - 1:
        hairline(s, M, y + row_h - 0.06, CW)
    y += row_h
footer(s, 12)

# ═══════════════════════════════════════════════════════════════════════════
# 13 · TEAM
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
header(s, "Team", "The builders behind WalletGuard.", "Anna University affiliated college.", "13")

members = [
    ("Team Lead", "Full-stack, architecture and presentation"),
    ("Backend Lead", "Python engine, rules, audit and state"),
    ("Security Lead", "PSBT, signing choke point, threat model, PQ"),
    ("Frontend Lead", "Liquid-glass UI, live simulator, web pages"),
]
col_gap, row_gap = 0.6, 0.5
col_w = (CW - col_gap) / 2
row_h = 1.3
for i, (role, body) in enumerate(members):
    x = M + (i % 2) * (col_w + col_gap)
    y = 2.45 + (i // 2) * (row_h + row_gap)
    textbox(s, x, y, col_w, 0.3, role, size=13, color=TEXT, bold=True)
    textbox(s, x, y + 0.35, col_w, 0.3,
            [("Name:  ", {"color": ACCENT, "bold": True}), ("Member Name", {"color": TEXT})],
            size=11)
    textbox(s, x, y + 0.68, col_w, 0.5, body, size=10.5, color=MUTED)
    hairline(s, x, y + 0.3, col_w)
footer(s, 13)

# ═══════════════════════════════════════════════════════════════════════════
# 14 · THANK YOU
# ═══════════════════════════════════════════════════════════════════════════
s = slide()
hairline(s, (SW - 0.65) / 2, 2.6, 0.65, color=ACCENT, h=0.03)
textbox(s, M, 2.8, CW, 0.9, "Thank you.", size=48, color=TEXT, bold=True,
        align=PP_ALIGN.CENTER)
textbox(s, M, 3.75, CW, 0.45, "WalletGuard: the local-first Bitcoin transaction guard.",
        size=15, color=MUTED, align=PP_ALIGN.CENTER)
textbox(s, M, 4.45, CW, 0.35,
        "Live at http://127.0.0.1:8091   |   Dashboard · Simulator · Wallet",
        size=11, color=DIM, align=PP_ALIGN.CENTER)
textbox(s, M, 5.4, CW, 0.3,
        "Team: Member 1 · Member 2 · Member 3 · Member 4    |    Anna University Hackathon 2026",
        size=10.5, color=MUTED, align=PP_ALIGN.CENTER)
footer(s, 14)

# ── Save ──────────────────────────────────────────────────────────────────
out = "/home/living_paradox/walletguard/WalletGuard_Anna_University_Hackathon.pptx"
prs.save(out)
print("Saved:", out)
print("Slides:", len(prs.slides._sldIdLst))
