from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List

class TransactionBase(BaseModel):
    amount: float
    merchant: Optional[str] = ""
    raw_description: str
    transaction_type: str
    payment_method: str
    date: datetime
    notes: Optional[str] = None
    account_id: int

class TransactionCreate(TransactionBase):
    pass

class Transaction(TransactionBase):
    id: int
    category_id: Optional[int]

    model_config = {"from_attributes": True}

class AccountBase(BaseModel):
    account_name: str
    account_type: str
    balance: float
    provider: str

class AccountCreate(AccountBase):
    user_id: int

class Account(AccountBase):
    id: int
    user_id: int

    model_config = {"from_attributes": True}

class MerchantPatternBase(BaseModel):
    pattern: str
    merchant_name: str
    category_name: str

class MerchantPatternCreate(MerchantPatternBase):
    pass

class MerchantPattern(MerchantPatternBase):
    id: int

    model_config = {"from_attributes": True}

class GoalBase(BaseModel):
    goal_name: str
    target_amount: float
    current_amount: float
    deadline: datetime

class GoalCreate(GoalBase):
    user_id: int

class Goal(GoalBase):
    id: int
    user_id: int

    model_config = {"from_attributes": True}

class LoanBase(BaseModel):
    provider: str
    loan_type: str
    total_amount: float
    emi_amount: float
    remaining_balance: float
    due_day: int
    start_date: datetime
    end_date: datetime

class LoanCreate(LoanBase):
    user_id: int

class Loan(LoanBase):
    id: int
    user_id: int

    model_config = {"from_attributes": True}
