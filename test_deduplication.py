import requests
import json
import time

url = "http://localhost:8000/transactions/"

# 1. Clear data
requests.post(url + "clear-all-data/")

payload = {
    "amount": 500.0,
    "raw_description": "SWIGGY BANGALORE",
    "transaction_type": "expense",
    "payment_method": "UPI",
    "date": "2026-03-14T15:15:00",
    "user_id": 1,
    "account_id": 1,
    "merchant": "Swiggy"
}

print("--- Step 1: Sending first transaction ---")
r1 = requests.post(url, json=payload)
print(f"Status: {r1.status_code}, Body: {r1.text[:50]}...")

print("\n--- Step 2: Sending second identical transaction (Deduplication Check) ---")
r2 = requests.post(url, json=payload)
print(f"Status: {r2.status_code}, Body: {r2.text[:50]}...")

print("\n--- Step 3: Verifying transaction count ---")
r3 = requests.get(url)
count = len(r3.json())
print(f"Count: {count}")
if count == 1:
    print("SUCCESS: Deduplication worked!")
else:
    print("FAILURE: Duplicate found!")

print("\n--- Step 4: Sending transaction with different amount ---")
payload_diff = payload.copy()
payload_diff["amount"] = 600.0
r4 = requests.post(url, json=payload_diff)
print(f"Status: {r4.status_code}")

print("\n--- Step 5: Final count (Should be 2) ---")
r5 = requests.get(url)
count = len(r5.json())
print(f"Final Count: {count}")
if count == 2:
    print("SUCCESS: Unique transaction accepted!")
else:
    print("FAILURE: Unique transaction rejected!")
