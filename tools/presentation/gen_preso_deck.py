#!/usr/bin/env python3
"""Build the Preso Developer WalletGuard deck on the 3D Glass template.

The deck is the "Black and Purple Modern 3D Glass Pitch Deck" template with
its text slots filled with WalletGuard content and one slide (pricing)
removed, leaving 14 slides. No slide, shape or transition is otherwise
added or removed, so the theme is reproduced exactly.
"""
from __future__ import annotations

import os
import zipfile
from xml.etree import ElementTree

from pptx import Presentation
from pptx.util import Pt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(
    ROOT,
    "presentations",
    "reference",
    "Black and Purple Modern 3D Glass Pitch Deck Presentation.pptx",
)
DST = os.path.join(ROOT, "presentations", "Preso_Developer_WalletGuard_Deck.pptx")

SLIDE_COUNT = 14  # 15 template slides minus the pricing slide

# ---------------------------------------------------------------------------
# Content. Keys are 1-based template slide numbers; inner keys are the
# paragraph index in document order (as in the template text inventory).
# A str replaces a paragraph; a tuple (str, factor) also scales the font;
# a list of parts fills a two-tone title, preserving the template colours.
# ---------------------------------------------------------------------------
REPLACE: dict[int, dict[int, object]] = {
    1: {
        0: "WalletGuard Team",
        1: ("Anna University", 0.90),
        2: ("WalletGuard", 0.60),          # narrow top-left brand slot
        3: ("WalletGuard", 0.66),          # 85 pt -> 56 pt
        4: ("Bitcoin Guard", 0.62),        # 50 pt -> 31 pt
        5: "Server :",
        6: "127.0.0.1:8091",
        7: "Track :",
        8: ("FinTech, Fraud & Financial Security", 0.75),
    },
    2: {
        0: "WalletGuard",
        1: "About",
        2: ["Your Bitcoin, ", "Guarded"],
        3: "WalletGuard is a local-first Bitcoin payment wallet with a built-in guard. "
           "It runs offline on your machine, needs zero API keys, and serves its own "
           "interface at 127.0.0.1:8091. Python 3.11+, stdlib-first.",
        4: "02/14",
    },
    3: {
        0: "The Gap",
        1: "WalletGuard",
        2: ["Never Sign ", "Blind"],
        3: "Bitcoin payments are final. A wallet that signs whatever it is asked to sign "
           "is one bad address away from irreversible loss. WalletGuard puts a "
           "deterministic guard between the user and the signing step - offline, "
           "explainable, and running on your machine.",
        4: "03/14",
    },
    4: {
        0: "Few wallets keep a tamper-evident record of what was signed, why, and by whom.",
        1: "No audit trail",
        2: "No second opinion",
        3: "Most wallets show a raw transaction and leave the judgement to the user.",
        4: ["Why Wallets ", "Need A Guard"],
        5: "The signing step trusts whatever request reaches it - a swapped address or a "
           "compromised key can drain funds.",
        6: "Silent signing",
        7: "04/14",
        8: "Problem",
        9: "WalletGuard",
    },
    5: {
        0: "01",
        1: "21 deterministic rules",
        2: "18 core + 3 post-quantum checks. The verdict is the maximum severity found.",
        3: "Critical findings freeze signing. Early clearance needs a recovery code, a "
           "reason and a 15-minute cool-down.",
        4: "24-hour panic lock",
        5: "02",
        6: "Every verdict and signature is appended to a tamper-evident log.",
        7: "Hash-chained audit",
        8: "03",
        9: "05/14",
        10: "Guard",
        11: ["Three Layers, ", "One Verdict"],
        12: "One signing choke point at wallet/sign.py, capability-gated with a single-use "
            "nonce. The guard decides; the wallet signs.",
        13: "WalletGuard",
    },
    6: {
        0: "06/14",
        1: "Pipeline",
        2: ["Transaction ", "To Verdict"],
        3: "Evaluate",
        4: "Every transaction is decoded and checked against 21 deterministic rules.",
        5: "21",
        6: "Decide",
        7: "The verdict is the maximum severity of all findings - no averaging.",
        8: "Max",
        9: "1",
        10: "Enforce",
        11: "One capability-gated signing path. Critical risk triggers the 24-hour panic lock.",
        12: "WalletGuard",
    },
    7: {
        0: "3",
        1: "Web pages",
        2: "07/14",
        3: "Live Demo",
        4: ["A Simulator ", "You Can Attack"],
        5: "Three pages - Dashboard /, Live Simulator /sim, Wallet /wallet - from one local "
           "server. A mock regtest-style chain with a faucet lets you send, break and "
           "defend transactions; mainnet is hard-refused.",
        6: "10 tBTC",
        7: "Faucet per call",
        8: "test only",
        9: "",
        10: "8",
        11: "",
        12: "Attack scenarios",
        13: "Live simulator",
        14: "WalletGuard",
    },
    8: {
        0: "08/14",
        1: "Quantum",
        2: ["PQ ", "Witness"],
        3: "Winternitz witness",
        4: "WOTS, w=8 over SHA-256: 34 chains, 1088-byte public key and signature.",
        5: "Standardized family",
        6: "NIST hash-based SLH-DSA (FIPS 205); ML-KEM (FIPS 203) and ML-DSA (FIPS 204) "
           "are the other standardized families.",
        7: "3 PQ rules",
        8: "The post-quantum checks join the same 21-rule verdict engine - no separate signing path.",
        9: "Hash-based signatures behind the same choke point: a witness today, with a "
           "clear path to the standardized PQ families.",
        10: "WalletGuard",
    },
    9: {
        0: "Harden the rules",
        1: "Keep expanding the 21-rule set and its adversarial tests.",
        2: "09/14",
        3: "Timeline",
        4: ["What ", "Comes ", "Next"],
        5: "Post-quantum path",
        6: "Move the WOTS witness toward SLH-DSA as the standardized target.",
        7: "Audit the chain",
        8: "Independent review of the signing path, audit log and web layer.",
        9: "Grow the suite",
        10: "Extend 169 tests across 18 files with fuzzing and property tests.",
        11: "WalletGuard",
    },
    10: {
        0: "169",
        1: "Automated tests",
        2: "18",
        3: "Test files",
        4: "21",
        5: "Deterministic rules",
        6: "10/14",
        7: "By The Numbers",
        8: ["Proof, ", "Not Promises"],
        9: "Every number is reproducible from the repo: run the suite, open the server, "
           "read the audit chain.",
        10: "8",
        11: "Attack scenarios",
        12: "WalletGuard",
    },
    11: {
        0: "11/14",
        1: "Member 1",
        2: "Anna University affiliated college.",
        3: "Team",
        4: "Member 2",
        5: "Team",
        6: "Anna University affiliated college.",
        7: ["Four, ", "One Guard"],
        8: "Members 3 and 4 complete the team.",
        9: "Team",
        10: "WalletGuard",
    },
    12: {
        0: "12/14",
        1: "Signing",
        2: ["One Choke ", "Point To Sign"],
        3: "wallet/sign.py is the only path to a signature. It is capability-gated and "
           "every nonce is single-use, so a request cannot be replayed. The hash-chained "
           "audit log records every verdict and signature.",
        4: "sign.py",
        5: "Gate",
        6: "Nonce",
        7: "WalletGuard",
    },
    13: {
        0: "Keys stay on the user's machine: self-custody, no server, no API keys.",
        1: "Self-custody",
        2: "The guard runs offline on 127.0.0.1:8091 - no internet dependency.",
        3: "Offline trust",
        4: "A hash-based witness today, aligned with the standardized PQ families.",
        5: "Post-quantum ready",
        6: "13/14",
        7: ["What Changes ", "For The User"],
        8: "The safe path becomes the default: every payment is checked, every critical "
           "finding stops signing, and every decision leaves evidence.",
        9: "Impact",
        10: "WalletGuard",
    },
    15: {
        0: "127.0.0.1:8091",
        1: ("HackZ'26 · CSEA-CEG · Anna University", 0.90),
        2: "Questions? Try the simulator and see if you can break the guard.",
        4: "WalletGuard",
    },
}

