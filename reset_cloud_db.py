import json
import requests

API_URL = "https://finance-tracker-backend-o8sd.onrender.com"

def clear_dummy_data():
    print("🧹 Cleaning up all dummy data from the cloud...")
    try:
        response = requests.post(f"{API_URL}/clear-all-data/")
        if response.status_code == 200:
            print("✅ Database wiped clean.")
        else:
            print(f"❌ Error wiping data: {response.text}")
    except Exception as e:
        print(f"❌ Connection error: {e}")

def reset_and_seed_patterns():
    print("🧠 Re-seeding merchant patterns (The Brain)...")
    try:
        with open("d:\\Finace_tracker\\data\\merchant_patterns.json", "r") as f:
            patterns = json.load(f)
        
        payload = []
        for p in patterns:
            payload.append({
                "pattern": p["pattern"],
                "merchant_name": p["merchant"],
                "category_name": p["category"]
            })
            
        response = requests.post(f"{API_URL}/seed-patterns/", json=payload)
        if response.status_code == 200:
            print("✅ Merchant patterns are ready.")
        else:
            print(f"❌ Error seeding patterns: {response.text}")
    except Exception as e:
        print(f"❌ Seeding error: {e}")

if __name__ == "__main__":
    print(f"Targeting Backend: {API_URL}")
    confirm = input("This will WIPE all transactions but KEEP merchant logic. Ready? (y/n): ")
    if confirm.lower() == 'y':
        clear_dummy_data()
        reset_and_seed_patterns()
        print("\n✨ YOUR FINANCE TRACKER IS NOW A CLEAN SLATE! ✨")
        print("1. Install 'app-release.apk' on your phone.")
        print("2. The app will work everywhere!")
