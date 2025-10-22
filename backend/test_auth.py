"""Test authentication functions"""
import sys
import os
sys.path.append(os.path.dirname(__file__))

from database import SessionLocal
from models import User
from auth import authenticate_user

def test_auth():
    db = SessionLocal()
    try:
        # Fetch user
        user = db.query(User).filter(User.email == "test@voicerag.ai").first()
        if not user:
            print("ERROR: User not found!")
            return

        print(f"User found: {user.email}")
        print(f"Password hash (first 20 chars): {user.password_hash[:20]}...")

        # Test authentication
        print("\nTesting authentication...")
        result = authenticate_user(db, "test@voicerag.ai", "Test1234")

        if result:
            print(f"SUCCESS! Authenticated as: {result.name}")
        else:
            print("FAILED: Authentication failed")

    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    test_auth()
