"""
Stipulation Assignment Engine

Determines which documentation requirements (stipulations) are needed
based on the applicant's credit tier, LTV ratio, and dealer standing.
"""
from typing import List
from src.models import CreditTier, StipulationType


def assign_stipulations(
    tier: CreditTier,
    ltv: float,
    dealer_tier: str,
    months_employed: int,
    loan_amount: float,
) -> List[StipulationType]:
    """
    Assign stipulations based on risk factors.

    Higher-risk deals require more documentation. Stipulations are
    cumulative — a Tier E applicant gets everything a Tier D gets,
    plus additional requirements.

    Parameters:
        tier: Assigned credit tier
        ltv: Loan-to-value ratio as percentage
        dealer_tier: Dealer's standing (Preferred/Standard/Probation)
        months_employed: Months at current employer
        loan_amount: Requested loan amount

    Returns:
        List of required stipulation types
    """
    stips = []

    # All tiers: basic proof of income
    if tier in [CreditTier.C, CreditTier.D, CreditTier.E]:
        stips.append(StipulationType.PROOF_OF_INCOME)

    # Employment verification for short tenure
    if months_employed < 12:
        stips.append(StipulationType.EMPLOYMENT_VERIFICATION)

    # Proof of residence for Tier C and below
    if tier in [CreditTier.D, CreditTier.E]:
        stips.append(StipulationType.PROOF_OF_RESIDENCE)

    # Bank statements for higher risk
    if tier == CreditTier.E:
        stips.append(StipulationType.BANK_STATEMENTS)

    # High LTV requires insurance verification
    if ltv > 100:
        stips.append(StipulationType.PROOF_OF_INSURANCE)

    # Very high LTV or large loans need down payment verification
    if ltv > 120 or loan_amount > 50000:
        stips.append(StipulationType.DOWN_PAYMENT_VERIFICATION)

    # Probation dealers require additional stips
    if dealer_tier == "Probation":
        if StipulationType.PROOF_OF_INCOME not in stips:
            stips.append(StipulationType.PROOF_OF_INCOME)
        stips.append(StipulationType.VEHICLE_INSPECTION)

    # Co-signer required for Tier E with high LTV
    if tier == CreditTier.E and ltv > 100:
        stips.append(StipulationType.CO_SIGNER_REQUIRED)

    return stips
