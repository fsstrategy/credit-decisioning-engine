"""
Pricing Engine

Calculates interest rates and monthly payments based on the
applicant's credit tier, loan term, and LTV band.

UPDATED: Supports A+ tier (but pricing matrix entries NOT added yet).
"""
from config.pricing_matrix import PRICING_MATRIX, MAX_DEALER_MARKUP
from src.models import CreditTier, PricingResult
from src.utils import calculate_monthly_payment, calculate_ltv, get_ltv_band


def calculate_pricing(
    tier: CreditTier,
    loan_amount: float,
    vehicle_value: float,
    term_months: int,
    dealer_markup_bps: int = 0,
) -> PricingResult:
    """
    Calculate loan pricing based on tier, term, and LTV.

    Looks up the base rate from the pricing matrix, applies dealer
    markup (capped at maximum), and calculates monthly payment.

    Parameters:
        tier: Assigned credit tier (now includes A+)
        loan_amount: Requested loan amount
        vehicle_value: Appraised vehicle value
        term_months: Loan term in months
        dealer_markup_bps: Dealer markup in basis points (100 bps = 1%)

    Returns:
        PricingResult with rate details and monthly payment
    """
    ltv = calculate_ltv(loan_amount, vehicle_value)
    ltv_band = get_ltv_band(ltv)

    # Look up base rate from pricing matrix
    # BUG: No A+ rates exist in PRICING_MATRIX — this will KeyError for A+ tier
    tier_value = tier.value if hasattr(tier, 'value') else tier
    base_rate = PRICING_MATRIX[(tier_value, term_months, ltv_band)]

    # Apply dealer markup (capped)
    dealer_markup = min(dealer_markup_bps, MAX_DEALER_MARKUP) / 100
    final_rate = base_rate + dealer_markup

    # Calculate monthly payment
    monthly = calculate_monthly_payment(loan_amount, final_rate, term_months)

    return PricingResult(
        tier=tier_value,
        base_rate=base_rate,
        dealer_markup=dealer_markup,
        final_rate=round(final_rate, 2),
        monthly_payment=monthly,
        term_months=term_months,
        ltv=round(ltv, 2),
        ltv_band=ltv_band,
    )
