"""
Credit Scorecard - Tier Assignment

Assigns a credit tier (A+ through E) based on FICO score,
debt-to-income ratio, and derogatory marks on the credit report.

UPDATED: Added A+ tier for super-prime borrowers.
"""
from src.models import CreditTier


# Tier boundary reference (not currently used in logic)
TIER_BOUNDARIES = {
    "A+": {"min_fico": 780, "max_dti": 0.35, "max_derogs": 0},
    "A": {"min_fico": 720, "max_dti": 0.45, "max_derogs": 1},
    "B": {"min_fico": 680, "max_dti": 0.50, "max_derogs": 2},
    "C": {"min_fico": 640, "max_dti": 0.55, "max_derogs": 3},
    "D": {"min_fico": 600, "max_dti": 0.60, "max_derogs": 5},
    "E": {"min_fico": 0, "max_dti": 1.00, "max_derogs": 999},
}


def assign_tier(fico_score: int, dti_ratio: float, derogatory_marks: int) -> CreditTier:
    """
    Assign a credit tier based on the applicant's credit profile.

    Tier assignment logic:
      A+: FICO >= 780, DTI <= 0.35, derogs == 0  (NEW)
      A: FICO >= 720, DTI <= 0.45, derogs <= 1
      B: FICO >= 680, DTI <= 0.50, derogs <= 2
      C: FICO >= 640, DTI <= 0.55, derogs <= 3
      D: FICO >= 600, DTI <= 0.60, derogs <= 5
      E: Everyone else (subprime)

    Parameters:
        fico_score: Applicant's FICO credit score (300-850)
        dti_ratio: Debt-to-income ratio as decimal (e.g., 0.35 = 35%)
        derogatory_marks: Count of negative items on credit report

    Returns:
        CreditTier enum value
    """
    # NEW: Super-prime tier for best borrowers
    if fico_score >= 780 and dti_ratio <= 0.35 and derogatory_marks == 0:
        return "A+"  # BUG: Returns string instead of CreditTier enum

    if fico_score >= 720 and dti_ratio <= 0.45 and derogatory_marks <= 1:
        return CreditTier.A
    elif fico_score >= 680 and dti_ratio <= 0.50 and derogatory_marks <= 2:
        return CreditTier.B
    elif fico_score >= 640 and dti_ratio <= 0.55 and derogatory_marks <= 3:
        return CreditTier.C
    elif fico_score >= 600 and dti_ratio <= 0.60 and derogatory_marks <= 5:
        return CreditTier.D
    else:
        return CreditTier.E


def get_tier_description(tier: CreditTier) -> str:
    """Return a human-readable description of the credit tier."""
    descriptions = {
        CreditTier.A: "Prime - Best rates available",
        CreditTier.B: "Near-Prime - Competitive rates",
        CreditTier.C: "Non-Prime - Standard rates",
        CreditTier.D: "Subprime - Higher rates apply",
        CreditTier.E: "Deep Subprime - Highest rates, additional stipulations",
    }
    return descriptions.get(tier, "Unknown tier")