# Slide removed from the template: 14 (pricing).
DELETE_SLIDE = 14


def run_cat(run) -> str:
    """Colour category of a run: 'W' for white, 'A' for the accent colour."""
    try:
        color = run.font.color
        if color is not None and color.type is not None and color.rgb is not None:
            return "W" if str(color.rgb).upper() == "FFFFFF" else "A"
    except Exception:  # theme colours raise on .rgb
        pass
    return "A"


def set_paragraph(paragraph, text: str, factor: float | None = None) -> None:
    """Put text in the first run, blank the rest, keep run 0 formatting."""
    if not paragraph.runs:
        return
    paragraph.runs[0].text = text
    for run in paragraph.runs[1:]:
        run.text = ""
    if factor and paragraph.runs[0].font.size:
        paragraph.runs[0].font.size = Pt(paragraph.runs[0].font.size.pt * factor)


def set_title(paragraph, parts: list[str]) -> None:
    """Fill a multi-run title by colour group, preserving each group's format."""
    runs = list(paragraph.runs)
    groups: list[list] = []
    for run in runs:
        cat = run_cat(run)
        if groups and groups[-1][0] == cat:
            groups[-1][1].append(run)
        else:
            groups.append([cat, [run]])
    for gi, (_cat, group_runs) in enumerate(groups):
        value = parts[gi] if gi < len(parts) else ""
        group_runs[0].text = value
        for run in group_runs[1:]:
            run.text = ""


