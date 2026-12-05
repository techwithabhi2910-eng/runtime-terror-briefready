"""Deterministic rule-based requirement analysis engine for BriefReady MVP.

This module implements honest, transparent NLP/heuristic analysis without calling
any external LLM or paid API. Every classification includes its source evidence
and rule rationale.
"""

from __future__ import annotations

import re
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Sequence

from app.schemas import (
    AnalysisSummary,
    BriefAnalysisResponse,
    ClarificationQuestion,
    ConfirmedRequirement,
    EngineMetadata,
    ExtractedProjectFacts,
    MissingRequirement,
    PriorityLevel,
    ReadinessStatus,
    RequirementKind,
    ResolvedClarification,
    SourceDocumentMetadata,
    UnclearRequirement,
)
from app.services.analyzer_base import BaseRequirementAnalyzer
from app.services.risk_detector import detect_risks
from app.services.session_store import StoredClarificationRecord


@dataclass(frozen=True)
class DomainRule:
    name: str
    keywords: tuple[str, ...]


@dataclass(frozen=True)
class AmbiguityRule:
    id: str
    label: str
    category: str | None
    patterns: tuple[str, ...]
    reason: str
    question_template: str
    impact: PriorityLevel = "medium"


@dataclass(frozen=True)
class UnderspecifiedFeatureRule:
    id: str
    category: str
    title: str
    trigger_patterns: tuple[str, ...]
    specificity_patterns: tuple[str, ...]
    reason: str
    question: str
    impact: PriorityLevel


@dataclass(frozen=True)
class DiscoveryDimensionRule:
    id: str
    title: str
    category: str
    priority: PriorityLevel
    weight: int
    coverage_patterns: tuple[str, ...]
    why_it_matters: str
    question: str


DOMAIN_RULES: tuple[DomainRule, ...] = (
    DomainRule(
        "Authentication & Access",
        (
            "login", "log in", "signup", "sign up", "auth", "authentication", "oauth",
            "jwt", "sso", "rbac", "role", "permission", "2fa", "mfa", "password", "session",
        ),
    ),
    DomainRule(
        "UI / UX & Frontend",
        (
            "dashboard", "ui", "ux", "interface", "frontend", "react", "vue", "angular",
            "page", "screen", "responsive", "mobile", "theme", "dark mode", "form", "wizard",
        ),
    ),
    DomainRule(
        "Data & Storage",
        (
            "database", "postgres", "postgresql", "mysql", "mongodb", "sqlite", "redis",
            "storage", "s3", "upload", "file", "csv", "json", "pdf", "backup", "schema",
        ),
    ),
    DomainRule(
        "Integrations & APIs",
        (
            "api", "rest", "graphql", "webhook", "stripe", "razorpay", "paypal", "payment",
            "twilio", "sendgrid", "slack", "crm", "erp", "shopify", "integration", "sync",
        ),
    ),
    DomainRule(
        "Notifications & Messaging",
        ("notification", "email", "sms", "push", "alert", "reminder", "chat", "messaging"),
    ),
    DomainRule(
        "Reporting & Export",
        ("report", "analytics", "chart", "export", "download", "markdown", "metrics", "kpi"),
    ),
    DomainRule(
        "Security & Compliance",
        ("security", "gdpr", "hipaa", "soc2", "pci", "encryption", "https", "audit", "compliance"),
    ),
    DomainRule(
        "Performance & Scale",
        ("fast", "scalable", "performance", "latency", "concurrent", "uptime", "sla", "load", "real-time", "traffic", "visitors", "shoppers", "throughput"),
    ),
    DomainRule(
        "E-Commerce & Orders",
        (
            "e-commerce", "ecommerce", "storefront", "shop", "cart", "wishlist",
            "checkout", "order", "orders", "catalog", "product", "products",
        ),
    ),
    DomainRule(
        "Platform & Deployment",
        ("web", "browser", "browsers", "responsive", "ios", "android", "desktop", "cloud", "aws", "gcp", "azure", "docker", "vercel", "hosting", "deploy"),
    ),
    DomainRule(
        "Timeline & Milestones",
        ("deadline", "timeline", "launch", "milestone", "delivery", "deliver", "day", "days", "week", "weeks", "month", "months"),
    ),
    DomainRule(
        "Budget & Resource Constraints",
        ("budget", "cost", "price", "pricing", "inr", "usd", "eur", "gbp", "rupees", "dollars", "lakhs", "crores"),
    ),
)

GREETING_OR_FILLER_RE = re.compile(
    r"^(hi|hello|hey|dear\s+\w+|good\s+(morning|afternoon|evening)|thanks|thank\s+you|"
    r"best\s+regards|regards|sincerely|cheers|please\s+find\s+below|let\s+me\s+know|"
    r"please\s+let\s+us\s+know|looking\s+forward\s+to|hope\s+this\s+helps)\b",
    re.IGNORECASE,
)

METADATA_OR_HEADER_RE = re.compile(
    r"^(?:(?:project(?:\s+name)?|client(?:\s+name)?|title|author|date|version|prepared\s+by)\s*:|"
    r"(?:explicit\s+requirements|requirements|overview|background|notes(?:\s*&\s*open\s+points)?|open\s+points|summary)\s*:?$)",
    re.IGNORECASE,
)

ACTION_OR_INTENT_RE = re.compile(
    r"\b(must|should|need(?:s)?|require(?:s|d)?|want(?:s)?|will|shall|build|create|"
    r"develop|implement|support|include|allow|enable|provide|integrate|export|import|"
    r"upload|download|track|manage|display|send|authenticate|store|generate|analyze|"
    r"deploy|host|launch|deliver|target)\b",
    re.IGNORECASE,
)

CONCRETE_TECH_OR_METRIC_RE = re.compile(
    r"(\b(?:react|next\.?js|vue|angular|vite|fastapi|django|flask|node\.?js|express|"
    r"python|typescript|javascript|postgres(?:ql)?|mysql|mongodb|sqlite|redis|docker|"
    r"aws|gcp|azure|vercel|render|stripe|razorpay|paypal|paytm|phonepe|cashfree|instamojo|upi|"
    r"oauth2?|jwt|sso|rbac|2fa|mfa|rest\s*api|graphql|csv|json|pdf|markdown|md|xlsx|docx|"
    r"gdpr|hipaa|soc\s*2|wcag)\b|"
    r"[₹$€£¥]\s?\d[\d,]*(?:\.\d+)?[kKmM]?|"
    r"\b(?:rs\.?|inr|usd|eur|gbp)\s*\d[\d,]*(?:\.\d+)?[kKmM]?|"
    r"\b\d[\d,]*(?:\.\d+)?\s*(?:%|ms|s|mb|gb|users?|customers?|shoppers?|visitors?|days?|weeks?|months?|years?|hours?|inr|usd|eur|gbp|rupees?|dollars?|lakhs?|lacs?|crores?)\b|"
    r"\bq[1-4]\s*20\d{2}\b)",
    re.IGNORECASE,
)

