"""Builds two PDFs for the team: the detailed project/tech-stack report and the three-person script.

  python3 build_speaker_docs.py   # writes ../CRATE-SCAN_Project_Details_Report.docx/.pdf and ../CRATE-SCAN_Three_Person_Script.docx/.pdf

Yellow = still to confirm or fill (speaker names, hosting details)."""

from __future__ import annotations

import pathlib
import subprocess

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor

from build_report import add_runs, cell_margins, set_font, shade

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent
GREEN = RGBColor(0x3E, 0x52, 0x28)
NOTE = ("[[Hosting as told by the team: the website is deployed on Netlify and the database is MongoDB Atlas (not Supabase). Please confirm where the FastAPI back-end runs – "
        "the repository configuration (render.yaml) still points the API to Render.]]")


def base_doc(margin=2.0, size=11):
    d = Document()
    s = d.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.left_margin = s.right_margin = Cm(margin)
    s.top_margin = s.bottom_margin = Cm(1.7)
    st = d.styles["Normal"]
    st.font.name, st.font.size = "Calibri", Pt(size)
    return d


def para(d, text, size=11, bold=False, after=4, before=0, align=WD_ALIGN_PARAGRAPH.LEFT, color=None, indent=None, keep=False):
    p = d.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_after, pf.space_before, pf.line_spacing = Pt(after), Pt(before), 1.12
    pf.keep_with_next = keep
    if indent:
        pf.left_indent = Cm(indent)
    add_runs(p, text, size, bold, name="Calibri")
    if color is not None:
        for r in p.runs:
            if r.font.highlight_color is None:
                r.font.color.rgb = color
    return p


def bullet(d, text, size=10.5, after=2):
    p = d.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent, pf.first_line_indent, pf.space_after, pf.line_spacing = Cm(0.9), Cm(-0.45), Pt(after), 1.1
    add_runs(p, "•  " + text, size, name="Calibri")


def table(d, headers, rows, widths, size=9.5):
    t = d.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.width = Cm(widths[i])
        shade(c, "E3EACF")
        cell_margins(c, 40, 40, 80, 80)
        c.paragraphs[0].text = ""
        add_runs(c.paragraphs[0], h, size, True, name="Calibri")
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].width = Cm(widths[i])
            cell_margins(cells[i], 30, 30, 80, 80)
            cells[i].paragraphs[0].text = ""
            cells[i].paragraphs[0].paragraph_format.space_after = Pt(0)
            add_runs(cells[i].paragraphs[0], v, size, bold=(i == 0), name="Calibri")
    d.add_paragraph().paragraph_format.space_after = Pt(2)


def h(d, text, size=13, before=8):
    p = para(d, text, size, True, after=3, before=before, color=GREEN, keep=True)
    return p


