"""Explainable Risk and Conflict Detection Engine for BriefReady (Phase B).

Every detected risk or conflict links explicitly to supporting text evidence
from the submitted brief/clarifications or clearly labels itself as a
Potential Gap derived from missing discovery requirements.
"""

from __future__ import annotations

import re
from typing import Sequence

from app.schemas import (
    ConfirmedRequirement,
    MissingRequirement,
    PriorityLevel,
    RiskItem,
    UnclearRequirement,
)

PRIORITY_ORDER: dict[PriorityLevel, int] = {
    "critical": 0,
    "high": 1,
    "medium": 2,
    "low": 3,
}


def _find_missing(missing: Sequence[MissingRequirement], title_substr: str) -> MissingRequirement | None:
    needle = title_substr.lower()
    return next((m for m in missing if needle in m.title.lower()), None)


def _find_unclear(unclear: Sequence[UnclearRequirement], keyword: str) -> UnclearRequirement | None:
    needle = keyword.lower()
    return next(
        (u for u in unclear if needle in u.title.lower() or needle in u.ambiguity_reason.lower()),
        None,
    )


def detect_risks(
    *,
    brief_text: str,
    confirmed: Sequence[ConfirmedRequirement],
    unclear: Sequence[UnclearRequirement],
    missing: Sequence[MissingRequirement],
) -> list[RiskItem]:
    """Identify evidence-backed conflicts and potential-gap risks from analyzed requirements."""
    risks: list[RiskItem] = []
    combined_text = "\n".join(
        [brief_text, *(c.description for c in confirmed)]
    )
    lowered = combined_text.lower()

    # 1. Scope vs. Timeline / Budget Conflict
    tight_match = re.search(
        r"\b(1\s*week|2\s*weeks|few\s+days|asap|as\s+soon\s+as\s+possible|tight\s+budget|minimal\s+budget|zero\s+budget|cheap)\b",
        combined_text,
        re.IGNORECASE,
    )
    heavy_matches = list(
        dict.fromkeys(
            m.group(0)
            for m in re.finditer(
                r"\b(ai|ai[\s-]?powered|machine\s+learning|multi[\s-]?tenant|real[\s-]?time|video|ios|android|erp|hipaa|marketplace)\b",
                combined_text,
                re.IGNORECASE,
            )
        )
    )
    scope_tension_unc = _find_unclear(unclear, "scope vs. timeline/budget")
    if tight_match and len(heavy_matches) >= 2:
        related = [scope_tension_unc.id] if scope_tension_unc else []
        risks.append(
            RiskItem(
                id="RSK-00",
                title="Timeline/budget constraint conflicts with complex feature scope",
                risk_type="conflict",
                severity="critical",
                explanation=(
                    f"The request pairs a tight delivery/budget signal ('{tight_match.group(0)}') "
                    f"with multiple high-complexity capabilities ({', '.join(heavy_matches[:4])}), creating high risk of schedule overrun or incomplete MVP delivery."
                ),
                evidence_type="conflict_pair",
                evidence=[
                    f"Constraint signal: \"{tight_match.group(0)}\"",
                    f"Complex scope signals: {', '.join(heavy_matches[:4])}",
                ],
                related_item_ids=related,
                mitigation="Lock a strict Phase 1 MVP with 2–3 core workflows and defer secondary platforms or AI features to Phase 2.",
            )
        )

    # 2. Competing or Unaligned Tech Stack Mentions
    frontend_stacks = sorted(
        {m.group(0).lower() for m in re.finditer(r"\b(react|angular|vue)\b", combined_text, re.IGNORECASE)}
    )
    backend_stacks = sorted(
        {m.group(0).lower() for m in re.finditer(r"\b(fastapi|django|flask|express)\b", combined_text, re.IGNORECASE)}
    )
    if len(frontend_stacks) >= 2 or len(backend_stacks) >= 2:
        conflict_terms = frontend_stacks if len(frontend_stacks) >= 2 else backend_stacks
        risks.append(
            RiskItem(
                id="RSK-00",
                title="Competing technology stack preferences mentioned",
                risk_type="conflict",
                severity="high",
                explanation=(
                    f"Multiple competing frameworks ({', '.join(t.title() for t in conflict_terms)}) appear in the brief without specifying which is primary or whether separate apps are intended."
                ),
                evidence_type="conflict_pair",
                evidence=[f"Conflicting stack mentions: {', '.join(conflict_terms)}"],
                related_item_ids=[],
                mitigation="Confirm one primary framework per layer before repository scaffolding begins.",
            )
        )

    # 3. Sensitive Workflows / Payments / Admin Without Auth & Security
    sensitive_match = re.search(
        r"\b(payment|payments|checkout|billing|patient|patients|medical|hipaa|invoice|invoices|admin\s+panel|user\s+accounts?|customer\s+data)\b",
        combined_text,
        re.IGNORECASE,
    )
    has_explicit_auth = bool(
        re.search(
            r"\b(login|log\s+in|auth|authentication|oauth|jwt|sso|password|2fa|mfa|rbac|public\s+access|no\s+login)\b",
            combined_text,
            re.IGNORECASE,
        )
    )
    missing_auth = _find_missing(missing, "Authentication & Security")
    if sensitive_match and (missing_auth or not has_explicit_auth):
        evidence_list = [f"Brief evidence: \"{sensitive_match.group(0)}\""]
        related_ids: list[str] = []
        if missing_auth:
            evidence_list.append(f"Potential Gap: {missing_auth.title} ({missing_auth.id})")
            related_ids.append(missing_auth.id)
        else:
            evidence_list.append("Potential Gap: No authentication or access-control mechanism specified")
        risks.append(
            RiskItem(
                id="RSK-00",
                title="Sensitive workflows requested without authentication or security specification",
                risk_type="security_risk",
                severity="critical",
                explanation=(
                    f"The brief requests '{sensitive_match.group(0)}', which handles protected user actions or sensitive data, "
                    "without defining an authentication or role-based access control strategy."
                ),
                evidence_type="potential_gap",
                evidence=evidence_list,
                related_item_ids=related_ids,
                mitigation="Define authentication (e.g., OAuth2/JWT), role-based access boundaries, and encryption/compliance expectations before implementation.",
            )
        )

    # 4. Payment or Notification Integration Without Provider Details
    unc_payment = _find_unclear(unclear, "payment integration")
    if unc_payment:
        risks.append(
            RiskItem(
                id="RSK-00",
                title="Unbounded payment gateway & billing workflow risk",
                risk_type="technical_risk",
                severity="high",
                explanation=(
                    "Online payments or billing are requested without naming a payment gateway, supported currencies, webhook verification, or refund/failure handling."
                ),
                evidence_type="brief_evidence",
                evidence=[f"Brief evidence: \"{unc_payment.evidence}\""],
                related_item_ids=[unc_payment.id],
                mitigation="Select a concrete provider (e.g., Stripe, Razorpay) and confirm one-time vs. subscription billing and refund policies.",
            )
        )

    # 5. File Upload Security & Storage Gap
    unc_upload = _find_unclear(unclear, "file upload")
    missing_storage = _find_missing(missing, "Data Model, Storage")
    if unc_upload or (re.search(r"\b(upload|attachments?)\b", lowered) and missing_storage):
        ev: list[str] = []
        rel: list[str] = []
        if unc_upload:
            ev.append(f"Brief evidence: \"{unc_upload.evidence}\"")
            rel.append(unc_upload.id)
        if missing_storage:
            ev.append(f"Potential Gap: {missing_storage.title} ({missing_storage.id})")
            rel.append(missing_storage.id)
        risks.append(
            RiskItem(
                id="RSK-00",
                title="Unconstrained file upload & storage exposure",
                risk_type="security_risk",
                severity="high",
                explanation=(
                    "File upload capability without defined MIME/extension allowlists, file-size caps, or storage retention increases security and cost risk."
                ),
                evidence_type="potential_gap" if missing_storage and not unc_upload else "brief_evidence",
                evidence=ev,
                related_item_ids=rel,
                mitigation="Enforce strict file extension allowlists, maximum byte limits, and object-storage retention rules.",
            )
        )

    # 6. Scope Creep & Sign-off Risk (Open-ended scope or Missing Acceptance Criteria)
    unc_open = _find_unclear(unclear, "open-ended scope") or _find_unclear(unclear, "reference-based")
    missing_accept = _find_missing(missing, "Acceptance Criteria")
    if unc_open or (missing_accept and (len(confirmed) + len(unclear)) >= 3):
        ev = []
        rel = []
        if unc_open:
            ev.append(f"Brief evidence: \"{unc_open.evidence}\"")
            rel.append(unc_open.id)
        if missing_accept:
            ev.append(f"Potential Gap: {missing_accept.title} ({missing_accept.id})")
            rel.append(missing_accept.id)
        risks.append(
            RiskItem(
                id="RSK-00",
                title="Scope creep & ambiguous MVP sign-off criteria",
                risk_type="scope_risk",
                severity="high" if unc_open else "medium",
                explanation=(
                    "Open-ended phrasing ('etc.', lookalike app comparisons) or missing acceptance criteria makes it difficult to bound MVP completion."
                ),
                evidence_type="brief_evidence" if unc_open else "potential_gap",
                evidence=ev,
                related_item_ids=rel,
                mitigation="Document concrete user stories and measurable UAT acceptance criteria before sprint execution.",
            )
        )

    # 7. Performance / Scale Uncertainty Risk
    unc_perf = _find_unclear(unclear, "subjective performance")
    missing_scale = _find_missing(missing, "Expected Scale")
    if unc_perf or (missing_scale and re.search(r"\b(multi[\s-]?user|public|customers?|patients?|marketplace|real[\s-]?time)\b", lowered)):
        ev = []
        rel = []
        if unc_perf:
            ev.append(f"Brief evidence: \"{unc_perf.evidence}\"")
            rel.append(unc_perf.id)
        if missing_scale:
            ev.append(f"Potential Gap: {missing_scale.title} ({missing_scale.id})")
            rel.append(missing_scale.id)
        risks.append(
            RiskItem(
                id="RSK-00",
                title="Unbounded concurrency and SLA expectations",
                risk_type="delivery_risk",
                severity="medium",
                explanation=(
                    "Subjective performance goals or missing user-volume estimates risk under-provisioning database/API concurrency or over-engineering early infrastructure."
                ),
                evidence_type="brief_evidence" if unc_perf else "potential_gap",
                evidence=ev,
                related_item_ids=rel,
                mitigation="Confirm expected launch users, peak concurrent requests, and target response time / uptime SLA.",
            )
        )

    # 8. Missing Timeline & Budget Governance Risk
    missing_timeline = _find_missing(missing, "Timeline & Delivery")
    missing_budget = _find_missing(missing, "Budget & Resource")
    if missing_timeline and missing_budget:
        risks.append(
            RiskItem(
                id="RSK-00",
                title="Missing timeline and budget baseline",
                risk_type="delivery_risk",
                severity="high",
                explanation=(
                    "Neither target launch dates nor budget constraints are defined, preventing realistic architecture trade-offs and sprint sizing."
                ),
                evidence_type="potential_gap",
                evidence=[
                    f"Potential Gap: {missing_timeline.title} ({missing_timeline.id})",
                    f"Potential Gap: {missing_budget.title} ({missing_budget.id})",
                ],
                related_item_ids=[missing_timeline.id, missing_budget.id],
                mitigation="Establish an MVP target date and approved build/hosting budget range during discovery.",
            )
        )

    risks.sort(key=lambda r: PRIORITY_ORDER[r.severity])
    return [
        item.model_copy(update={"id": f"RSK-{idx:02d}"})
        for idx, item in enumerate(risks, start=1)
    ]
