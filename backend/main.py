import os
import random
import logging
import re
import asyncio
import time
import base64
from io import BytesIO
from typing import Any, Dict, List, Optional, Tuple

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("nexusai")

# If Gemini returns 429, we pause further Gemini calls for a short window to avoid
# hammering the API and to give a clear UX (offline fallback will be used).
_GEMINI_RATE_LIMIT_UNTIL: float = 0.0


def _gemini_cooldown_seconds() -> int:
    try:
        return int((os.getenv("GEMINI_RATE_LIMIT_COOLDOWN_SECONDS") or "60").strip())
    except Exception:
        return 60


def _is_gemini_rate_limited_now() -> Tuple[bool, int]:
    now = time.monotonic()
    if now < _GEMINI_RATE_LIMIT_UNTIL:
        return True, max(1, int(_GEMINI_RATE_LIMIT_UNTIL - now))
    return False, 0


def _set_gemini_rate_limited() -> None:
    global _GEMINI_RATE_LIMIT_UNTIL
    _GEMINI_RATE_LIMIT_UNTIL = time.monotonic() + _gemini_cooldown_seconds()


def _sanitize_gemini_model_name(model: str) -> str:
    m = (model or "").strip()
    if not m:
        return m
    if m.startswith("models/"):
        m = m[len("models/"):]
    return m


def _gemini_model_candidates(primary: str, fallbacks: Optional[List[str]] = None) -> List[str]:
    seen: set[str] = set()
    out: List[str] = []

    def add(x: str) -> None:
        sx = _sanitize_gemini_model_name(x)
        if sx and sx not in seen:
            seen.add(sx)
            out.append(sx)

    add(primary)
    for fb in (fallbacks or []):
        add(fb)

    # 2.x-only defaults (avoid using older 1.5 models).
    for fb in [
        "gemini-flash-latest",
        "gemini-flash-latest",
    ]:
        add(fb)

    return out


