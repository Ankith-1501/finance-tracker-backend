from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from .database import Base
import datetime

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    email = Column(String, unique=True, index=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class Account(Base):
    __tablename__ = "accounts"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    account_name = Column(String)
    account_type = Column(String) # bank, credit_card, slice, wallet
    balance = Column(Float, default=0.0)
    provider = Column(String)
    
    transactions = relationship("Transaction", back_populates="account")

class Category(Base):
    __tablename__ = "categories"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True)
    parent_id = Column(Integer, ForeignKey("categories.id"), nullable=True)

class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    account_id = Column(Integer, ForeignKey("accounts.id"))
    amount = Column(Float)
    merchant = Column(String, index=True)
    raw_description = Column(String)
    category_id = Column(Integer, ForeignKey("categories.id"), index=True)
    transaction_type = Column(String) # expense, income, refund, transfer, emi
    payment_method = Column(String)
    date = Column(DateTime, index=True)
    notes = Column(String, nullable=True)
    
    account = relationship("Account", back_populates="transactions")

class Loan(Base):
    __tablename__ = "loans"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    provider = Column(String)
    loan_type = Column(String) # credit_card_emi, slice_emi, amazon_pay_later
    total_amount = Column(Float)
    emi_amount = Column(Float)
    remaining_balance = Column(Float)
    due_day = Column(Integer)
    start_date = Column(DateTime)
    end_date = Column(DateTime)

class Goal(Base):
    __tablename__ = "goals"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    goal_name = Column(String)
    target_amount = Column(Float)
    current_amount = Column(Float, default=0.0)
    deadline = Column(DateTime)

class MerchantPattern(Base):
    __tablename__ = "merchant_patterns"
    id = Column(Integer, primary_key=True, index=True)
    pattern = Column(String, unique=True)
    merchant_name = Column(String)
    category_name = Column(String)
