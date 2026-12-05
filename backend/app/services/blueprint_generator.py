"""Automated Project Blueprint Generator (Phase C — Hardened).

Synthesizes technical architecture, separated functional MVP scope vs. delivery
constraints, domain-aware suggested data entities, confirmed vs. suggested REST API
endpoints, a 6-stage dependency-aware roadmap, and explicit assumptions strictly
from analyzed brief data without hallucinating unsupported capabilities.
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone

from app.schemas import (
    BlueprintArchitectureLayer,
    BlueprintAssumption,
    BlueprintConstraint,
    BlueprintEndpoint,
    BlueprintEntity,
    BlueprintFeature,
    BlueprintPhase,
    BriefAnalysisResponse,
    ConfirmedRequirement,
    ProjectBlueprintResponse,
)


def _find_tech_mentions(text: str, pattern: str) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    for match in re.finditer(pattern, text, re.IGNORECASE):
        raw = match.group(0).strip()
        key = raw.lower()
        if key not in seen:
            seen.add(key)
            found.append(raw)
    return found


def _find_linked_req_ids(
    functional_reqs: list[ConfirmedRequirement],
    pattern: str,
) -> list[str]:
    regex = re.compile(pattern, re.IGNORECASE)
    return [
        req.id
        for req in functional_reqs
        if regex.search(f"{req.title} {req.description}")
    ]


def _build_architecture(
    combined_text: str,
    platforms: list[str],
    assumptions: list[BlueprintAssumption],
) -> list[BlueprintArchitectureLayer]:
    layers: list[BlueprintArchitectureLayer] = []

    # Frontend
    fe_mentions = _find_tech_mentions(
        combined_text,
        r"\b(react|next\.?js|vue(?:\.js)?|angular|svelte|flutter|react\s+native|ios|android)\b",
    )
    if fe_mentions:
        rec = ", ".join(fe_mentions)
        if platforms:
            extra_platforms = [p for p in platforms if p.lower() not in rec.lower()]
            if extra_platforms:
                rec = f"{rec} ({', '.join(extra_platforms)})"
        layers.append(
            BlueprintArchitectureLayer(
                layer="Frontend / Client",
                recommendation=rec,
                source_status="confirmed_by_client",
                rationale="Explicitly referenced in the client brief or follow-up clarification.",
            )
        )
    elif platforms:
        layers.append(
            BlueprintArchitectureLayer(
                layer="Frontend / Client",
                recommendation=f"{', '.join(platforms)} [Framework Assumption: React + Vite]",
                source_status="confirmed_by_client",
                rationale="Target browser/device platforms confirmed by client; UI framework assumed pending preference.",
            )
        )
        assumptions.append(
            BlueprintAssumption(
                id=f"ASM-{len(assumptions) + 1:02d}",
                category="Frontend Framework",
                assumption="Assume React + Vite to deliver the confirmed browser/platform targets.",
                reason="Client confirmed target platforms without naming a specific frontend framework.",
            )
        )
    else:
        layers.append(
            BlueprintArchitectureLayer(
                layer="Frontend / Client",
                recommendation="[Assumption] Responsive Web SPA (React + Vite)",
                source_status="assumption",
                rationale="No frontend framework or native platform constraint was confirmed.",
            )
        )
        assumptions.append(
            BlueprintAssumption(
                id=f"ASM-{len(assumptions) + 1:02d}",
                category="Frontend & Platforms",
                assumption="Assume a responsive web application (React + Vite) as the primary client interface.",
                reason="Frontend framework or target device platform was not definitively specified.",
            )
        )

    # Backend
    be_mentions = _find_tech_mentions(
        combined_text,
        r"\b(fastapi|django|flask|node\.?js|express|nest\.?js|spring\s+boot|go|rails|python)\b",
    )
    if be_mentions:
        layers.append(
            BlueprintArchitectureLayer(
                layer="Backend API",
                recommendation=", ".join(be_mentions),
                source_status="confirmed_by_client",
                rationale="Explicitly requested in the brief or stakeholder clarification.",
            )
        )
    else:
        layers.append(
            BlueprintArchitectureLayer(
                layer="Backend API",
                recommendation="[Assumption] RESTful API Service (Python FastAPI)",
                source_status="assumption",
                rationale="No backend runtime or API framework was specified by the client.",
            )
        )
        assumptions.append(
            BlueprintAssumption(
                id=f"ASM-{len(assumptions) + 1:02d}",
                category="Backend Stack",
                assumption="Assume a modular REST API using Python FastAPI with schema validation.",
                reason="Client brief did not specify a preferred backend language or framework.",
            )
        )

    # Data & Storage
    db_mentions = _find_tech_mentions(
        combined_text,
        r"\b(postgres(?:ql)?|mysql|mongodb|sqlite|redis|s3|aws\s+s3|dynamodb|supabase|firebase)\b",
    )
    if db_mentions:
        layers.append(
            BlueprintArchitectureLayer(
                layer="Database & Object Storage",
                recommendation=", ".join(db_mentions),
                source_status="confirmed_by_client",
                rationale="Explicit storage technology stated in requirements.",
            )
        )
    else:
        layers.append(
            BlueprintArchitectureLayer(
                layer="Database & Object Storage",
                recommendation="[Assumption] Relational PostgreSQL + Managed Object Storage for media/files",
                source_status="assumption",
                rationale="Database engine and file retention architecture were not specified.",
            )
        )
        assumptions.append(
            BlueprintAssumption(
                id=f"ASM-{len(assumptions) + 1:02d}",
                category="Data & Storage",
                assumption="Assume PostgreSQL for transactional entities and S3-compatible object storage if media/files are stored.",
                reason="No explicit database or file storage service was stated.",
            )
        )

    # Auth & Security
    auth_mentions = _find_tech_mentions(
        combined_text,
        r"\b(google\s+oauth|oauth2?|jwt|sso|rbac|role[\s-]?based|email/password|2fa|mfa|hipaa|gdpr|no\s+login|public\s+access)\b",
    )
    if auth_mentions:
        layers.append(
            BlueprintArchitectureLayer(
                layer="Auth & Access Control",
                recommendation=", ".join(auth_mentions),
                source_status="confirmed_by_client",
                rationale="Authentication or compliance control explicitly stated.",
            )
        )
    else:
        layers.append(
            BlueprintArchitectureLayer(
                layer="Auth & Access Control",
                recommendation="[Assumption] Email/Password + JWT Session with Role-Based Access Control (RBAC)",
                source_status="assumption",
                rationale="Authentication method and user role boundaries remain unconfirmed.",
            )
        )
        assumptions.append(
            BlueprintAssumption(
                id=f"ASM-{len(assumptions) + 1:02d}",
                category="Authentication & Security",
                assumption="Assume authenticated JWT/OAuth access with Admin and Standard User roles.",
                reason="Authentication and authorization requirements were missing or unconfirmed.",
            )
        )

    # Hosting / Deployment
    host_mentions = _find_tech_mentions(
        combined_text,
        r"\b(aws|gcp|google\s+cloud|azure|vercel|netlify|render|heroku|docker|kubernetes|on[\s-]?premise|self[\s-]?host(?:ed)?)\b",
    )
    if host_mentions:
        layers.append(
            BlueprintArchitectureLayer(
                layer="Hosting & Deployment",
                recommendation=", ".join(host_mentions),
                source_status="confirmed_by_client",
                rationale="Cloud or deployment environment specified by stakeholder.",
            )
        )
    else:
        layers.append(
            BlueprintArchitectureLayer(
                layer="Hosting & Deployment",
                recommendation="[Assumption] Containerized Cloud Deployment (Docker on managed PaaS/AWS)",
                source_status="assumption",
                rationale="No hosting provider or self-hosting constraint was specified.",
            )
        )
        assumptions.append(
            BlueprintAssumption(
                id=f"ASM-{len(assumptions) + 1:02d}",
                category="Hosting & Deployment",
                assumption="Assume containerized deployment (Docker) on a single-region cloud PaaS for MVP.",
                reason="Hosting provider and DevOps constraints were omitted.",
            )
        )

    return layers


def _infer_entities_and_endpoints(
    combined_text: str,
    functional_reqs: list[ConfirmedRequirement],
    assumptions: list[BlueprintAssumption],
) -> tuple[list[BlueprintEntity], list[BlueprintEndpoint]]:
    lowered = combined_text.lower()
    entities: list[BlueprintEntity] = []
    entity_names: set[str] = set()
    endpoints: list[BlueprintEndpoint] = [
        BlueprintEndpoint(
            method="GET",
            path="/api/health",
            summary="Service liveness and readiness probe",
            source_status="assumption",
            linked_requirement_ids=[],
        )
    ]

    def add_entity(entity: BlueprintEntity) -> None:
        if entity.name not in entity_names:
            entity_names.add(entity.name)
            entities.append(entity)

    def add_endpoint(ep: BlueprintEndpoint) -> None:
        if not any(e.method == ep.method and e.path == ep.path for e in endpoints):
            endpoints.append(ep)

    is_ecommerce = bool(
        re.search(
            r"\b(e-?commerce|online\s+store|storefront|shopping\s+cart|cart|wishlist|place\s+orders?|order\s+tracking|buy\s+products?|product\s+catalog)\b",
            lowered,
        )
    )

    # 1. Users / Auth (shared across domains when user accounts or auth are referenced)
    user_req_ids = _find_linked_req_ids(
        functional_reqs,
        r"\b(users?|customers?|shoppers?|patients?|doctors?|staff|admins?|managers?|login|log\s+in|register|signup|auth|oauth|jwt|roles?|rbac)\b",
    )
    if user_req_ids or re.search(
        r"\b(users?|customers?|shoppers?|patients?|doctors?|staff|admins?|managers?|login|auth|roles?|rbac)\b",
        lowered,
    ):
        add_entity(
            BlueprintEntity(
                name="User",
                purpose="Suggested account & role model for authenticated users/customers",
                key_fields=["id", "email", "name", "role", "auth_provider", "created_at"],
                source_status="suggested_from_brief" if user_req_ids else "assumption",
            )
        )
        auth_req_ids = _find_linked_req_ids(
            functional_reqs,
            r"\b(login|log\s+in|register|signup|sign\s+up|auth|oauth|jwt|sso|password)\b",
        )
        add_endpoint(
            BlueprintEndpoint(
                method="POST",
                path="/api/auth/login",
                summary="Authenticate user and issue session/JWT token",
                source_status="confirmed_from_requirements" if auth_req_ids else "assumption",
                linked_requirement_ids=auth_req_ids,
            )
        )

    # 2. E-Commerce Domain (Product, Cart, CartItem, Order, OrderItem, PaymentTransaction)
    if is_ecommerce:
        product_req_ids = _find_linked_req_ids(
            functional_reqs, r"\b(products?|catalog|browse|search|listing|storefront|shop)\b"
        )
        cart_req_ids = _find_linked_req_ids(
            functional_reqs, r"\b(cart|basket|add\s+to\s+cart|wishlist)\b"
        )
        checkout_req_ids = _find_linked_req_ids(
            functional_reqs, r"\b(checkout|place\s+orders?|purchase)\b"
        )
        order_req_ids = _find_linked_req_ids(
            functional_reqs, r"\b(orders?|order\s+tracking|order\s+history|track\s+order)\b"
        )

        add_entity(
            BlueprintEntity(
                name="Product",
                purpose="Suggested catalog entity representing purchasable store items and pricing",
                key_fields=["id", "name", "slug", "description", "price", "currency", "stock_qty", "is_active"],
                source_status="suggested_from_brief" if product_req_ids else "assumption",
            )
        )
        add_entity(
            BlueprintEntity(
                name="Cart",
                purpose="Suggested shopping cart container linked to a shopper or guest session",
                key_fields=["id", "user_id", "session_id", "updated_at"],
                source_status="suggested_from_brief" if cart_req_ids else "assumption",
            )
        )
        add_entity(
            BlueprintEntity(
                name="CartItem",
                purpose="Suggested line item joining Cart and Product with selected quantity",
                key_fields=["id", "cart_id", "product_id", "quantity", "unit_price"],
                source_status="suggested_from_brief" if cart_req_ids else "assumption",
            )
        )
        add_entity(
            BlueprintEntity(
                name="Order",
                purpose="Suggested customer order entity tracking fulfillment and payment status",
                key_fields=["id", "user_id", "total_amount", "currency", "status", "shipping_address", "created_at"],
                source_status="suggested_from_brief" if (order_req_ids or checkout_req_ids) else "assumption",
            )
        )
        add_entity(
            BlueprintEntity(
                name="OrderItem",
                purpose="Suggested immutable line item capturing purchased product quantity and price snapshot",
                key_fields=["id", "order_id", "product_id", "quantity", "unit_price"],
                source_status="suggested_from_brief" if (order_req_ids or checkout_req_ids) else "assumption",
            )
        )

        add_endpoint(
            BlueprintEndpoint(
                method="GET",
                path="/api/products",
                summary="List and filter products in the storefront catalog",
                source_status="confirmed_from_requirements" if product_req_ids else "suggested_extension",
                linked_requirement_ids=product_req_ids,
            )
        )
        add_endpoint(
            BlueprintEndpoint(
                method="GET",
                path="/api/products/{product_id}",
                summary="Retrieve detailed product information and availability",
                source_status="suggested_extension",
                linked_requirement_ids=product_req_ids,
            )
        )
        add_endpoint(
            BlueprintEndpoint(
                method="GET",
                path="/api/cart",
                summary="Fetch current shopper cart and line items",
                source_status="confirmed_from_requirements" if cart_req_ids else "suggested_extension",
                linked_requirement_ids=cart_req_ids,
            )
        )
        add_endpoint(
            BlueprintEndpoint(
                method="POST",
                path="/api/cart/items",
                summary="Add or update product quantity in the shopping cart",
                source_status="confirmed_from_requirements" if cart_req_ids else "suggested_extension",
                linked_requirement_ids=cart_req_ids,
            )
        )
        add_endpoint(
            BlueprintEndpoint(
                method="POST",
                path="/api/checkout",
                summary="Validate cart totals, shipping details, and initiate checkout",
                source_status="confirmed_from_requirements" if checkout_req_ids else "suggested_extension",
                linked_requirement_ids=checkout_req_ids,
            )
        )
        add_endpoint(
            BlueprintEndpoint(
                method="GET",
                path="/api/orders",
                summary="List customer orders and current fulfillment statuses",
                source_status="confirmed_from_requirements" if order_req_ids else "suggested_extension",
                linked_requirement_ids=order_req_ids,
            )
        )
        add_endpoint(
            BlueprintEndpoint(
                method="GET",
                path="/api/orders/{order_id}",
                summary="Track order details, line items, and shipment progress",
                source_status="confirmed_from_requirements" if order_req_ids else "suggested_extension",
                linked_requirement_ids=order_req_ids,
            )
        )

        assumptions.append(
            BlueprintAssumption(
                id=f"ASM-{len(assumptions) + 1:02d}",
                category="Data Model (E-Commerce)",
                assumption="Suggested e-commerce entities (Product, Cart, CartItem, Order, OrderItem) represent an inferred schema, not explicit client-authored database specs.",
                reason="Client described storefront/shopping workflows without specifying exact table schemas.",
            )
        )

    # 3. Explicit Inventory / Warehouse / Barcode Scanning (ONLY if explicitly present!)
    has_explicit_inventory = bool(
        re.search(
            r"\b(inventory|sku|stock\s+(?:count|summary|summaries|adjust|level)|warehouse|barcode|qr\s*scan|scan(?:ning)?)\b",
            lowered,
        )
    )
    if has_explicit_inventory:
        inv_req_ids = _find_linked_req_ids(
            functional_reqs, r"\b(inventory|sku|stock|warehouse|barcode|scan(?:ning)?)\b"
        )
        has_explicit_scanning = bool(
            re.search(r"\b(barcode|qr\s*scan|scan(?:ning)?|sku\s*scan)\b", lowered)
        )
        add_entity(
            BlueprintEntity(
                name="InventoryItem",
                purpose="Suggested entity for tracked SKU items, stock counts, and warehouse updates",
                key_fields=["id", "sku", "name", "quantity", "warehouse_location", "updated_at"],
                source_status="suggested_from_brief",
            )
        )
        add_endpoint(
            BlueprintEndpoint(
                method="GET",
                path="/api/inventory",
                summary="List tracked SKU items and current stock levels",
                source_status="confirmed_from_requirements" if inv_req_ids else "suggested_extension",
                linked_requirement_ids=inv_req_ids,
            )
        )
        if has_explicit_scanning:
            scan_req_ids = _find_linked_req_ids(
                functional_reqs, r"\b(barcode|qr\s*scan|scan(?:ning)?|sku)\b"
            )
            add_endpoint(
                BlueprintEndpoint(
                    method="POST",
                    path="/api/inventory/scan",
                    summary="Record barcode or SKU scan event and update stock count",
                    source_status="confirmed_from_requirements" if scan_req_ids else "suggested_extension",
                    linked_requirement_ids=scan_req_ids,
                )
            )

    # 4. Appointments / Bookings
    if re.search(r"\b(appointment|appointments|book(?:ing)?|schedule|reschedule|technicians?)\b", lowered):
        book_req_ids = _find_linked_req_ids(
            functional_reqs, r"\b(appointment|appointments|book(?:ing)?|schedule|reschedule|technicians?)\b"
        )
        add_entity(
            BlueprintEntity(
                name="Booking",
                purpose="Suggested entity for scheduled appointment/service slots",
                key_fields=["id", "requester_id", "provider_id", "scheduled_at", "status"],
                source_status="suggested_from_brief",
            )
        )
        add_endpoint(
            BlueprintEndpoint(
                method="GET",
                path="/api/bookings",
                summary="List scheduled bookings with filters",
                source_status="confirmed_from_requirements" if book_req_ids else "suggested_extension",
                linked_requirement_ids=book_req_ids,
            )
        )
        add_endpoint(
            BlueprintEndpoint(
                method="POST",
                path="/api/bookings",
                summary="Create or reschedule a booking",
                source_status="confirmed_from_requirements" if book_req_ids else "suggested_extension",
                linked_requirement_ids=book_req_ids,
            )
        )

    # 5. Uploads / Documents (only when upload/attachments/documents are mentioned)
    if re.search(r"\b(upload|file\s+import|attachments?|documents?)\b", lowered):
        doc_req_ids = _find_linked_req_ids(
            functional_reqs, r"\b(upload|file\s+import|attachments?|documents?)\b"
        )
        add_entity(
            BlueprintEntity(
                name="Document",
                purpose="Suggested entity for uploaded files and validation metadata",
                key_fields=["id", "owner_id", "filename", "mime_type", "storage_key", "uploaded_at"],
                source_status="suggested_from_brief",
            )
        )
        add_endpoint(
            BlueprintEndpoint(
                method="POST",
                path="/api/documents/upload",
                summary="Validate, store, and index uploaded files",
                source_status="confirmed_from_requirements" if doc_req_ids else "suggested_extension",
                linked_requirement_ids=doc_req_ids,
            )
        )

    # 6. Payments / Billing
    if re.search(r"\b(payment|payments|checkout|billing|subscription|stripe|razorpay|paypal|paytm|phonepe|upi)\b", lowered):
        pay_req_ids = _find_linked_req_ids(
            functional_reqs, r"\b(payment|payments|checkout|billing|subscription|stripe|razorpay|paypal|paytm|phonepe|upi)\b"
        )
        add_entity(
            BlueprintEntity(
                name="PaymentTransaction",
                purpose="Suggested entity for payment intents, provider references, and settlement state",
                key_fields=["id", "user_id", "order_id", "amount", "currency", "provider", "provider_ref", "status"],
                source_status="suggested_from_brief" if pay_req_ids else "assumption",
            )
        )
        add_endpoint(
            BlueprintEndpoint(
                method="POST",
                path="/api/payments/process",
                summary="Create payment session and process checkout payment",
                source_status="confirmed_from_requirements" if pay_req_ids else "suggested_extension",
                linked_requirement_ids=pay_req_ids,
            )
        )
        add_endpoint(
            BlueprintEndpoint(
                method="POST",
                path="/api/payments/webhook",
                summary="Verify asynchronous payment gateway webhook events",
                source_status="assumption",
                linked_requirement_ids=[],
            )
        )

    # 7. Notifications
    if re.search(r"\b(notification|notifications|email|sms|reminder|reminders|alert|alerts|sendgrid|twilio)\b", lowered):
        add_entity(
            BlueprintEntity(
                name="NotificationLog",
                purpose="Suggested audit log of outbound notifications and delivery statuses",
                key_fields=["id", "recipient_id", "channel", "event_type", "sent_at", "status"],
                source_status="suggested_from_brief",
            )
        )

    # 8. Reporting / Analytics / Export
    if re.search(r"\b(report|reports|analytics|dashboard|export|summary|summaries|metrics)\b", lowered):
        rep_req_ids = _find_linked_req_ids(
            functional_reqs, r"\b(report|reports|analytics|dashboard|export|summary|summaries|metrics)\b"
        )
        add_endpoint(
            BlueprintEndpoint(
                method="GET",
                path="/api/reports/export",
                summary="Generate and download structured summary reports",
                source_status="confirmed_from_requirements" if rep_req_ids else "suggested_extension",
                linked_requirement_ids=rep_req_ids,
            )
        )

    if not entities:
        add_entity(
            BlueprintEntity(
                name="CoreRecord",
                purpose="[Assumption] Primary domain entity pending detailed workflow discovery",
                key_fields=["id", "title", "status", "created_at", "updated_at"],
                source_status="assumption",
            )
        )
        assumptions.append(
            BlueprintAssumption(
                id=f"ASM-{len(assumptions) + 1:02d}",
                category="Data Model",
                assumption="Assume a generic CoreRecord entity until domain entities are confirmed.",
                reason="Brief did not explicitly describe persistent business objects.",
            )
        )

    if len(endpoints) == 1:
        add_endpoint(
            BlueprintEndpoint(
                method="POST",
                path="/api/records",
                summary="[Assumption] Primary workflow submission endpoint",
                source_status="assumption",
                linked_requirement_ids=[],
            )
        )

    return entities, endpoints


def _classify_constraint_type(category: str) -> str:
    lower = category.lower()
    if "timeline" in lower:
        return "timeline"
    if "budget" in lower:
        return "budget"
    if "platform" in lower or "deployment" in lower:
        return "platform"
    if "performance" in lower or "scale" in lower:
        return "scale"
    if "security" in lower:
        return "security"
    return "general"


def _assign_question_stage(question_text: str, category: str) -> str:
    text = f"{category} {question_text}".lower()
    if any(k in text for k in ("payment", "gateway", "notification", "integrat", "webhook")):
        return "Integration"
    if any(k in text for k in ("auth", "authenticate", "database", "storage", "role", "permission", "platform", "tech stack")):
        return "Architecture"
    if any(k in text for k in ("acceptance", "kpi", "concurrent", "scale", "performance", "uptime", "sla")):
        return "Testing"
    if any(k in text for k in ("hosting", "deploy", "launch", "delivery date", "milestone", "budget")):
        return "Deployment"
    return "Discovery"


def _build_roadmap(
    *,
    analysis: BriefAnalysisResponse,
    architecture: list[BlueprintArchitectureLayer],
    in_scope: list[BlueprintFeature],
    delivery_constraints: list[BlueprintConstraint],
    entities: list[BlueprintEntity],
    endpoints: list[BlueprintEndpoint],
) -> list[BlueprintPhase]:
    stage_unresolved: dict[str, list[str]] = {
        "Discovery": [],
        "Architecture": [],
        "Implementation": [],
        "Integration": [],
        "Testing": [],
        "Deployment": [],
    }
    for q in analysis.clarification_questions:
        owner_stage = _assign_question_stage(q.question, q.category)
        stage_unresolved[owner_stage].append(f"{q.id}: {q.question}")

    phases: list[BlueprintPhase] = []

    # Stage 1: Discovery
    discovery_deliverables: list[str] = []
    if analysis.clarification_questions:
        discovery_deliverables.append(
            f"Resolve {len(analysis.clarification_questions)} open clarification question(s) with client stakeholders"
        )
    if analysis.risks:
        discovery_deliverables.append(
            f"Review and mitigate {len(analysis.risks)} flagged risk/conflict item(s) ({', '.join(r.id for r in analysis.risks[:4])})"
        )
    if not discovery_deliverables:
        discovery_deliverables.append("Confirm final scope sign-off and lock MVP acceptance criteria with stakeholder")

    phases.append(
        BlueprintPhase(
            phase="Phase 1: Discovery & Scope Alignment",
            stage="Discovery",
            focus="Resolve ambiguities, validate assumptions, and lock MVP sign-off criteria",
            deliverables=discovery_deliverables,
            linked_requirement_ids=[u.id for u in analysis.unclear_requirements[:4]] + [m.id for m in analysis.missing_requirements[:3]],
            dependencies=["Stakeholder availability for discovery sign-off"],
            unresolved_decisions=stage_unresolved["Discovery"],
        )
    )

    # Stage 2: Architecture
    arch_req_ids = [
        c.source_id
        for c in delivery_constraints
        if c.constraint_type in {"platform", "security", "scale"}
    ]
    phases.append(
        BlueprintPhase(
            phase="Phase 2: System Architecture & Schema Design",
            stage="Architecture",
            focus="Define repository structure, stack boundaries, auth model, and database schema",
            deliverables=[
                f"Provision {architecture[0].recommendation} and {architecture[1].recommendation}",
                f"Design schema migrations for {', '.join(e.name for e in entities[:5])}",
                f"Configure {architecture[3].recommendation}",
            ],
            linked_requirement_ids=arch_req_ids,
            dependencies=["Phase 1 Discovery & Scope Alignment"],
            unresolved_decisions=stage_unresolved["Architecture"],
        )
    )

    # Stage 3: Implementation (strictly functional requirements, NEVER deadlines/budgets!)
    impl_reqs = [
        f for f in in_scope
        if f.category not in {"Integrations & APIs", "Notifications & Messaging"}
    ] or in_scope
    impl_deliverables = [
        f"Implement [{feat.source_id}] ({feat.category}): {feat.title}"
        for feat in impl_reqs[:5]
    ]
    if not impl_deliverables:
        impl_deliverables = ["Implement core functional MVP workflows once confirmed in Discovery"]

    phases.append(
        BlueprintPhase(
            phase="Phase 3: Core Feature Implementation",
            stage="Implementation",
            focus="Build confirmed functional user workflows and core REST endpoints",
            deliverables=impl_deliverables,
            linked_requirement_ids=[feat.source_id for feat in impl_reqs],
            dependencies=["Phase 2 System Architecture & Schema Design"],
            unresolved_decisions=stage_unresolved["Implementation"],
        )
    )

    # Stage 4: Integration
    integration_reqs = [
        f for f in in_scope
        if f.category in {"Integrations & APIs", "Notifications & Messaging"}
    ]
    int_deliverables = [
        f"Integrate [{feat.source_id}]: {feat.title}"
        for feat in integration_reqs
    ]
    if not int_deliverables:
        int_deliverables = [
            f"Connect frontend client to {len(endpoints)} REST API endpoints and external services if confirmed"
        ]
    else:
        int_deliverables.append("Add webhook signature verification, retry handling, and sandbox testing")

    phases.append(
        BlueprintPhase(
            phase="Phase 4: External Integrations & End-to-End Wiring",
            stage="Integration",
            focus="Connect payment gateways, notification providers, and client-server data flows",
            deliverables=int_deliverables,
            linked_requirement_ids=[feat.source_id for feat in integration_reqs],
            dependencies=["Phase 3 Core Feature Implementation"],
            unresolved_decisions=stage_unresolved["Integration"],
        )
    )

    # Stage 5: Testing
    phases.append(
        BlueprintPhase(
            phase="Phase 5: Automated Testing & QA Verification",
            stage="Testing",
            focus="Validate API contracts, role permissions, error paths, and UAT acceptance",
            deliverables=[
                "Write unit and integration tests covering confirmed functional workflows and edge cases",
                "Run security checks (input validation, auth boundaries, upload limits) and cross-device UI QA",
                "Complete stakeholder UAT sign-off against defined acceptance criteria",
            ],
            linked_requirement_ids=[feat.source_id for feat in in_scope[:4]],
            dependencies=["Phase 4 External Integrations & End-to-End Wiring"],
            unresolved_decisions=stage_unresolved["Testing"],
        )
    )

    # Stage 6: Deployment
    deadlines = analysis.summary.extracted_facts.deadlines
    budgets = analysis.summary.extracted_facts.budgets
    target_note = f" within target delivery window ({', '.join(deadlines)})" if deadlines else ""
    budget_note = f" and budget envelope ({', '.join(budgets)})" if budgets else ""
    phases.append(
        BlueprintPhase(
            phase="Phase 6: Production Deployment & Handoff",
            stage="Deployment",
            focus="Provision production environment, observability, and release handoff",
            deliverables=[
                f"Deploy to {architecture[4].recommendation}{target_note}{budget_note}",
                "Configure automated backups, health checks (/api/health), and environment secrets",
                "Deliver runbook, API documentation, and post-launch monitoring checklist",
            ],
            linked_requirement_ids=[
                c.source_id
                for c in delivery_constraints
                if c.constraint_type in {"timeline", "budget", "platform"}
            ],
            dependencies=["Phase 5 Automated Testing & QA Verification"],
            unresolved_decisions=stage_unresolved["Deployment"],
        )
    )

    return phases


def _build_blueprint_markdown(bp: ProjectBlueprintResponse) -> str:
    lines = [
        f"# Project Blueprint: {bp.project_name}",
        "",
        f"- **Blueprint ID:** {bp.blueprint_id}",
        f"- **Based On Analysis:** {bp.based_on_analysis_id}",
        f"- **Client:** {bp.client_name or 'Not specified'}",
        f"- **Readiness:** {bp.readiness_score}/100 ({bp.readiness_status})",
        f"- **Generated At:** {bp.generated_at}",
        "",
        "## Executive Summary",
        bp.executive_summary,
        "",
        "## Extracted Client Facts",
        f"- **Budgets:** {', '.join(bp.extracted_facts.budgets) or 'Not specified'}",
        f"- **Deadlines:** {', '.join(bp.extracted_facts.deadlines) or 'Not specified'}",
        f"- **Platforms:** {', '.join(bp.extracted_facts.platforms) or 'Not specified'}",
        f"- **Payment Providers:** {', '.join(bp.extracted_facts.payment_providers) or 'Not specified'}",
        f"- **User Volume / SLA:** {', '.join(bp.extracted_facts.user_volumes) or 'Not specified'}",
        "",
        "## Recommended Architecture",
    ]
    for layer in bp.architecture:
        tag = "Client Confirmed" if layer.source_status == "confirmed_by_client" else "Explicit Assumption"
        lines.append(f"- **{layer.layer}:** {layer.recommendation} _[{tag}]_ — {layer.rationale}")

    lines.extend(["", f"## MVP Functional Features ({len(bp.in_scope_features)})"])
    if bp.in_scope_features:
        for feat in bp.in_scope_features:
            lines.append(f"- **[{feat.source_id}] ({feat.category})** {feat.original_text or feat.title}")
    else:
        lines.append("- _No confirmed functional MVP features locked yet._")

    lines.extend(["", f"## Delivery & Resource Constraints ({len(bp.delivery_constraints)})"])
    if bp.delivery_constraints:
        for con in bp.delivery_constraints:
            lines.append(f"- **[{con.source_id}] ({con.category})** {con.text}")
    else:
        lines.append("- _No explicit timeline, budget, or hosting constraints confirmed._")

    if bp.pending_clarification_items:
        lines.extend(["", f"## Pending Client Clarification ({len(bp.pending_clarification_items)})"])
        for item in bp.pending_clarification_items:
            lines.append(f"- **[{item.source_id}] ({item.category})** {item.title}")

    lines.extend(["", "## Suggested Data Entities (Inferred / Assumed — Not Client-Confirmed)"])
    for ent in bp.data_entities:
        label = "Suggested from brief" if ent.source_status == "suggested_from_brief" else "Assumption"
        lines.append(f"- **{ent.name}** _[{label}]_: {ent.purpose} — fields: `{', '.join(ent.key_fields)}`")

    lines.extend(["", "## API Endpoints"])
    for ep in bp.suggested_endpoints:
        linked = f" (linked: {', '.join(ep.linked_requirement_ids)})" if ep.linked_requirement_ids else ""
        lines.append(f"- `{ep.method} {ep.path}` — {ep.summary} _[{ep.source_status.replace('_', ' ')}]_{linked}")

    lines.extend(["", "## 6-Stage Delivery Roadmap"])
    for phase in bp.delivery_roadmap:
        lines.append(f"### {phase.phase} — {phase.focus}")
        if phase.dependencies:
            lines.append(f"- **Dependencies:** {'; '.join(phase.dependencies)}")
        if phase.linked_requirement_ids:
            lines.append(f"- **Linked Requirements:** {', '.join(phase.linked_requirement_ids)}")
        for d in phase.deliverables:
            lines.append(f"- {d}")
        if phase.unresolved_decisions:
            lines.append(f"- **Unresolved Decisions:** {'; '.join(phase.unresolved_decisions)}")

    lines.extend(["", f"## Explicit Assumptions ({len(bp.explicit_assumptions)})"])
    if bp.explicit_assumptions:
        for asm in bp.explicit_assumptions:
            lines.append(f"- **{asm.id} ({asm.category}):** {asm.assumption} _(Reason: {asm.reason})_")
    else:
        lines.append("- _All major architectural choices were explicitly confirmed by the client._")

    lines.append("")
    return "\n".join(lines)


def generate_project_blueprint(
    analysis: BriefAnalysisResponse,
    original_brief_text: str,
) -> ProjectBlueprintResponse:
    """Synthesize a structured engineering blueprint from analyzed brief data and explicit assumptions."""
    combined_text = "\n".join(
        [
            original_brief_text,
            *(c.description for c in analysis.confirmed_requirements),
            *(r.answer for r in analysis.resolved_clarifications if r.resolution_status == "resolved"),
        ]
    )

    functional_reqs = [
        req for req in analysis.confirmed_requirements if req.requirement_kind == "functional"
    ]
    constraint_reqs = [
        req for req in analysis.confirmed_requirements if req.requirement_kind == "constraint"
    ]

    assumptions: list[BlueprintAssumption] = []
    architecture = _build_architecture(
        combined_text,
        analysis.summary.extracted_facts.platforms,
        assumptions,
    )
    entities, endpoints = _infer_entities_and_endpoints(combined_text, functional_reqs, assumptions)

    in_scope = [
        BlueprintFeature(
            source_id=req.id,
            title=req.title,
            category=req.category,
            original_text=req.description,
            priority="mvp_core",
        )
        for req in functional_reqs
    ]

    delivery_constraints = [
        BlueprintConstraint(
            source_id=req.id,
            category=req.category,
            constraint_type=_classify_constraint_type(req.category),
            text=req.description,
        )
        for req in constraint_reqs
    ]

    # FIX 4: Keep pending clarification items 1-to-1 with active clarification_questions
    pending_items: list[BlueprintFeature] = [
        BlueprintFeature(
            source_id=q.id,
            title=q.question,
            category=q.category,
            original_text=f"Linked to {q.related_item_id} ({q.priority} priority)",
            priority="pending_clarification",
        )
        for q in analysis.clarification_questions
    ]

    missing_titles = {m.title for m in analysis.missing_requirements}
    if "Timeline & Delivery Milestones" in missing_titles:
        assumptions.append(
            BlueprintAssumption(
                id=f"ASM-{len(assumptions) + 1:02d}",
                category="Timeline & Milestones",
                assumption="Assume a standard 4–6 week phased MVP delivery cadence pending stakeholder date confirmation.",
                reason="Timeline & Delivery Milestones were missing from the brief.",
            )
        )
    if "Expected Scale & Performance Targets" in missing_titles and not analysis.summary.extracted_facts.user_volumes:
        assumptions.append(
            BlueprintAssumption(
                id=f"ASM-{len(assumptions) + 1:02d}",
                category="Scale & Performance",
                assumption="Assume initial launch scale under 1,000 daily active users without multi-region clustering.",
                reason="Expected Scale & Performance Targets were omitted.",
            )
        )
    elif analysis.summary.extracted_facts.user_volumes and any(
        "concurrent" in q.question.lower() for q in analysis.clarification_questions
    ):
        assumptions.append(
            BlueprintAssumption(
                id=f"ASM-{len(assumptions) + 1:02d}",
                category="Scale & Concurrency",
                assumption=f"Assume modest peak concurrency derived from supplied volume ({', '.join(analysis.summary.extracted_facts.user_volumes)}) pending explicit peak concurrent-user confirmation.",
                reason="Daily/launch user volume was provided without peak concurrent-user targets.",
            )
        )

    roadmap = _build_roadmap(
        analysis=analysis,
        architecture=architecture,
        in_scope=in_scope,
        delivery_constraints=delivery_constraints,
        entities=entities,
        endpoints=endpoints,
    )

    confirmed_layers = sum(1 for layer in architecture if layer.source_status == "confirmed_by_client")
    executive_summary = (
        f"Blueprint for '{analysis.project_name}' derived from {len(in_scope)} confirmed functional requirement(s) "
        f"and {len(delivery_constraints)} delivery constraint(s) at {analysis.summary.readiness_score}/100 "
        f"readiness ({analysis.summary.readiness_status}). {confirmed_layers}/{len(architecture)} architecture layers "
        f"were confirmed by the client; {len(assumptions)} explicit assumption(s) and {len(pending_items)} pending item(s) "
        f"require confirmation."
    )

    preliminary = ProjectBlueprintResponse(
        blueprint_id=f"BP-{uuid.uuid4().hex[:8].upper()}",
        based_on_analysis_id=analysis.analysis_id,
        project_name=analysis.project_name,
        client_name=analysis.client_name,
        generated_at=datetime.now(timezone.utc).isoformat(),
        readiness_score=analysis.summary.readiness_score,
        readiness_status=analysis.summary.readiness_status,
        executive_summary=executive_summary,
        architecture=architecture,
        in_scope_features=in_scope,
        delivery_constraints=delivery_constraints,
        extracted_facts=analysis.summary.extracted_facts,
        pending_clarification_items=pending_items,
        data_entities=entities,
        suggested_endpoints=endpoints,
        delivery_roadmap=roadmap,
        explicit_assumptions=assumptions,
        blueprint_markdown="",
    )
    return preliminary.model_copy(
        update={"blueprint_markdown": _build_blueprint_markdown(preliminary)}
    )
