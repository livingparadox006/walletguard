#!/usr/bin/env python3
"""
Fill the 3D Glass pitch deck template with WalletGuard content, in place.
- Never adds/removes slides or text shapes (the cube is the only graphic swap).
- Preserves run formatting; two-tone titles are preserved by category grouping.
- Does not touch transitions.
"""
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.util import Inches, Pt

SRC = "/home/living_paradox/walletguard/Black and Purple Modern 3D Glass Pitch Deck Presentation.pptx"
DST = "/home/living_paradox/walletguard/WalletGuard_HackZ26_3D_Glass_Deck.pptx"
COIN = "/tmp/opencode/deck_images/bitcoin_coin.png"

prs = Presentation(SRC)

# ── 1. per-slide paragraph replacements (index from the inventory) ────────
REPLACE = {
    1: {0: "WalletGuard Team", 3: "WalletGuard", 4: "Bitcoin Guard",
        6: "127.0.0.1:8091", 8: "team@walletguard.dev"},
    2: {1: "About",
        3: "Bitcoin payments are irreversible, yet wallets sign whatever they are asked to sign. "
           "We built a local-first guard that checks every transaction against 21 deterministic rules, "
           "freezes signing on critical risk, and keeps a tamper-evident audit trail. The AI only "
           "explains findings - it never decides."},
    3: {3: "The wallet should be the last line of defence, not the weakest link. WalletGuard sits "
           "between the user and the signing step: deterministic rules, a 24-hour panic lock, a "
           "hash-chained audit log and a post-quantum witness - all running offline on your machine."},
    4: {0: "Few wallets keep a tamper-evident record of what was signed and why.",
        1: "No audit trail",
        2: "Silent signing attacks",
        3: "Clipboard swaps, debugger attach, library injection and rapid signing hijack the signing step.",
        5: "A wrong address or a compromised key drains the wallet forever: there is no undo.",
        6: "Irreversible loss"},
    5: {1: "21 deterministic rules", 4: "24-hour panic lock", 7: "Hash-chained audit",
        2: "18 core + 3 post-quantum. Verdict = maximum severity.",
        3: "Critical risk freezes signing. Clearance needs code, reason and cool-down.",
        6: "Every verdict and signature is tamper-evident.",
        12: "WalletGuard wraps signing with three layers: a rules engine that scores every "
            "transaction, a state machine that freezes signing on critical risk, and a hash-chained "
            "audit log. The AI explains findings in plain language but has zero authority over the "
            "verdict."},
    6: {1: "By the numbers", 3: "Deterministic rules", 5: "21",
        6: "Attack scenarios", 8: "8", 9: "169", 10: "Automated tests",
        4: "18 core rules plus 3 post-quantum rules, each with an ID and a severity.",
        7: "Clipboard swap, debugger attach, preload injection, rapid signing and more.",
        11: "Every rule, decoder, API gate and signing path is covered."},
    7: {0: "8/8", 1: "Scenarios", 3: "Evidence",
        5: "Independent reviews, automated tests and live server checks back every claim in this deck.",
        6: "0", 7: "API keys", 8: "no deps",
        10: "169/169", 12: "tests passing", 13: "Test Suite"},
    8: {3: "Deterministic rules", 5: "24-hour panic lock", 7: "Hash-chained audit",
        4: "21 explainable checks on every transaction.",
        6: "Critical risk freezes all signing for 24 hours.",
        8: "Every action is appended to a tamper-evident chain.",
        9: "A local-first Bitcoin wallet with a deterministic guard in front of the signing step."},
    9: {0: "Rules engine fixed", 5: "PQ witness added",
        7: "Decoders hardened", 9: "Web layer locked",
        1: "All review findings closed and re-verified.",
        6: "WOTS witness behind the signing choke point.",
        8: "Bounds-checked and fuzzed against malformed input.",
        10: "Traversal, CSRF and lockdown bypass fixed."},
    10: {0: "24", 1: "Panic lock", 2: "18", 3: "Test files", 4: "0", 5: "Failing tests",
         8: "Quality Proven By Numbers",
         9: "Every number here is reproducible: run the suite and check the server.",
         10: "169", 11: "Tests passing"},
    11: {1: "Member 2", 2: "Python engine, rules, audit and state.", 3: "Core",
         4: "Member 1", 5: "Team Lead", 6: "Full-stack, architecture and presentation.",
         8: "One team, one guard: every layer built and verified."},
    12: {1: "Open source",
         3: "ML fraud tools are probabilistic and post-hoc; wallet builders have no guard at all.",
         4: "Offline", 5: "Audit", 6: "Rules"},
    13: {0: "Lockdown bypassable and audit chain truncatable: fixed.",
         1: "Threat model",
         2: "Unreachable signing path and broken chart: fixed.",
         3: "Code review",
         4: "Path traversal and weakly stored keys: fixed.",
         5: "SAST",
         8: "Four independent reviews: threat model, code quality, SAST and test coverage."},
    14: {0: "Offline-ready", 1: "Live simulator", 2: "Audit chain", 3: "PQ witness",
         4: "Local", 5: "0", 7: "/ forever",
         8: "Offline-ready", 9: "Live simulator", 10: "Audit chain", 11: "PQ witness",
         12: "Trust", 13: "0", 15: "/ forever",
         16: "Included",
         20: "Run it on the spot: python3 walletguard.py serve, then open 127.0.0.1:8091."},
    15: {0: "127.0.0.1:8091", 1: "team@walletguard.dev",
         2: "Questions? Let's build safer Bitcoin together."},
}