BUDGET_VALUE_RE = re.compile(
    r"([₹$€£¥]\s?\d[\d,]*(?:\.\d+)?(?:\s*[kKmM]|\s*(?:lakhs?|lacs?|crores?|cr))?|"
    r"\b(?:Rs\.?|INR|USD|EUR|GBP)\s*\d[\d,]*(?:\.\d+)?(?:\s*[kKmM]|\s*(?:lakhs?|lacs?|crores?|cr))?|"
    r"\b\d[\d,]*(?:\.\d+)?\s*(?:usd|inr|eur|gbp|dollars?|rupees?|lakhs?|lacs?|crores?)\b)",
    re.IGNORECASE,
)

DEADLINE_VALUE_RE = re.compile(
    r"(\b(?:within\s+)?\d+\s*(?:days?|weeks?|months?|years?)\b|"
    r"\bby\s+(?:january|february|march|april|may|june|july|august|september|october|november|december)(?:\s+\d{1,2}(?:st|nd|rd|th)?)?(?:\s*,?\s*20\d{2})?\b|"
    r"\bq[1-4]\s*20\d{2}\b|\b\d{1,2}[-/]\d{1,2}[-/]20\d{2}\b)",
    re.IGNORECASE,
)

PAYMENT_PROVIDER_RE = re.compile(
    r"\b(stripe|razorpay|paypal|paytm|phonepe|cashfree|instamojo|square|braintree|paddle|adyen|upi|cod|cash\s+on\s+delivery)\b",
    re.IGNORECASE,
)

PLATFORM_VALUE_RE = re.compile(
    r"\b(responsive\s+web|desktop\s+web|mobile\s+web|web\s+(?:app|portal|application|platform|store|storefront|site)|web|ios|android|pwa|desktop|mobile\s+app)\b",
    re.IGNORECASE,
)

USER_VOLUME_RE = re.compile(
    r"(\b\d[\d,]*(?:\s*[kKmM])?\s*(?:(?:concurrent|daily|monthly|active)\s+)*(?:users?|customers?|shoppers?|visitors?|orders?/(?:day|month|hour)|requests?/(?:sec|s|min)|req/s|rps)\b|"
    r"\b99\.\d+%\s*(?:uptime|sla)?\b|\b\d+\s*ms\b)",
    re.IGNORECASE,
)

TECH_EXTRACT_RE = re.compile(
    r"\b(react|next\.?js|vue(?:\.js)?|angular|svelte|vite|fastapi|django|flask|node\.?js|express|"
    r"python|typescript|javascript|postgres(?:ql)?|mysql|mongodb|sqlite|redis|docker|kubernetes|"
    r"aws|aws\s+s3|s3|gcp|azure|vercel|netlify|render|oauth2?|google\s+oauth|jwt|sso|rbac)\b",
    re.IGNORECASE,
)

FUNCTIONAL_FEATURE_RE = re.compile(
    r"\b(login|log\s+in|register|signup|sign\s+up|auth|authenticate|browse|search|filter|"
    r"cart|wishlist|checkout|order|orders|track(?:ing)?|book(?:ing)?|reschedule|cancel|"
    r"upload|download|export|import|scan(?:ning)?|barcode|sku|inventory|warehouse|"
    r"notify|notification|alert|reminder|dashboard|analytics|report|admin|manage|chat|"
    r"pay|payment|payments|catalog|product|products|storefront|shop|portal)\b",
    re.IGNORECASE,
)

HEDGING_RE = re.compile(
    r"\b(maybe|might|could\s+be|possibly|optionally|eventually|if\s+possible|"
    r"open\s+to|not\s+sure|tbd|to\s+be\s+decided|roughly|around|approx(?:imately)?|"
    r"or\s+something|either\s+.+\s+or)\b",
    re.IGNORECASE,
)

QUANTITATIVE_ESTIMATE_RE = re.compile(
    r"\b(?:approx(?:imately)?|around|roughly)\b",
    re.IGNORECASE,
)


def _is_tentative_hedge(text: str) -> re.Match[str] | None:
    """Return hedging match only if the clause is genuinely uncommitted (not an estimate before a concrete metric)."""
    match = HEDGING_RE.search(text)
    if not match:
        return None
    has_metric = bool(
        USER_VOLUME_RE.search(text)
        or BUDGET_VALUE_RE.search(text)
        or DEADLINE_VALUE_RE.search(text)
    )
    if has_metric and QUANTITATIVE_ESTIMATE_RE.fullmatch(match.group(0).strip()):
        # Check if any non-estimate hedging remains once estimate adverbs are removed
        stripped = QUANTITATIVE_ESTIMATE_RE.sub("", text)
        return HEDGING_RE.search(stripped)
    return match

AMBIGUITY_RULES: tuple[AmbiguityRule, ...] = (
    AmbiguityRule(
        id="amb_subjective_perf",
        label="Subjective performance or scale target",
        category="Performance & Scale",
        patterns=(r"\b(fast|super\s+fast|quick|blazing|scalable|high\s+performance|high\s+availability|real[\s-]?time)\b",),
        reason="Uses subjective performance terminology without measurable latency, throughput, or concurrency targets.",
        question_template="What concrete performance targets apply here (e.g., expected concurrent users, max response latency in ms, or uptime SLA)?",
        impact="high",
    ),
    AmbiguityRule(
        id="amb_subjective_ui",
        label="Subjective UI/UX expectation",
        category="UI / UX & Frontend",
        patterns=(r"\b(modern|clean|nice|pretty|intuitive|user[\s-]?friendly|sleek|amazing|world[\s-]?class|seamless)\b",),
        reason="Describes visual or UX expectations qualitatively without brand guidelines, wireframes, or accessibility standards.",
        question_template="Do you have existing brand colors, Figma wireframes, reference apps, or accessibility (e.g., WCAG) requirements for the UI?",
        impact="medium",
    ),
    AmbiguityRule(
        id="amb_open_ended_scope",
        label="Open-ended scope ('etc.' / 'and more')",
        category=None,
        patterns=(r"\b(etc\.?|and\s+more|and\s+so\s+on|things\s+like|stuff\s+like|similar\s+features)\b",),
        reason="Contains open-ended phrasing that leaves the exact feature boundary undefined.",
        question_template="Which specific features must be included in MVP scope versus deferred beyond the open-ended items mentioned?",
        impact="high",
    ),
    AmbiguityRule(
        id="amb_lookalike",
        label="Reference-based specification ('like X')",
        category=None,
        patterns=(r"\b(like\s+(?:uber|airbnb|notion|amazon|shopify|slack|trello|spotify|stripe)|similar\s+to)\b",),
        reason="References an existing product instead of enumerating which core workflows are actually required.",
        question_template="Which specific workflows from the referenced product are essential for v1, and which parts should be excluded?",
        impact="high",
    ),
    AmbiguityRule(
        id="amb_vague_timeline_budget",
        label="Unspecified timeline or budget urgency",
        category="Timeline & Milestones",
        patterns=(r"\b(asap|as\s+soon\s+as\s+possible|soon|urgently|flexible\s+budget|reasonable\s+cost|cheap|tight\s+budget)\b",),
        reason="Expresses urgency or budget sensitivity without an actual target date or numeric budget range.",
        question_template="What is your target launch date (or MVP milestone date) and approved budget range?",
        impact="high",
    ),
    AmbiguityRule(
        id="amb_subjective_security",
        label="Unqualified security or robustness claim",
        category="Security & Compliance",
        patterns=(r"\b(secure|robust|enterprise[\s-]?grade|bulletproof|smart|ai[\s-]?powered|intelligent)\b",),
        reason="Uses broad quality/AI buzzwords without specifying concrete controls, compliance standards, or model/rule expectations.",
        question_template="What specific security controls, compliance requirements, or AI/automation behaviors are expected?",
        impact="medium",
    ),
)

