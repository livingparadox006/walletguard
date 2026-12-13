#!/usr/bin/env python3
"""Generate the WalletGuard deck by filling the '3D Glass' template.

The deck is produced from the reference template only: every slide, shape,
font, colour and decorative element comes from
  presentations/reference/Black and Purple Modern 3D Glass Pitch Deck Presentation.pptx
Only the text runs are replaced (and one unused template slide removed), so
the visual language stays exactly the template's.
"""

from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.oxml.ns import qn

ROOT = Path("/home/living_paradox/walletguard")
TEMPLATE = (
    ROOT
    / "presentations/reference/Black and Purple Modern 3D Glass Pitch Deck Presentation.pptx"
)
OUT = ROOT / "presentations/Open_Gamma_Developer_WalletGuard_Deck.pptx"

# ---------------------------------------------------------------------------
# Slide content, keyed by the template slide index (0-based).
# A string replaces the whole text; a list maps segments onto the existing
# runs so the template's accent-coloured words keep their colour.
# ---------------------------------------------------------------------------
CONTENT: dict[int, dict[str, str | list[str]]] = {
    # 1 - Title
    0: {
        "TextBox 15": "WalletGuard",
        "TextBox 16": "WalletGuard",
        "TextBox 17": "Bitcoin Guard",
        "TextBox 11": "Team WalletGuard",
        "TextBox 12": "Presented By",
        "TextBox 19": "Event:",
        "TextBox 20": "HackZ'26",
        "TextBox 22": "Track:",
        "TextBox 23": "FinTech, Fraud & Financial Security",
    },
    # 2 - Problem
    1: {
        "TextBox 13": "WalletGuard",
        "TextBox 22": "Problem",
        "TextBox 23": ["Irreversible ", "By Design"],
        "TextBox 24": (
            "A signed Bitcoin payment is final: no chargeback, no undo. Most "
            "wallets sign whatever the app asks for, with no check of "
            "destination, amount or risk."
        ),
    },
    # 3 - Principle
    2: {
        "TextBox 12": "Principle",
        "TextBox 16": "WalletGuard",
        "TextBox 17": ["Never Sign ", "Blind"],
        "TextBox 18": (
            "The wallet should be the last line of defence, not the weakest "
            "link. WalletGuard puts a deterministic guard between the "
            "transaction and the private key, running entirely on your machine."
        ),
    },
    # 4 - Problem breakdown (3 cards)
    3: {
        "TextBox 33": ["Three Gaps, ", "One Risk"],
        "TextBox 46": "Problem Statement",
        "TextBox 49": "WalletGuard",
        "TextBox 36": "Irreversible Loss",
        "TextBox 35": "Wrong address or stolen key: funds are gone with no undo.",
        "TextBox 31": "Blind Signing",
        "TextBox 32": "Wallets sign what the app asks, with no independent check.",
        "TextBox 29": "No Audit Trail",
        "TextBox 28": "Nothing records what was signed, why, or who approved it.",
    },
    # 5 - Solution (3 pillars)
    4: {
        "TextBox 40": "Solution",
        "TextBox 41": ["One Guard, ", "Three Layers"],
        "TextBox 42": (
            "WalletGuard wraps every payment in three layers: deterministic "
            "rules, a panic lock and a tamper-evident audit log."
        ),
        "TextBox 10": "21 Deterministic Rules",
        "TextBox 11": "18 core + 3 post-quantum checks. Verdict = maximum severity.",
        "TextBox 20": "24-Hour Panic Lock",
        "TextBox 19": (
            "Critical findings freeze signing. Early clearance needs a "
            "recovery code, a reason and a 15-minute cool-down."
        ),
        "TextBox 29": "Hash-Chained Audit",
        "TextBox 28": "Every verdict and signature is recorded, tamper-evident by design.",
        "TextBox 45": "WalletGuard",
    },
    # 6 - At a glance (3 big numbers + 3 cards)
    5: {
        "TextBox 14": "Overview",
        "TextBox 15": ["The Guard ", "At A Glance"],
        "TextBox 18": "Deterministic Rules",
        "TextBox 19": "18 core rules plus 3 post-quantum rules, each with a severity.",
        "TextBox 25": "21",
        "TextBox 28": "Panic Lock",
        "TextBox 29": "Critical findings freeze spending for 24 hours before clearance.",
        "TextBox 35": "24h",
        "TextBox 40": "1088",
        "TextBox 44": "Post-Quantum Key",
        "TextBox 45": "Winternitz key and signature: 34 chains of SHA-256.",
        "TextBox 48": "WalletGuard",
    },
    # 7 - Post-quantum layer
    6: {
        "TextBox 22": "Post-Quantum",
        "TextBox 23": ["Post-Quantum ", "By Design"],
        "TextBox 24": (
            "Bitcoin's ECDSA breaks under a quantum computer. WalletGuard adds "
            "a NIST hash-based witness (SLH-DSA, FIPS 205). ML-KEM (FIPS 203) "
            "and ML-DSA (FIPS 204) are the other standardized families."
        ),
        "TextBox 8": "w=8",
        "TextBox 9": "Winternitz window",
        "TextBox 33": "34",
        "TextBox 34": "Hash chains",
        "TextBox 35": "SHA-256",
        "TextBox 36": "",
        "TextBox 43": "1088",
        "TextBox 44": "",
        "TextBox 45": "byte key & signature",
        "TextBox 46": "PQ witness size",
        "TextBox 49": "WalletGuard",
    },
    # 8 - How it works (3 cards)
    7: {
        "TextBox 15": "How It Works",
        "TextBox 16": ["From Payment ", "To Signature"],
        "TextBox 50": "Every payment follows the same path: score, decide, then sign or refuse.",
        "TextBox 26": "1 · Score",
        "TextBox 27": "21 deterministic rules run offline on every transaction.",
        "TextBox 37": "2 · Decide",
        "TextBox 38": "The verdict is the maximum severity: allow, warn or lock.",
        "TextBox 48": "3 · Sign",
        "TextBox 49": "Only cleared payments reach wallet/sign.py, the sole signing choke point.",
        "TextBox 53": "WalletGuard",
    },
    # 9 - Roadmap
    8: {
        "TextBox 46": "Timeline",
        "TextBox 47": ["What ", "Comes ", "Next"],
        "TextBox 55": "Now · HackZ'26 demo",
        "TextBox 56": "Live simulator, wallet and dashboard running locally.",
        "TextBox 52": "Next · Mainnet adapter",
        "TextBox 53": "Read-only mainnet watch with the same guard rules.",
        "TextBox 49": "Later · Hardware signer",
        "TextBox 50": "Capability-gated signing on an offline device.",
        "TextBox 35": "Vision · Wallet plugins",
        "TextBox 36": "Guard-as-a-library for other Bitcoin wallets.",
        "TextBox 59": "WalletGuard",
    },
    # 10 - Numbers
    9: {
        "TextBox 37": "By The Numbers",
        "TextBox 38": ["Proof, ", "Not Promises"],
        "TextBox 39": "Every number is reproducible: run the test suite and open the server.",
        "TextBox 8": "21",
        "TextBox 10": "Guard rules",
        "TextBox 16": "169",
        "TextBox 18": "Tests passing",
        "TextBox 24": "18",
        "TextBox 26": "Test files",
        "TextBox 46": "8",
        "TextBox 47": "Attack scenarios",
        "TextBox 50": "WalletGuard",
    },
    # 11 - Team
    10: {
        "TextBox 28": ["Four People, ", "One Guard"],
        "TextBox 29": (
            "Four engineers from an Anna University affiliated college: "
            "Member 1, Member 2, Member 3, Member 4."
        ),
        "TextBox 22": "Member 1",
        "TextBox 26": "Team Lead",
        "TextBox 27": "Architecture, rules engine and presentation.",
        "TextBox 10": "Member 2",
        "TextBox 15": "Core",
        "TextBox 11": "Wallet, signing choke point and audit log.",
        "TextBox 39": "Our Team",
        "TextBox 43": "WalletGuard",
    },
    # 13 - Impact (3 cards)
    12: {
        "TextBox 77": ["Why ", "It Matters"],
        "TextBox 78": "A guard like this changes who can safely hold and spend Bitcoin.",
        "TextBox 26": "For Users",
        "TextBox 25": "Clear reasons before money moves, and a lock on critical risk.",
        "TextBox 50": "For Builders",
        "TextBox 49": "Small deterministic engine, easy to audit and extend.",
        "TextBox 74": "For Bitcoin",
        "TextBox 73": "Post-quantum ready, self-custody, fully offline.",
        "TextBox 86": "Impact",
        "TextBox 90": "WalletGuard",
    },
    # 14 - Demo
    13: {
        "TextBox 69": ["Try It ", "Live"],
        "TextBox 70": (
            "Run python3 walletguard.py serve, then open 127.0.0.1:8091. "
            "Everything stays on your machine."
        ),
        "TextBox 64": "Demo",
        "TextBox 67": "WalletGuard",
        "TextBox 22": "Simulator",
        "TextBox 23": "10 tBTC",
        "TextBox 24": "",
        "TextBox 25": "per faucet call",
        "TextBox 17": "Mock regtest chain",
        "TextBox 19": "Faucet on demand",
        "TextBox 20": "Mainnet hard-refused",
        "TextBox 21": "Live verdicts",
        "TextBox 50": "Wallet",
        "TextBox 51": "0",
        "TextBox 52": "",
        "TextBox 53": "API keys",
        "TextBox 43": "Dashboard /",
        "TextBox 45": "Live Simulator /sim",
        "TextBox 47": "Wallet /wallet",
        "TextBox 49": "Offline by default",
    },
    # 15 - Closing
    14: {
        "TextBox 31": "WalletGuard",
        "TextBox 28": "Thank you!",
        "TextBox 27": "Questions? Let's build safer Bitcoin together.",
        "TextBox 12": "127.0.0.1:8091",
        "TextBox 22": "CSEA-CEG · Anna University",
    },
}