# =============================================================== detailed report
STACK = [
    ("Frontend", [
        ("Next.js 16 + React 19", "Full-stack React framework with file-based routing, server rendering and a strong production build; React 19 for the component model.", "Builds every screen: landing page, sign-in, the six-step inspection workflow, Ask AI, history and the administrator console. It signs the user in and calls the API with the Firebase token."),
        ("TypeScript", "Types catch mistakes before the code runs; the API types are generated from the back-end's OpenAPI description (openapi-typescript).", "All front-end code is typed, so a changed API field breaks the build instead of breaking inspectors in the field."),
        ("Tailwind CSS 4", "Fast, consistent styling with design tokens; easy to make mobile-first layouts.", "Gives the green, calm design, the bottom tab bar on phones and the sidebar on desktop; no horizontal scrolling on any page."),
        ("Firebase JS SDK", "Handles Google sign-in safely in the browser without us storing passwords.", "Opens the Google pop-up, returns an ID token that the front-end attaches to every API request."),
        ("Netlify", "Simple hosting for the website with HTTPS, a global CDN and automatic builds from GitHub.", "Serves the website to inspectors. Security headers and the content-security policy are applied to the site."),
    ]),
    ("Backend", [
        ("FastAPI (Python 3.12)", "Fast, async, and generates interactive API documentation and a typed OpenAPI contract automatically.", "About 78 API routes: inspections, photographs, AI reading, matching, rules, reports, admin, analytics, diagnostics, Ask AI."),
        ("Pydantic v2", "Strict data validation: unknown fields are rejected and every request and response has a defined shape.", "Validates all input (so injected or unexpected fields are refused) and defines the 22 label fields and findings models."),
        ("PyMongo (async)", "Official MongoDB driver with native async support, so slow AI calls do not block other users.", "The only layer that talks to the database is the repository layer built on it; every query carries the owner id."),
        ("httpx", "Async HTTP client with timeouts.", "Calls Gemini and NVIDIA with retry and back-off (2 s, 5 s) when a provider is overloaded."),
        ("firebase-admin", "Server-side verification of Firebase ID tokens and custom claims.", "Verifies signature, audience and expiry of every token, and sets role claims after an administrator approves an account."),
        ("Pillow + NumPy", "Reliable image decoding and processing.", "Validates photographs (type, size, 50-megapixel cap, blur check), crops, thumbnails and compresses images for the report."),
        ("RapidFuzz", "Fast fuzzy string matching.", "Matches brand, product and manufacturer on the label with reference records even when spelling differs."),
        ("ReportLab", "Programmatic PDF generation.", "Builds the 13-section inspection report with photographs, values, findings, decision and disclaimers."),
        ("openpyxl", "Reads and writes Excel files.", "CSV/Excel export of inspections and import of reference records, with protection against spreadsheet formula injection."),
        ("Uvicorn", "Production ASGI server.", "Runs the API; started with proxy-header handling disabled so the rate limiter reads the real client address safely."),
    ]),
    ("Data and identity", [
        ("MongoDB Atlas", "A document database fits our data: one inspection is a nested document (photographs, 22 fields with AI value, correction and confidence, findings, decision). The schema can grow without table migrations, and Atlas has a free tier. We chose MongoDB, not Supabase/SQL, for this document-shaped data.", "Stores users, inspections, reference records, rules, proposals, chat history, audit logs and usage counters. JSON-schema validators and indexes are created by ordered, repeatable migrations."),
        ("GridFS", "MongoDB's file storage for files larger than a document.", "Stores photographs, PDF reports, packaging reference images and the website images, in the same database and under the same access rules."),
        ("Firebase Authentication", "Google sign-in with no password handling, and secure signed tokens.", "Identity only: who the user is. What the user may do (role, active status) comes from our own user record and is cross-checked with token claims."),
    ]),
    ("AI", [
        ("Google Gemini", "Strong vision-language model with a free tier; reads labels well.", "First provider in the chain: reads the photographs and returns structured JSON with 22 fields and a confidence for each."),
        ("NVIDIA hosted models", "An independent second provider, so one outage does not stop inspections.", "Fallback provider, used through an OpenAI-compatible API when Gemini fails or is overloaded."),
        ("Hugging Face / PaddleOCR (optional)", "Extra fallbacks if enabled; OCR works without an AI model.", "OCR text plus a parser gives low-confidence fields when all AI providers fail; otherwise the inspection is marked incomplete and can be retried."),
    ]),
    ("Quality, security and delivery", [
        ("pytest, Vitest, Playwright", "Three levels of automatic tests: back-end, front-end unit, and real-browser journeys.", "75 back-end tests (89 % coverage), 9 unit tests, 44 browser tests on desktop and phone, plus 49 attack-style security tests."),
        ("ruff, mypy, ESLint, Bandit, CodeQL, gitleaks, pip-audit", "Static checks find style, type, security, secret and dependency problems early.", "Run on every push; a failing check blocks the merge."),
        ("GitHub + GitHub Actions", "Version control and automatic checks.", "Protected main branch: pull request required, six required checks, no force push. Deployments follow green checks."),
        ("uv, pnpm, Docker, VS Code", "Fast, reproducible dependency and local-environment tools.", "One command starts local MongoDB, the Firebase Auth emulator, the API and the website with demonstration data."),
    ]),
]


