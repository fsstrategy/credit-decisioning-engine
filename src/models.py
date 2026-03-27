"""
Data models for the Credit Decisioning Engine.
"""
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel


class DecisionStatus(str, Enum):
    APPROVED = "approved"
    DECLINED = "declined"
    CONDITIONAL = "conditional"
    REFERRED = "referred"


class CreditTier(str, Enum):
    A = "A"
    B = "B"
    C = "C"
    D = "D"
    E = "E"


class StipulationType(str, Enum):
    PROOF_OF_INCOME = "proof_of_income"
    PROOF_OF_RESIDENCE = "proof_of_residence"
    PROOF_OF_INSURANCE = "proof_of_insurance"
    EMPLOYMENT_VERIFICATION = "employment_verification"
    BANK_STATEMENTS = "bank_statements"
    DOWN_PAYMENT_VERIFICATION = "down_payment_verification"
    CO_SIGNER_REQUIRED = "co_signer_required"
    VEHICLE_INSPECTION = "vehicle_inspection"


class LoanApplication(BaseModel):
    application_id: str
    applicant_name: str
    ssn: str
    ssn_last4: str
    annual_income: float
    employer_name: str
    months_employed: int
    housing_type: str
    monthly_housing_payment: float
    vehicle_year: int
    vehicle_make: str
    vehicle_model: str
    vehicle_mileage: int
    vehicle_value: float
    loan_amount_requested: float
    term_requested: int
    dealer_id: str
    application_date: str
    co_applicant_flag: bool
    co_applicant_income: Optional[float] = None


class CreditBureauTrade(BaseModel):
    applicant_id: str
    trade_type: str
    account_number: str
    original_amount: float
    current_balance: float
    monthly_payment: float
    status: str
    open_date: str
    is_joint: bool
    joint_with_applicant_id: Optional[str] = None


class CreditProfile(BaseModel):
    applicant_id: str
    ssn: str  # Full SSN for internal processing
    ssn_last4: str
    fico_score: int
    total_tradelines: int
    open_tradelines: int
    derogatory_marks: int
    total_monthly_obligations: float
    dti_ratio: float
    oldest_trade_date: str
    total_revolving_balance: float
    revolving_utilization: float


class PricingResult(BaseModel):
    tier: str
    base_rate: float
    dealer_markup: float
    final_rate: float
    monthly_payment: float
    term_months: int
    ltv: float
    ltv_band: str


class DecisionResult(BaseModel):
    application_id: str
    decision: DecisionStatus
    tier: Optional[str] = None
    pricing: Optional[PricingResult] = None
    stipulations: List[StipulationType] = []
    decline_reasons: List[str] = []
    risk_flags: List[str] = []