# Template slide 12 (the world-map "branch coverage" slide) has no place in
# this deck; removing it keeps the deck at 14 slides.
DELETE_INDEX = 11

# Final running order, expressed as template indices (order of the kept
# slides). Everything is reused from the template; this only re-orders it.
FINAL_ORDER = [0, 1, 2, 3, 4, 5, 7, 6, 12, 8, 9, 10, 11, 13]

PAGE_RE = re.compile(r"^\d{2}/\d{2}$")


def walk_text_shapes(shapes):
    """Yield every text-bearing shape, descending into groups."""
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from walk_text_shapes(shape.shapes)
        elif shape.has_text_frame:
            yield shape


def set_segments(shape, value: str | list[str]) -> None:
    """Replace a shape's text, reusing the existing runs' formatting."""
    tf = shape.text_frame
    paragraphs = list(tf.paragraphs)
    if not paragraphs:
        return
    para = paragraphs[0]
    runs = list(para.runs)
    segments = [value] if isinstance(value, str) else list(value)

    if not runs:
        run = para.add_run()
        run.text = "".join(segments)
    elif len(segments) == 1:
        runs[0].text = segments[0]
        for run in runs[1:]:
            run._r.getparent().remove(run._r)
    elif len(segments) == len(runs):
        for run, segment in zip(runs, segments):
            run.text = segment
    else:
        # Keep the first and last run formatting (plain + accent in this
        # template) and collapse everything in between.
        runs[0].text = "".join(segments[:-1])
        runs[-1].text = segments[-1]
        for run in runs[1:-1]:
            run._r.getparent().remove(run._r)

    # Drop any further paragraphs: the replacement is a single paragraph.
    for extra in paragraphs[1:]:
        extra._p.getparent().remove(extra._p)


