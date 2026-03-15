"""Test OTP send and verify flow."""
import json
import urllib.request
import urllib.error

BASE = "http://127.0.0.1:8000"


def _post(path, data):
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.status, json.loads(r.read().decode())


def test_otp():
    # 1. Send OTP
    print("1. Sending OTP to mobile 9876543210...")
    try:
        status, data = _post("/auth/otp/send", {"mobile": "9876543210"})
    except urllib.error.URLError as e:
        print(f"   Error: {e}")
        print("\n   Start backend: uvicorn app.main:app --reload")
        return
    print(f"   Status: {status}")
    print(f"   Response: {data}")

    if status != 200:
        print("\n   FAILED - Is backend running? Start: uvicorn app.main:app --reload")
        return

    mobile_norm = data.get("mobile_normalized", "9876543210")
    print(f"\n   Use mobile '{mobile_norm}' in verify request")
    print("   Check backend console for OTP (e.g. [OTP DEV] sms 9876543210: 123456)")

    # 2. Verify with wrong OTP - expect 401
    print("\n2. Verify with wrong OTP (expect 401)...")
    try:
        status2, data2 = _post("/auth/otp/verify", {"mobile": "9876543210", "otp": "000000"})
        print(f"   Status: {status2}")
        print(f"   Response: {data2}")
    except urllib.error.HTTPError as e:
        print(f"   Status: {e.code}")
        print(f"   Response: {json.loads(e.read().decode())}")
    except urllib.error.URLError as e:
        print(f"   Error: {e}")

    # 3. Prompt for correct OTP
    otp = input("\n3. Enter OTP from console to verify (or Enter to skip): ").strip()
    if not otp:
        print("   Skipped")
        return
    try:
        status3, data3 = _post("/auth/otp/verify", {"mobile": "9876543210", "otp": otp})
        print(f"   Status: {status3}")
        print(f"   Response: {data3}")
        if status3 == 200:
            print("\n   SUCCESS - OTP verified, token received")
        else:
            print("\n   FAILED - Invalid OTP or error")
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print(f"   Status: {e.code}")
        print(f"   Response: {json.loads(body) if body else {}}")


if __name__ == "__main__":
    test_otp()
