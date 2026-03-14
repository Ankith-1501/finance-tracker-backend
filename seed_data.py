import json
import requests
import pandas as pd
import time

API_URL = "https://finance-tracker-backend-o8sd.onrender.com"

def seed_patterns():
    with open("d:\\Finace_tracker\\data\\merchant_patterns.json", "r") as f:
        patterns = json.load(f)
    
    # Map to schema field names
    payload = []
    for p in patterns:
        payload.append({
            "pattern": p["pattern"],
            "merchant_name": p["merchant"],
            "category_name": p["category"]
        })
        
    response = requests.post(f"{API_URL}/seed-patterns/", json=payload)
    print(response.json())

def import_transactions():
    files = {'file': open('d:\\Finace_tracker\\data\\test_transactions.csv', 'rb')}
    response = requests.post(f"{API_URL}/import-csv/", files=files)
    print(response.json())

def seed_loans():
    loans = [
        {"user_id": 1, "provider": "HDFC Bank", "loan_type": "credit_card_emi", "total_amount": 50000.0, "emi_amount": 4200.0, "remaining_balance": 38000.0, "due_day": 5, "start_date": "2025-10-01T10:00:00", "end_date": "2026-09-01T10:00:00"},
        {"user_id": 1, "provider": "Slice", "loan_type": "slice_emi", "total_amount": 12000.0, "emi_amount": 2000.0, "remaining_balance": 6000.0, "due_day": 10, "start_date": "2026-01-01T10:00:00", "end_date": "2026-06-01T10:00:00"},
        {"user_id": 1, "provider": "Amazon Pay", "loan_type": "amazon_pay_later", "total_amount": 8000.0, "emi_amount": 1500.0, "remaining_balance": 3500.0, "due_day": 5, "start_date": "2026-01-01T10:00:00", "end_date": "2026-04-01T10:00:00"},
    ]
    for loan in loans:
        requests.post(f"{API_URL}/loans/", json=loan)
    print("Loans seeded.")

def seed_goals():
    goals = [
        {"user_id": 1, "goal_name": "Emergency Fund", "target_amount": 100000.0, "current_amount": 45000.0, "deadline": "2027-12-31T10:00:00"},
        {"user_id": 1, "goal_name": "New iPhone", "target_amount": 120000.0, "current_amount": 15000.0, "deadline": "2026-09-30T10:00:00"},
    ]
    for goal in goals:
        requests.post(f"{API_URL}/goals/", json=goal)
    print("Goals seeded.")

def seed_accounts():
    accounts = [
        {"account_name": "HDFC Savings", "account_type": "savings", "balance": 125000.0, "provider": "HDFC", "user_id": 1},
        {"account_name": "ICICI Credit Card", "account_type": "credit_card", "balance": -15000.0, "provider": "ICICI", "user_id": 1},
        {"account_name": "Slice Wallet", "account_type": "wallet", "balance": 2500.0, "provider": "Slice", "user_id": 1},
    ]
    for acc in accounts:
        requests.post(f"{API_URL}/accounts/", json=acc)
    print("Accounts seeded.")

if __name__ == "__main__":
    # Note: Backend must be running
    try:
        seed_patterns()
        seed_accounts()
        import_transactions()
        seed_loans()
        seed_goals()
    except Exception as e:
        print(f"Error: {e}. Make sure the FastAPI server is running at {API_URL}")
