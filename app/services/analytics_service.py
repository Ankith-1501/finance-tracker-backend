from sqlalchemy.orm import Session
from .. import models
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Any

class AnalyticsService:
    def __init__(self, db: Session):
        self.db = db

    def detect_subscriptions(self) -> List[Dict[str, Any]]:
        transactions = self.db.query(models.Transaction).all()
        if not transactions:
            return []
        
        df = pd.DataFrame([{
            "amount": t.amount,
            "merchant": t.merchant,
            "date": t.date
        } for t in transactions])
        
        # Group by merchant and check for frequency
        # Normal subscriptions have similar amounts and occur monthly
        subs = []
        for merchant, group in df.groupby('merchant'):
            if len(group) >= 2:
                group = group.sort_values('date')
                group['date_diff'] = group['date'].diff().dt.days
                
                # Check for monthly interval (approx 28-31 days)
                is_periodic = group['date_diff'].dropna().between(27, 33).all()
                # Check if amounts are similar (within 5% variance)
                mean_amount = group['amount'].mean()
                is_consistent = ((group['amount'] - mean_amount).abs() / mean_amount < 0.05).all()
                
                if is_periodic and is_consistent:
                    subs.append({
                        "service": merchant,
                        "amount": mean_amount,
                        "frequency": "Monthly",
                        "last_payment": group['date'].max()
                    })
        return subs

    def predict_cash_flow(self, days: int = 30) -> Dict[str, Any]:
        transactions = self.db.query(models.Transaction).filter(
            models.Transaction.transaction_type == 'expense'
        ).all()
        
        if not transactions:
            return {"expected_spend": 0, "daily_burn_rate": 0}
            
        df = pd.DataFrame([{"amount": t.amount, "date": t.date} for t in transactions])
        
        # Calculate daily burn rate
        total_days = (df['date'].max() - df['date'].min()).days + 1
        daily_burn_rate = df['amount'].sum() / total_days
        
        expected_spend = daily_burn_rate * days
        
        return {
            "daily_burn_rate": round(daily_burn_rate, 2),
            "expected_spend_next_30_days": round(expected_spend, 2)
        }

    def get_debt_analytics(self) -> Dict[str, Any]:
        loans = self.db.query(models.Loan).all()
        total_debt = sum(l.remaining_balance for l in loans)
        monthly_emi_total = sum(l.emi_amount for l in loans)
        
        return {
            "total_outstanding_debt": total_debt,
            "monthly_emi_commitment": monthly_emi_total,
            "loan_details": [{
                "provider": l.provider,
                "remaining": l.remaining_balance,
                "emi": l.emi_amount,
                "due_day": l.due_day
            } for l in loans]
        }

    def detect_money_leaks(self) -> List[str]:
        # Simple leak detection: High frequency of small "Food" orders
        transactions = self.db.query(models.Transaction).all()
        if not transactions:
            return []
            
        df = pd.DataFrame([{
            "amount": t.amount,
            "merchant": t.merchant,
            "category_id": t.category_id,
            "date": t.date
        } for t in transactions])
        
        leaks = []
        
        # Check for high frequency merchants (e.g., > 10 times a month)
        df['month'] = df['date'].dt.to_period('M')
        freq = df.groupby(['month', 'merchant']).size()
        high_freq = freq[freq > 10]
        
        for (month, merchant), count in high_freq.items():
            leaks.append(f"High frequency detector: You ordered from {merchant} {count} times in {month}.")
            
        return leaks

    def get_net_worth(self) -> Dict[str, Any]:
        accounts = self.db.query(models.Account).all()
        loans = self.db.query(models.Loan).all()
        
        total_assets = sum(a.balance for a in accounts)
        total_liabilities = sum(l.remaining_balance for l in loans)
        
        return {
            "total_assets": total_assets,
            "total_liabilities": total_liabilities,
            "net_worth": total_assets - total_liabilities
        }

    def get_goals(self) -> List[Dict[str, Any]]:
        goals = self.db.query(models.Goal).all()
        return [{
            "goal_name": g.goal_name,
            "target_amount": g.target_amount,
            "current_amount": g.current_amount,
            "deadline": g.deadline,
            "percentage": (g.current_amount / g.target_amount * 100) if g.target_amount > 0 else 0
        } for g in goals]
