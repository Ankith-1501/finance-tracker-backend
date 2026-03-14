from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Optional
import pandas as pd
import io

from . import models, schemas, database, services
from .database import engine, get_db
from .services.merchant_service import MerchantService
from .services.analytics_service import AnalyticsService

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Finance Tracker API")

@app.get("/")
def read_root():
    return {"message": "Welcome to Finance Tracker API"}

@app.post("/transactions/", response_model=schemas.Transaction)
def create_transaction(transaction: schemas.TransactionCreate, db: Session = Depends(get_db)):
    # Get patterns for merchant detection
    patterns = db.query(models.MerchantPattern).all()
    merchant_service = MerchantService(patterns)
    
    merchant, category_name = merchant_service.detect_merchant(transaction.raw_description)
    
    # Simple category mapping (could be improved with a proper Category table query)
    category = db.query(models.Category).filter(models.Category.name == category_name).first()
    if not category:
        category = models.Category(name=category_name)
        db.add(category)
        db.commit()
        db.refresh(category)
        
    db_transaction = models.Transaction(
        **transaction.dict(),
        merchant=merchant,
        category_id=category.id
    )
    db.add(db_transaction)
    db.commit()
    db.refresh(db_transaction)
    return db_transaction

@app.get("/transactions/", response_model=List[schemas.Transaction])
def read_transactions(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    transactions = db.query(models.Transaction).offset(skip).limit(limit).all()
    return transactions

@app.post("/import-csv/")
async def import_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    content = await file.read()
    df = pd.read_csv(io.BytesIO(content))
    
    # Load patterns
    patterns = db.query(models.MerchantPattern).all()
    merchant_service = MerchantService(patterns)
    
    imported_count = 0
    for _, row in df.iterrows():
        # Basic mapping logic based on the generated test_transactions.csv
        # In a real app, this would be more flexible
        merchant, category_name = merchant_service.detect_merchant(str(row.get('raw_description', '')))
        
        category = db.query(models.Category).filter(models.Category.name == category_name).first()
        if not category:
            category = models.Category(name=category_name)
            db.add(category)
            db.commit()
            db.refresh(category)
            
        db_transaction = models.Transaction(
            amount=row.get('amount', 0),
            raw_description=str(row.get('raw_description', '')),
            merchant=merchant,
            category_id=category.id,
            transaction_type='expense', # default
            payment_method=row.get('source', 'Unknown'),
            date=pd.to_datetime(row.get('date', pd.Timestamp.now())),
            user_id=1, # Mock user
            account_id=1 # Mock account
        )
        db.add(db_transaction)
        imported_count += 1
        
    db.commit()
    return {"message": f"Successfully imported {imported_count} transactions"}

from sqlalchemy import text

@app.post("/seed-patterns/")
def seed_patterns(patterns: List[schemas.MerchantPatternCreate], db: Session = Depends(get_db)):
    for p in patterns:
        # Raw SQL to bypass RETURNING issues
        existing = db.execute(text("SELECT id FROM merchant_patterns WHERE pattern = :p"), {"p": p.pattern}).fetchone()
        if not existing:
            db.execute(
                text("INSERT INTO merchant_patterns (pattern, merchant_name, category_name) VALUES (:p, :m, :c)"),
                {"p": p.pattern, "m": p.merchant_name, "c": p.category_name}
            )
    db.commit()
    return {"message": "Patterns updated successfully via Raw SQL"}

@app.get("/seed-patterns/", response_model=List[schemas.MerchantPattern])
def get_patterns(db: Session = Depends(get_db)):
    return db.query(models.MerchantPattern).all()

@app.get("/analytics/monthly-summary/")
def get_monthly_summary(db: Session = Depends(get_db)):
    # Simple query to get totals per month/category
    # Real app would use SQL grouping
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

@app.get("/analytics/category-breakdown/")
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

@app.get("/analytics/subscriptions/")
def get_subscriptions(db: Session = Depends(get_db)):
    analytics = AnalyticsService(db)
    return analytics.detect_subscriptions()

@app.get("/analytics/prediction/")
def get_prediction(days: int = 30, db: Session = Depends(get_db)):
    analytics = AnalyticsService(db)
    return analytics.predict_cash_flow(days)

@app.get("/analytics/debt/")
def get_debt_analytics(db: Session = Depends(get_db)):
    analytics = AnalyticsService(db)
    return analytics.get_debt_analytics()

@app.get("/analytics/leaks/")
def get_leaks(db: Session = Depends(get_db)):
    analytics = AnalyticsService(db)
    return analytics.detect_money_leaks()

@app.get("/analytics/net-worth/")
def get_net_worth(db: Session = Depends(get_db)):
    analytics = AnalyticsService(db)
    return analytics.get_net_worth()

@app.get("/goals/", response_model=List[schemas.Goal])
def read_goals(db: Session = Depends(get_db)):
    analytics = AnalyticsService(db)
    return db.query(models.Goal).all()

@app.post("/goals/", response_model=schemas.Goal)
def create_goal(goal: schemas.GoalCreate, db: Session = Depends(get_db)):
    db_goal = models.Goal(**goal.dict())
    db.add(db_goal)
    db.commit()
    db.refresh(db_goal)
    return db_goal

@app.post("/loans/", response_model=schemas.Loan)
def create_loan(loan: schemas.LoanCreate, db: Session = Depends(get_db)):
    db_loan = models.Loan(**loan.dict())
    db.add(db_loan)
    db.commit()
    db.refresh(db_loan)
    return db_loan

@app.get("/loans/", response_model=List[schemas.Loan])
def read_loans(db: Session = Depends(get_db)):
    return db.query(models.Loan).all()

@app.get("/export-csv/")
def export_csv(db: Session = Depends(get_db)):
    transactions = db.query(models.Transaction).all()
    if not transactions:
        return {"message": "No transactions to export"}
        
    df = pd.DataFrame([{
        "id": t.id,
        "date": t.date,
        "amount": t.amount,
        "merchant": t.merchant,
        "category": db.query(models.Category).get(t.category_id).name if t.category_id else "Uncategorized",
        "type": t.transaction_type,
        "source": t.payment_method
    } for t in transactions])
    
    stream = io.StringIO()
    df.to_csv(stream, index=False)
    
    from fastapi.responses import StreamingResponse
    response = StreamingResponse(
        iter([stream.getvalue()]),
        media_type="text/csv"
    )
    response.headers["Content-Disposition"] = "attachment; filename=transactions.csv"
    return response

@app.post("/clear-all-data/")
def clear_all_data(db: Session = Depends(get_db)):
    db.query(models.Transaction).delete()
    db.query(models.Loan).delete()
    db.query(models.Goal).delete()
    db.query(models.Account).delete()
    db.commit()
    return {"message": "All data cleared successfully. Database is now fresh."}