def _extract_json_object(text: str) -> str:
    s = (text or "").strip()
    if not s:
        return s

    # Remove common fenced code blocks.
    s = re.sub(r"^```(?:json)?\s*", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\s*```$", "", s)
    s = s.strip()

    # If the model added prose around JSON, extract the outermost JSON object.
    first = s.find("{")
    last = s.rfind("}")
    if first != -1 and last != -1 and last > first:
        return s[first : last + 1].strip()
    return s

app = FastAPI(title="NexusAI — Advanced Startup Architect", version="1.0.0")


@app.on_event("startup")
async def _log_startup_env() -> None:
    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    key_hint = "(missing)"
    if api_key:
        key_hint = f"{api_key[:6]}…len={len(api_key)}"
    logger.info(
        "Startup env loaded: GEMINI_MODEL=%s GEMINI_IMAGE_MODEL=%s GEMINI_IMAGE_ENABLED=%s GEMINI_API_KEY=%s",
        os.getenv("GEMINI_MODEL"),
        os.getenv("GEMINI_IMAGE_MODEL"),
        os.getenv("GEMINI_IMAGE_ENABLED"),
        key_hint,
    )

ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
]

# Support any localhost/127.0.0.1 port (Vite can auto-switch ports; IDE proxies may vary).
ALLOWED_ORIGIN_REGEX = r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_origin_regex=ALLOWED_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class GenerateRequest(BaseModel):
    category: str = Field(..., examples=["EdTech", "Developer Tools", "FinTech", "MedTech"])
    prompt: Optional[str] = Field(default=None, description="Optional extra constraints from user")
    use_ai: bool = Field(default=True, description="If true, attempt AI first; otherwise force offline DB.")


class GenerateResponse(BaseModel):
    startup_name: str
    tagline: str
    problem_statement: str
    solution: str
    target_audience: str
    monetization_model: str
    unique_advantage: str
    competitors: List[str]
    domain_suggestions: List[str]
    logo_url: str
    meta: Dict[str, Any]


def _available_sounding_domains(name: str) -> List[str]:
    base = "".join([c for c in name.lower() if c.isalnum()])
    if not base:
        base = "nexusai"
    variants = [
        f"{base}.ai",
        f"get{base}.io",
        f"{base}hq.dev",
        f"try{base}.io",
        f"{base}labs.ai",
        f"use{base}.dev",
    ]
    random.shuffle(variants)
    return variants[:3]


def _placeholder_logo_url(startup_name: str) -> str:
    seed = "".join([c for c in startup_name if c.isalnum()])[:24] or "NexusAI"
    return f"https://api.dicebear.com/9.x/shapes/svg?seed={seed}&backgroundType=gradientLinear&radius=12"


FALLBACK_DB: Dict[str, List[Dict[str, Any]]] = {
    "EdTech": [
        {
            "startup_name": "MentorMesh",
            "tagline": "AI-powered learning paths that feel handcrafted.",
            "problem_statement": "Students waste weeks bouncing between disconnected resources, lacking clear progression and feedback loops.",
            "solution": "MentorMesh builds adaptive learning roadmaps from goals, prior knowledge, and time constraints, then generates practice, quizzes, and weekly check-ins.",
            "target_audience": "University students, bootcamp learners, self-taught professionals",
            "monetization_model": "Freemium + $19/mo Pro, campus licensing for institutions",
            "unique_advantage": "Goal-to-curriculum graph engine that maps prerequisites and verifies mastery with spaced repetition.",
            "competitors": ["Khan Academy", "Coursera", "Duolingo"],
        },
        {
            "startup_name": "LabSim Atlas",
            "tagline": "Virtual science labs for schools that can’t afford equipment.",
            "problem_statement": "Many schools can’t provide lab infrastructure, limiting hands-on STEM learning and experimentation.",
            "solution": "Interactive browser-based lab simulations with teacher dashboards, auto-graded lab reports, and curriculum-aligned modules.",
            "target_audience": "K-12 schools, STEM teachers, homeschooling networks",
            "monetization_model": "Per-seat annual license + district bundles",
            "unique_advantage": "Pedagogy-first simulations with assessment rubrics and lesson-plan templates built-in.",
            "competitors": ["Labster", "PhET", "Nearpod"],
        },
        {
            "startup_name": "SpeakSprint",
            "tagline": "Fluency training with real-world micro-conversations.",
            "problem_statement": "Language learners plateau because they don’t practice realistic conversations frequently enough.",
            "solution": "Daily 5-minute scenario drills (travel, interviews, support calls) with instant pronunciation and clarity feedback.",
            "target_audience": "Busy professionals learning English and other languages",
            "monetization_model": "$12/mo subscription, team plans for companies",
            "unique_advantage": "Conversation library tuned to job roles (sales, engineering, healthcare) with measurable fluency metrics.",
            "competitors": ["Babbel", "ELSA Speak", "Busuu"],
        },
        {
            "startup_name": "ExamForge",
            "tagline": "Turn any syllabus into exam-grade practice in minutes.",
            "problem_statement": "Creating quality practice questions takes educators too long and often lacks consistent difficulty coverage.",
            "solution": "Upload topics or syllabi, generate question banks by Bloom level, produce answer keys, and auto-create revision schedules.",
            "target_audience": "Teachers, tutors, test-prep centers",
            "monetization_model": "Creator plan $29/mo + institution tiers",
            "unique_advantage": "Difficulty calibration using historical performance and topic coverage heatmaps.",
            "competitors": ["Quizlet", "Gradescope", "ClassMarker"],
        },
        {
            "startup_name": "ScholarScope",
            "tagline": "Scholarship discovery that actually matches your profile.",
            "problem_statement": "Students miss funding because scholarship lists are generic, repetitive, and time-consuming to filter.",
            "solution": "Profile-based matching with deadlines, document checklists, and application timeline reminders.",
            "target_audience": "High school seniors, undergraduates, international applicants",
            "monetization_model": "Affiliate + premium application assistant $9/mo",
            "unique_advantage": "Eligibility rules engine with alerts when profile updates unlock new scholarships.",
            "competitors": ["Scholarships.com", "Fastweb", "Niche"],
        },
        {
            "startup_name": "InternIQ",
            "tagline": "Project-based internships that prove skills, not just resumes.",
            "problem_statement": "Students struggle to get experience; companies struggle to evaluate entry-level candidates.",
            "solution": "Curated micro-internship projects with mentor feedback, rubrics, and portfolio outputs.",
            "target_audience": "Students, career switchers, SMEs hiring interns",
            "monetization_model": "Company project fees + talent marketplace placements",
            "unique_advantage": "Skill verification via standardized deliverables and reviewer scoring.",
            "competitors": ["Forage", "Handshake", "LinkedIn"],
        },
    ],
    "Developer Tools": [
        {
            "startup_name": "PatchPilot",
            "tagline": "Ship safe code changes with AI-assisted diffs you can trust.",
            "problem_statement": "Teams waste time in review because patches are large, unclear, and risky without context.",
            "solution": "PatchPilot generates minimal, contextual diffs, proposes tests, and summarizes blast radius per change.",
            "target_audience": "Engineering teams, open-source maintainers",
            "monetization_model": "$25/dev/mo + enterprise SSO",
            "unique_advantage": "Change-risk scoring using dependency graph + runtime heuristics.",
            "competitors": ["GitHub Copilot", "Sourcegraph Cody", "LinearB"],
        },
        {
            "startup_name": "LogLens",
            "tagline": "Observability for humans: read logs like a story.",
            "problem_statement": "Modern systems produce too many logs; finding root cause is slow and cognitively expensive.",
            "solution": "Semantic log clustering, incident narratives, and one-click dashboards for suspected failure paths.",
            "target_audience": "SRE, backend engineers, platform teams",
            "monetization_model": "Usage-based + team tiers",
            "unique_advantage": "Narrative incident timelines built from traces + logs + deploy metadata.",
            "competitors": ["Datadog", "New Relic", "Honeycomb"],
        },
        {
            "startup_name": "APIWeaver",
            "tagline": "Design, test, and ship APIs with zero drift.",
            "problem_statement": "API specs drift from implementation, breaking clients and slowing development.",
            "solution": "Contract-first workflows: schema linting, mock servers, client SDK generation, and CI drift detection.",
            "target_audience": "Backend teams, API platform owners",
            "monetization_model": "Per-repo pricing + enterprise governance",
            "unique_advantage": "Runtime traffic validation against spec with actionable diffs.",
            "competitors": ["Stoplight", "Postman", "SwaggerHub"],
        },
        {
            "startup_name": "CacheSmith",
            "tagline": "Predictable caching policies for distributed apps.",
            "problem_statement": "Caching is powerful but error-prone; stale data bugs and invalidation complexity are common.",
            "solution": "Policy templates, automatic cache keys, invalidation hooks, and simulator for freshness vs. cost.",
            "target_audience": "Platform engineers, high-traffic SaaS teams",
            "monetization_model": "Open-core + managed control plane",
            "unique_advantage": "Policy simulator that estimates staleness risk before shipping.",
            "competitors": ["Redis", "Varnish", "Cloudflare"],
        },
        {
            "startup_name": "DocuDiff",
            "tagline": "Documentation that stays correct as code evolves.",
            "problem_statement": "Docs go stale because updates are manual and context is lost during fast iteration.",
            "solution": "Detect doc-code mismatches, suggest updates, and generate onboarding guides per repo.",
            "target_audience": "Engineering orgs with multiple services",
            "monetization_model": "$15/dev/mo + org plan",
            "unique_advantage": "Behavioral snapshots from tests and examples that keep docs grounded.",
            "competitors": ["ReadMe", "Docusaurus", "Confluence"],
        },
        {
            "startup_name": "DeployCanary",
            "tagline": "Rollouts that explain themselves.",
            "problem_statement": "Canary deployments exist, but teams still don’t understand why a rollout was halted or safe to proceed.",
            "solution": "Automated canary analysis with plain-language reasoning, threshold tuning, and rollback suggestions.",
            "target_audience": "DevOps teams, SRE, product engineers",
            "monetization_model": "Per-service pricing",
            "unique_advantage": "Explainable analysis reports tied to metrics and change sets.",
            "competitors": ["Argo Rollouts", "Spinnaker", "LaunchDarkly"],
        },
    ],
    "FinTech": [
        {
            "startup_name": "LedgerLift",
            "tagline": "Instant cashflow clarity for small businesses.",
            "problem_statement": "SMBs struggle to predict runway due to messy invoicing, bank feeds, and inconsistent reporting.",
            "solution": "Unified dashboard aggregating bank + invoices, forecasting cashflow, and recommending actions (follow-ups, expense timing).",
            "target_audience": "SMBs, freelancers, small agencies",
            "monetization_model": "$29/mo + premium forecasting add-on",
            "unique_advantage": "Forecast engine that models invoice probability and payment delay per client.",
            "competitors": ["QuickBooks", "Xero", "FreshBooks"],
        },
        {
            "startup_name": "KYC Compass",
            "tagline": "Compliance onboarding that customers don’t hate.",
            "problem_statement": "KYC processes are slow, increasing drop-off and creating compliance risk.",
            "solution": "Adaptive KYC workflows, doc capture, liveness checks integration, and fraud scoring routing.",
            "target_audience": "Fintech apps, neobanks, marketplaces",
            "monetization_model": "Per-verification + platform fee",
            "unique_advantage": "Dynamic KYC that reduces friction for low-risk users while hardening high-risk paths.",
            "competitors": ["Onfido", "Trulioo", "Jumio"],
        },
        {
            "startup_name": "SpendSphere",
            "tagline": "Corporate cards with real-time policy intelligence.",
            "problem_statement": "Teams overspend because policies are vague and approvals lag.",
            "solution": "Smart corporate cards with automated policy checks, merchant controls, and instant approval workflows.",
            "target_audience": "Startups and mid-market companies",
            "monetization_model": "Interchange + SaaS admin fee",
            "unique_advantage": "Policy rules + contextual prompts at purchase time, not after the fact.",
            "competitors": ["Brex", "Ramp", "Airbase"],
        },
        {
            "startup_name": "InvoiceGuard",
            "tagline": "Stop invoice fraud before it hits your ledger.",
            "problem_statement": "AP teams face rising invoice fraud and vendor impersonation scams.",
            "solution": "Vendor identity verification, anomaly detection for bank detail changes, and approval routing.",
            "target_audience": "Finance teams, procurement departments",
            "monetization_model": "Per-entity monitored + enterprise pricing",
            "unique_advantage": "Change-of-bank verification with multi-signal risk scoring.",
            "competitors": ["Tipalti", "Bill.com", "Coupa"],
        },
        {
            "startup_name": "TaxNudge",
            "tagline": "Micro-savings that make tax season boring.",
            "problem_statement": "Freelancers and creators get hit by surprise tax bills because they don’t set aside money consistently.",
            "solution": "Automated tax set-aside rules per income stream, quarterly reminders, and exportable reports.",
            "target_audience": "Freelancers, creators, gig workers",
            "monetization_model": "$6/mo + partner referrals",
            "unique_advantage": "Income classifier + dynamic set-aside that adjusts with earnings volatility.",
            "competitors": ["Keeper Tax", "QuickBooks Self-Employed", "Stripe Tax"],
        },
        {
            "startup_name": "CreditCraft",
            "tagline": "Build business credit with guided, step-by-step actions.",
            "problem_statement": "New businesses don’t know how to establish credit history and get better financing terms.",
            "solution": "Action plans: vendor accounts, reporting setup, and credit-building milestones with progress tracking.",
            "target_audience": "New SMB founders",
            "monetization_model": "$15/mo + financing marketplace",
            "unique_advantage": "Credit milestone engine with personalized next-best action.",
            "competitors": ["Nav", "Credit Karma", "Lendio"],
        },
    ],
    "MedTech": [
        {
            "startup_name": "ClinicFlow AI",
            "tagline": "Turn patient visits into clean notes and better follow-ups.",
            "problem_statement": "Clinicians lose hours to documentation, reducing quality time with patients.",
            "solution": "Visit summary generation, structured SOAP notes, and follow-up task creation with reminders.",
            "target_audience": "Small clinics, telehealth providers",
            "monetization_model": "Per-provider monthly subscription",
            "unique_advantage": "Actionable follow-up pipeline that links symptoms to suggested check-ins and education packets.",
            "competitors": ["Nuance DAX", "Suki AI", "Abridge"],
        },
        {
            "startup_name": "TrialMatchr",
            "tagline": "Find eligible clinical trials faster—with less paperwork.",
            "problem_statement": "Patients and doctors struggle to match eligibility criteria across thousands of trials.",
            "solution": "Structured intake + eligibility matching + document packaging for submission.",
            "target_audience": "Hospitals, research coordinators, patients",
            "monetization_model": "B2B licensing + referral partnerships",
            "unique_advantage": "Eligibility rule engine with explainable match reasons.",
            "competitors": ["Antidote", "TrialSpark", "IQVIA"],
        },
        {
            "startup_name": "MedSupply Signal",
            "tagline": "Predict shortages before they impact care.",
            "problem_statement": "Hospitals face supply chain volatility causing procedure delays and increased costs.",
            "solution": "Demand forecasting, vendor risk alerts, and substitution recommendations for critical supplies.",
            "target_audience": "Hospitals, procurement teams",
            "monetization_model": "Annual enterprise contracts",
            "unique_advantage": "Risk scoring that blends internal usage with external disruption signals.",
            "competitors": ["GHX", "SAP Ariba", "Oracle SCM"],
        },
        {
            "startup_name": "NeuroTrack Home",
            "tagline": "Cognitive monitoring from home—clinically meaningful.",
            "problem_statement": "Early cognitive decline often goes unnoticed; clinic assessments are infrequent and stressful.",
            "solution": "Short weekly assessments, trend dashboards, and clinician alerts for meaningful changes.",
            "target_audience": "Neurology clinics, caregivers, aging populations",
            "monetization_model": "Per-patient subscription reimbursable pathways + B2B",
            "unique_advantage": "Signal-to-noise tuned tasks with longitudinal baselines.",
            "competitors": ["CogniFit", "BrainCheck", "Cambridge Cognition"],
        },
        {
            "startup_name": "DermAssist",
            "tagline": "Skin triage that gets patients to care sooner.",
            "problem_statement": "Dermatology waitlists are long; many cases are benign and could be triaged earlier.",
            "solution": "Symptom-guided intake, image upload, routing to telederm vs. in-person, and care recommendations.",
            "target_audience": "Telehealth providers, primary care clinics",
            "monetization_model": "Per-consult fee + clinic subscription",
            "unique_advantage": "Triage workflows integrated with clinic scheduling and follow-up plans.",
            "competitors": ["DermatologistOnCall", "Teladoc", "K Health"],
        },
        {
            "startup_name": "VitalsBridge",
            "tagline": "Remote patient monitoring that clinicians actually use.",
            "problem_statement": "RPM data is noisy; clinicians get alert fatigue and can’t prioritize interventions.",
            "solution": "Smart thresholds, patient context scoring, and prioritized intervention queues.",
            "target_audience": "Care management teams, hospitals",
            "monetization_model": "Per-patient-per-month + device partnerships",
            "unique_advantage": "Prioritization model that reduces false alerts and highlights actionable trends.",
            "competitors": ["Current Health", "Biofourmis", "Livongo"],
        },
    ],
}

CATEGORY_ALIASES = {
    "devtools": "Developer Tools",
    "developer tools": "Developer Tools",
    "edtech": "EdTech",
    "fintech": "FinTech",
    "medtech": "MedTech",
}


def _normalize_category(category: str) -> str:
    c = (category or "").strip()
    if not c:
        return "Developer Tools"
    key = c.lower()
    return CATEGORY_ALIASES.get(key, c)


def _pick_from_fallback(category: str) -> Dict[str, Any]:
    cat = _normalize_category(category)
    if cat not in FALLBACK_DB:
        cat = random.choice(list(FALLBACK_DB.keys()))
    idea = random.choice(FALLBACK_DB[cat])

    startup_name = idea["startup_name"]
    domains = _available_sounding_domains(startup_name)
    logo = _placeholder_logo_url(startup_name)

    return {
        "startup_name": idea["startup_name"],
        "tagline": idea["tagline"],
        "problem_statement": idea["problem_statement"],
        "solution": idea["solution"],
        "target_audience": idea["target_audience"],
        "monetization_model": idea["monetization_model"],
        "unique_advantage": idea["unique_advantage"],
        "competitors": idea["competitors"][:3],
        "domain_suggestions": domains,
        "logo_url": logo,
        "meta": {
            "engine": "offline_fallback_db",
            "category_used": cat,
        },
    }


def _build_generation_prompt(category: str, user_prompt: Optional[str]) -> str:
    cat = _normalize_category(category)
    extra = (user_prompt or "").strip()

    return f"""
You are NexusAI — Advanced Startup Architect.
Generate ONE startup idea as a SINGLE valid JSON object ONLY.
Do not include markdown, code fences, comments, or any extra text.
All JSON string values must be single-line (no newline characters). If needed, replace newlines with spaces.
Use double quotes for all JSON strings.

Category: {cat}
Extra constraints (optional): {extra if extra else "None"}

Return a JSON object with exactly these keys:
startup_name (string)
tagline (string)
problem_statement (string)
solution (string)
target_audience (string)
monetization_model (string)
unique_advantage (string)
competitors (array of exactly 3 strings; real or highly plausible)
domain_suggestions (array of exactly 3 strings; available-sounding, like .io/.dev/.ai)
logo_url (string; can be placeholder url)
Ensure the content is specific, premium, and coherent (no generic filler).
""".strip()


def _guess_ext_from_mime(mime: str) -> str:
    m = (mime or "").lower()
    if "png" in m:
        return "png"
    if "jpeg" in m or "jpg" in m:
        return "jpg"
    return "bin"


def _decode_data_image(data_url: str) -> Optional[Tuple[bytes, str]]:
    s = (data_url or "").strip()
    if not s.startswith("data:"):
        return None
    # data:<mime>;base64,<payload>
    try:
        header, b64 = s.split(",", 1)
        if ";base64" not in header:
            return None
        mime = header[5:].split(";", 1)[0]
        raw = base64.b64decode(b64)
        return raw, mime
    except Exception:
        return None


def _to_safe_filename(name: str) -> str:
    base = "".join([c for c in (name or "") if c.isalnum() or c in {"-", "_"}]).strip("-_")
    return base or "nexusai_pitch_deck"


@app.post("/api/pitchdeck/pdf")
async def pitchdeck_pdf(payload: Dict[str, Any]):
    try:
        data = GenerateResponse.model_validate(payload)
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))

    try:
        from reportlab.lib.pagesizes import landscape
        from reportlab.lib.units import inch
        from reportlab.lib import colors
        from reportlab.pdfgen import canvas
        from reportlab.lib.utils import ImageReader
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"PDF export dependency missing or failed to import. Install backend requirements and restart. Import error: {e}",
        )

    def draw_wrapped(c: Any, text: str, x: float, y: float, w: float, font: str, size: int, leading: int) -> float:
        c.setFont(font, size)
        words = (text or "").replace("\n", " ").split()
        line = ""
        yy = y
        for word in words:
            test = (line + " " + word).strip()
            if c.stringWidth(test, font, size) <= w:
                line = test
            else:
                if line:
                    c.drawString(x, yy, line)
                    yy -= leading
                line = word
        if line:
            c.drawString(x, yy, line)
            yy -= leading
        return yy

    def bullet_block(c: Any, items: List[str], x: float, y: float, w: float, font: str, size: int, leading: int) -> float:
        yy = y
        for item in items:
            t = (item or "").strip()
            if not t:
                continue
            c.setFont(font, size)
            c.drawString(x, yy, "•")
            yy = draw_wrapped(c, t, x + 14, yy, w - 14, font, size, leading)
            yy -= int(leading * 0.25)
        return yy

    try:
        # 16:9 landscape canvas
        W, H = landscape((13.333 * inch, 7.5 * inch))
        out = BytesIO()
        c = canvas.Canvas(out, pagesize=(W, H))

        bg = colors.HexColor("#050712")
        card = colors.HexColor("#0B1220")
        ink = colors.HexColor("#E6E8FF")
        muted = colors.HexColor("#A8B0D6")
        accent = colors.HexColor("#8B5CF6")

        def page_bg():
            c.setFillColor(bg)
            c.rect(0, 0, W, H, fill=1, stroke=0)
            # soft accents
            c.setFillColor(colors.Color(0.39, 0.40, 0.95, alpha=0.10))
            c.circle(W * 0.18, H * 0.88, 160, fill=1, stroke=0)
            c.setFillColor(colors.Color(0.66, 0.33, 0.97, alpha=0.10))
            c.circle(W * 0.82, H * 0.86, 190, fill=1, stroke=0)

        def header(title: str, subtitle: str):
            c.setFillColor(ink)
            c.setFont("Helvetica-Bold", 36)
            c.drawString(0.8 * inch, H - 1.4 * inch, title)
            c.setFillColor(muted)
            c.setFont("Helvetica", 16)
            c.drawString(0.82 * inch, H - 1.75 * inch, subtitle)

        def section(label: str, body: str, y_top: float):
            pad = 0.55 * inch
            x = 0.8 * inch
            w = W - 1.6 * inch
            h = 2.05 * inch
            y = y_top - h

            c.setFillColor(card)
            c.roundRect(x, y, w, h, 18, fill=1, stroke=0)

            c.setFillColor(accent)
            c.setFont("Helvetica-Bold", 13)
            c.drawString(x + pad, y_top - 0.55 * inch, label.upper())

            c.setFillColor(ink)
            c.setFont("Helvetica-Bold", 20)
            c.drawString(x + pad, y_top - 0.92 * inch, label)

            c.setFillColor(muted)
            yy = y_top - 1.25 * inch
            yy = draw_wrapped(c, body, x + pad, yy, w - 2 * pad, "Helvetica", 14, 18)
            return y - 0.32 * inch

        def slide_title(t: str):
            c.setFillColor(ink)
            c.setFont("Helvetica-Bold", 30)
            c.drawString(0.8 * inch, H - 1.0 * inch, t)
            c.setStrokeColor(colors.Color(1, 1, 1, alpha=0.08))
            c.setLineWidth(1)
            c.line(0.8 * inch, H - 1.12 * inch, W - 0.8 * inch, H - 1.12 * inch)

        # Cover
        page_bg()
        header(data.startup_name, data.tagline)

        decoded = _decode_data_image(data.logo_url)
        if decoded is not None:
            raw, mime = decoded
            try:
                img = ImageReader(BytesIO(raw))
                c.drawImage(img, W - 2.1 * inch, H - 1.9 * inch, 1.1 * inch, 1.1 * inch, mask='auto')
            except Exception:
                pass

        c.setFillColor(muted)
        c.setFont("Helvetica", 12)
        c.drawString(0.8 * inch, 0.6 * inch, "GRAVITY • Pitch Deck")
        c.showPage()

        # Problem + Solution page
        page_bg()
        slide_title("Overview")
        y = H - 1.4 * inch
        y = section("Problem", data.problem_statement, y)
        y = section("Solution", data.solution, y)
        c.showPage()

        # Market + Model page
        page_bg()
        slide_title("Market & Business")
        y = H - 1.4 * inch
        y = section("Target Audience", data.target_audience, y)
        y = section("Monetization", data.monetization_model, y)
        c.showPage()

        # Moat + Competition
        page_bg()
        slide_title("Moat & Competition")
        y = H - 1.5 * inch
        x = 0.8 * inch
        w = W - 1.6 * inch
        c.setFillColor(card)
        c.roundRect(x, 0.95 * inch, w, H - 2.15 * inch, 18, fill=1, stroke=0)

        c.setFillColor(accent)
        c.setFont("Helvetica-Bold", 13)
        c.drawString(x + 0.55 * inch, H - 1.75 * inch, "UNIQUE ADVANTAGE")
        c.setFillColor(ink)
        c.setFont("Helvetica-Bold", 20)
        c.drawString(x + 0.55 * inch, H - 2.1 * inch, "Unique Advantage")
        c.setFillColor(muted)
        yy = draw_wrapped(c, data.unique_advantage, x + 0.55 * inch, H - 2.45 * inch, w - 1.1 * inch, "Helvetica", 14, 18)

        c.setFillColor(accent)
        c.setFont("Helvetica-Bold", 13)
        c.drawString(x + 0.55 * inch, yy - 0.25 * inch, "COMPETITORS")
        c.setFillColor(ink)
        c.setFont("Helvetica-Bold", 18)
        c.drawString(x + 0.55 * inch, yy - 0.58 * inch, "Reference Anchors")
        c.setFillColor(muted)
        bullet_block(c, list(data.competitors), x + 0.62 * inch, yy - 0.95 * inch, w - 1.2 * inch, "Helvetica", 14, 18)
        c.showPage()

        # Domains + next steps
        page_bg()
        slide_title("Brand")
        x = 0.8 * inch
        w = W - 1.6 * inch
        c.setFillColor(card)
        c.roundRect(x, 0.95 * inch, w, H - 2.15 * inch, 18, fill=1, stroke=0)

        c.setFillColor(accent)
        c.setFont("Helvetica-Bold", 13)
        c.drawString(x + 0.55 * inch, H - 1.75 * inch, "DOMAINS")
        c.setFillColor(muted)
        bullet_block(c, list(data.domain_suggestions), x + 0.62 * inch, H - 2.1 * inch, w - 1.2 * inch, "Helvetica", 14, 18)

        c.setFillColor(accent)
        c.setFont("Helvetica-Bold", 13)
        c.drawString(x + 0.55 * inch, 2.4 * inch, "NEXT STEPS")
        c.setFillColor(muted)
        bullet_block(
            c,
            [
                "Validate the problem with 10 target users (interviews + workflow mapping).",
                "Prototype the core workflow (1-week clickable demo).",
                "Build MVP around one wedge feature and one buyer persona.",
                "Ship, measure retention, iterate pricing & positioning."
            ],
            x + 0.62 * inch,
            2.1 * inch,
            w - 1.2 * inch,
            "Helvetica",
            14,
            18,
        )

        c.save()
        out.seek(0)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("PDF export failed")
        raise HTTPException(status_code=500, detail=f"PDF export failed: {e}")

    filename = f"{_to_safe_filename(data.startup_name)}_pitchdeck.pdf"
    headers = {"Content-Disposition": f"attachment; filename=\"{filename}\""}
    return StreamingResponse(out, media_type="application/pdf", headers=headers)


@app.post("/api/pitchdeck/pptx")
async def pitchdeck_pptx(payload: Dict[str, Any]):
    try:
        data = GenerateResponse.model_validate(payload)
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))

    # Local import to avoid import-time failures if dependency isn't installed yet.
    try:
        from pptx import Presentation  # type: ignore
        from pptx.util import Inches, Pt  # type: ignore
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"PPTX export dependency missing or failed to import. Install backend requirements and restart. Import error: {e}",
        )

    try:
        prs = Presentation()

        def _blank_layout_index() -> int:
            # Common templates: 6 is 'Blank'. Fallback to 0 if not available.
            try:
                _ = prs.slide_layouts[6]
                return 6
            except Exception:
                return 0

        BLANK = _blank_layout_index()

        def add_title_slide(title: str, subtitle: str) -> None:
            slide = prs.slides.add_slide(prs.slide_layouts[BLANK])
            t = slide.shapes.add_textbox(Inches(0.8), Inches(1.2), Inches(12.0), Inches(1.0))
            tf = t.text_frame
            tf.text = title
            tf.paragraphs[0].font.size = Pt(40)
            tf.paragraphs[0].font.bold = True

            s = slide.shapes.add_textbox(Inches(0.8), Inches(2.3), Inches(12.0), Inches(0.9))
            sf = s.text_frame
            sf.text = subtitle
            sf.paragraphs[0].font.size = Pt(20)

        def add_bullets_slide(title: str, bullets: List[str]) -> None:
            slide = prs.slides.add_slide(prs.slide_layouts[BLANK])

            head = slide.shapes.add_textbox(Inches(0.8), Inches(0.7), Inches(12.0), Inches(0.7))
            hf = head.text_frame
            hf.text = title
            hf.paragraphs[0].font.size = Pt(30)
            hf.paragraphs[0].font.bold = True

            body = slide.shapes.add_textbox(Inches(0.9), Inches(1.6), Inches(12.0), Inches(5.5))
            tf = body.text_frame
            tf.word_wrap = True
            tf.text = ""
            for i, b in enumerate(bullets):
                text = (b or "").strip()
                if not text:
                    continue
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                p.text = text
                p.level = 0
                p.font.size = Pt(18)

        add_title_slide(
            data.startup_name,
            data.tagline,
        )

        add_bullets_slide("Problem", [data.problem_statement])
        add_bullets_slide("Solution", [data.solution])
        add_bullets_slide("Target Audience", [data.target_audience])
        add_bullets_slide("Monetization", [data.monetization_model])
        add_bullets_slide("Unique Advantage", [data.unique_advantage])
        add_bullets_slide("Competitors", list(data.competitors))
        add_bullets_slide("Domains", list(data.domain_suggestions))

        # Brand slide with optional logo.
        brand = prs.slides.add_slide(prs.slide_layouts[BLANK])
        head = brand.shapes.add_textbox(Inches(0.8), Inches(0.7), Inches(12.0), Inches(0.7))
        hf = head.text_frame
        hf.text = "Brand"
        hf.paragraphs[0].font.size = Pt(30)
        hf.paragraphs[0].font.bold = True
        left = Inches(0.8)
        top = Inches(1.6)
        width = Inches(2.0)

        decoded = _decode_data_image(data.logo_url)
        if decoded is not None:
            raw, mime = decoded
            brand.shapes.add_picture(BytesIO(raw), left, top, width=width)
        else:
            tx = brand.shapes.add_textbox(left, top, Inches(8.0), Inches(1.2))
            tf = tx.text_frame
            tf.text = "Logo: "
            p = tf.add_paragraph()
            p.text = data.logo_url
            p.font.size = Pt(12)

        out = BytesIO()
        prs.save(out)
        out.seek(0)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("PPTX export failed")
        raise HTTPException(status_code=500, detail=f"PPTX export failed: {e}")

    filename = f"{_to_safe_filename(data.startup_name)}_pitchdeck.pptx"
    headers = {"Content-Disposition": f"attachment; filename=\"{filename}\""}
    return StreamingResponse(
        out,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers=headers,
    )


async def _repair_json_with_gemini(api_key: str, model: str, raw_text: str) -> str:
    limited, wait_s = _is_gemini_rate_limited_now()
    if limited:
        raise RuntimeError(f"Gemini temporarily rate-limited (429). Cooldown {wait_s}s")

    repair_prompt = (
        "You are a strict JSON repair tool. "
        "Fix the following text into a single valid JSON object. "
        "Rules: output JSON only, no markdown, no commentary, no trailing commas. "
        "Preserve keys and meaning; if a value is cut off, complete it plausibly. "
        "Text to repair:\n"
        f"{raw_text}"
    )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    params = {"key": api_key}
    payload = {
        "contents": [{"parts": [{"text": repair_prompt}]}],
        "generationConfig": {
            "temperature": 0.0,
            "topP": 0.9,
            "maxOutputTokens": 900,
            "responseMimeType": "application/json",
        },
    }

    last_exc: Optional[Exception] = None
    for attempt in range(3):
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                r = await client.post(url, params=params, json=payload)
                if r.status_code == 429:
                    _set_gemini_rate_limited()
                    await asyncio.sleep(2 ** (attempt + 1))
                    last_exc = RuntimeError("Gemini rate-limited (429) during JSON repair")
                    continue
                r.raise_for_status()
                data = r.json()
            break
        except Exception as e:
            last_exc = e
            if attempt < 2:
                await asyncio.sleep(2 ** (attempt + 1))
                continue
            raise
    else:
        raise RuntimeError(f"Gemini JSON repair failed. Last error: {last_exc}")

    try:
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        raise RuntimeError(f"Unexpected Gemini repair response format: {e}") from e


async def _call_gemini_generate_text(prompt: str) -> Dict[str, Any]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    model_fallbacks_env = os.getenv("GEMINI_MODEL_FALLBACKS", "").strip()
    model_fallbacks = [x.strip() for x in model_fallbacks_env.split(",") if x.strip()] if model_fallbacks_env else []

    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY")

    limited, wait_s = _is_gemini_rate_limited_now()
    if limited:
        raise RuntimeError(f"Gemini temporarily rate-limited (429). Cooldown {wait_s}s")

    params = {"key": api_key}

    payload = {
        "contents": [
            {
                "parts": [{"text": prompt}],
            }
        ],
        "generationConfig": {
            "temperature": 0.8,
            "topP": 0.9,
            "maxOutputTokens": 900,
            "responseMimeType": "application/json",
        },
    }

    last_exc: Optional[Exception] = None
    used_model: Optional[str] = None
    raw_text: Optional[str] = None
    for candidate_model in _gemini_model_candidates(model, model_fallbacks):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{candidate_model}:generateContent"
        try:
            # Retry transient rate limiting per model.
            data = None
            for attempt in range(3):
                async with httpx.AsyncClient(timeout=30.0) as client:
                    r = await client.post(url, params=params, json=payload)
                if r.status_code == 404:
                    last_exc = RuntimeError(f"Gemini model not found: {candidate_model} (404)")
                    data = None
                    break
                if r.status_code == 429:
                    _set_gemini_rate_limited()
                    last_exc = RuntimeError(f"Gemini rate-limited (429) for model {candidate_model}")
                    await asyncio.sleep(2 ** (attempt + 1))
                    continue
                r.raise_for_status()
                data = r.json()
                break
            if data is None:
                continue
            used_model = candidate_model
            try:
                raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
            except Exception as e:
                raise RuntimeError(f"Unexpected Gemini response format: {e}") from e
            break
        except Exception as e:
            last_exc = e
            continue
    else:
        raise RuntimeError(f"Gemini text generation failed for all model candidates. Last error: {last_exc}")

    import json

    cleaned = _extract_json_object(raw_text or "")

    try:
        obj = json.loads(cleaned)
    except Exception as e:
        # Attempt JSON repair via Gemini once (same model that produced the output).
        try:
            repaired_text = await _repair_json_with_gemini(api_key=api_key, model=used_model or model, raw_text=raw_text or "")
            repaired_clean = _extract_json_object(repaired_text)
            obj = json.loads(repaired_clean)
        except Exception:
            preview = (cleaned or "")[:400].replace("\n", "\\n")
            raise RuntimeError(f"Gemini returned non-JSON output: {e}. Cleaned preview: {preview}") from e

    obj["_model_used"] = used_model
    return obj


async def _call_image_api_for_logo(startup_name: str, tagline: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    image_model = os.getenv("GEMINI_IMAGE_MODEL", "gemini-2.0-flash-exp").strip()
    image_fallbacks_env = os.getenv("GEMINI_IMAGE_MODEL_FALLBACKS", "").strip()
    image_fallbacks = [x.strip() for x in image_fallbacks_env.split(",") if x.strip()] if image_fallbacks_env else []
    enabled = os.getenv("GEMINI_IMAGE_ENABLED", "true").strip().lower() in {"1", "true", "yes", "y", "on"}

    if not enabled:
        return _placeholder_logo_url(startup_name)

    if not api_key:
        return _placeholder_logo_url(startup_name)

    prompt = (
        "Create a clean, modern, premium SaaS startup logo. "
        "Style: minimal, geometric, high-contrast, dark-mode friendly. "
        "No text, no words, no letters. "
        "Return a single square logo icon. "
        f"Startup name: {startup_name}. Tagline: {tagline}."
    )

    params = {"key": api_key}

    payload = {
        "contents": [
            {
                "parts": [{"text": prompt}],
            }
        ],
        "generationConfig": {
            "temperature": 0.7,
            "topP": 0.9,
            "maxOutputTokens": 512,
        },
    }

    try:
        data: Optional[Dict[str, Any]] = None
        last_exc: Optional[Exception] = None
        for candidate_model in _gemini_model_candidates(image_model, image_fallbacks + [
            "gemini-2.5-flash",
            "gemini-2.0-flash",
            "gemini-2.0-pro",
        ]):
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{candidate_model}:generateContent"
            try:
                async with httpx.AsyncClient(timeout=45.0) as client:
                    r = await client.post(url, params=params, json=payload)
                    if r.status_code == 404:
                        last_exc = RuntimeError(f"Gemini image model not found: {candidate_model} (404)")
                        continue
                    r.raise_for_status()
                    data = r.json()
                break
            except Exception as e:
                last_exc = e
                continue

        if data is None:
            return _placeholder_logo_url(startup_name)

        # We try to extract an inline image payload (base64) if the model returns one.
        # Different Gemini image-capable models may return different shapes; we handle common patterns.
        parts = (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [])
        )

        for p in parts:
            inline = p.get("inlineData") or p.get("inline_data")
            if isinstance(inline, dict):
                mime = inline.get("mimeType") or inline.get("mime_type")
                b64 = inline.get("data")
                if mime and b64 and isinstance(b64, str):
                    return f"data:{mime};base64,{b64}"

        return _placeholder_logo_url(startup_name)
    except Exception:
        return _placeholder_logo_url(startup_name)


def _validate_and_finalize(obj: Dict[str, Any]) -> Dict[str, Any]:
    required_keys = [
        "startup_name",
        "tagline",
        "problem_statement",
        "solution",
        "target_audience",
        "monetization_model",
        "unique_advantage",
        "competitors",
        "domain_suggestions",
        "logo_url",
    ]

    # Gemini sometimes omits one or two fields. Instead of failing hard and forcing
    # offline fallback, we fill missing fields with reasonable defaults.
    if "startup_name" not in obj or not isinstance(obj.get("startup_name"), str) or not obj.get("startup_name", "").strip():
        raise ValueError("Missing key: startup_name")

    if "tagline" not in obj or not isinstance(obj.get("tagline"), str) or not obj.get("tagline", "").strip():
        obj["tagline"] = f"{obj['startup_name'].strip()} — a premium solution.".strip()

    if "problem_statement" not in obj or not isinstance(obj.get("problem_statement"), str) or not obj.get("problem_statement", "").strip():
        obj["problem_statement"] = f"{obj['startup_name'].strip()} targets a painful, high-frequency problem in its category.".strip()

    for k in ["solution", "target_audience", "monetization_model", "unique_advantage"]:
        if k not in obj or not isinstance(obj.get(k), str) or not obj.get(k, "").strip():
            obj[k] = "".join([
                "A premium, production-ready approach tailored to ",
                obj.get("target_audience") if isinstance(obj.get("target_audience"), str) and obj.get("target_audience") else "modern teams",
                ".",
            ])

    # Ensure all required keys exist for the response_model.
    for k in required_keys:
        if k not in obj:
            obj[k] = "" if k not in {"competitors", "domain_suggestions"} else []

    if not isinstance(obj["competitors"], list):
        obj["competitors"] = []
    obj["competitors"] = [c for c in obj["competitors"] if isinstance(c, str) and c.strip()]
    if len(obj["competitors"]) < 3:
        obj["competitors"] = (obj["competitors"] + [
            "An incumbent enterprise suite",
            "A focused vertical SaaS",
            "An open-source alternative",
        ])[:3]
    if len(obj["competitors"]) > 3:
        obj["competitors"] = obj["competitors"][:3]

    if not isinstance(obj["domain_suggestions"], list):
        obj["domain_suggestions"] = _available_sounding_domains(obj["startup_name"])
    if len(obj["domain_suggestions"]) != 3:
        obj["domain_suggestions"] = _available_sounding_domains(obj["startup_name"])

    if any((not isinstance(d, str) or "." not in d) for d in obj["domain_suggestions"]):
        obj["domain_suggestions"] = _available_sounding_domains(obj["startup_name"])

    if not isinstance(obj["logo_url"], str) or not obj["logo_url"].strip():
        obj["logo_url"] = _placeholder_logo_url(obj["startup_name"])

    return obj


async def _hybrid_generate(category: str, prompt: Optional[str], use_ai: bool) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    if not use_ai:
        offline = _pick_from_fallback(category)
        offline["meta"] = {**offline.get("meta", {}), "ai_attempted": False}
        return offline, offline["meta"]

    gen_prompt = _build_generation_prompt(category, prompt)

    try:
        obj = await _call_gemini_generate_text(gen_prompt)
        obj = _validate_and_finalize(obj)

        logo_url = await _call_image_api_for_logo(obj["startup_name"], obj["tagline"])
        obj["logo_url"] = logo_url

        meta = {
            "engine": "gemini_text_generation",
            "ai_attempted": True,
            "category_used": _normalize_category(category),
            "model": os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            "model_used": obj.get("_model_used"),
        }
        if "_model_used" in obj:
            del obj["_model_used"]
        obj["meta"] = meta
        return obj, meta

    except Exception as e:
        offline = _pick_from_fallback(category)
        offline["meta"] = {
            **offline.get("meta", {}),
            "ai_attempted": True,
            "ai_error": str(e),
            "engine": "offline_fallback_db",
        }
        return offline, offline["meta"]


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "nexusai-backend"}


@app.post("/api/generate", response_model=GenerateResponse)
async def generate(req: GenerateRequest):
    try:
        result, _meta = await _hybrid_generate(req.category, req.prompt, req.use_ai)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