def fill_slide(slide, mapping: dict[str, str | list[str]]) -> None:
    pending = dict(mapping)
    for shape in walk_text_shapes(slide.shapes):
        if shape.name in pending:
            set_segments(shape, pending.pop(shape.name))
    if pending:
        raise RuntimeError(f"Template shapes not found on slide: {sorted(pending)}")


def delete_slide(prs: Presentation, index: int) -> None:
    sld_id_lst = prs.slides._sldIdLst
    sld_ids = list(sld_id_lst)
    r_id = sld_ids[index].get(qn("r:id"))
    prs.part.drop_rel(r_id)
    sld_id_lst.remove(sld_ids[index])


def reorder_slides(prs: Presentation, order: list[int]) -> None:
    sld_id_lst = prs.slides._sldIdLst
    sld_ids = list(sld_id_lst)
    if sorted(order) != list(range(len(sld_ids))):
        raise RuntimeError("FINAL_ORDER must be a permutation of the kept slides")
    for element in sld_ids:
        sld_id_lst.remove(element)
    for index in order:
        sld_id_lst.append(sld_ids[index])


def renumber_pages(prs: Presentation) -> None:
    total = len(prs.slides)
    for position, slide in enumerate(prs.slides, start=1):
        for shape in walk_text_shapes(slide.shapes):
            text = shape.text_frame.text.strip()
            if PAGE_RE.match(text):
                set_segments(shape, f"{position:02d}/{total}")


def validate(path: Path, expected_slides: int) -> str:
    report = []
    with zipfile.ZipFile(path) as archive:
        bad = archive.testzip()
        report.append(f"zipfile.testzip() -> {bad!r} (None = OK)")
        if bad is not None:
            raise RuntimeError(f"Corrupt zip member: {bad}")
        xml_parts = 0
        for name in archive.namelist():
            if name.endswith(".xml") or name.endswith(".rels"):
                etree.fromstring(archive.read(name))
                xml_parts += 1
        report.append(f"XML parts parsed -> {xml_parts} OK")

    prs = Presentation(str(path))
    count = len(prs.slides)
    report.append(
        f"Presentation(path) -> {count} slides, "
        f"{prs.slide_width / 914400:.2f} x {prs.slide_height / 914400:.2f} in"
    )
    if count != expected_slides:
        raise RuntimeError(f"Expected {expected_slides} slides, found {count}")
    for index, slide in enumerate(prs.slides, start=1):
        texts = [
            shape.text_frame.text.strip()
            for shape in walk_text_shapes(slide.shapes)
            if shape.text_frame.text.strip()
        ]
        report.append(f"  slide {index:02d}: " + " | ".join(texts[:4]))
    return "\n".join(report)


def main() -> int:
    prs = Presentation(str(TEMPLATE))

    for index, mapping in CONTENT.items():
        fill_slide(prs.slides[index], mapping)

    delete_slide(prs, DELETE_INDEX)
    reorder_slides(prs, FINAL_ORDER)
    renumber_pages(prs)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))

    print(f"Saved: {OUT}")
    print(validate(OUT, expected_slides=len(FINAL_ORDER)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
