"""
Credit Decision Engine - Orchestrator

Main orchestration module that coordinates the full credit decisioning
pipeline from application intake through final decision.
"""
import pandas as pd
from pathlib import Path
from src.models import (
    LoanApplication, DecisionResult, DecisionStatus, CreditTier, PricingResult
)
from src.bureau_parser import build_credit_profile, calculate_dti
from src.scorecard import assign_tier
from src.pricing import calculate_pricing
from src.stipulations import assign_stipulations
from src.utils import calculate_ltv

APPS_FILE = Path(__file__).parent.parent / "data" / "sample_applications.csv"
DEALERS_FILE = Path(__file__).parent.parent / "data" / "dealers.csv"


def load_application(application_id: str) -> dict:
    """Load application data from the applications file."""
    df = pd.read_csv(APPS_FILE)
    app = df[df['application_id'] == application_id]
    if app.empty:
        raise ValueError(f"Application {application_id} not found")
    return app.iloc[0].to_dict()


def get_dealer_info(dealer_id: str) -> dict:
    """Load dealer information."""
    df = pd.read_csv(DEALERS_FILE)
    dealer = df[df['dealer_id'] == dealer_id]
    if dealer.empty:
        return {"dealer_tier": "Standard", "max_markup_bps": 200}
    return dealer.iloc[0].to_dict()


def process_application(application_id: str) -> DecisionResult:
    """
    Process a loan application through the full decisioning pipeline.

    Pipeline Steps:
        1. Load application data
        2. Parse bureau data and build credit profile
        3. Assign credit tier based on FICO, DTI, and derogatories
        4. Calculate pricing based on tier, term, and LTV
        5. Assign stipulations based on risk factors
        6. Return final decision

    Parameters:
        application_id: Unique application identifier (e.g., "APP-00042")

    Returns:
        DecisionResult containing the full decision with pricing and stipulations
    """
    # Step 1: Load application
    app_data = load_application(application_id)

    # Step 2: Build credit profile from bureau data
    credit_profile = build_credit_profile(application_id)

    # Step 3: Assign credit tier
    tier = assign_tier(
        fico_score=credit_profile.fico_score,
        dti_ratio=credit_profile.dti_ratio,
        derogatory_marks=credit_profile.derogatory_marks,
    )

    # Step 4: Calculate pricing
    loan_amount = app_data['loan_amount_requested']
    vehicle_value = app_data['vehicle_value']
    term_months = app_data['term_requested']

    dealer_info = get_dealer_info(app_data['dealer_id'])
    dealer_markup = dealer_info.get('max_markup_bps', 200)

    try:
        pricing = calculate_pricing(
            tier=tier,
            loan_amount=loan_amount,
            vehicle_value=vehicle_value,
            term_months=term_months,
            dealer_markup_bps=dealer_markup,
        )
    except KeyError as e:
        # Missing pricing matrix entry
        return DecisionResult(
            application_id=application_id,
            decision=DecisionStatus.REFERRED,
            tier=tier.value,
            decline_reasons=[f"No pricing available for combination: {e}"],
            risk_flags=["missing_pricing_matrix_entry"],
        )

    # Step 5: Assign stipulations
    ltv = calculate_ltv(loan_amount, vehicle_value)
    stips = assign_stipulations(
        tier=tier,
        ltv=ltv,
        dealer_tier=dealer_info.get('dealer_tier', 'Standard'),
        months_employed=app_data.get('months_employed', 0),
        loan_amount=loan_amount,
    )

    # Step 6: Make final decision
    decline_reasons = []
    risk_flags = []

    # DTI too high
    if credit_profile.dti_ratio > 0.65:
        decline_reasons.append(f"DTI ratio {credit_profile.dti_ratio:.1%} exceeds maximum 65%")

    # FICO too low
    if credit_profile.fico_score < 520:
        decline_reasons.append(f"FICO score {credit_profile.fico_score} below minimum 520")

    # Risk flags
    if credit_profile.derogatory_marks > 3:
        risk_flags.append("high_derogatory_count")
    if credit_profile.dti_ratio > 0.50:
        risk_flags.append("elevated_dti")
    if ltv > 120:
        risk_flags.append("high_ltv")

    if decline_reasons:
        decision = DecisionStatus.DECLINED
        pricing = None
    elif risk_flags:
        decision = DecisionStatus.CONDITIONAL
    else:
        decision = DecisionStatus.APPROVED

    return DecisionResult(
        application_id=application_id,
        decision=decision,
        tier=tier.value,
        pricing=pricing,
        stipulations=stips,
        decline_reasons=decline_reasons,
        risk_flags=risk_flags,
    )
