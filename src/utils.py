"""
Utility functions for the Credit Decisioning Engine.
"""


def calculate_ltv(loan_amount: float, vehicle_value: float) -> float:
    """
    Calculate Loan-to-Value ratio.

    LTV = (Loan Amount / Vehicle Value) * 100

    Parameters:
        loan_amount: Requested loan amount in dollars
        vehicle_value: Appraised vehicle value in dollars

    Returns:
        LTV ratio as a percentage (e.g., 95.0 = 95%)
    """
    if vehicle_value <= 0:
        return 999.0
    return (loan_amount / vehicle_value) * 100


def get_ltv_band(ltv: float) -> str:
    """
    Convert LTV percentage into a pricing band.

    Bands:
        <80   - Low LTV (best rates)
        80-90 - Standard LTV
        90-100 - Elevated LTV
        100-120 - High LTV
        120+  - Very High LTV (worst rates)
    """
    if ltv < 80:
        return "<80"
    elif ltv < 90:
        return "80-90"
    elif ltv < 100:
        return "90-100"
    elif ltv < 120:
        return "100-120"
    else:
        return "120+"


def calculate_monthly_payment(principal: float, annual_rate: float, term_months: int) -> float:
    """
    Calculate monthly payment using standard amortization formula.

    M = P * [r(1+r)^n] / [(1+r)^n - 1]

    Where:
        P = principal (loan amount)
        r = monthly interest rate (annual rate / 12)
        n = number of payments (term in months)
    """
    if annual_rate <= 0:
        return principal / term_months

    monthly_rate = annual_rate / 100 / 12
    payment = principal * (monthly_rate * (1 + monthly_rate) ** term_months) / \
              ((1 + monthly_rate) ** term_months - 1)

    return payment  # Note: not rounded to 2 decimal places