UNDERSPECIFIED_FEATURES: tuple[UnderspecifiedFeatureRule, ...] = (
    UnderspecifiedFeatureRule(
        id="feat_payment",
        category="Integrations & APIs",
        title="Payment integration lacks provider & billing details",
        trigger_patterns=(r"\b(payment|payments|checkout|billing|subscription|invoice|pay\s+online)\b",),
        specificity_patterns=(r"\b(stripe|razorpay|paypal|paytm|phonepe|cashfree|instamojo|square|braintree|paddle|adyen|upi|cod|cash\s+on\s+delivery|usd|inr|eur)\b|[₹$€£]",),
        reason="Payments are requested, but the payment gateway, currencies, billing model (one-time vs. recurring), and refund rules are omitted.",
        question="Which payment gateway (e.g., Stripe, Razorpay, PayPal), supported currencies, and billing/refund rules are required?",
        impact="high",
    ),
    UnderspecifiedFeatureRule(
        id="feat_notifications",
        category="Notifications & Messaging",
        title="Notification channels & triggers not specified",
        trigger_patterns=(r"\b(notification|notifications|alerts?|reminders?)\b",),
        specificity_patterns=(r"\b(email|sms|push|whatsapp|slack|in[\s-]?app|webhook|sendgrid|twilio)\b",),
        reason="Notifications are mentioned without stating delivery channels (email, SMS, push, in-app) or exact trigger events.",
        question="Which delivery channels (email, SMS, push, in-app) and user actions should trigger notifications?",
        impact="medium",
    ),
    UnderspecifiedFeatureRule(
        id="feat_upload",
        category="Data & Storage",
        title="File upload constraints not defined",
        trigger_patterns=(r"\b(upload|file\s+import|attachments?|documents?)\b",),
        specificity_patterns=(r"\b(pdf|docx|csv|json|txt|md|png|jpg|mb|gb|max\s+size)\b",),
        reason="File upload is mentioned without specifying allowed file formats, maximum file size, or retention policy.",
        question="Which file formats, maximum file size limits, and storage/retention rules apply to uploaded files?",
        impact="medium",
    ),
    UnderspecifiedFeatureRule(
        id="feat_roles",
        category="Authentication & Access",
        title="User roles & permissions matrix unspecified",
        trigger_patterns=(r"\b(roles?|permissions?|multi[\s-]?user|team\s+members|admin\s+panel)\b",),
        specificity_patterns=(r"\b(admin|editor|viewer|customer|vendor|moderator|manager|owner|rbac)\b",),
        reason="Multiple user roles or permissions are implied without listing each role and what actions it may perform.",
        question="What distinct user roles exist, and what exact permissions should each role have?",
        impact="high",
    ),
    UnderspecifiedFeatureRule(
        id="feat_analytics",
        category="Reporting & Export",
        title="Analytics / reporting metrics not defined",
        trigger_patterns=(r"\b(analytics|reports?|reporting|insights?|metrics)\b",),
        specificity_patterns=(r"\b(kpi|conversion|revenue|csv|pdf|json|chart|daily|weekly|monthly)\b",),
        reason="Reporting or analytics is requested without naming the KPIs, date filters, or export formats needed.",
        question="Which exact KPIs, filters, and export formats (CSV, PDF, JSON) are required in the reports?",
        impact="medium",
    ),
)

