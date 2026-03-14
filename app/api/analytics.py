from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
import pandas as pd

from .. import models, schemas
from ..database import get_db
from ..services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics"])

@router.get("/monthly-summary/")
def get_monthly_summary(db: Session = Depends(get_db)):
    transactions = db.query(models.Transaction).all()
    if not transactions:
        return {}
    
    df = pd.DataFrame([{
        "amount": t.amount,
        "date": t.date,
        "category": db.query(models.Category).get(t.category_id).name if t.category_id else "Uncategorized"
    } for t in transactions])
    
    df['month'] = df['date'].dt.to_period('M').astype(str)
    summary = df.groupby(['month', 'category'])['amount'].sum().unstack(fill_value=0).to_dict('index')
    return summary

@router.get("/category-breakdown/")
def get_category_breakdown(month: Optional[str] = None, db: Session = Depends(get_db)):
    transactions = db.query(models.Transaction).all()
    if not transactions:
        return {}
        
    df = pd.DataFrame([{
        "amount": t.amount,
        "date": t.date,
        "category": db.query(models.Category).get(t.category_id).name if t.category_id else "Uncategorized"
    } for t in transactions])
    
    if month:
        df['month'] = df['date'].dt.to_period('M').astype(str)
        df = df[df['month'] == month]
        
    breakdown = df.groupby('category')['amount'].sum().to_dict()
    return breakdown

@router.get("/subscriptions/")
def get_subscriptions(db: Session = Depends(get_db)):
    analytics = AnalyticsService(db)
    return analytics.detect_subscriptions()

@router.get("/prediction/")
def get_prediction(days: int = 30, db: Session = Depends(get_db)):
    analytics = AnalyticsService(db)
    return analytics.predict_cash_flow(days)

@router.get("/debt/")
def get_debt_analytics(db: Session = Depends(get_db)):
    analytics = AnalyticsService(db)
    return analytics.get_debt_analytics()

@router.get("/leaks/")
def get_leaks(db: Session = Depends(get_db)):
    analytics = AnalyticsService(db)
    return analytics.detect_money_leaks()

@router.get("/net-worth/")
def get_net_worth(db: Session = Depends(get_db)):
    analytics = AnalyticsService(db)
    return analytics.get_net_worth()
