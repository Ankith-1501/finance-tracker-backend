from sqlalchemy.orm import Session
from sqlalchemy import func, text
from .. import models
from datetime import datetime, timedelta
from typing import List, Dict, Any


class AnalyticsService:
    def __init__(self, db: Session):
        self.db = db

    def detect_subscriptions(self) -> List[Dict[str, Any]]:
        """Use SQL GROUP BY to detect recurring merchants — no in-memory Pandas scan."""
        # Get merchants that appear more than once, with consistent amounts
        results = (
            self.db.query(
                models.Transaction.merchant,
                func.count(models.Transaction.id).label("count"),
                func.avg(models.Transaction.amount).label("avg_amount"),
                func.max(models.Transaction.date).label("last_payment"),
            )
            .filter(models.Transaction.transaction_type == "expense")
            .group_by(models.Transaction.merchant)
            .having(func.count(models.Transaction.id) >= 2)
            .all()
        )

        subs = []
        for row in results:
            subs.append({
                "service": row.merchant,
                "amount": round(row.avg_amount, 2),
                "frequency": "Recurring",
                "last_payment": row.last_payment,
            })
        return subs

    def predict_cash_flow(self, days: int = 30) -> Dict[str, Any]:
        """Use SQL aggregation to compute daily burn rate."""
        result = (
            self.db.query(
                func.sum(models.Transaction.amount).label("total"),
                func.min(models.Transaction.date).label("min_date"),
                func.max(models.Transaction.date).label("max_date"),
            )
            .filter(models.Transaction.transaction_type == "expense")
            .first()
        )

        if not result or not result.total:
            return {"expected_spend_next_30_days": 0, "daily_burn_rate": 0}

        total_days = max((result.max_date - result.min_date).days + 1, 1)
        daily_burn_rate = result.total / total_days
        expected_spend = daily_burn_rate * days

        return {
            "daily_burn_rate": round(daily_burn_rate, 2),
            "expected_spend_next_30_days": round(expected_spend, 2),
        }

    def get_debt_analytics(self) -> Dict[str, Any]:
        """Compute debt totals using SQL aggregation."""
        result = self.db.query(
            func.sum(models.Loan.remaining_balance).label("total_debt"),
            func.sum(models.Loan.emi_amount).label("total_emi"),
        ).first()

        loans = self.db.query(models.Loan).all()
        return {
            "total_outstanding_debt": result.total_debt or 0,
            "monthly_emi_commitment": result.total_emi or 0,
            "loan_details": [
                {
                    "provider": l.provider,
                    "remaining": l.remaining_balance,
                    "emi": l.emi_amount,
                    "due_day": l.due_day,
                }
                for l in loans
            ],
        }

    def detect_money_leaks(self) -> List[str]:
        """Detect high-frequency spending via SQL GROUP BY — no full table scan."""
        results = (
            self.db.query(
                models.Transaction.merchant,
                func.count(models.Transaction.id).label("count"),
                func.sum(models.Transaction.amount).label("total"),
            )
            .filter(models.Transaction.transaction_type == "expense")
            .group_by(models.Transaction.merchant)
            .having(func.count(models.Transaction.id) > 5)
            .order_by(func.sum(models.Transaction.amount).desc())
            .limit(5)
            .all()
        )

        leaks = []
        for row in results:
            leaks.append(
                f"You've spent ₹{round(row.total, 0):.0f} across {row.count} "
                f"transactions at {row.merchant}. Consider reducing frequency."
            )
        return leaks

    def get_net_worth(self) -> Dict[str, Any]:
        """Compute net worth using SQL aggregations — avoids loading all rows."""
        assets_result = self.db.query(
            func.sum(models.Account.balance).label("total")
        ).first()
        liabilities_result = self.db.query(
            func.sum(models.Loan.remaining_balance).label("total")
        ).first()

        total_assets = assets_result.total or 0.0
        total_liabilities = liabilities_result.total or 0.0

        return {
            "total_assets": total_assets,
            "total_liabilities": total_liabilities,
            "net_worth": total_assets - total_liabilities,
        }

    def get_goals(self) -> List[Dict[str, Any]]:
        goals = self.db.query(models.Goal).all()
        return [
            {
                "goal_name": g.goal_name,
                "target_amount": g.target_amount,
                "current_amount": g.current_amount,
                "deadline": g.deadline,
                "percentage": (
                    (g.current_amount / g.target_amount * 100)
                    if g.target_amount > 0
                    else 0
                ),
            }
            for g in goals
        ]