DISCOVERY_DIMENSIONS: tuple[DiscoveryDimensionRule, ...] = (
    DiscoveryDimensionRule(
        id="dim_users_roles",
        title="Target Users & Role Permissions",
        category="Authentication & Access",
        priority="critical",
        weight=12,
        coverage_patterns=(
            r"\b(users?|customers?|clients?|admins?|administrators?|managers?|developers?|"
            r"staff|students?|patients?|vendors?|buyers?|sellers?|roles?|personas?|tenants?)\b",
        ),
        why_it_matters="Without knowing who uses the system and their permission boundaries, access control and workflows cannot be designed accurately.",
        question="Who are the primary user personas/roles, and what permissions does each role need?",
    ),
    DiscoveryDimensionRule(
        id="dim_auth_security",
        title="Authentication & Security Requirements",
        category="Security & Compliance",
        priority="critical",
        weight=12,
        coverage_patterns=(
            r"\b(login|log\s+in|auth|authentication|oauth|jwt|sso|password|2fa|mfa|"
            r"gdpr|hipaa|soc\s*2|pci|encrypt(?:ion)?|privacy|public\s+access|no\s+login)\b",
        ),
        why_it_matters="Authentication strategy and data protection rules heavily affect architecture, onboarding UX, and compliance risk.",
        question="How should users authenticate (email/password, OAuth/SSO, or public no-login access), and are there compliance/privacy rules (e.g., GDPR)?",
    ),
    DiscoveryDimensionRule(
        id="dim_data_storage",
        title="Data Model, Storage & Retention",
        category="Data & Storage",
        priority="high",
        weight=10,
        coverage_patterns=(
            r"\b(database|postgres(?:ql)?|mysql|mongodb|sqlite|redis|s3|storage|"
            r"save|store|persist|records?|history|backup|retention|schema)\b",
        ),
        why_it_matters="Core entities, persistence expectations, and backup/retention rules determine database schema and hosting costs.",
        question="What core data must be persisted long-term vs. processed transiently, and are there backup or data-retention requirements?",
    ),
    DiscoveryDimensionRule(
        id="dim_platform_device",
        title="Target Platforms & Devices",
        category="Platform & Deployment",
        priority="high",
        weight=10,
        coverage_patterns=(
            r"\b(web|browser|responsive|desktop|mobile|ios|android|pwa|tablet|mac|windows|linux)\b",
        ),
        why_it_matters="Supporting native mobile apps vs. responsive web fundamentally changes technology choices, effort, and timeline.",
        question="Which platforms must be supported at launch (desktop web, mobile web, native iOS/Android)?",
    ),
    DiscoveryDimensionRule(
        id="dim_timeline",
        title="Timeline & Delivery Milestones",
        category="Timeline & Milestones",
        priority="critical",
        weight=12,
        coverage_patterns=(
            r"\b(timeline|deadline|launch|milestone|phase|mvp|\d+\s*(?:days?|weeks?|months?|years?)|"
            r"q[1-4]\s*20\d{2}|january|february|march|april|may|june|july|august|september|october|november|december)\b",
        ),
        why_it_matters="A concrete target date or phased milestone plan is required to prioritize MVP features realistically.",
        question="What is the target MVP delivery date or phased milestone schedule?",
    ),
    DiscoveryDimensionRule(
        id="dim_budget",
        title="Budget & Resource Constraints",
        category="Budget & Resource Constraints",
        priority="high",
        weight=10,
        coverage_patterns=(
            r"([₹$€£¥]\s?\d[\d,]*|\b(?:rs\.?|inr|usd|eur|gbp)\s*\d[\d,]*\b|"
            r"\b\d[\d,]*(?:\.\d+)?\s*(?:usd|inr|eur|gbp|dollars?|rupees?|lakhs?|lacs?|crores?)\b|"
            r"\b(?:free\s+tier|zero\s+cost|open[\s-]?source|fixed[\s-]?price\s+of\s+[₹$€£]?\d)\b)",
        ),
        why_it_matters="Budget and infrastructure cost limits govern third-party services, hosting architecture, and scope trade-offs.",
        question="What is the approved development budget and ongoing monthly infrastructure/API budget?",
    ),
    DiscoveryDimensionRule(
        id="dim_integrations",
        title="External Integrations & Existing Systems",
        category="Integrations & APIs",
        priority="medium",
        weight=8,
        coverage_patterns=(
            r"\b(api|webhook|integrat(?:e|ion)|stripe|razorpay|paypal|twilio|sendgrid|slack|"
            r"github|google|crm|erp|shopify|legacy|import|export)\b",
        ),
        why_it_matters="Third-party APIs or legacy data migrations often introduce hidden lead time, sandbox access, and rate-limit constraints.",
        question="Does this product need to integrate with any external tools, APIs, payment gateways, or existing databases?",
    ),
    DiscoveryDimensionRule(
        id="dim_deployment_hosting",
        title="Hosting, Deployment & Tech Stack Preferences",
        category="Platform & Deployment",
        priority="medium",
        weight=8,
        coverage_patterns=(
            r"\b(aws|gcp|azure|vercel|netlify|render|heroku|docker|kubernetes|cloud|on[\s-]?premise|"
            r"self[\s-]?host(?:ed)?|deploy|hosting|react|fastapi|django|node|next\.?js|python)\b",
        ),
        why_it_matters="Preferred cloud providers or existing team tech stacks affect maintainability and handoff readiness.",
        question="Do you have preferred tech stacks, cloud providers, or self-hosting requirements for deployment and handoff?",
    ),
    DiscoveryDimensionRule(
        id="dim_nfr_scale",
        title="Expected Scale & Performance Targets",
        category="Performance & Scale",
        priority="medium",
        weight=8,
        coverage_patterns=(
            r"\b(\d[\d,]*(?:\s*[kKmM])?\s*(?:(?:concurrent|daily|monthly|active)\s+)*(?:users?|customers?|shoppers?|visitors?|orders?/(?:day|month|hour)|requests?|req/s|rps)|uptime|sla|99\.\d+%|latency|\d+\s*ms)\b",
        ),
        why_it_matters="Traffic volume and SLA expectations determine caching, concurrency, and scaling design from day one.",
        question="Approximately how many total and concurrent users do you expect at launch and in 6–12 months?",
    ),
    DiscoveryDimensionRule(
        id="dim_acceptance",
        title="Acceptance Criteria & Success Metrics",
        category="Testing & Acceptance",
        priority="medium",
        weight=10,
        coverage_patterns=(
            r"\b(acceptance\s+criteria|definition\s+of\s+done|kpi|success\s+metric|uat|test(?:ing)?|qa|deliverables?)\b",
        ),
        why_it_matters="Clear acceptance criteria prevent scope creep and align developers and stakeholders on what 'done' means.",
        question="What measurable acceptance criteria or KPIs will determine that the MVP is ready for sign-off?",
    ),
)

PRIORITY_ORDER: dict[PriorityLevel, int] = {
    "critical": 0,
    "high": 1,
    "medium": 2,
    "low": 3,
}


def _normalize_whitespace(text: str) -> str:
    return re.sub(r"[ \t]+", " ", text).strip()


def _shorten_title(clause: str, max_len: int = 72) -> str:
    cleaned = re.sub(r"^(?:[-*•]+|\d+[.)])\s*", "", clause).strip()
    cleaned = re.sub(r"\s+", " ", cleaned).rstrip(".;:,")
    if len(cleaned) <= max_len:
        return cleaned[:1].upper() + cleaned[1:] if cleaned else "Requirement"
    truncated = cleaned[: max_len - 1].rsplit(" ", 1)[0].rstrip(",;:")
    return (truncated[:1].upper() + truncated[1:] + "…") if truncated else cleaned[: max_len - 1] + "…"