def build_report():
    d = base_doc(1.8, 10.5)
    d.sections[0].top_margin = d.sections[0].bottom_margin = Cm(1.6)
    para(d, "CRATE-SCAN – Project Details and Technology Report", 17, True, after=0, color=GREEN)
    para(d, "AI-Assisted Food Product Inspection Toolkit · MVSR Engineering College, Department of CSE (Allied)", 10.5, after=3)
    para(d, NOTE, 9, after=4)

    h(d, "1. What the project is", 12, 2)
    para(d, "A Food Safety Inspector photographs a packaged food product. A vision AI model reads 22 label fields (product name, brand, manufacturer, FSSAI licence number, dates, batch, quantity, MRP, ingredients, nutrition, allergens, claims) with a confidence for each. "
            "The inspector verifies or corrects every value; the system matches them with reference records and compliance rules, shows findings with evidence, and produces a 13-section PDF report. "
            "**The AI only suggests; the inspector always decides.** The problem it solves: reading labels by hand is slow and inconsistent, and the evidence behind a decision is poorly documented.", 10.5, after=3)

    h(d, "2. How the whole system fits together", 12, 4)
    for t in ["**Browser (Netlify):** the Next.js website. It signs the user in with Google through Firebase and sends the ID token with every API call. It never talks to the database or to the AI providers and holds no secrets.",
              "**API (FastAPI):** verifies the token, loads the user record, checks the role and rate limits, then runs the workflow services. Code is layered: routers (HTTP) → services (business logic) → repositories (the only code that touches MongoDB).",
              "**MongoDB Atlas:** all data plus GridFS for photographs and reports. **Firebase:** identity only. **AI providers:** called by the API only, with keys stored only in the hosting environment.",
              "**Delivery:** GitHub Actions runs tests and scans on every change; the protected main branch deploys only after the checks pass."]:
        bullet(d, t, 10.5)

    h(d, "3. Technology stack – why we used each piece and what it does here", 12, 4)
    for group, rows in STACK:
        para(d, group, 10.5, True, after=1, before=2, keep=True)
        table(d, ["Technology", "Why we chose it", "What it does in CRATE-SCAN"], rows, [3.4, 6.5, 7.7], 9.5)

    h(d, "Why this combination of technologies", 12, 4)
    for t in ["**One language per side:** TypeScript in the browser and typed Python on the server, both with generated or strict types, so a wrong field name is caught by the build, not by an inspector.",
              "**Async end to end:** FastAPI, async PyMongo and httpx mean one slow AI call does not block other users on a small free server.",
              "**Managed services for the risky parts:** Firebase for identity and MongoDB Atlas for data, instead of writing our own password and storage code.",
              "**Free-tier friendly:** every service we use (Netlify, Atlas, Firebase, Gemini, GitHub Actions) has a free tier, which suits a student project; the design copes with sleeping servers and provider limits.",
              "**Testable:** each layer can be tested alone, and a deterministic fake AI provider lets the whole workflow run in automatic tests without paid keys."]:
        bullet(d, t, 10.5)

    h(d, "Deployment: how the application goes live", 12, 4)
    for t in ["**Code:** pushed to GitHub; pull requests must pass six checks before they reach the protected main branch.",
              "**Website:** built from the frontend folder and published on Netlify with HTTPS; the site's address is added to Firebase authorised domains so Google sign-in works.",
              "**Database:** MongoDB Atlas cluster with a least-privilege database user; migrations create validators and indexes; network access allows the hosting provider.",
              "**Secrets:** database string, Firebase service account and AI keys are stored only in the hosting provider's environment settings, never in the repository.",
              "**After deploying:** open the Diagnostics page to confirm the database, file storage, Firebase and every AI provider work, and that the client address seen by the rate limiter is correct."]:
        bullet(d, t, 10.5)

    h(d, "4. Features and how they work", 12, 4)
    table(d, ["Feature", "How it works"], [
        ("Google sign-in + approval", "Firebase verifies the account; the server checks the token every time. New accounts are pending until an administrator approves them and assigns a role."),
        ("Six-step inspection", "Photographs → verify fields → AI review → findings → decision → report. Every step autosaves so work can be resumed."),
        ("Photographs", "Up to 5 (JPG/PNG/WebP). Type, size, pixels and blur are checked; originals are deleted once the report is saved."),
        ("Verification", "Each field shows AI confidence; high-confidence values are auto-confirmed; the inspector edits the rest. The AI value is kept beside the correction."),
        ("Matching and rules", "Fuzzy match with reference records, licence-format and barcode check, then versioned compliance rules create findings with severity and evidence photograph."),
        ("Report, history, exports", "13-section PDF with disclaimer; searchable history with CSV/Excel export."),
        ("Ask AI and proposals", "Context-aware assistant; inspectors propose unknown products, administrators approve them into the reference database."),
        ("Administrator console", "User approval, reference database with CSV import, rules with version history, analytics, read-only audit log, diagnostics, website images and limits."),
    ], [3.8, 13.8], 10)

    h(d, "5. The AI pipeline", 12, 2)
    for t in ["**1 Validate** photographs (decode, size, 50-megapixel cap, blur).", "**2 Read:** photographs and a strict prompt go to Gemini; the answer must be JSON with 22 fields, a value and a confidence each.",
              "**3 Retry and fall back:** temporary errors (e.g. 503) are retried after 2 s and 5 s, then NVIDIA is tried; optional Hugging Face; then OCR with a parser; otherwise the inspection is marked *incomplete* and can be retried – nothing is lost.",
              "**4 Normalise and validate** (dates, licence number, barcode); reasoning text is stripped from model output.", "**5 Human review:** only values approved by the inspector reach matching, rules and the report.",
              "**6 Limits:** an atomic per-user daily AI quota and rate limits protect cost and availability; the Diagnostics page tests every provider live."]:
        bullet(d, t, 10.5)

    h(d, "6. Security measures", 12, 4)
    for t in ["Google-only sign-in (no passwords); every token verified; pending, disabled and unverified accounts refused; roles come from the server-side record, not the browser; only a Super Administrator manages administrators.",
              "Owner-scoped data: every query includes the owner id, so another user's record answers 'not found'; an automated test fails if a router touches the database directly.",
              "Strict input models, literal search text (no NoSQL injection), decoded and size-limited uploads, rate limits on the real client address, exact CORS origins, HTTPS, CSP and security headers.",
              "Secrets only in the hosting settings, repository scanned for secrets, protected main branch, append-only audit log, originals deleted after the report."]:
        bullet(d, t, 10.5)

    h(d, "7. Bugs and challenges – and how we fixed them with AI assistance", 12, 4)
    para(d, "We built the project with an AI coding assistant. For each problem we reproduced it, asked the assistant to explain the cause, fixed it, and added a regression test.", 9.5, after=2)
    table(d, ["Problem", "Cause", "Fix"], [
        ("Gemini 503 'high demand'", "Provider overloaded for short periods", "Retry 2 s / 5 s, then fall back to NVIDIA; real error text in Diagnostics"),
        ("NVIDIA 410 / 400, Hugging Face 403", "Retired model, a non-vision model, a limited-permission provider", "Switched to a vision model, made providers configurable, Hugging Face optional"),
        ("'Answer was not JSON' / cut off", "A reasoning model spent its token budget thinking", "Reasoning switched off for label reading; think-blocks stripped"),
        ("Huge image could crash the server", "A small file can expand to over 100 megapixels", "50-megapixel limit checked before decoding"),
        ("Rate-limit bypass", "Spoofed X-Forwarded-For header", "Trust the header only through the configured proxy hops; verified in Diagnostics"),
        ("Search with a NUL byte gave 503", "MongoDB rejected the regex", "Literal-match helper strips NUL bytes in all search boxes"),
        ("Atlas SSL handshake failed", "Atlas network access list did not allow the host", "Opened Atlas network access with a least-privilege database user"),
        ("Firebase 'auth/unauthorized-domain'", "Site domain missing from Firebase authorised domains", "Added the domain; CSP updated for Firebase frames and endpoints"),
        ("Flaky browser test", "Photos attached before the page finished loading", "Test waits for the input to be ready; 48 repeat runs pass"),
        ("Merge blocked on GitHub", "Protected main needs a PR and six green checks", "Fix, push, wait for green checks, merge – the protection working as intended"),
    ], [4.2, 5.6, 7.8], 9.5)

    h(d, "8. Testing, limits and what comes next", 12, 2)
    for t in ["**Tested at five levels:** 75 back-end tests (89 % coverage), 9 unit tests, 44 browser tests (desktop + phone), 49 attack-style tests, and static scans – all in GitHub Actions.",
              "**Limits:** reference records and rules are demonstration data; AI availability depends on providers; free hosting may sleep when idle, so the site shows 'Starting the server'.",
              "**Next:** official reference data and licence verification, mobile app with offline mode and barcode scanning, multilingual labels, model evaluation, assignment and supervisor review."]:
        bullet(d, t, 10.5)
    p = OUT / "CRATE-SCAN_Project_Details_Report.docx"
    d.save(p)
    return p


