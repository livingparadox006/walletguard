#!/usr/bin/env python3
"""
WalletGuard deck generator - "3D Glass" theme only.

Loads the Black and Purple Modern 3D Glass template, drops one slide (the
world-map slide) to land on 14 slides, and fills the existing text slots with
WalletGuard content. Nothing is added or restyled: every glass panel, 3D shard,
gradient and font comes from the template itself.

Usage: python3 gen_presai_deck.py
"""
import re
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.util import Pt

SRC = "/home/living_paradox/walletguard/presentations/reference/Black and Purple Modern 3D Glass Pitch Deck Presentation.pptx"
DST = "/home/living_paradox/walletguard/presentations/Presentation_AI_Developer_WalletGuard_Deck.pptx"
TOTAL = 14          # final slide count
DELETE = 12         # 1-based index of the template slide to drop (world-map slide)

# ---------------------------------------------------------------- content ---
# key = (final slide number, shape name, paragraph index)
# value = plain text (formatting of the first run is preserved)
TEXTS = {
    # 1 - title
    (1, "TextBox 11", 0): "Member 1-4",
    (1, "TextBox 16", 0): "WalletGuard",
    (1, "TextBox 17", 0): "Bitcoin Guard",
    (1, "TextBox 19", 0): "Event:",
    (1, "TextBox 20", 0): "HackZ'26 \u00b7 CSEA-CEG",
    (1, "TextBox 22", 0): "Track :",
    (1, "TextBox 23", 0): "FinTech, Fraud & Financial Security",

    # 2 - what it is
    (2, "TextBox 22", 0): "What it is",
    (2, "TextBox 24", 0): "WalletGuard is a self-custody Bitcoin payment wallet with a built-in guard: local-first, offline and stdlib-first, running on 127.0.0.1:8091 with zero API keys.",

    # 3 - problem statement
    (3, "TextBox 12", 0): "The problem",
    (3, "TextBox 18", 0): "Bitcoin payments are irreversible. Yet a wallet signs whatever it is asked to sign: a swapped address or an injected library can drain it, with no undo.",

    # 4 - three failure modes
    (4, "TextBox 36", 0): "Irreversible loss",
    (4, "TextBox 35", 0): "One wrong address or one compromised key drains the wallet forever.",
    (4, "TextBox 31", 0): "Silent signing attacks",
    (4, "TextBox 32", 0): "Clipboard swaps, debugger attach and library injection hijack the signing step.",
    (4, "TextBox 29", 0): "No audit trail",
    (4, "TextBox 28", 0): "Few wallets keep a tamper-evident record of what was signed and why.",

    # 5 - solution: three layers
    (5, "TextBox 42", 0): "Three layers wrap the signing step: deterministic rules, a panic lock and a hash-chained audit. Nothing signs around the guard.",
    (5, "TextBox 10", 0): "21 deterministic rules",
    (5, "TextBox 11", 0): "18 core + 3 post-quantum. Verdict = maximum severity.",
    (5, "TextBox 20", 0): "24-hour panic lock",
    (5, "TextBox 19", 0): "Critical findings freeze signing. Early clearance needs a recovery code, a reason and a 15-minute cool-down.",
    (5, "TextBox 29", 0): "Hash-chained audit",
    (5, "TextBox 28", 0): "Every verdict and signature is appended to a tamper-evident chain.",

    # 6 - scope numbers
    (6, "TextBox 14", 0): "By the numbers",
    (6, "TextBox 25", 0): "21",
    (6, "TextBox 18", 0): "Deterministic rules",
    (6, "TextBox 19", 0): "18 core + 3 post-quantum. Verdict = maximum severity.",
    (6, "TextBox 35", 0): "3",
    (6, "TextBox 28", 0): "Web pages",
    (6, "TextBox 29", 0): "Dashboard /, Live Simulator /sim and Wallet /wallet.",
    (6, "TextBox 40", 0): "10",
    (6, "TextBox 44", 0): "tBTC per faucet call",
    (6, "TextBox 45", 0): "Mock regtest-style chain. Mainnet is hard-refused.",

    # 7 - post-quantum layer
    (7, "TextBox 22", 0): "Post-quantum",
    (7, "TextBox 24", 0): "Winternitz one-time signatures: w=8, SHA-256, 34 chains, 1088-byte public key and signature. The NIST hash-based family is SLH-DSA (FIPS 205); ML-KEM (FIPS 203) and ML-DSA (FIPS 204) are the other standardized families.",
    (7, "TextBox 8", 0): "1088",
    (7, "TextBox 9", 0): "byte key + signature",
    (7, "TextBox 33", 0): "34",
    (7, "TextBox 34", 0): "Winternitz chains",
    (7, "TextBox 35", 0): "SHA-256",
    (7, "TextBox 36", 0): "",
    (7, "TextBox 43", 0): "3",
    (7, "TextBox 44", 0): "",
    (7, "TextBox 45", 0): "post-quantum rules",
    (7, "TextBox 46", 0): "Post-quantum layer",

    # 8 - how it works
    (8, "TextBox 15", 0): "How it works",
    (8, "TextBox 50", 0): "Every transaction takes the same path. The guard decides; one function signs.",
    (8, "TextBox 26", 0): "Decode locally",
    (8, "TextBox 27", 0): "Amount, fee and recipient are parsed on your machine. No network, no API keys.",
    (8, "TextBox 37", 0): "Score 21 rules",
    (8, "TextBox 38", 0): "18 core + 3 post-quantum. The verdict is the maximum severity found.",
    (8, "TextBox 48", 0): "Sign once",
    (8, "TextBox 49", 0): "wallet/sign.py is the sole signing path: capability-gated with a single-use nonce.",

    # 9 - roadmap
    (9, "TextBox 46", 0): "Roadmap",
    (9, "TextBox 52", 0): "Local-first guard",
    (9, "TextBox 53", 0): "21 rules, panic lock, audit chain and PQ witness, shipping today.",
    (9, "TextBox 55", 0): "Deeper review",
    (9, "TextBox 56", 0): "More attack scenarios and decoder hardening.",
    (9, "TextBox 35", 0): "Mainnet readiness",
    (9, "TextBox 36", 0): "Mainnet stays refused until every flow is reviewed.",
    (9, "TextBox 49", 0): "Post-quantum path",
    (9, "TextBox 50", 0): "Benchmark WOTS and map a path to SLH-DSA.",

    # 10 - quality numbers
    (10, "TextBox 37", 0): "Quality",
    (10, "TextBox 39", 0): "Run the suite, open the server: no keys, no network, no hidden numbers.",
    (10, "TextBox 8", 0): "169/169",
    (10, "TextBox 10", 0): "Tests passing",
    (10, "TextBox 16", 0): "18",
    (10, "TextBox 18", 0): "Test files",
    (10, "TextBox 24", 0): "8",
    (10, "TextBox 26", 0): "Attack scenarios",
    (10, "TextBox 46", 0): "0",
    (10, "TextBox 47", 0): "API keys",

    # 11 - team
    (11, "TextBox 29", 0): "Members 1-4, Anna University affiliated college. One guard, every layer built and verified.",
    (11, "TextBox 22", 0): "Member 1",
    (11, "TextBox 26", 0): "Team Lead",
    (11, "TextBox 27", 0): "Architecture, full-stack and presentation.",
    (11, "TextBox 10", 0): "Member 2",
    (11, "TextBox 15", 0): "Core",
    (11, "TextBox 11", 0): "Python engine, rules, audit and state.",

    # 12 - impact
    (12, "TextBox 86", 0): "Impact",
    (12, "TextBox 78", 0): "Self-custody should not mean self-blind. WalletGuard makes every signature explainable, freezeable in time and auditable after the fact.",
    (12, "TextBox 26", 0): "For users",
    (12, "TextBox 25", 0): "A second pair of eyes before irreversible money moves.",
    (12, "TextBox 50", 0): "For builders",
    (12, "TextBox 49", 0): "A signing choke point with capability gates and a single-use nonce.",
    (12, "TextBox 74", 0): "For the field",
    (12, "TextBox 73", 0): "Deterministic guards and a post-quantum witness, fully offline.",

    # 13 - demo
    (13, "TextBox 64", 0): "Demo",
    (13, "TextBox 70", 0): "python3 walletguard.py serve, then open 127.0.0.1:8091. No keys, no network.",
    (13, "TextBox 22", 0): "Local",
    (13, "TextBox 23", 0): "3",
    (13, "TextBox 24", 0): "",
    (13, "TextBox 25", 0): "/ pages",
    (13, "TextBox 17", 0): "Dashboard /",
    (13, "TextBox 19", 0): "Live Simulator /sim",
    (13, "TextBox 20", 0): "Wallet /wallet",
    (13, "TextBox 21", 0): "Panic lock + audit",
    (13, "TextBox 50", 0): "Sim",
    (13, "TextBox 51", 0): "10",
    (13, "TextBox 52", 0): "",
    (13, "TextBox 53", 0): "/ faucet call",
    (13, "TextBox 43", 0): "Mock regtest chain",
    (13, "TextBox 45", 0): "Faucet on demand",
    (13, "TextBox 47", 0): "8 attack scenarios",
    (13, "TextBox 49", 0): "Mainnet hard-refused",

    # 14 - closing
    (14, "TextBox 27", 0): "Questions? Let's build safer Bitcoin together.",
    (14, "TextBox 12", 0): "127.0.0.1:8091",
    (14, "TextBox 22", 0): "HackZ'26 \u00b7 CSEA-CEG, Chennai",
}