def _dedup_ordered(values: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for val in values:
        cleaned = _normalize_whitespace(val).rstrip(".,;:")
        key = cleaned.lower()
        if cleaned and key not in seen:
            seen.add(key)
            result.append(cleaned)
    return result


def _extract_platforms(text: str) -> list[str]:
    """Extract explicitly stated browser/device platforms without inventing native mobile apps."""
    platforms: list[str] = []
    has_web_context = bool(
        re.search(r"\b(responsive\s+web|web\s+browsers?|browsers?|web\s+(?:app|portal|application|platform|store|storefront|site)|web)\b", text, re.IGNORECASE)
    )
    if re.search(r"\bresponsive\s+web\b", text, re.IGNORECASE) or (
        re.search(r"\bresponsive\b", text, re.IGNORECASE) and has_web_context
    ):
        platforms.append("Responsive web")
    elif has_web_context:
        platforms.append("Web browser")

    if re.search(r"\bdesktop\b", text, re.IGNORECASE):
        platforms.append("Desktop")

    if re.search(r"\bmobile\s+app(?:lication)?s?\b", text, re.IGNORECASE):
        platforms.append("Mobile app")
    elif re.search(r"\bmobile\b", text, re.IGNORECASE):
        platforms.append("Mobile browser" if has_web_context else "Mobile")

    if re.search(r"\bpwa\b", text, re.IGNORECASE):
        platforms.append("PWA")
    if re.search(r"\bios\b", text, re.IGNORECASE):
        platforms.append("iOS")
    if re.search(r"\bandroid\b", text, re.IGNORECASE):
        platforms.append("Android")
    return _dedup_ordered(platforms)


def _extract_project_facts(text: str) -> ExtractedProjectFacts:
    """Extract quantitative constraints and technical choices verbatim from non-hedged text."""
    budgets = _dedup_ordered([m.group(0) for m in BUDGET_VALUE_RE.finditer(text)])
    deadlines = _dedup_ordered([m.group(0) for m in DEADLINE_VALUE_RE.finditer(text)])
    platforms = _extract_platforms(text)
    payment_providers = _dedup_ordered([m.group(0) for m in PAYMENT_PROVIDER_RE.finditer(text)])
    user_volumes = _dedup_ordered([m.group(0) for m in USER_VOLUME_RE.finditer(text)])
    tech_stack = _dedup_ordered([m.group(0) for m in TECH_EXTRACT_RE.finditer(text)])

    return ExtractedProjectFacts(
        budgets=budgets,
        deadlines=deadlines,
        platforms=platforms,
        payment_providers=payment_providers,
        user_volumes=user_volumes,
        tech_stack=tech_stack,
    )


def _detect_domain(text: str, *, exclude_constraints: bool = False) -> str:
    best_domain = "Core Features"
    best_hits = 0
    lowered = text.lower()
    for rule in DOMAIN_RULES:
        if exclude_constraints and rule.name in {"Timeline & Milestones", "Budget & Resource Constraints"}:
            continue
        hits = sum(1 for kw in rule.keywords if re.search(rf"\b{re.escape(kw)}\b", lowered))
        if hits > best_hits:
            best_hits = hits
            best_domain = rule.name
    return best_domain


def _extract_project_name(brief_text: str, explicit_name: str | None) -> str:
    if explicit_name and explicit_name.strip():
        return explicit_name.strip()

    for line in brief_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        heading_match = re.match(r"^#{1,3}\s+(.+)$", stripped)
        if heading_match:
            candidate = heading_match.group(1).strip()
            if 3 <= len(candidate) <= 80:
                return candidate
        label_match = re.match(r"^(?:project(?:\s+name)?|title)\s*:\s*(.+)$", stripped, re.IGNORECASE)
        if label_match:
            candidate = label_match.group(1).strip()
            if 3 <= len(candidate) <= 80:
                return candidate
    return "Untitled Client Brief"


def _split_into_clauses(brief_text: str) -> list[str]:
    """Split unstructured text and bullet lists into clean requirement candidate clauses."""
    # Protect common dotted tokens from naive sentence splitting
    protected = brief_text
    protected_tokens = {
        "Node.js": "Node__DOT__js",
        "Next.js": "Next__DOT__js",
        "Vue.js": "Vue__DOT__js",
        "React.js": "React__DOT__js",
        "e.g.": "eg__DOT__",
        "i.e.": "ie__DOT__",
        "etc.": "etc__DOT__",
    }
    for original, token in protected_tokens.items():
        protected = re.sub(re.escape(original), token, protected, flags=re.IGNORECASE)

    # Protect decimals like 99.9 or 1.5
    protected = re.sub(r"(\d)\.(\d)", r"\1__NUMDOT__\2", protected)

    raw_lines = protected.splitlines()
    clauses: list[str] = []
    seen: set[str] = set()

    for raw_line in raw_lines:
        line = _normalize_whitespace(raw_line)
        if not line:
            continue
        # Skip pure markdown divider lines
        if re.fullmatch(r"[-_=*#]{2,}", line):
            continue

        # Remove leading bullet or numbering marker
        line = re.sub(r"^(?:[-*•]+|\d+[.)])\s+", "", line).strip()
        # Strip markdown heading hashes
        line = re.sub(r"^#{1,6}\s+", "", line).strip()

        # Split longer paragraphs on sentence boundaries
        parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", line)
        for part in parts:
            restored = part.replace("__NUMDOT__", ".")
            for original, token in protected_tokens.items():
                restored = restored.replace(token, original)
            restored = _normalize_whitespace(restored).strip()

            if len(restored) < 8:
                continue
            if METADATA_OR_HEADER_RE.match(restored):
                continue
            if GREETING_OR_FILLER_RE.match(restored) and len(restored.split()) <= 14:
                continue
            key = re.sub(r"[^a-z0-9]+", " ", restored.lower()).strip()
            if not key or key in seen:
                continue
            seen.add(key)
            clauses.append(restored)

    return clauses


class RuleBasedRequirementAnalyzer(BaseRequirementAnalyzer):
    """Transparent deterministic rule-based requirement analyzer for the free MVP."""

    engine_id = "rule_based_v1"
    engine_label = "Rule-Based Heuristic Engine v1"
    is_llm = False

    def analyze(
        self,
        brief_text: str,
        *,
        project_name: str | None = None,
        client_name: str | None = None,
        source: SourceDocumentMetadata | None = None,
        clarifications: Sequence[StoredClarificationRecord] | None = None,
        clarification_round: int = 0,
        previous_score: int | None = None,
        analysis_id_override: str | None = None,
    ) -> BriefAnalysisResponse:
        start = time.perf_counter()

        cleaned_text = brief_text.strip()
        resolved_project = _extract_project_name(cleaned_text, project_name)
        clauses = _split_into_clauses(cleaned_text)
        word_count = len(re.findall(r"\b\w+\b", cleaned_text))

        confirmed: list[ConfirmedRequirement] = []
        unclear: list[UnclearRequirement] = []
        seen_unclear_keys: set[str] = set()
        seen_constraint_keys: set[str] = set()

        for clause in clauses:
            domain = _detect_domain(clause)
            has_action = bool(ACTION_OR_INTENT_RE.search(clause))
            tech_matches = CONCRETE_TECH_OR_METRIC_RE.findall(clause)
            has_concrete = bool(tech_matches)
            hedging_match = _is_tentative_hedge(clause)

            matched_ambiguities: list[AmbiguityRule] = []
            for rule in AMBIGUITY_RULES:
                if any(re.search(pat, clause, re.IGNORECASE) for pat in rule.patterns):
                    matched_ambiguities.append(rule)

            # Check underspecified features in this clause if the entire brief lacks specificity
            matched_underspec: list[UnderspecifiedFeatureRule] = []
            for feat_rule in UNDERSPECIFIED_FEATURES:
                triggered_here = any(re.search(p, clause, re.IGNORECASE) for p in feat_rule.trigger_patterns)
                if not triggered_here:
                    continue
                specified_anywhere = any(
                    re.search(p, cleaned_text, re.IGNORECASE) for p in feat_rule.specificity_patterns
                )
                if not specified_anywhere:
                    matched_underspec.append(feat_rule)

            # Classify clause
            if hedging_match:
                unclear_key = f"hedge:{clause[:45].lower()}"
                if unclear_key not in seen_unclear_keys:
                    seen_unclear_keys.add(unclear_key)
                    unclear.append(
                        UnclearRequirement(
                            id=f"UNC-{len(unclear) + 1:02d}",
                            title=_shorten_title(clause),
                            description=clause,
                            category=domain,
                            evidence=clause,
                            ambiguity_reason=(
                                f"Contains tentative/uncertain phrasing ('{hedging_match.group(0)}'), "
                                "indicating this item is not yet committed to MVP scope."
                            ),
                            impact="high",
                            clarification_question=(
                                f"Regarding '{_shorten_title(clause, 48)}', should this be mandatory for MVP, "
                                "optional, or deferred to Phase 2?"
                            ),
                        )
                    )
                continue

            # If a clause carries explicit feature/tech details AND is not a vague lookalike/open-ended pitch,
            # record the concrete requirement as Confirmed AND surface any ambiguity flags cleanly.
            is_lookalike_or_open = any(
                a.id in {"amb_lookalike", "amb_open_ended_scope", "amb_vague_timeline_budget"}
                for a in matched_ambiguities
            )
            if has_action or has_concrete or ":" in clause:
                is_purely_vague = (
                    (bool(matched_ambiguities) and not has_concrete and len(clause.split()) <= 16)
                    or (is_lookalike_or_open and not has_concrete)
                )
                if not is_purely_vague:
                    confidence = "high" if (has_concrete and has_action) or len(tech_matches) >= 2 else "medium"
                    rationale_parts = []
                    if has_action:
                        rationale_parts.append("contains explicit requirement/action intent")
                    if has_concrete:
                        sample_terms = ", ".join(dict.fromkeys(t.strip() for t in tech_matches[:3]))
                        rationale_parts.append(f"specifies concrete details ({sample_terms})")
                    if not rationale_parts:
                        rationale_parts.append("states an explicit deliverable or structured specification")
                    base_rationale = "Classified as confirmed because the statement " + " and ".join(rationale_parts) + "."

                    has_functional = bool(FUNCTIONAL_FEATURE_RE.search(clause))
                    deadline_matches = [m.group(0).strip() for m in DEADLINE_VALUE_RE.finditer(clause)]
                    budget_matches = [m.group(0).strip() for m in BUDGET_VALUE_RE.finditer(clause)]
                    has_timeline_kw = bool(
                        re.search(
                            r"\b(deadline|timeline|milestone|launch\s+(?:date|in|by|within|window)|target\s+launch|deliver(?:y)?\s+(?:date|in|by|within))\b",
                            clause,
                            re.IGNORECASE,
                        )
                    )
                    has_budget_kw = bool(re.search(r"\b(budget|cost|pricing)\b", clause, re.IGNORECASE))

                    emitted_here = False
                    if has_functional:
                        func_domain = _detect_domain(clause, exclude_constraints=True)
                        confirmed.append(
                            ConfirmedRequirement(
                                id=f"REQ-{len(confirmed) + 1:02d}",
                                title=_shorten_title(clause),
                                description=clause,
                                category=func_domain,
                                requirement_kind="functional",
                                evidence=clause,
                                confidence=confidence,
                                rationale=base_rationale,
                            )
                        )
                        emitted_here = True

                    if deadline_matches or (not has_functional and has_timeline_kw):
                        d_label = deadline_matches[0] if deadline_matches else "Timeline"
                        d_norm = re.sub(r"^within\s+", "", d_label.lower()).strip()
                        c_key = f"timeline:{d_norm}"
                        if c_key not in seen_constraint_keys:
                            seen_constraint_keys.add(c_key)
                            if not has_functional and not budget_matches:
                                title = _shorten_title(clause)
                                desc = clause
                            else:
                                title = f"Completion deadline: {d_label}"
                                desc = f"Timeline constraint: {d_label}"
                            confirmed.append(
                                ConfirmedRequirement(
                                    id=f"REQ-{len(confirmed) + 1:02d}",
                                    title=title,
                                    description=desc,
                                    category="Timeline & Milestones",
                                    requirement_kind="constraint",
                                    evidence=clause,
                                    confidence=confidence,
                                    rationale=f"Classified as a delivery timeline constraint preserving original wording ({d_label}).",
                                )
                            )
                            emitted_here = True

                    if budget_matches or (not has_functional and has_budget_kw):
                        b_label = budget_matches[0] if budget_matches else "Budget"
                        c_key = f"budget:{b_label.lower()}"
                        if c_key not in seen_constraint_keys:
                            seen_constraint_keys.add(c_key)
                            if not has_functional and not deadline_matches:
                                title = _shorten_title(clause)
                                desc = clause
                            else:
                                title = f"Development budget: {b_label}"
                                desc = f"Budget constraint: {b_label}"
                            confirmed.append(
                                ConfirmedRequirement(
                                    id=f"REQ-{len(confirmed) + 1:02d}",
                                    title=title,
                                    description=desc,
                                    category="Budget & Resource Constraints",
                                    requirement_kind="constraint",
                                    evidence=clause,
                                    confidence=confidence,
                                    rationale=f"Classified as a budget constraint preserving original wording ({b_label}).",
                                )
                            )
                            emitted_here = True

                    if not emitted_here:
                        is_constraint_domain = domain in {
                            "Platform & Deployment",
                            "Performance & Scale",
                            "Timeline & Milestones",
                            "Budget & Resource Constraints",
                        }
                        req_kind: RequirementKind = "constraint" if is_constraint_domain else "functional"
                        confirmed.append(
                            ConfirmedRequirement(
                                id=f"REQ-{len(confirmed) + 1:02d}",
                                title=_shorten_title(clause),
                                description=clause,
                                category=domain,
                                requirement_kind=req_kind,
                                evidence=clause,
                                confidence=confidence,
                                rationale=base_rationale,
                            )
                        )

            # Emit ambiguity flags for vague qualifiers in this clause (deduplicated per rule)
            for amb in matched_ambiguities:
                dedup_key = amb.id
                if dedup_key in seen_unclear_keys:
                    continue
                seen_unclear_keys.add(dedup_key)
                amb_category = amb.category or domain
                unclear.append(
                    UnclearRequirement(
                        id=f"UNC-{len(unclear) + 1:02d}",
                        title=f"{amb.label} ({amb_category})",
                        description=clause,
                        category=amb_category,
                        evidence=clause,
                        ambiguity_reason=amb.reason,
                        impact=amb.impact,
                        clarification_question=amb.question_template,
                    )
                )

            # Emit underspecified feature flags
            for feat in matched_underspec:
                dedup_key = feat.id
                if dedup_key in seen_unclear_keys:
                    continue
                seen_unclear_keys.add(dedup_key)
                unclear.append(
                    UnclearRequirement(
                        id=f"UNC-{len(unclear) + 1:02d}",
                        title=feat.title,
                        description=clause,
                        category=feat.category,
                        evidence=clause,
                        ambiguity_reason=feat.reason,
                        impact=feat.impact,
                        clarification_question=feat.question,
                    )
                )

        # Detect scope-vs-constraint tension across the whole brief
        tight_constraint = re.search(
            r"\b(1\s*week|2\s*weeks|few\s+days|asap|tiny\s+budget|minimal\s+budget|zero\s+budget|cheap)\b",
            cleaned_text,
            re.IGNORECASE,
        )
        heavy_scope_hits = re.findall(
            r"\b(ai|machine\s+learning|multi[\s-]?tenant|real[\s-]?time|video|ios|android|erp|hipaa|marketplace)\b",
            cleaned_text,
            re.IGNORECASE,
        )
        if tight_constraint and len({h.lower() for h in heavy_scope_hits}) >= 2:
            if "scope_tension" not in seen_unclear_keys:
                seen_unclear_keys.add("scope_tension")
                unclear.append(
                    UnclearRequirement(
                        id=f"UNC-{len(unclear) + 1:02d}",
                        title="Potential scope vs. timeline/budget mismatch",
                        description=f"Brief combines '{tight_constraint.group(0)}' with complex scope ({', '.join(sorted({h.lower() for h in heavy_scope_hits})[:4])}).",
                        category="Timeline & Milestones",
                        evidence=tight_constraint.group(0),
                        ambiguity_reason="Requested multi-system or advanced capabilities may not fit within the stated tight timeline or budget.",
                        impact="critical",
                        clarification_question="If timeline or budget prevents shipping all features at once, which 2–3 capabilities form the strict MVP?",
                    )
                )

        # Evaluate global discovery dimensions for Missing Requirements using non-hedged clauses
        non_hedged_text = "\n".join(c for c in clauses if not _is_tentative_hedge(c)) or cleaned_text
        missing: list[MissingRequirement] = []
        covered_dimensions: list[str] = []
        covered_weight = 0
        total_weight = sum(dim.weight for dim in DISCOVERY_DIMENSIONS)

        for dim in DISCOVERY_DIMENSIONS:
            is_covered = any(re.search(pat, non_hedged_text, re.IGNORECASE) for pat in dim.coverage_patterns)
            if is_covered:
                covered_dimensions.append(dim.title)
                covered_weight += dim.weight
            else:
                missing.append(
                    MissingRequirement(
                        id=f"MIS-{len(missing) + 1:02d}",
                        title=dim.title,
                        category=dim.category,
                        priority=dim.priority,
                        why_it_matters=dim.why_it_matters,
                        clarification_question=dim.question,
                    )
                )

        # FIX 1: If launch user volume is supplied without concurrent-user estimates, ask a separate concurrent-user question
        base_facts = _extract_project_facts(non_hedged_text)
        has_concurrent_spec = bool(
            re.search(
                r"\b(concurrent|peak\s+(?:users?|traffic|load|shoppers?|visitors?)|req/s|rps|requests?\s+per\s+second)\b",
                non_hedged_text,
                re.IGNORECASE,
            )
        )
        if base_facts.user_volumes and not has_concurrent_spec and "amb_subjective_perf" not in seen_unclear_keys:
            seen_unclear_keys.add("missing_concurrent_users")
            supplied_vol = base_facts.user_volumes[0]
            unclear.append(
                UnclearRequirement(
                    id=f"UNC-{len(unclear) + 1:02d}",
                    title="Peak concurrent-user estimate not specified",
                    description=f"Launch volume ({supplied_vol}) was provided without peak concurrency targets.",
                    category="Performance & Scale",
                    evidence=supplied_vol,
                    ambiguity_reason=(
                        f"Supplied user-volume metric ({supplied_vol}) covers daily/launch volume, "
                        "but peak concurrent users are still needed for capacity planning."
                    ),
                    impact="medium",
                    clarification_question=(
                        f"You specified {supplied_vol} — what peak concurrent users or requests per second should the system handle?"
                    ),
                )
            )

        missing.sort(key=lambda item: PRIORITY_ORDER[item.priority])
        unclear.sort(key=lambda item: PRIORITY_ORDER[item.impact])

        # Apply stakeholder clarification answers (Phase A)
        resolved_clarifications: list[ResolvedClarification] = []
        dimension_weights = {dim.title: dim.weight for dim in DISCOVERY_DIMENSIONS}

        if clarifications:
            for record in clarifications:
                answer_clean = _normalize_whitespace(record.answer)
                is_still_tentative = bool(_is_tentative_hedge(answer_clean)) or bool(
                    re.fullmatch(
                        r"(?:tbd|to\s+be\s+decided|unknown|not\s+sure|unsure|maybe|later|idk)[.!?]*",
                        answer_clean,
                        re.IGNORECASE,
                    )
                )

                norm_record_q = record.question.strip().lower()

                if is_still_tentative:
                    resolved_clarifications.append(
                        ResolvedClarification(
                            question_id=record.question_id,
                            related_item_id=record.related_item_id,
                            category=record.category,
                            question=record.question,
                            answer=answer_clean,
                            resolution_status="still_unclear",
                            resolution_note="Stakeholder reply remains tentative; keeping requirement open for confirmation.",
                        )
                    )
                    for idx, u_item in enumerate(unclear):
                        if u_item.clarification_question.strip().lower() == norm_record_q or u_item.id == record.related_item_id:
                            unclear[idx] = u_item.model_copy(
                                update={
                                    "ambiguity_reason": f"{u_item.ambiguity_reason} (Latest reply '{answer_clean}' was still tentative.)"
                                }
                            )
                            break
                    continue

                resolved_clarifications.append(
                    ResolvedClarification(
                        question_id=record.question_id,
                        related_item_id=record.related_item_id,
                        category=record.category,
                        question=record.question,
                        answer=answer_clean,
                        resolution_status="resolved",
                        resolution_note="Clarified by stakeholder and promoted to Confirmed Requirements.",
                    )
                )

                if record.source == "unclear_requirement":
                    matched_idx = next(
                        (
                            idx
                            for idx, u_item in enumerate(unclear)
                            if u_item.clarification_question.strip().lower() == norm_record_q
                            or u_item.id == record.related_item_id
                        ),
                        None,
                    )
                    if matched_idx is not None:
                        removed = unclear.pop(matched_idx)
                        confirmed.append(
                            ConfirmedRequirement(
                                id=f"REQ-{len(confirmed) + 1:02d}",
                                title=f"{removed.category}: {_shorten_title(answer_clean, 50)}",
                                description=answer_clean,
                                category=removed.category,
                                evidence=f"Client clarification ({record.question_id}): {answer_clean}",
                                confidence="high",
                                rationale=f"Resolved previously unclear item '{removed.title}' via direct stakeholder answer.",
                            )
                        )
                else:
                    matched_idx = next(
                        (
                            idx
                            for idx, m_item in enumerate(missing)
                            if m_item.clarification_question.strip().lower() == norm_record_q
                            or m_item.id == record.related_item_id
                        ),
                        None,
                    )
                    if matched_idx is not None:
                        removed_gap = missing.pop(matched_idx)
                        if removed_gap.title not in covered_dimensions:
                            covered_dimensions.append(removed_gap.title)
                            covered_weight += dimension_weights.get(removed_gap.title, 0)
                        req_kind: RequirementKind = (
                            "constraint"
                            if removed_gap.category
                            in {
                                "Timeline & Milestones",
                                "Budget & Resource Constraints",
                                "Platform & Deployment",
                                "Performance & Scale",
                                "Testing & Acceptance",
                            }
                            else "functional"
                        )
                        confirmed.append(
                            ConfirmedRequirement(
                                id=f"REQ-{len(confirmed) + 1:02d}",
                                title=f"{removed_gap.title}: {_shorten_title(answer_clean, 46)}",
                                description=answer_clean,
                                category=removed_gap.category,
                                requirement_kind=req_kind,
                                evidence=f"Client clarification ({record.question_id}): {answer_clean}",
                                confidence="high",
                                rationale=f"Addressed previously missing discovery dimension ({removed_gap.title}) via stakeholder answer.",
                            )
                        )

        # Re-number IDs cleanly after priority sort and clarification refinement
        confirmed = [
            item.model_copy(update={"id": f"REQ-{idx:02d}"})
            for idx, item in enumerate(confirmed, start=1)
        ]
        missing = [
            item.model_copy(update={"id": f"MIS-{idx:02d}"})
            for idx, item in enumerate(missing, start=1)
        ]
        unclear = [
            item.model_copy(update={"id": f"UNC-{idx:02d}"})
            for idx, item in enumerate(unclear, start=1)
        ]

        # Synthesize deduplicated, prioritized clarification questions
        questions: list[ClarificationQuestion] = []
        seen_questions: set[str] = set()

        for item in unclear:
            norm_q = item.clarification_question.strip().lower()
            if norm_q not in seen_questions:
                seen_questions.add(norm_q)
                questions.append(
                    ClarificationQuestion(
                        id=f"Q-{len(questions) + 1:02d}",
                        question=item.clarification_question,
                        category=item.category,
                        priority=item.impact,
                        source="unclear_requirement",
                        related_item_id=item.id,
                    )
                )

        for item in missing:
            norm_q = item.clarification_question.strip().lower()
            if norm_q not in seen_questions:
                seen_questions.add(norm_q)
                questions.append(
                    ClarificationQuestion(
                        id=f"Q-{len(questions) + 1:02d}",
                        question=item.clarification_question,
                        category=item.category,
                        priority=item.priority,
                        source="missing_gap",
                        related_item_id=item.id,
                    )
                )

        questions.sort(key=lambda q: PRIORITY_ORDER[q.priority])
        questions = [
            q.model_copy(update={"id": f"Q-{idx:02d}"})
            for idx, q in enumerate(questions, start=1)
        ]

        # Calculate transparent readiness score (0..100)
        coverage_points = round((covered_weight / max(total_weight, 1)) * 65)
        confirmed_bonus = min(len(confirmed) * 4, 25)
        specificity_bonus = 10 if len(confirmed) >= 4 and sum(1 for c in confirmed if c.confidence == "high") >= 2 else (5 if confirmed else 0)
        ambiguity_penalty = min(sum(6 if u.impact == "critical" else (4 if u.impact == "high" else 2) for u in unclear), 28)
        critical_missing_penalty = min(sum(5 for m in missing if m.priority == "critical"), 15)

        raw_score = coverage_points + confirmed_bonus + specificity_bonus - ambiguity_penalty - critical_missing_penalty
        readiness_score = max(5, min(100, raw_score)) if confirmed or covered_dimensions else 5

        if readiness_score >= 80:
            readiness_status: ReadinessStatus = "Ready for Scoping"
        elif readiness_score >= 55:
            readiness_status = "Needs Clarification"
        else:
            readiness_status = "Insufficient Detail"

        score_explanation = (
            f"Covered {len(covered_dimensions)}/{len(DISCOVERY_DIMENSIONS)} core discovery dimensions "
            f"({coverage_points}/65 pts), extracted {len(confirmed)} confirmed requirement(s) "
            f"(+{confirmed_bonus + specificity_bonus} pts), with {len(unclear)} ambiguity flag(s) "
            f"(-{ambiguity_penalty} pts) and {sum(1 for m in missing if m.priority == 'critical')} critical gap(s) "
            f"(-{critical_missing_penalty} pts)."
        )

        detected_domains = sorted(
            {
                *(c.category for c in confirmed),
                *(u.category for u in unclear),
            }
        )

        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        source_meta = source or SourceDocumentMetadata(
            source_type="text",
            filename=None,
            file_format=None,
            character_count=len(cleaned_text),
        )

        score_delta = (readiness_score - previous_score) if previous_score is not None else None
        risks = detect_risks(
            brief_text=cleaned_text,
            confirmed=confirmed,
            unclear=unclear,
            missing=missing,
        )

        fact_source_text = "\n".join(
            [
                non_hedged_text,
                *(r.answer for r in resolved_clarifications if r.resolution_status == "resolved"),
            ]
        )
        extracted_facts = _extract_project_facts(fact_source_text)

        return BriefAnalysisResponse(
            analysis_id=analysis_id_override or f"BR-{uuid.uuid4().hex[:8].upper()}",
            project_name=resolved_project,
            client_name=client_name,
            analyzed_at=datetime.now(timezone.utc).isoformat(),
            clarification_round=clarification_round,
            score_delta_from_previous=score_delta,
            summary=AnalysisSummary(
                readiness_score=readiness_score,
                readiness_status=readiness_status,
                score_explanation=score_explanation,
                confirmed_count=len(confirmed),
                unclear_count=len(unclear),
                missing_count=len(missing),
                question_count=len(questions),
                risk_count=len(risks),
                word_count=word_count,
                clause_count=len(clauses),
                detected_domains=detected_domains,
                covered_dimensions=covered_dimensions,
                extracted_facts=extracted_facts,
            ),
            confirmed_requirements=confirmed,
            unclear_requirements=unclear,
            missing_requirements=missing,
            clarification_questions=questions,
            resolved_clarifications=resolved_clarifications,
            risks=risks,
            engine=EngineMetadata(
                engine_id=self.engine_id,
                engine_label=self.engine_label,
                is_llm=self.is_llm,
                llm_ready_interface=True,
                note=(
                    "Analyzed deterministically using BriefReady's zero-cost Rule-Based Heuristic Engine. "
                    "Modular BaseRequirementAnalyzer interface is ready for future Gemini LLM integration."
                ),
                analysis_time_ms=elapsed_ms,
            ),
            source=source_meta,
        )


def get_sample_briefs() -> list[dict[str, str]]:
    """Return realistic client project briefs for instant Round 2 demonstration."""
    return [
        {
            "id": "saas-portal",
            "title": "B2B Client Onboarding Portal",
            "client_name": "Northstar Logistics",
            "tag": "Detailed Brief",
            "description": "Well-structured brief with explicit tech stack, auth, and milestones, plus a few subtle gaps.",
            "brief_text": (
                "Project: Northstar B2B Onboarding Portal\n"
                "We need a responsive web portal built with React and FastAPI for our enterprise customers and internal account managers.\n"
                "- Users must log in using email/password and Google OAuth, with role-based permissions for Admin, Account Manager, and Client Viewer.\n"
                "- Clients must be able to upload onboarding CSV and PDF documents (up to 10 MB per file) stored in PostgreSQL and AWS S3.\n"
                "- Internal staff need a dashboard showing onboarding progress, automated email reminders via SendGrid, and CSV export.\n"
                "- The system should also include analytics reports and feel fast and modern.\n"
                "- Target MVP launch is in 8 weeks on AWS with a development budget of $12,000 and 99.5% uptime expectation."
            ),
        },
        {
            "id": "ambiguous-startup",
            "title": "On-Demand Marketplace Startup Pitch",
            "client_name": "QuickFix Founders",
            "tag": "Ambiguous Brief",
            "description": "Typical vague startup pitch full of buzzwords ('like Uber', 'ASAP', 'AI-powered') and missing constraints.",
            "brief_text": (
                "Hi team, we want to build an app like Uber for home repairs and maintenance, etc.\n"
                "It needs to be super fast, scalable, modern, and AI-powered with smart matching.\n"
                "Users should be able to book technicians, chat in real-time, and make online payments.\n"
                "We also want notifications and an admin panel with analytics.\n"
                "Maybe we can launch on iOS and Android too if possible. Need this ASAP on a tight budget!"
            ),
        },
        {
            "id": "sparse-email",
            "title": "Sparse Internal Tool Email",
            "client_name": "Apex Retail Ops",
            "tag": "Minimal Brief",
            "description": "Short 3-sentence client request showing how BriefReady uncovers critical missing discovery items.",
            "brief_text": (
                "We need an internal inventory tracking tool for our warehouse team.\n"
                "Staff should scan or enter SKU numbers and export weekly stock summaries.\n"
                "Please let us know what else you need to estimate this."
            ),
        },
    ]
