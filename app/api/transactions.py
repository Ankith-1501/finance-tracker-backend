from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
import pandas as pd
import io
from sqlalchemy import text
from datetime import timedelta

from .. import models, schemas, database
from ..database import get_db
from ..services.merchant_service import MerchantService

router = APIRouter(tags=["Transactions"])

@router.post("/", response_model=schemas.Transaction)
def create_transaction(transaction: schemas.TransactionCreate, db: Session = Depends(get_db)):
    patterns = db.query(models.MerchantPattern).all()
    merchant_service = MerchantService(patterns)
    merchant, category_name = merchant_service.detect_merchant(transaction.raw_description)
    
    # Deduplication Check
    existing = db.query(models.Transaction).filter(
        models.Transaction.amount == transaction.amount,
        models.Transaction.merchant == merchant,
        models.Transaction.date >= transaction.date - timedelta(minutes=5),
        models.Transaction.date <= transaction.date + timedelta(minutes=5)
    ).first()

    if existing:
        return existing

    category = db.query(models.Category).filter(models.Category.name == category_name).first()
    if not category:
        category = models.Category(name=category_name)
        db.add(category)
        db.commit()
        db.refresh(category)
        
    db_transaction = models.Transaction(
        **transaction.dict(exclude={"merchant"}),
        merchant=merchant,
        category_id=category.id
    )
    db.add(db_transaction)
    db.commit()
    db.refresh(db_transaction)
    return db_transaction

@router.get("/", response_model=List[schemas.Transaction])
def read_transactions(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    transactions = db.query(models.Transaction).offset(skip).limit(limit).all()
    return transactions

@router.post("/import-csv/")
async def import_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    content = await file.read()
    df = pd.read_csv(io.BytesIO(content))
    patterns = db.query(models.MerchantPattern).all()
    merchant_service = MerchantService(patterns)
    
    imported_count = 0
    for _, row in df.iterrows():
        # Basic mapping logic based on the generated test_transactions.csv
        merchant, category_name = merchant_service.detect_merchant(str(row.get('raw_description', '')))
        tx_date = pd.to_datetime(row.get('date', pd.Timestamp.now()))
        
        # Deduplication Check for CSV imports
        existing = db.query(models.Transaction).filter(
            models.Transaction.amount == row.get('amount', 0),
            models.Transaction.merchant == merchant,
            models.Transaction.date >= tx_date - timedelta(minutes=5),
            models.Transaction.date <= tx_date + timedelta(minutes=5)
        ).first()

        if existing:
            continue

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
            transaction_type='expense',
            payment_method=row.get('source', 'Unknown'),
            date=tx_date,
            user_id=1,
            account_id=1
        )
        db.add(db_transaction)
        imported_count += 1
    db.commit()
    return {"message": f"Successfully imported {imported_count} transactions"}

@router.post("/seed-patterns/")
def seed_patterns(patterns: List[schemas.MerchantPatternCreate], db: Session = Depends(get_db)):
    for p in patterns:
        existing = db.execute(text("SELECT id FROM merchant_patterns WHERE pattern = :p"), {"p": p.pattern}).fetchone()
        if not existing:
            db.execute(
                text("INSERT INTO merchant_patterns (pattern, merchant_name, category_name) VALUES (:p, :m, :c)"),
                {"p": p.pattern, "m": p.merchant_name, "c": p.category_name}
            )
    db.commit()
    return {"message": "Patterns updated successfully via Raw SQL"}

@router.get("/patterns/", response_model=List[schemas.MerchantPattern])
def get_patterns(db: Session = Depends(get_db)):
    return db.query(models.MerchantPattern).all()

@router.get("/export-csv/")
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

@router.post("/clear-all-data/")
def clear_all_data(db: Session = Depends(get_db)):
    db.query(models.Transaction).delete()
    db.query(models.Loan).delete()
    db.query(models.Goal).delete()
    db.query(models.Account).delete()
    db.commit()
    return {"message": "All data cleared successfully. Database is now fresh."}