# Two-tone titles: parts are assigned to the existing colour groups in run
# order (white group / accent group), so the template's purple stays purple.
TITLES = {
    (2, "TextBox 23", 0): ["A Bitcoin Wallet ", "With A Guard"],
    (3, "TextBox 17", 0): ["Never Sign ", "Blind"],
    (4, "TextBox 33", 0): ["Three Ways ", "Signing Fails"],
    (5, "TextBox 41", 0): ["Guard Every ", "Signature"],
    (6, "TextBox 15", 0): ["Proof, ", "Not Promises"],
    (7, "TextBox 23", 0): ["Harvest Now, ", "Forge Later"],
    (8, "TextBox 16", 0): ["From Check ", "To Signature"],
    (9, "TextBox 47", 0): ["What Comes ", "Next", ""],
    (10, "TextBox 38", 0): ["Quality, ", "Proven By Numbers"],
    (11, "TextBox 28", 0): ["Built By ", "Four Engineers"],
    (12, "TextBox 77", 0): ["Why It Matters"],
    (13, "TextBox 69", 0): ["See It ", "Running"],
}

# Font-size overrides (pt) where the replacement text is wider than the lorem.
SIZES = {
    (1, "TextBox 23", 0): 12,
    (7, "TextBox 9", 0): 16,
    (10, "TextBox 8", 0): 48,
}


