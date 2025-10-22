"""Test login API endpoint"""
import requests
import json

def test_login():
    url = "http://localhost:8000/auth/login"
    payload = {
        "email": "test@voicerag.ai",
        "password": "Test1234"
    }

    try:
        response = requests.post(url, json=payload)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")

        if response.status_code == 200:
            data = response.json()
            print("\n[SUCCESS] Login successful!")
            print(f"Access Token (first 30 chars): {data.get('access_token', '')[:30]}...")
            print(f"User: {data.get('user', {}).get('name')}")
        else:
            print(f"\n[ERROR] Login failed")
            try:
                error_data = response.json()
                print(f"Error details: {error_data}")
            except:
                print(f"Raw error: {response.text}")

    except Exception as e:
        print(f"[EXCEPTION] {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_login()
