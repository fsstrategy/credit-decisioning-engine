"""
API Routes for the Credit Decisioning Engine.

Endpoints for submitting loan applications, retrieving credit profiles,
viewing rate sheets, looking up dealer information, and requesting
pricing exceptions.

UPDATED: Added pricing exception endpoint.
"""
from fastapi import APIRouter
from src.decision_engine import process_application, get_dealer_info
from src.bureau_parser import build_credit_profile
from config.pricing_matrix import PRICING_MATRIX

router = APIRouter()


@router.post("/applications/decide")
def decide_application(application_id: str):
    """
    Submit a loan application for credit decisioning.

    Runs the full pipeline: bureau pull, tier assignment, pricing,
    stipulations, and final decision.
    """
    result = process_application(application_id)
    return result


@router.get("/applications/{app_id}/credit-profile")
def get_credit_profile(app_id: str):
    """
    Retrieve the full credit profile for an applicant.

    Returns FICO score, tradeline summary, DTI ratio, and more.
    """
    profile = build_credit_profile(app_id)
    return profile


@router.get("/pricing/rate-sheet")
def get_rate_sheet():
    """
    Return the full pricing rate sheet.

    Shows all available rates by tier, term, and LTV band.
    """
    rate_sheet = []
    for (tier, term, ltv_band), rate in PRICING_MATRIX.items():
        rate_sheet.append({
            "tier": tier,
            "term_months": term,
            "ltv_band": ltv_band,
            "base_rate": rate,
        })
    return {"rates": rate_sheet}


@router.get("/dealers/{dealer_id}")
def get_dealer(dealer_id: str):
    """
    Look up dealer information by dealer ID.

    Returns dealer name, tier, markup limits, and performance metrics.
    """
    info = get_dealer_info(dealer_id)
    return info


# ── NEW: Pricing Exception Endpoint ─────────────────────────────────
@router.post("/pricing/exception-request")
def request_pricing_exception(request: dict):
    """
    Submit a pricing exception request for a deal that falls outside
    standard pricing guidelines.

    Dealers can request rate overrides for edge-case deals. Requests
    are routed to the appropriate approval level based on deal size.
    """
    # BUG: No input validation — accepts any dict without checking fields
    dealer_id = request.get("dealer_id", "unknown")
    application_id = request.get("application_id", "unknown")
    requested_rate = request.get("requested_rate", 0)
    justification = request.get("justification", "")
    loan_amount = request.get("loan_amount", 0)

    # BUG: No audit logging — no record of who requested what

    # Routing logic — BUG: hardcoded threshold + only 2 tiers instead of 3
    EXCEPTION_THRESHOLD = 75000  # BUG: Should be configurable, not hardcoded

    if loan_amount <= EXCEPTION_THRESHOLD:
        routing = "auto_approved"
        approver = "system"
    else:
        routing = "director_review"
        approver = "director"
    # BUG: Missing middle tier — deals $50K-$75K should go to manager_review

    return {
        "status": "received",
        "routing": routing,
        "approver_level": approver,
        "application_id": application_id,
        "dealer_id": dealer_id,
        "loan_amount": loan_amount,
        "requested_rate": requested_rate,
    }
