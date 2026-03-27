"""
Credit Bureau Data Parser

Handles parsing of credit bureau tradeline data, FICO score retrieval,
and DTI (Debt-to-Income) ratio calculation.
"""
import pandas as pd
import numpy as np
from pathlib import Path
from src.models import CreditProfile, CreditBureauTrade

# Path to tradeline data
TRADES_FILE = Path(__file__).parent.parent / "data" / "credit_bureau_trades.csv"
APPS_FILE = Path(__file__).parent.parent / "data" / "sample_applications.csv"


def get_fico_score(applicant_id: str) -> int:
    """
    Retrieve FICO score for an applicant.
    In production, this would call the credit bureau API.
    For demo purposes, we derive a score from the tradeline data.
    """
    df = pd.read_csv(TRADES_FILE)
    trades = df[df['applicant_id'] == applicant_id]

    if trades.empty:
        return 580  # Default for no-hit

    # Score factors: payment status, balances, age of accounts
    on_time = trades[trades['status'] == 'current'].shape[0]
    total = trades.shape[0]
    payment_ratio = on_time / total if total > 0 else 0

    # Base score calculation
    base_score = 550 + int(payment_ratio * 250)

    # Penalty for derogatory marks
    derog_count = trades[trades['status'].isin(['collections', 'chargeoff', 'late_90'])].shape[0]
    base_score -= derog_count * 30

    return max(300, min(850, base_score))


def parse_tradelines(applicant_id: str) -> list:
    """
    Parse all tradelines for an applicant from bureau data.
    Returns list of CreditBureauTrade objects.
    """
    df = pd.read_csv(TRADES_FILE)
    trades = df[df['applicant_id'] == applicant_id]

    tradeline_list = []
    for _, row in trades.iterrows():
        trade = CreditBureauTrade(
            applicant_id=row['applicant_id'],
            trade_type=row['trade_type'],
            account_number=row['account_number'],
            original_amount=row['original_amount'],
            current_balance=row['current_balance'],
            monthly_payment=row['monthly_payment'],
            status=row['status'],
            open_date=row['open_date'],
            is_joint=row['is_joint'],
            joint_with_applicant_id=row.get('joint_with_applicant_id', None),
        )
        tradeline_list.append(trade)

    return tradeline_list


def calculate_dti(applicant_id: str) -> dict:
    """
    Calculate Debt-to-Income ratio for an applicant.

    DTI = Total Monthly Debt Obligations / Gross Monthly Income

    Pulls all tradelines and sums monthly payments, then divides
    by the applicant's gross monthly income.
    """
    # Load tradeline data
    df = pd.read_csv(TRADES_FILE)
    trades = df[df['applicant_id'] == applicant_id]

    # Sum all monthly obligations from tradelines
    total_monthly = trades['monthly_payment'].sum()

    # Load applicant income data
    apps_df = pd.read_csv(APPS_FILE)
    app_row = apps_df[apps_df['application_id'] == applicant_id]

    if app_row.empty:
        return {"dti": 0.0, "monthly_obligations": 0.0, "monthly_income": 0.0}

    annual_income = app_row.iloc[0]['annual_income']
    monthly_income = annual_income / 12

    # Include housing payment
    housing_payment = app_row.iloc[0]['monthly_housing_payment']
    total_monthly += housing_payment

    dti = total_monthly / monthly_income if monthly_income > 0 else 999.0

    return {
        "dti": round(dti, 4),
        "monthly_obligations": round(total_monthly, 2),
        "monthly_income": round(monthly_income, 2),
        "tradeline_count": len(trades),
    }


def build_credit_profile(applicant_id: str) -> CreditProfile:
    """
    Build a complete credit profile for an applicant by combining
    FICO score, tradeline analysis, and DTI calculation.
    """
    apps_df = pd.read_csv(APPS_FILE)
    app_row = apps_df[apps_df['application_id'] == applicant_id]

    if app_row.empty:
        raise ValueError(f"Applicant {applicant_id} not found")

    ssn = app_row.iloc[0]['ssn']
    ssn_last4 = app_row.iloc[0]['ssn_last4']

    fico = get_fico_score(applicant_id)
    tradelines = parse_tradelines(applicant_id)
    dti_result = calculate_dti(applicant_id)

    df = pd.read_csv(TRADES_FILE)
    trades = df[df['applicant_id'] == applicant_id]

    open_trades = trades[trades['status'].isin(['current', 'open'])].shape[0]
    derog = trades[trades['status'].isin(['collections', 'chargeoff', 'late_90', 'late_60'])].shape[0]

    revolving = trades[trades['trade_type'] == 'revolving']
    total_revolving_balance = revolving['current_balance'].sum()
    revolving_limit = revolving['original_amount'].sum()
    revolving_util = (total_revolving_balance / revolving_limit * 100) if revolving_limit > 0 else 0

    oldest_date = trades['open_date'].min() if not trades.empty else "N/A"

    return CreditProfile(
        applicant_id=applicant_id,
        ssn=ssn,
        ssn_last4=ssn_last4,
        fico_score=fico,
        total_tradelines=len(tradelines),
        open_tradelines=open_trades,
        derogatory_marks=derog,
        total_monthly_obligations=dti_result['monthly_obligations'],
        dti_ratio=dti_result['dti'],
        oldest_trade_date=oldest_date,
        total_revolving_balance=round(total_revolving_balance, 2),
        revolving_utilization=round(revolving_util, 2),
    )
