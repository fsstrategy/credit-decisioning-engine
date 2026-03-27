"""
API Routes for the Credit Decisioning Engine.

Endpoints for submitting loan applications, retrieving credit profiles,
viewing rate sheets, and looking up dealer information.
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