# =============================================================== three-person script
def build_script():
    d = base_doc(2.0, 11)
    para(d, "CRATE-SCAN – Three-Person Presentation Script", 19, True, after=1, color=GREEN)
    para(d, "Read the text aloud. Person 1: introduction, problem, objectives (≈3 min). Person 2: what we built, how it works, how it will evolve (≈4 min). Person 3: back-end, frameworks, technology, quality and close (≈4 min).", 10.5, after=4)
    para(d, NOTE, 9, after=6)

    def person(n, title):
        h(d, f"PERSON {n} – {title}", 14, 8)

    def part(label, text):
        para(d, f"**{label}**", 11, after=1, before=3, keep=True)
        para(d, text, 11, after=4, indent=0.4)

    person(1, "Introduction and problem statement (the starting part)")
    part("Opening", "Good morning everyone. We are [[Student Name 1]], [[Student Name 2]] and [[Student Name 3]] from the Department of CSE (Allied), MVSR Engineering College, and our guide is [[Guide Name]]. "
         "Our mini project is called CRATE-SCAN, an AI-assisted food-product inspection toolkit. I will introduce the project and the problem; my teammate will explain what we built and how it works; and our third teammate will explain the back-end and the technology behind it.")
    part("The problem", "Packaged food in India must carry many mandatory declarations: the name of the food, ingredients, nutrition information, allergens, the vegetarian or non-vegetarian symbol, net quantity, dates, batch number, the manufacturer's address and the FSSAI licence number. "
         "A food-safety inspector has to read all of this in the field, check the format, and compare it with licence records and regulations. Done by hand it is slow, it differs from one inspector to another, and the evidence behind a decision is often poorly documented.")
    part("Why not just use AI?", "AI can read a label in seconds, but it can misread small print, and in a regulatory setting an AI cannot be the final authority. "
         "So the real challenge was not only reading labels, but building something trustworthy: the inspector must see how confident the AI is, correct it easily, and every decision must be recorded.")
    part("Our objectives", "First, cut the time to inspect and document a product. Second, make the AI transparent, with a value and a confidence for every field. Third, keep every decision with the inspector. "
         "Fourth, protect photographs and reports. And fifth, keep working even when an AI service is slow or down.")
    part("Who benefits", "Field inspection of packaged foods, evidence-backed reports, management of reference data and rules, inspector training and quality review, and follow-up of suspicious products. "
         "With that, I hand over to my teammate, who will show what we built.")

    person(2, "What we built, how it works and how it will evolve")
    part("What we built", "CRATE-SCAN is a web application for phones and computers. It has two sides. For inspectors, a guided six-step workflow. For administrators, a console to manage users, reference data, rules, analytics and the audit log. Sign-in is with Google only, so there are no passwords to leak. "
         "New accounts wait until an administrator approves them and assigns a role.")
    part("How an inspection works", "Step one: the inspector photographs the product, up to five pictures. Step two: the AI reads 22 label fields, each with a confidence. High-confidence fields are confirmed automatically; the inspector checks and corrects the rest, and the AI value is always kept next to the correction. "
         "Step three: the system matches the product with reference records, checks the licence format and the barcode, and applies compliance rules. Step four: findings appear with the rule, what was expected, what was found and the evidence photograph. The inspector accepts, dismisses or corrects each one. "
         "Step five: the final decision. Step six: a 13-section PDF report, after which the original photographs are deleted. Every step is saved automatically, so the inspector can continue later.")
    part("Making it reliable and safe", "If the first AI provider is busy, the system retries and then switches to another. If all fail, the inspection is marked incomplete and can be retried; nothing is lost. "
         "On security: roles are checked on the server, each user can only see their own inspections, uploads are validated, requests are rate-limited, and we ran our own security audit with attack-style tests.")
    part("Results", "We tested it at five levels: 75 back-end tests, 9 unit tests, 44 browser tests on desktop and phone, 49 attack-style security tests, and static scans, all running automatically on GitHub.")
    part("How it will evolve", "Next, we want to replace the demonstration reference data with official data and add licence verification; build a mobile app with offline mode and barcode scanning; support labels in Hindi, Telugu and other languages; "
         "measure and improve the AI's accuracy; and add assignment of inspections and supervisor review. Now my teammate will explain how the back-end works and the technology we used.")

    person(3, "Back-end, frameworks and technology")
    part("Architecture", "The website runs on Netlify. It is built with Next.js 16 and React 19 in TypeScript, styled with Tailwind CSS. It signs users in with Firebase, gets a token, and sends that token with every request to our back-end. The browser never talks to the database or to the AI providers.")
    part("The back-end", "The back-end is FastAPI on Python 3.12, with about 78 API routes. Pydantic version 2 validates every request strictly, so unknown fields are rejected. The code is layered: routers handle HTTP, services hold the business logic, and repositories are the only code that touches the database. "
         "An automated test fails the build if a router breaks that rule. For every request, the API verifies the Firebase token, loads the user's record, checks the role, and applies rate limits.")
    part("Database", "Our database is MongoDB Atlas, not an SQL database or Supabase. We chose it because one inspection is naturally a nested document: photographs, 22 fields with the AI value, the inspector's value and the confidence, findings, and the decision. "
         "The schema can evolve without table migrations, and Atlas has a free tier. Photographs and reports are stored in GridFS, MongoDB's file storage. Validators and indexes are created by ordered, repeatable migrations, and every inspector query includes the owner id.")
    part("The AI pipeline", "Photographs are validated, then sent to Gemini with a strict prompt that must return JSON. If Gemini is overloaded we retry after two and five seconds, then fall back to NVIDIA; if everything fails, OCR gives low-confidence fields, otherwise the inspection is marked incomplete. "
         "The answer is normalised and format-checked before it is saved. We use httpx for the calls, Pillow for images, RapidFuzz for matching, and ReportLab for the PDF.")
    part("Problems we faced", "We hit real problems and fixed them with the help of an AI coding assistant: Gemini 503 overload errors; NVIDIA and Hugging Face model and permission errors; a reasoning model that returned no JSON because it used all its tokens thinking; "
         "a huge-image memory risk, fixed with a 50-megapixel limit; a rate-limit bypass using a spoofed header; an Atlas connection error; a Firebase unauthorised-domain error; and a flaky browser test. Each one was reproduced, fixed and locked in with a regression test.")
    part("Quality and delivery", "We use GitHub Actions to run linting, strict type checks, Bandit, CodeQL, secret scanning, dependency audits and all tests on every change. The main branch is protected: a pull request and six passing checks are needed before anything is deployed.")
    part("Closing", "To summarise: CRATE-SCAN gives inspectors a guided, evidence-based and secure way to inspect packaged food, with the AI suggesting and the human deciding. Thank you. We are happy to answer your questions.")
    p = OUT / "CRATE-SCAN_Three_Person_Script.docx"
    d.save(p)
    return p


def pdf(p):
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(p.parent), str(p)], check=True, capture_output=True, timeout=300)
    out = subprocess.run(["pdfinfo", str(p.with_suffix(".pdf"))], capture_output=True, text=True).stdout
    return [ln for ln in out.splitlines() if ln.startswith("Pages")][0]


if __name__ == "__main__":
    for f in (build_report, build_script):
        p = f()
        print(p.name, pdf(p))
