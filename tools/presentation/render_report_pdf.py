#!/usr/bin/env python3
"""
Render the complete WalletGuard A-Z project report to PDF.
Pure ReportLab; no system fonts required (built-in Type1 fonts + glyph sanitization).
"""
import re
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph,
                                Spacer, Table, TableStyle, KeepTogether)
from reportlab.platypus.tableofcontents import TableOfContents

OUT = "/home/living_paradox/walletguard/PROJECT_REPORT_FULL.pdf"

NAVY = colors.HexColor("#0B0F1C")
ACCENT = colors.HexColor("#7C3AED")
MUTED = colors.HexColor("#5B6474")
LIGHT = colors.HexColor("#F2F3F7")
GRID = colors.HexColor("#D5D9E2")

# ── Glyph sanitization: Type1 built-in fonts are WinAnsi only ──────────────
GLYPH_MAP = {
    "→": "->", "←": "<-", "↔": "<->", "✓": "OK", "✔": "OK", "✗": "X",
    "₹": "Rs.", "≥": ">=", "≤": "<=", "≈": "~", "≠": "!=", "×": "x",
    "•": "·", "─": "-", "═": "=", "▸": ">", "…": "...", "⇒": "=>",
    "🔴": "[!]", "🟡": "[!]", "🟢": "[ok]", "🔒": "[lock]", "💬": "",
    "🟣": "*", "⚡": "", "🧠": "", "🎯": "", "📐": "", "🚨": "", "📋": "",
    "✅": "[ok]", "❌": "[x]", "⚠": "[!]", "⚠️": "[!]", "☑": "[x]", "▣": "",
}
SUPERSCRIPT = {"⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4", "⁵": "5",
               "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9"}


def esc(text: str) -> str:
    for k, v in GLYPH_MAP.items():
        text = text.replace(k, v)
    for k, v in SUPERSCRIPT.items():
        text = text.replace(k, v)
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    # restore markdown-ish emphasis handled separately
    text = text.replace("&lt;b&gt;", "<b>").replace("&lt;/b&gt;", "</b>")
    text = text.replace("&lt;i&gt;", "<i>").replace("&lt;/i&gt;", "</i>")
    # strip any remaining non-latin-1 chars
    text = "".join(c if ord(c) < 256 else "?" for c in text)
    return text


