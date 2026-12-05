"""Tests for Phase C: Automated Project Blueprint Generator."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_blueprint_reflects_confirmed_stack_and_explicit_assumptions() -> None:
    analyzed = client.post(
        "/api/analyze",
        json={
            "project_name": "MedSync Portal",
            "client_name": "MedSync Group",
            "brief_text": (
                "Build a React and FastAPI web portal for patients and doctors with Google OAuth. "
                "Store appointment records in PostgreSQL and send reminders via SendGrid. "
                "Patients must book and reschedule appointments."
            ),
        },
    ).json()

    bp_resp = client.post("/api/blueprint", json={"analysis_id": analyzed["analysis_id"]})
    assert bp_resp.status_code == 200
    bp = bp_resp.json()

    assert bp["based_on_analysis_id"] == analyzed["analysis_id"]
    assert bp["project_name"] == "MedSync Portal"
    assert bp["readiness_score"] == analyzed["summary"]["readiness_score"]

    arch_by_layer = {item["layer"]: item for item in bp["architecture"]}
    assert arch_by_layer["Frontend / Client"]["source_status"] == "confirmed_by_client"
    assert "React" in arch_by_layer["Frontend / Client"]["recommendation"]
    assert arch_by_layer["Backend API"]["source_status"] == "confirmed_by_client"
    assert "FastAPI" in arch_by_layer["Backend API"]["recommendation"]
    assert arch_by_layer["Hosting & Deployment"]["source_status"] == "assumption"
    assert "[Assumption]" in arch_by_layer["Hosting & Deployment"]["recommendation"]

    assert any(a["category"] == "Hosting & Deployment" for a in bp["explicit_assumptions"])
    assert any(e["name"] == "Booking" for e in bp["data_entities"])
    assert any("/api/bookings" in ep["path"] for ep in bp["suggested_endpoints"])
    assert "# Project Blueprint: MedSync Portal" in bp["blueprint_markdown"]


def test_blueprint_updates_after_clarification_answers() -> None:
    initial = client.post(
        "/api/analyze",
        json={
            "project_name": "Warehouse Tracker",
            "brief_text": "Build an internal inventory tracking tool for warehouse staff to scan SKU numbers.",
        },
    ).json()

    bp_before = client.post("/api/blueprint", json={"analysis_id": initial["analysis_id"]}).json()
    arch_before = {a["layer"]: a for a in bp_before["architecture"]}
    assert arch_before["Hosting & Deployment"]["source_status"] == "assumption"

    # Answer hosting/tech & timeline questions in Phase A
    answers = []
    for q in initial["clarification_questions"]:
        if "tech stack" in q["question"].lower() or "hosting" in q["question"].lower():
            answers.append({"question_id": q["id"], "answer": "Use React frontend, FastAPI backend, PostgreSQL, and deploy on AWS."})
        elif "delivery date" in q["question"].lower() or "timeline" in q["question"].lower():
            answers.append({"question_id": q["id"], "answer": "Launch MVP in 6 weeks."})

    assert len(answers) == 2
    client.post("/api/clarify", json={"analysis_id": initial["analysis_id"], "answers": answers})

    bp_after = client.post("/api/blueprint", json={"analysis_id": initial["analysis_id"]}).json()
    arch_after = {a["layer"]: a for a in bp_after["architecture"]}
    assert arch_after["Frontend / Client"]["source_status"] == "confirmed_by_client"
    assert arch_after["Hosting & Deployment"]["source_status"] == "confirmed_by_client"
    assert "AWS" in arch_after["Hosting & Deployment"]["recommendation"]
    assert len(bp_after["explicit_assumptions"]) < len(bp_before["explicit_assumptions"])


def test_blueprint_fallback_from_text_and_validation_error() -> None:
    ok_resp = client.post(
        "/api/blueprint",
        json={
            "project_name": "Stateless Blueprint Test",
            "brief_text": "Build a React dashboard for invoice uploads and weekly CSV reports.",
        },
    )
    assert ok_resp.status_code == 200
    assert ok_resp.json()["project_name"] == "Stateless Blueprint Test"

    err_resp = client.post("/api/blueprint", json={"analysis_id": "BR-NONE"})
    assert err_resp.status_code == 422
    assert err_resp.json()["code"] == "BLUEPRINT_INPUT_REQUIRED"


def test_ecommerce_brief_with_rupee_budget_and_30_day_deadline() -> None:
    brief_text = (
        "Build a responsive web e-commerce storefront using React and FastAPI with PostgreSQL.\n"
        "- Customers must browse the product catalog, add items to cart, checkout with Razorpay, and track orders.\n"
        "- Users must register and log in using email/password.\n"
        "- Expected launch traffic is 500 daily shoppers.\n"
        "- Budget is ₹50,000 and deadline is 30 days."
    )
    analyzed_resp = client.post(
        "/api/analyze",
        json={"project_name": "DesiCraft Store", "brief_text": brief_text},
    )
    assert analyzed_resp.status_code == 200
    analyzed = analyzed_resp.json()

    facts = analyzed["summary"]["extracted_facts"]
    assert "₹50,000" in facts["budgets"]
    assert any("30 days" in d for d in facts["deadlines"])
    assert any("razorpay" in p.lower() for p in facts["payment_providers"])
    assert any("500" in v for v in facts["user_volumes"])

    missing_titles = {m["title"] for m in analyzed["missing_requirements"]}
    assert "Budget & Resource Constraints" not in missing_titles
    assert "Timeline & Delivery Milestones" not in missing_titles

    confirmed = analyzed["confirmed_requirements"]
    timeline_items = [c for c in confirmed if c["category"] == "Timeline & Milestones"]
    budget_items = [c for c in confirmed if c["category"] == "Budget & Resource Constraints"]
    assert len(timeline_items) == 1 and timeline_items[0]["requirement_kind"] == "constraint"
    assert "30 days" in timeline_items[0]["evidence"]
    assert len(budget_items) == 1 and budget_items[0]["requirement_kind"] == "constraint"
    assert "₹50,000" in budget_items[0]["evidence"]

    bp = client.post("/api/blueprint", json={"analysis_id": analyzed["analysis_id"]}).json()

    # Functional requirements separated cleanly from delivery constraints
    mvp_categories = {f["category"] for f in bp["in_scope_features"]}
    assert "Timeline & Milestones" not in mvp_categories
    assert "Budget & Resource Constraints" not in mvp_categories
    assert not any("30 days" in f["title"].lower() for f in bp["in_scope_features"])
    assert any(c["constraint_type"] == "timeline" and "30 days" in c["text"] for c in bp["delivery_constraints"])
    assert any(c["constraint_type"] == "budget" and "₹50,000" in c["text"] for c in bp["delivery_constraints"])

    # Domain-aware e-commerce entities, explicitly marked as suggested/assumed (never client-confirmed)
    entity_names = {e["name"] for e in bp["data_entities"]}
    for expected_entity in ("Product", "Cart", "CartItem", "Order", "OrderItem", "User", "PaymentTransaction"):
        assert expected_entity in entity_names
    assert "InventoryItem" not in entity_names
    assert all(e["source_status"] in {"suggested_from_brief", "assumption"} for e in bp["data_entities"])

    # E-commerce endpoints present; NO hallucinated barcode/inventory scan endpoints
    ep_paths = {ep["path"] for ep in bp["suggested_endpoints"]}
    for expected_path in (
        "/api/products",
        "/api/products/{product_id}",
        "/api/cart",
        "/api/cart/items",
        "/api/checkout",
        "/api/payments/process",
        "/api/orders",
        "/api/orders/{order_id}",
    ):
        assert expected_path in ep_paths
    assert "/api/inventory/scan" not in ep_paths
    assert "/api/inventory" not in ep_paths
    statuses = {ep["source_status"] for ep in bp["suggested_endpoints"]}
    assert "confirmed_from_requirements" in statuses
    assert "suggested_extension" in statuses

    # 6-stage roadmap separating Discovery, Architecture, Implementation, Integration, Testing, Deployment
    stages = [p["stage"] for p in bp["delivery_roadmap"]]
    assert stages == ["Discovery", "Architecture", "Implementation", "Integration", "Testing", "Deployment"]
    impl_phase = next(p for p in bp["delivery_roadmap"] if p["stage"] == "Implementation")
    assert all("30 days" not in d.lower() and "₹50,000" not in d.lower() for d in impl_phase["deliverables"])
    assert len(impl_phase["linked_requirement_ids"]) >= 1
    assert len(impl_phase["dependencies"]) >= 1


def test_brief_with_no_specified_budget_marks_budget_missing() -> None:
    analyzed = client.post(
        "/api/analyze",
        json={
            "project_name": "No Budget Store",
            "brief_text": "Build an online store with product catalog, shopping cart, and order tracking in React.",
        },
    ).json()
    assert analyzed["summary"]["extracted_facts"]["budgets"] == []
    missing_titles = {m["title"] for m in analyzed["missing_requirements"]}
    assert "Budget & Resource Constraints" in missing_titles


def test_explicit_barcode_scanning_vs_without_barcode_scanning() -> None:
    with_scan = client.post(
        "/api/analyze",
        json={
            "project_name": "Scanner Warehouse",
            "brief_text": "Build an inventory app where warehouse staff use barcode scanning to update SKU stock levels.",
        },
    ).json()
    bp_scan = client.post("/api/blueprint", json={"analysis_id": with_scan["analysis_id"]}).json()
    assert any(e["name"] == "InventoryItem" for e in bp_scan["data_entities"])
    assert any(ep["path"] == "/api/inventory/scan" for ep in bp_scan["suggested_endpoints"])

    without_scan = client.post(
        "/api/analyze",
        json={
            "project_name": "Stock Dashboard Only",
            "brief_text": "Build an internal inventory dashboard to view monthly stock summaries in PostgreSQL.",
        },
    ).json()
    bp_no_scan = client.post("/api/blueprint", json={"analysis_id": without_scan["analysis_id"]}).json()
    assert any(e["name"] == "InventoryItem" for e in bp_no_scan["data_entities"])
    assert not any(ep["path"] == "/api/inventory/scan" for ep in bp_no_scan["suggested_endpoints"])


def test_non_ecommerce_brief_does_not_generate_ecommerce_entities() -> None:
    analyzed = client.post(
        "/api/analyze",
        json={
            "project_name": "Clinic Booking System",
            "brief_text": (
                "Build a React and FastAPI portal for patients to book doctor appointments, "
                "upload medical PDF reports, and receive email reminders."
            ),
        },
    ).json()
    bp = client.post("/api/blueprint", json={"analysis_id": analyzed["analysis_id"]}).json()
    entity_names = {e["name"] for e in bp["data_entities"]}
    for ecom_entity in ("Product", "Cart", "CartItem", "Order", "OrderItem"):
        assert ecom_entity not in entity_names
    assert "Booking" in entity_names
    assert "Document" in entity_names


def test_fix1_500_daily_shoppers_extraction_and_concurrent_user_question() -> None:
    brief = (
        "Build a responsive web e-commerce storefront in React and FastAPI for customers to browse products and order online.\n"
        "We expect approximately 500 daily shoppers at launch."
    )
    analyzed = client.post("/api/analyze", json={"project_name": "ShopScale", "brief_text": brief}).json()

    facts = analyzed["summary"]["extracted_facts"]
    assert "500 daily shoppers" in facts["user_volumes"]
    assert "Expected Scale & Performance Targets" in analyzed["summary"]["covered_dimensions"]
    assert not any(m["title"] == "Expected Scale & Performance Targets" for m in analyzed["missing_requirements"])

    # Does not ask to repeat total launch traffic; asks a separate concurrent-user question
    q_texts = [q["question"].lower() for q in analyzed["clarification_questions"]]
    assert not any("how many total and concurrent users" in qt for qt in q_texts)
    concurrent_qs = [q for q in analyzed["clarification_questions"] if "concurrent" in q["question"].lower()]
    assert len(concurrent_qs) == 1
    assert "500 daily shoppers" in concurrent_qs[0]["question"]

    # When concurrent users ARE already provided, no extra concurrent-user question is added
    with_concurrent = client.post(
        "/api/analyze",
        json={
            "brief_text": (
                "Build a React web e-commerce store. We expect approximately 500 daily shoppers at launch "
                "and peak 80 concurrent users."
            )
        },
    ).json()
    assert not any("peak concurrent-user" in u["title"].lower() for u in with_concurrent["unclear_requirements"])


def test_fix2_separate_budget_and_deadline_no_duplicate_constraints() -> None:
    brief = (
        "Build an e-commerce web portal with product catalog, shopping cart, and Razorpay checkout.\n"
        "The project must be completed within 30 days with a total development budget of ₹50,000."
    )
    analyzed = client.post("/api/analyze", json={"project_name": "SplitTest", "brief_text": brief}).json()
    confirmed = analyzed["confirmed_requirements"]

    req_ids = [c["id"] for c in confirmed]
    assert len(req_ids) == len(set(req_ids))

    timeline_reqs = [c for c in confirmed if c["category"] == "Timeline & Milestones"]
    budget_reqs = [c for c in confirmed if c["category"] == "Budget & Resource Constraints"]
    assert len(timeline_reqs) == 1
    assert len(budget_reqs) == 1
    assert timeline_reqs[0]["id"] != budget_reqs[0]["id"]
    assert timeline_reqs[0]["description"] != budget_reqs[0]["description"]
    assert "30 days" in timeline_reqs[0]["description"]
    assert "₹50,000" in budget_reqs[0]["description"]
    assert "within 30 days" in timeline_reqs[0]["evidence"]
    assert "₹50,000" in budget_reqs[0]["evidence"]

    bp = client.post("/api/blueprint", json={"analysis_id": analyzed["analysis_id"]}).json()
    constraints = bp["delivery_constraints"]
    constraint_texts = [c["text"] for c in constraints]
    assert len(constraint_texts) == len(set(constraint_texts))
    assert any(c["constraint_type"] == "timeline" and "30 days" in c["text"] for c in constraints)
    assert any(c["constraint_type"] == "budget" and "₹50,000" in c["text"] for c in constraints)
    assert not any(f["category"] in {"Timeline & Milestones", "Budget & Resource Constraints"} for f in bp["in_scope_features"])


def test_fix3_platform_extraction_desktop_mobile_web_without_native_invention() -> None:
    brief = (
        "Build an online store with product catalog and shopping cart.\n"
        "The application should support responsive web browsers on desktop and mobile."
    )
    analyzed = client.post("/api/analyze", json={"project_name": "WebStore", "brief_text": brief}).json()

    platforms = analyzed["summary"]["extracted_facts"]["platforms"]
    assert "Responsive web" in platforms
    assert "Desktop" in platforms
    assert "Mobile browser" in platforms
    assert "iOS" not in platforms
    assert "Android" not in platforms

    bp = client.post("/api/blueprint", json={"analysis_id": analyzed["analysis_id"]}).json()
    fe_layer = next(l for l in bp["architecture"] if l["layer"] == "Frontend / Client")
    assert fe_layer["source_status"] == "confirmed_by_client"
    assert "Responsive web" in fe_layer["recommendation"]
    assert "Desktop" in fe_layer["recommendation"]
    assert "Mobile browser" in fe_layer["recommendation"]
    assert "ios" not in fe_layer["recommendation"].lower()
    assert "android" not in fe_layer["recommendation"].lower()


def test_fix4_clarification_counts_consistency_and_reanalysis() -> None:
    brief = (
        "Build an e-commerce store with product catalog, cart, checkout, and order tracking.\n"
        "The application should support responsive web browsers on desktop and mobile.\n"
        "We expect approximately 500 daily shoppers at launch.\n"
        "The project must be completed within 30 days with a total development budget of ₹50,000."
    )
    initial = client.post("/api/analyze", json={"project_name": "DesiShop", "brief_text": brief}).json()
    bp_before = client.post("/api/blueprint", json={"analysis_id": initial["analysis_id"]}).json()

    # Exact consistency before clarification
    open_qs_before = initial["clarification_questions"]
    assert len(bp_before["pending_clarification_items"]) == len(open_qs_before)

    roadmap_unresolved_before = [
        item for phase in bp_before["delivery_roadmap"] for item in phase["unresolved_decisions"]
    ]
    assert len(roadmap_unresolved_before) == len(open_qs_before)
    assert len(roadmap_unresolved_before) == len(set(roadmap_unresolved_before))

    # Answer the concurrent-user question and payment question (if present)
    answers = []
    for q in open_qs_before:
        ql = q["question"].lower()
        if "concurrent" in ql:
            answers.append({"question_id": q["id"], "answer": "Peak 100 concurrent shoppers during flash sales."})
        elif "payment" in ql:
            answers.append({"question_id": q["id"], "answer": "Use Razorpay for INR UPI and card payments."})
    assert len(answers) >= 1

    updated = client.post(
        "/api/clarify",
        json={"analysis_id": initial["analysis_id"], "answers": answers},
    ).json()
    assert updated["summary"]["question_count"] == len(open_qs_before) - len(answers)

    bp_after = client.post("/api/blueprint", json={"analysis_id": initial["analysis_id"]}).json()
    open_qs_after = updated["clarification_questions"]
    roadmap_unresolved_after = [
        item for phase in bp_after["delivery_roadmap"] for item in phase["unresolved_decisions"]
    ]

    assert len(bp_after["pending_clarification_items"]) == len(open_qs_after)
    assert len(roadmap_unresolved_after) == len(open_qs_after)
    assert len(roadmap_unresolved_after) == len(set(roadmap_unresolved_after))
    # Answered questions no longer appear anywhere in pending or roadmap unresolved lists
    assert not any("100 concurrent" in u.lower() for u in roadmap_unresolved_after)
    if any("razorpay" in a["answer"].lower() for a in answers):
        assert not any("which payment gateway" in u.lower() for u in roadmap_unresolved_after)