# ── 2. two-tone titles: parts aligned to colour groups, in order ─────────
TITLES = {
    (2, "TextBox 23"): ["Why We Built ", "WalletGuard"],
    (3, "TextBox 17"): ["Never Sign ", "Blind"],
    (5, "TextBox 41"): ["Guard Every ", "Signature"],
    (6, "TextBox 15"): ["Real Scope, ", "Real Proof"],
    (7, "TextBox 23"): ["Verified, Not ", "Guessed"],
    (8, "TextBox 16"): ["What We ", "Built"],
    (10, "TextBox 38"): ["Quality Proven ", "By Numbers"],
    (11, "TextBox 28"): ["Built By ", "Four Engineers"],
    (12, "TextBox 14"): ["Compared To ", "The Field"],
    (13, "TextBox 77"): ["What Our Reviewers ", "Found"],
    (14, "TextBox 69"): ["What You Get ", "In The Demo"],
}


SHRINK = {(1, 3): 0.80, (1, 4): 0.62, (10, 10): 0.75}


def run_cat(run):
    try:
        c = run.font.color
        if c is not None and c.type is not None:
            return "W" if str(c.rgb).upper() == "FFFFFF" else "A"
    except Exception:
        pass
    return "A"


def set_paragraph(para, new_text):
    """Put new_text in the first run, empty the rest; keep run 0 formatting."""
    if not para.runs:
        return False
    para.runs[0].text = new_text
    for r in para.runs[1:]:
        r.text = ""
    return True


def set_title(para, parts):
    runs = list(para.runs)
    groups = []
    for i, r in enumerate(runs):
        c = run_cat(r)
        if groups and groups[-1][0] == c:
            groups[-1][1].append(i)
        else:
            groups.append([c, [i]])
    for gi, (cat, idxs) in enumerate(groups):
        val = parts[gi] if gi < len(parts) else ""
        runs[idxs[0]].text = val
        for j in idxs[1:]:
            runs[j].text = ""
    return groups


def walk(shapes, sid, counter):
    for sh in shapes:
        if sh.has_text_frame:
            for pi, para in enumerate(sh.text_frame.paragraphs):
                full = "".join(r.text for r in para.runs)
                if not full.strip():
                    continue
                idx = counter[0]
                counter[0] += 1
                if full.strip() == "Studio Shodwe":
                    set_paragraph(para, "WalletGuard")
                    if sh.width and sh.width < Inches(2.0) and para.runs[0].font.size:
                        para.runs[0].font.size = Pt(para.runs[0].font.size.pt * 0.60)
                    continue
                key = (sid, sh.name)
                if key in TITLES and pi == 0:
                    groups = set_title(para, TITLES[key])
                    print(f"  title  S{sid:02d} {sh.name}: groups={[g[0] for g in groups]} -> {TITLES[key]}")
                    continue
                if idx in REPLACE.get(sid, {}):
                    new = REPLACE[sid][idx]
                    set_paragraph(para, new)
                    factor = SHRINK.get((sid, idx))
                    if factor and para.runs and para.runs[0].font.size:
                        para.runs[0].font.size = Pt(para.runs[0].font.size.pt * factor)
                        print(f"  shrink S{sid:02d} [{idx:2d}] font x{factor}")
                    print(f"  text   S{sid:02d} [{idx:2d}] {full[:40]!r} -> {new[:50]!r}")
        if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
            walk(sh.shapes, sid, counter)


for si, s in enumerate(prs.slides, 1):
    walk(s.shapes, si, [0])

# ── 3. slide 4: replace the centre cube with a Bitcoin coin ──────────────
cube = None
for sh in prs.slides[3].shapes:
    if sh.name == "Freeform 3":
        cube = sh
        break
if cube is None:
    raise SystemExit("cube not found on slide 4")
x, y, w, h = cube.left, cube.top, cube.width, cube.height
print(f"  cube  S04 Freeform 3 bbox=({x/914400:.2f},{y/914400:.2f},{w/914400:.2f},{h/914400:.2f})in -> bitcoin coin")
cube._element.getparent().remove(cube._element)
d = min(w, h)
prs.slides[3].shapes.add_picture(COIN, x + (w - d) // 2, y + (h - d) // 2, width=d, height=d)

prs.save(DST)
print("Saved:", DST)
print("Slides:", len(prs.slides._sldIdLst))
