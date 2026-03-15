"""
Test all Jyotish API endpoints. Run with backend up: python run.py (then python test_all_api.py)
"""
import json
import urllib.request
import urllib.error
import random
from datetime import datetime

BASE = "http://127.0.0.1:8000"

def req(method, path, body=None, headers=None):
    h = {"Content-Type": "application/json", **(headers or {})}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
    req_obj = urllib.request.Request(f"{BASE}{path}", data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req_obj, timeout=15) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read().decode())
        except Exception:
            body = {}
        return e.code, body
    except urllib.error.URLError as e:
        return None, {"error": str(e)}


def ok(status):
    return status and 200 <= status < 300


def run():
    print("Jyotish API – checking all endpoints (backend must be running on port 8000)\n")
    fails = []

    # ---- Core ----
    status, data = req("GET", "/health")
    if ok(status):
        print("[PASS] GET /health")
    else:
        print("[FAIL] GET /health", status, data)
        fails.append("/health")
        print("\nStart backend first: cd jyotish_api && python run.py")
        return

    # ---- Auth ----
    status, data = req("GET", "/auth/check-mobile?mobile=9876543210")
    if ok(status) and "exists" in data:
        print("[PASS] GET /auth/check-mobile")
    else:
        print("[FAIL] GET /auth/check-mobile", status, data)
        fails.append("/auth/check-mobile")

    status, data = req("GET", "/auth/check-email?email=test@example.com")
    if ok(status) and "exists" in data:
        print("[PASS] GET /auth/check-email")
    else:
        print("[FAIL] GET /auth/check-email", status, data)
        fails.append("/auth/check-email")

    status, data = req("POST", "/auth/otp/send", {"mobile": "9876543210"})
    if ok(status) and ("message" in data or "mobile_normalized" in data):
        print("[PASS] POST /auth/otp/send")
    else:
        print("[FAIL] POST /auth/otp/send", status, data)
        fails.append("/auth/otp/send")

    status, data = req("POST", "/auth/otp/verify", {"mobile": "9876543210", "otp": "000000"})
    if status == 401:
        print("[PASS] POST /auth/otp/verify (wrong OTP -> 401)")
    else:
        print("[FAIL] POST /auth/otp/verify (expected 401)", status, data)
        fails.append("/auth/otp/verify")

    # ---- Vedika ----
    status, data = req("GET", "/vedika/config")
    if ok(status):
        print("[PASS] GET /vedika/config")
    else:
        print("[FAIL] GET /vedika/config", status, data)
        fails.append("/vedika/config")

    status, data = req("GET", "/vedika/health")
    if ok(status) or status == 502:  # 502 if Vedika API unreachable
        print("[PASS] GET /vedika/health")
    else:
        print("[FAIL] GET /vedika/health", status, data)
        fails.append("/vedika/health")

    today = datetime.now().strftime("%Y-%m-%d")
    end = datetime.now().strftime("%Y-%m-%d")  # same day for quick test
    status, data = req("POST", "/vedika/muhurta", {
        "activity": "marriage", "start_date": today, "end_date": end,
        "place_of_birth": "Delhi", "max_results": 5
    })
    if ok(status) and (data.get("muhurtas") is not None or data.get("data", {}).get("muhurtas") is not None or isinstance(data.get("data"), list)):
        print("[PASS] POST /vedika/muhurta")
    elif ok(status):
        print("[PASS] POST /vedika/muhurta (no muhurtas in range)")
    else:
        print("[FAIL] POST /vedika/muhurta", status, data)
        fails.append("/vedika/muhurta")

    status, data = req("POST", "/vedika/panchang", {"date": today, "place_of_birth": "Delhi"})
    if ok(status):
        print("[PASS] POST /vedika/panchang")
    else:
        print("[FAIL] POST /vedika/panchang", status, data)
        fails.append("/vedika/panchang")

    status, data = req("POST", "/vedika/chart", {
        "date_of_birth": "1990-01-15", "time_of_birth": "10:30:00", "place_of_birth": "Delhi"
    })
    if ok(status):
        print("[PASS] POST /vedika/chart")
    else:
        print("[FAIL] POST /vedika/chart", status, data)
        fails.append("/vedika/chart")

    status, data = req("POST", "/vedika/compatibility", {
        "person1": {"date_of_birth": "1990-01-15", "time_of_birth": "10:30:00", "place_of_birth": "Delhi"},
        "person2": {"date_of_birth": "1992-05-20", "time_of_birth": "14:00:00", "place_of_birth": "Mumbai"}
    })
    if ok(status) or status == 502:
        print("[PASS] POST /vedika/compatibility")
    else:
        print("[FAIL] POST /vedika/compatibility", status, data)
        fails.append("/vedika/compatibility")

    status, data = req("POST", "/vedika/astrology/query-by-place", {
        "question": "Will I get a job this month?",
        "date_of_birth": "1990-01-15", "time_of_birth": "10:30:00", "place_of_birth": "Delhi"
    })
    if ok(status) or status == 502:
        print("[PASS] POST /vedika/astrology/query-by-place")
    else:
        print("[FAIL] POST /vedika/astrology/query-by-place", status, data)
        fails.append("/vedika/astrology/query-by-place")

    # ---- Rashifal ----
    status, data = req("GET", "/rashifal/today")
    if ok(status) and isinstance(data, list):
        print("[PASS] GET /rashifal/today")
    else:
        print("[FAIL] GET /rashifal/today", status, data)
        fails.append("/rashifal/today")

    status, data = req("GET", "/rashifal/weekly")
    if ok(status) and isinstance(data.get("items"), list) and "week_start" in data and "week_end" in data:
        print("[PASS] GET /rashifal/weekly")
    else:
        print("[FAIL] GET /rashifal/weekly", status, data)
        fails.append("/rashifal/weekly")

    status, data = req("GET", "/rashifal/monthly")
    if ok(status) and isinstance(data.get("items"), list) and "month_start" in data and "month_end" in data:
        print("[PASS] GET /rashifal/monthly")
    else:
        print("[FAIL] GET /rashifal/monthly", status, data)
        fails.append("/rashifal/monthly")

    status, data = req("POST", "/rashifal", {"zodiac_sign": "Aries", "period": "daily", "prediction": "Test prediction"})
    if ok(status) and (data.get("prediction") is not None or data.get("zodiac_sign")):
        print("[PASS] POST /rashifal")
    else:
        print("[FAIL] POST /rashifal", status, data)
        fails.append("/rashifal")

    # ---- Kundali ----
    status, data = req("GET", "/kundali/?date_of_birth=1990-01-15&time_of_birth=00:00:00&place_of_birth=Delhi")
    if status == 404 or ok(status):
        print("[PASS] GET /kundali/ (404 when not found is ok)")
    else:
        print("[FAIL] GET /kundali/", status, data)
        fails.append("/kundali GET")

    status, data = req("POST", "/kundali/", {
        "name": "Test User", "date_of_birth": "1990-01-15", "time_of_birth": "10:30:00", "place_of_birth": "Delhi"
    })
    if ok(status):
        print("[PASS] POST /kundali/")
    else:
        print("[FAIL] POST /kundali/", status, data)
        fails.append("/kundali POST")

    # ---- Matching ----
    status, data = req("POST", "/matching/", {
        "person1": {"date_of_birth": "1990-01-15", "time_of_birth": "10:30:00", "place_of_birth": "Delhi"},
        "person2": {"date_of_birth": "1992-05-20", "time_of_birth": "14:00:00", "place_of_birth": "Mumbai"}
    })
    if ok(status) or status == 502:
        print("[PASS] POST /matching/")
    else:
        print("[FAIL] POST /matching/", status, data)
        fails.append("/matching/")

    # ---- Payment ----
    status, data = req("POST", "/payment/initiate", {"amount": 100, "currency": "INR", "plan_id": "monthly"})
    if ok(status) and "payment_id" in data:
        print("[PASS] POST /payment/initiate")
    else:
        print("[FAIL] POST /payment/initiate", status, data)
        fails.append("/payment/initiate")

    # ---- Users ----
    status, data = req("GET", "/users/")
    if ok(status) and isinstance(data, list):
        print("[PASS] GET /users/")
    else:
        print("[FAIL] GET /users/", status, data)
        fails.append("/users/")

    suffix = str(random.randint(10000, 99999))
    status, data = req("POST", "/users/", {
        "name": "API Test User", "mobile": f"99999{suffix}", "email": f"apitest{suffix}@example.com"
    })
    if ok(status) and data.get("id"):
        user_id = data["id"]
        print("[PASS] POST /users/")
    else:
        list_status, list_data = req("GET", "/users/")
        if ok(list_status) and isinstance(list_data, list) and len(list_data) > 0:
            user_id = list_data[0].get("id", 1)
            print("[PASS] POST /users/ (using existing user for rest)")
        else:
            user_id = 1
        if not ok(status):
            print("[FAIL] POST /users/", status, data)
            fails.append("/users/ POST")

    status, data = req("GET", f"/users/{user_id}")
    if ok(status):
        print("[PASS] GET /users/{user_id}")
    else:
        print("[FAIL] GET /users/{user_id}", status, data)
        fails.append("/users/{id}")

    status, data = req("PATCH", f"/users/{user_id}", {"name": "API Test Updated"})
    if ok(status):
        print("[PASS] PATCH /users/{user_id}")
    else:
        print("[FAIL] PATCH /users/{user_id}", status, data)
        fails.append("/users PATCH")

    status, data = req("GET", "/users/me")
    if ok(status):
        print("[PASS] GET /users/me")
    else:
        print("[FAIL] GET /users/me", status, data)
        fails.append("/users/me")

    # ---- Wallet ----
    status, data = req("GET", f"/wallet/{user_id}")
    if ok(status) and "balance" in data:
        print("[PASS] GET /wallet/{user_id}")
    else:
        print("[FAIL] GET /wallet/{user_id}", status, data)
        fails.append("/wallet GET")

    status, data = req("POST", "/wallet/add", {"user_id": user_id, "amount": 50.0})
    if ok(status):
        print("[PASS] POST /wallet/add")
    else:
        print("[FAIL] POST /wallet/add", status, data)
        fails.append("/wallet/add")

    status, data = req("GET", f"/wallet/{user_id}/transactions")
    if ok(status) and isinstance(data, list):
        print("[PASS] GET /wallet/{user_id}/transactions")
    else:
        print("[FAIL] GET /wallet/{user_id}/transactions", status, data)
        fails.append("/wallet/transactions")

    # ---- Coupon ----
    status, data = req("GET", "/coupon/")
    if ok(status) and isinstance(data, list):
        print("[PASS] GET /coupon/")
    else:
        print("[FAIL] GET /coupon/", status, data)
        fails.append("/coupon/")

    status, data = req("POST", "/coupon/seed")
    if ok(status):
        print("[PASS] POST /coupon/seed")
    else:
        print("[FAIL] POST /coupon/seed", status, data)
        fails.append("/coupon/seed")

    status, data = req("POST", "/coupon/", {
        "code": f"TEST{suffix}", "coupon_type": "percent", "value": 10, "min_amount": 100,
        "description": "Test coupon"
    })
    if ok(status) and data.get("code"):
        print("[PASS] POST /coupon/")
    else:
        print("[FAIL] POST /coupon/", status, data)
        fails.append("/coupon POST")

    # ---- Auth protected (optional: need real token) ----
    status, data = req("GET", "/auth/me")
    if status == 403 or status == 401:
        print("[PASS] GET /auth/me (401/403 without token)")
    elif ok(status):
        print("[PASS] GET /auth/me")
    else:
        print("[FAIL] GET /auth/me", status, data)
        fails.append("/auth/me")

    # ---- Summary ----
    print()
    if not fails:
        print("All API checks passed.")
    else:
        print("Failed:", ", ".join(fails))


if __name__ == "__main__":
    run()