# ----------------------------------------------------------------- helpers --
def iter_shapes(shapes):
    for sh in shapes:
        if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from iter_shapes(sh.shapes)
        else:
            yield sh


def run_category(run):
    """'W' for the white runs, 'A' for the accent (inherited purple) runs."""
    try:
        c = run.font.color
        if c is not None and c.type is not None and str(c.rgb).upper() == "FFFFFF":
            return "W"
    except Exception:
        pass
    return "A"


def set_para(para, text, size=None):
    if not para.runs:
        return False
    para.runs[0].text = text
    for r in para.runs[1:]:
        r.text = ""
    if size:
        para.runs[0].font.size = Pt(size)
    return True


def set_title(para, parts):
    """Assign parts to colour groups in run order, preserving each run's style."""
    groups = []
    for r in para.runs:
        cat = run_category(r)
        if groups and groups[-1][0] == cat:
            groups[-1][1].append(r)
        else:
            groups.append((cat, [r]))
    for gi, (_, runs) in enumerate(groups):
        runs[0].text = parts[gi] if gi < len(parts) else ""
        for r in runs[1:]:
            r.text = ""


# ------------------------------------------------------------- build deck ---
prs = Presentation(SRC)

# Drop one slide so the deck is 14 slides (12-14 allowed).
sld_id_lst = prs.slides._sldIdLst
sld_ids = list(sld_id_lst)
victim = sld_ids[DELETE - 1]
prs.part.drop_rel(victim.rId)
sld_id_lst.remove(victim)

page_re = re.compile(r"^\d{1,2}/15$")
for si, slide in enumerate(prs.slides, 1):
    for sh in iter_shapes(slide.shapes):
        if not sh.has_text_frame:
            continue
        for pi, para in enumerate(sh.text_frame.paragraphs):
            full = "".join(r.text for r in para.runs)
            key = (si, sh.name, pi)
            if full.strip() == "Studio Shodwe":
                set_para(para, "WalletGuard")
            elif key in TITLES:
                set_title(para, TITLES[key])
            elif key in TEXTS:
                set_para(para, TEXTS[key], SIZES.get(key))
            elif page_re.match(full.strip()):
                set_para(para, f"{si:02d}/{TOTAL}")

cp = prs.core_properties
cp.title = "WalletGuard - Bitcoin Transaction Guard"
cp.author = "WalletGuard Team"
cp.subject = "HackZ'26 · FinTech, Fraud & Financial Security"
cp.comments = "3D Glass theme; built from the Black and Purple Modern template."

prs.save(DST)
print(f"Saved {DST} with {len(prs.slides)} slides")