def apply_slide(slide, mapping: dict[int, object]) -> None:
    counter = [0]

    def walk(shapes) -> None:
        for shape in shapes:
            if shape.has_text_frame:
                for paragraph in shape.text_frame.paragraphs:
                    full = "".join(r.text for r in paragraph.runs)
                    if not full.strip():
                        continue
                    index = counter[0]
                    counter[0] += 1
                    if index not in mapping:
                        continue
                    value = mapping[index]
                    if isinstance(value, list):
                        set_title(paragraph, value)
                    elif isinstance(value, tuple):
                        set_paragraph(paragraph, value[0], value[1])
                    else:
                        set_paragraph(paragraph, value)
            if shape.shape_type == 6:  # group
                walk(shape.shapes)

    walk(slide.shapes)


def delete_slide(prs: Presentation, number: int) -> None:
    """Delete a slide by 1-based number, including its relationship."""
    sld_ids = prs.slides._sldIdLst
    entries = list(sld_ids)
    entry = entries[number - 1]
    r_id = entry.get(
        "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    )
    prs.part.drop_rel(r_id)
    sld_ids.remove(entry)


def main() -> None:
    prs = Presentation(SRC)
    original_count = len(prs.slides)
    assert original_count == 15, original_count

    for number, mapping in REPLACE.items():
        apply_slide(prs.slides[number - 1], mapping)

    delete_slide(prs, DELETE_SLIDE)
    assert len(prs.slides) == SLIDE_COUNT, len(prs.slides)

    # Sanity check: no template placeholders left in the kept slides.
    leftovers = []
    for i, slide in enumerate(prs.slides, 1):
        def walk(shapes):
            for shape in shapes:
                if shape.has_text_frame:
                    text = shape.text_frame.text
                    for marker in ("Lorem ipsum", "Studio Shodwe", "reallygreatsite",
                                   "/15", "Connor Hamilton", "Morgan Maxwell",
                                   "Jonathan Patterson"):
                        if marker in text:
                            leftovers.append((i, marker, text[:60]))
                if shape.shape_type == 6:
                    walk(shape.shapes)
        walk(slide.shapes)
    assert not leftovers, leftovers

    prs.save(DST)
    print(f"Saved {DST}")
    print(f"Slides: {len(Presentation(DST).slides)} (template {original_count}, "
          f"deleted slide {DELETE_SLIDE})")

    # ---- validation -------------------------------------------------------
    with zipfile.ZipFile(DST) as archive:
        bad = archive.testzip()
        print(f"zipfile.testzip(): {bad!r}")
        assert bad is None
        xml_parts = [n for n in archive.namelist()
                     if n.endswith(".xml") or n.endswith(".rels")]
        for name in xml_parts:
            ElementTree.fromstring(archive.read(name))
        print(f"XML parts parsed: {len(xml_parts)}/{len(xml_parts)} OK")

    check = Presentation(DST)
    print(f"Presentation(path) loads: {len(check.slides)} slides, "
          f"{check.slide_width / 914400:.2f} x {check.slide_height / 914400:.2f} in")
    assert len(check.slides) == SLIDE_COUNT


if __name__ == "__main__":
    main()
