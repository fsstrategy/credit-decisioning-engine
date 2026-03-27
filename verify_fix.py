#!/usr/bin/env python3
"""
DTI Bug Fix Verification Script

Demonstrates the impact of the joint tradeline double-counting bug
by showing DTI before and after the fix for a specific applicant
who has joint auto tradelines.

Usage: python verify_fix.py
"""
import pandas as pd
from pathlib import Path

TRADES_FILE = Path(__file__).parent / "data" / "credit_bureau_trades.csv"
APPS_FILE = Path(__file__).parent / "data" / "sample_applications.csv"


def find_affected_applicant():
    """Find an applicant who has joint auto tradelines (duplicate account numbers)."""
    df = pd.read_csv(TRADES_FILE)

    # Find applicants with joint auto tradelines
    joint_auto = df[(df['is_joint'] == True) & (df['trade_type'] == 'auto')]

    if joint_auto.empty:
        print("No joint auto tradelines found in data.")
        return None

    # Find an applicant who has duplicated account numbers
    for app_id in joint_auto['applicant_id'].unique():
        app_trades = df[df['applicant_id'] == app_id]
        dupes = app_trades[app_trades.duplicated(subset='account_number', keep=False)]
        if not dupes.empty:
            return app_id

    # If no perfect duplicate, use first joint applicant
    return joint_auto['applicant_id'].iloc[0]


def calculate_dti_buggy(applicant_id):
    """DTI calculation WITH the bug (no deduplication)."""
    df = pd.read_csv(TRADES_FILE)
    apps_df = pd.read_csv(APPS_FILE)

    trades = df[df['applicant_id'] == applicant_id]
    total_monthly = trades['monthly_payment'].sum()  # BUG: counts joint loans twice

    app_row = apps_df[apps_df['application_id'] == applicant_id]
    if app_row.empty:
        return 0, 0, 0

    annual_income = app_row.iloc[0]['annual_income']
    monthly_income = annual_income / 12
    housing = app_row.iloc[0]['monthly_housing_payment']
    total_monthly += housing

    dti = total_monthly / monthly_income if monthly_income > 0 else 0
    return dti, total_monthly, monthly_income


def calculate_dti_fixed(applicant_id):
    """DTI calculation WITHOUT the bug (with deduplication)."""
    df = pd.read_csv(TRADES_FILE)
    apps_df = pd.read_csv(APPS_FILE)

    trades = df[df['applicant_id'] == applicant_id]
    trades_deduped = trades.drop_duplicates(subset='account_number', keep='first')  # FIX
    total_monthly = trades_deduped['monthly_payment'].sum()

    app_row = apps_df[apps_df['application_id'] == applicant_id]
    if app_row.empty:
        return 0, 0, 0

    annual_income = app_row.iloc[0]['annual_income']
    monthly_income = annual_income / 12
    housing = app_row.iloc[0]['monthly_housing_payment']
    total_monthly += housing

    dti = total_monthly / monthly_income if monthly_income > 0 else 0
    return dti, total_monthly, monthly_income


def main():
    print("=" * 60)
    print("  DTI FIX VERIFICATION")
    print("=" * 60)
    print()

    applicant_id = find_affected_applicant()
    if not applicant_id:
        print("ERROR: Could not find an affected applicant.")
        return

    # Count joint duplicates
    df = pd.read_csv(TRADES_FILE)
    trades = df[df['applicant_id'] == applicant_id]
    dupes = trades[trades.duplicated(subset='account_number', keep=False)]

    print(f"Applicant: {applicant_id}")
    print(f"Total tradelines: {len(trades)}")
    print(f"Duplicate account numbers (joint): {len(dupes)}")
    print()

    # Buggy calculation
    dti_bug, monthly_bug, income = calculate_dti_buggy(applicant_id)
    print(f"── BEFORE FIX (with bug) ──")
    print(f"  Monthly obligations: ${monthly_bug:,.2f}")
    print(f"  Monthly income:      ${income:,.2f}")
    print(f"  DTI ratio:           {dti_bug:.1%}")
    decision_bug = "DECLINE" if dti_bug > 0.50 else "APPROVE"
    print(f"  Decision impact:     --> {decision_bug}")
    print()

    # Fixed calculation
    dti_fix, monthly_fix, _ = calculate_dti_fixed(applicant_id)
    print(f"── AFTER FIX (deduplicated) ──")
    print(f"  Monthly obligations: ${monthly_fix:,.2f}")
    print(f"  Monthly income:      ${income:,.2f}")
    print(f"  DTI ratio:           {dti_fix:.1%}")
    decision_fix = "DECLINE" if dti_fix > 0.50 else "APPROVE"
    print(f"  Decision impact:     --> {decision_fix}")
    print()

    # Summary
    reduction = monthly_bug - monthly_fix
    print(f"── RESULT ──")
    print(f"  Monthly obligation reduction: ${reduction:,.2f}")
    print(f"  DTI change: {dti_bug:.1%} --> {dti_fix:.1%}")
    if dti_bug > dti_fix:
        print(f"  Fix correctly removes duplicate joint tradeline counting")
    else:
        print(f"  No difference detected — applicant may not have duplicate tradelines")

    print()
    print("=" * 60)


if __name__ == "__main__":
    main()