def inline(text: str) -> str:
    text = esc(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`(.+?)`", r"<font face='Courier'>\1</font>", text)
    return text


# ── Styles ─────────────────────────────────────────────────────────────────
BODY = ParagraphStyle("Body", fontName="Helvetica", fontSize=9.5, leading=13.5,
                      textColor=colors.HexColor("#1A1F2B"), spaceAfter=6)
H1 = ParagraphStyle("H1", fontName="Helvetica-Bold", fontSize=20, leading=24,
                    textColor=NAVY, spaceBefore=14, spaceAfter=10)
H2 = ParagraphStyle("H2", fontName="Helvetica-Bold", fontSize=13.5, leading=17,
                    textColor=NAVY, spaceBefore=12, spaceAfter=6)
H3 = ParagraphStyle("H3", fontName="Helvetica-Bold", fontSize=11, leading=14,
                    textColor=ACCENT, spaceBefore=8, spaceAfter=4)
BULLET = ParagraphStyle("Bullet", parent=BODY, leftIndent=14, bulletIndent=4, spaceAfter=3)
CODE = ParagraphStyle("Code", fontName="Courier", fontSize=8.5, leading=11.5,
                      textColor=colors.HexColor("#1A1F2B"), backColor=LIGHT,
                      borderPadding=4, spaceAfter=6, spaceBefore=2)
CELL = ParagraphStyle("Cell", fontName="Helvetica", fontSize=8, leading=10.5)
CELL_H = ParagraphStyle("CellH", fontName="Helvetica-Bold", fontSize=8, leading=10.5,
                        textColor=colors.white)
META = ParagraphStyle("Meta", fontName="Helvetica", fontSize=9.5, leading=13,
                      textColor=MUTED, spaceAfter=10)

# ── Report content (Markdown subset) ──────────────────────────────────────
REPORT = r"""
# WalletGuard - Complete Project Report (A to Z)

Project: /home/living_paradox/walletguard  |  Python 3.11+  |  stdlib-first  |  local-first
Date: December 12, 2026  |  Status: hardened, post-quantum witness layer added, 169/169 tests passing

## 1. What the project is

**WalletGuard** is a local-first Bitcoin transaction guard: a working Bitcoin wallet in which every transaction is decoded and evaluated against **21 deterministic rules** before it can be signed. The AI only explains findings; **rules decide**. If a critical risk is detected, signing is frozen for **24 hours** (panic lock). Everything runs on the user's machine against a mock chain, with a tamper-evident audit log and a liquid-glass web UI.

One-liner: "Your wallet, but with a bodyguard that never sleeps and can't be sweet-talked."

- **Stack:** Python 3.11+, standard library only, local-first
- **Status:** 169/169 tests passing, 8 attack scenarios, live web server

## 2. What we did (session journey)

1. **Built the project from the spec** (walletguard_project_info.txt) through phases: Phase 0, M0 (skeleton), M1 (rules engine), M2 (wallet/signing), M3 (web UI/API), M4 (simulator/alerts), then hardening, docs and demo.
2. **Ran the full demo** (9 steps) and verified the live simulator API: 34/34 tests, 8 scenarios, audit OK.
3. **Made the UI interactive and live**: 2-second polling and cross-page reactivity; expanded the Wallet page into a full wallet UI.
4. **Converted the UI to liquid glass** (backdrop blur, translucent panels, hover/active morphing) and applied Safari 26 compatibility (viewport-fit, sticky header, safe-area insets, 100dvh).
5. **Installed skills** with `npx skills add` (liquid-glass-design, safari26-liquid-glass, firecrawl).
6. **Compared against GitHub** by searching the public GitHub API for similar Bitcoin guard/scanner/simulator projects.
7. **Ran a four-way project review**: threat model, code quality, SAST, test coverage.
8. **Fixed every reported issue**: web layer, key storage, state machine, decoders, signing path, rules and tests.
9. **Implemented the post-quantum layer** (Plan A): hash-based WOTS signatures behind the same signing choke point, with 3 new rules.
10. **Created deliverables**: PROJECT_REPORT.md and PowerPoint decks (judge pitch, Anna University, HackZ'26).
11. **Researched HackZ'26** (the CSEA-CEG hackathon site) for the actual event rules and tracks.

## 3. What the project does

### 3.1 Core function

- **Decodes** transactions and PSBTs (varint, address, script, raw tx, PSBT decoders).
- **Evaluates** them with 18 deterministic rules (WG-001 to WG-018); verdict = **maximum severity**.
- **Explains** findings in plain language through the AI module (explain/llm.py), which has **zero authority** over verdicts or state.
- **Enforces a 24-hour panic lock** on critical verdicts; all signing is frozen. Early clearance requires a recovery code, a reason and a 15-minute cool-down.
- **Appends everything** to a hash-chained audit log, verifiable at any time.
- **Simulates** 8 attack scenarios end-to-end.
- **Serves** a live web UI: Dashboard, Simulator and Wallet.

### 3.2 The 21 rules

**18 core rules:** absent human, address reuse, app tamper, foreign change, debugger attach, dust output, fee spike, change redirection, large outflow, library injection, nonstandard script, opaque payload, out-of-band signing, recipient mismatch, replaceable (RBF), risky sighash, signing velocity, unknown counterparty.

**3 post-quantum rules:** WG-019 PQ one-time key reuse (CRITICAL), WG-020 legacy exposed-pubkey address (MEDIUM), WG-021 missing PQ witness (LOW).

Severity ladder: CRITICAL / HIGH / MEDIUM / LOW / INFO. A rule that crashes **fails closed as HIGH**, never INFO.

### 3.3 Wallet features

Create wallet, list addresses, receive, send form, clipboard paste capture, transaction preview, findings display, acknowledgement, confirm and sign, transaction history, commentary panel, lockdown banner, clearance form.

- **Mock chain** with a faucet (10 tBTC per call); **mainnet is hard-refused** at every derivation and broadcast boundary.
- Signing goes through wallet/sign.py, the sole public entry point; the primitive is private and capability-gated; nonces are single-use and cleared atomically (replay-proof).

### 3.4 Post-quantum layer

- **Winternitz one-time signatures** (WOTS-like, w=8, SHA-256): 34 hash chains, 1088-byte public key and signature, checksum-protected digits.
- One-time index is committed to the DB **before** signing; reuse raises OTSReuseError (fail closed).
- Honest limits: one-time only, no Merkle tree yet (XMSS/LMS is the production path), demo address format (pq1...), pure Python and not constant-time.

### 3.5 Web UI

| Page | URL | Content |
| --- | --- | --- |
| Dashboard | / | Live stats, host checks, audit chain, alerts, activity feed |
| Simulator | /sim | Run tests/scenarios/demo/everything, live loop, reset DB, wallet panel, faucet, event log |
| Wallet | /wallet | Balance, addresses, receive, send form, paste capture, preview, findings, ack, sign, history, commentary, clearance, lockdown banner |

### 3.6 CLI

`walletguard.py` provides: scan, verify-audit, sim (8 scenarios + advance-clock in dev mode), demo, db reset, manifest.

### 3.7 Attack scenarios

clean, new_recipient, clipboard_swap, tamper_change, debugger_attach, preload_inject, rapid_sign, injection.

## 4. Architecture

| Layer | Modules | Role |
| --- | --- | --- |
| CLI | walletguard.py | scan, verify-audit, sim, demo, db reset, manifest |
| HTTP API | app/main.py, app/db.py, app/config.py | local server on 127.0.0.1:8091, token-gated mutations, static pages |
| Core engine | core/engine.py, core/rules/ (21 rules), core/state.py, core/audit.py | rule evaluation, max-severity verdict, lockdown state machine, hash-chained audit |
| Decoders | core/tx.py, core/psbt.py, core/varint.py, core/script.py, core/address.py, core/sats.py | bounds-checked parsing of untrusted data |
| Wallet | wallet/keys.py, wallet/build.py, wallet/sign.py, wallet/pq.py, wallet/clipboard.py | key storage, PSBT building, signing choke point, PQ witness |
| Chain | chain/mock.py | mock regtest chain + faucet (10 tBTC/call) |
| Simulator | sim/scenarios.py, sim/hostint.py | 8 attack scenarios |
| Alerts | alerts/ | dashboard, desktop, SMTP routing |
| UI | static/ | liquid-glass pages with live polling |

## 5. Security model and reviews

### 5.1 Threat model (from the README)

**In scope:** malicious or tampered transaction data (decode + 18 rules), clipboard address substitution, change-output redirection, risky sighash flags, fee griefing, debugger/ptrace attach, LD_PRELOAD/LD_AUDIT injection, app binary or config modification (best effort), allowlist edited outside the app, automated signing without a human, prompt injection through OP_RETURN or labels (model has zero authority), rapid signing velocity.

**Partially in scope:** app tamper (detected, not prevented).

**Out of scope:** stolen seed phrase, root/OS compromise, exchange or counterparty compromise, social engineering, reversing a broadcast transaction.

Honest framing: the 24-hour lock is a brake for a user under attack, not a vault. An attacker with the seed can still spend elsewhere.

### 5.2 The four-way review and what was fixed

Four independent reviews were run (threat model, code quality, SAST, test coverage). Then all findings were fixed and verified with tests and live probes:

| Finding | Before | After |
| --- | --- | --- |
| Path traversal in /static/ | Key files, DB and source readable over HTTP | realpath containment + extension allowlist -> 404 |
| Lockdown bypass | /api/db/reset, /api/sim/advance-clock and scenarios reset LOCKDOWN to NORMAL | Dev-gated, Origin/Host/JSON/token checked; clock changes audited with actor "dev" |
| CORS / CSRF | Access-Control-Allow-Origin: * and no checks | Wildcard removed; Host/Origin validation; per-session token (0600) for mutations |
| Key storage | XOR, hardcoded passphrase, files 0644 | Authenticated v2 blob (salt, nonce, ciphertext, HMAC), per-install passphrase, 0600/0700, legacy migration, tamper detected |
| Signing choke point | Public stateless primitive; sign_tx unused; signing always blocked | Private capability-gated primitive; clean txs sign; nonce consumed atomically; replay and NULL nonce rejected |
| Decoders | IndexError crashes, silent truncation, unbounded counts | ValueError with messages, canonical varints, PSBT count caps, sighash key 0x03, version 0xFB |
| Clearance | Failed open on corrupt timestamp, static salt, no lockout | Fails closed, per-install salt, constant-time compare, 5 attempts then exponential lockout |
| Rule errors | Downgraded to INFO (fail open) | HIGH "Rule error" (fail closed) |
| WG-004 foreign change | Could never fire on enriched txs | Fires via claim marker and implied-change value |
| Audit chain | Edits detected, tail deletion not | Edits and non-tail deletions detected; tail limitation documented |
| API surface | /api/alerts broken; /api/tx/{id}/evaluate crashed | Both fixed; /api/test/* consistently dev-gated |
| DB and log permissions | 0644 | 0600 |

### 5.3 Remaining limitations (honest)

- Key storage is obfuscation-grade, not a vault: the per-install passphrase lives beside the blobs. Production needs an OS keyring/HSM.
- The CSRF token is not local-process authentication: any process running as the user can read data/server.token.
- Audit tail truncation cannot be detected without an external anchor.
- Clearance is rate-limited and salted but still a recovery-code scheme; out-of-band confirmation would be stronger.
- The host-integrity manifest is self-referential (it lives next to the code it attests).
- Mock cryptography is documented: SHA-256 mock signatures, non-BIP32 derivation, mock chain. Mainnet is refused.

## 6. Testing

**169 tests across 18 files, about 3.7 seconds**, stdlib unittest only:

| Area | Files |
| --- | --- |
| Signing choke point | test_sign.py (15) |
| 18-rule matrix + fail-closed | test_rules_matrix.py (3) |
| Decoder fuzzing | test_psbt_fuzz.py (17), test_tx_fuzz.py (10) |
| HTTP API (traversal, CSRF, dev gating) | test_api.py (26) |
| Wallet building | test_build.py (8) |
| Key storage | test_wallet.py (9) |
| Clearance/lockout | test_clearance.py (13) |
| Audit chain | test_audit_chain.py (7) |
| Simulator scenarios | test_scenarios.py (2) |
| Post-quantum | test_pq.py (25) |
| Original suite | 34 tests preserved |

## 7. Repository hygiene

- .gitignore prompt-injection payload removed; runtime artifacts ignored.
- Permissions tightened: data/ 0700, DB 0600, keys 0600.
- Presentation builders archived under tools/presentation/ so the project root stays clean.
- No git repository initialized yet.

## 8. External research

### 8.1 GitHub comparison

Searched the public GitHub API for Bitcoin guard/scanner/simulator projects. Closest matches: parveshlamba/TransactionGuard (ML + GNN fraud detection), akshat568/GraphGuard-AI (graph-based fraud detection), Akriti-Tyagi-2006/CryptoGuard (AML investigation), bitcoin anomaly detection repos, Zohaibarif69/bitcoin-psbt-wallet-simulator (testnet PSBT wallet). All are ML detectors or wallet builders - none combines deterministic rules, a panic lock, a signing choke point and an audit chain. WalletGuard is original in this combination.

### 8.2 HackZ'26 (CSEA-CEG, Anna University, Chennai)

- 24-hour national inter-collegiate hackathon; final round January 29-30, 2027; prize pool Rs.1,83,000; hybrid two rounds; teams of 2-4; registration on Unstop.
- Six tracks: Women's Safety & Digital Security; Supply Chain Logistics & Product Authenticity Security; Environment, Disaster Management & Disaster Response Security; **FinTech, Fraud & Financial Security**; Health, Privacy & MedTech Security; Critical Infrastructure, Energy & Grid Security.
- **Critical rule:** solutions must address a real-world problem with security as an important component but **not the sole focus**; "submissions that focus exclusively on security or fail to incorporate a security component will be rejected." WalletGuard is framed as a payments product with an embedded guard, under the FinTech track.

## 9. Deliverables

| Artifact | File |
| --- | --- |
| Project report (Markdown) | PROJECT_REPORT.md |
| Full A-Z report (PDF) | PROJECT_REPORT_FULL.pdf (this document) |
| HackZ'26 deck (17 slides) | WalletGuard_HackZ26_Project_Presentation.pptx |
| Anna University deck (14 slides) | WalletGuard_Anna_University_Hackathon.pptx |
| Judge pitch deck (12 slides) | WalletGuard_Judge_Pitch.pptx |
| PowerPoint opening diagnostic | WalletGuard_TEST_single_slide.pptx |

## 10. Current status

- 169/169 tests passing (about 3.7 s), compileall clean, manifest regenerated.
- Live server verified: pages 200; traversal 404; no CORS wildcard; foreign Host 400; reset without token 403; sim blocked without dev mode; /api/alerts 200.
- Permissions: data 0700, DB 0600, keys 0700/0600.
- PPTX files validated (zip integrity, XML, OOXML schema where checked); the user's PowerPoint could not open some decks, so a single-slide diagnostic file was provided.

## 11. Roadmap

| Stage | Content |
| --- | --- |
| Now | Hardened demo: 169 tests, PQ witness, liquid-glass UI, mock chain |
| Next | Signet integration, hardware wallets, real PSBT storage, UI sign/broadcast routes |
| Later | OS-keyring key storage, anchored audit chain, authenticated local API, Merkle-tree PQ (XMSS/LMS) |
| Vision | The default pre-sign safety layer for Bitcoin wallets |

## 12. Verdict

| Lens | Verdict |
| --- | --- |
| Idea | Strong, differentiated, judge-friendly |
| Hackathon demo | Ready: all critical findings fixed and verified; runs offline in seconds |
| Production / real funds | Not yet: key storage and local-process trust need platform-backed guarantees |

WalletGuard has moved from "promising prototype with critical holes" to "hardened prototype whose security claims are backed by tests and verification". Remaining risks are architectural (platform trust, external anchoring) rather than implementation bugs.
"""


# ── Markdown-subset renderer ──────────────────────────────────────────────
def build_story(md: str):
    story = []
    lines = md.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # table block
        if stripped.startswith("|"):
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i].strip())
                i += 1
            rows = []
            for row in block:
                if re.match(r"^\|[\s:\-|]+\|$", row):
                    continue
                cells = [c.strip() for c in row.strip("|").split("|")]
                rows.append(cells)
            if rows:
                ncols = max(len(r) for r in rows)
                data = []
                for ri, r in enumerate(rows):
                    r = r + [""] * (ncols - len(r))
                    style = CELL_H if ri == 0 else CELL
                    data.append([Paragraph(inline(c), style) for c in r])
                col_w = (170 * mm) / ncols
                t = Table(data, colWidths=[col_w] * ncols, repeatRows=1)
                t.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
                    ("GRID", (0, 0), (-1, -1), 0.4, GRID),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]))
                story.append(t)
                story.append(Spacer(1, 6))
            continue

        if not stripped:
            i += 1
            continue

        if stripped.startswith("### "):
            story.append(Paragraph(inline(stripped[4:]), H3))
        elif stripped.startswith("## "):
            story.append(Paragraph(inline(stripped[3:]), H2))
        elif stripped.startswith("# "):
            story.append(Paragraph(inline(stripped[2:]), H1))
        elif stripped.startswith("- "):
            story.append(Paragraph(inline(stripped[2:]), BULLET, bulletText="•"))
        elif re.match(r"^\d+\. ", stripped):
            story.append(Paragraph(inline(stripped), BULLET))
        else:
            story.append(Paragraph(inline(stripped), BODY))
        i += 1
    return story


# ── Document with header/footer ───────────────────────────────────────────
def on_page(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setFillColor(NAVY)
    canvas.rect(0, h - 16 * mm, w, 16 * mm, stroke=0, fill=1)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 11)
    canvas.drawString(18 * mm, h - 10 * mm, "WalletGuard")
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#B9BECB"))
    canvas.drawRightString(w - 18 * mm, h - 10 * mm, "Complete Project Report (A to Z)")
    canvas.setStrokeColor(GRID)
    canvas.line(18 * mm, 14 * mm, w - 18 * mm, 14 * mm)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(18 * mm, 9 * mm, "WalletGuard - HackZ'26 - CSEA-CEG, Anna University")
    canvas.drawRightString(w - 18 * mm, 9 * mm, f"Page {doc.page}")
    canvas.restoreState()


doc = BaseDocTemplate(OUT, pagesize=A4,
                      leftMargin=18 * mm, rightMargin=18 * mm,
                      topMargin=22 * mm, bottomMargin=20 * mm,
                      title="WalletGuard - Complete Project Report",
                      author="WalletGuard Team")
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="main")
doc.addPageTemplates([PageTemplate(id="page", frames=[frame], onPage=on_page)])
doc.build(build_story(REPORT))
print("Saved:", OUT)
