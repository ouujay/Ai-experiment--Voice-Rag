"""Create test user for VoiceRAG"""
import sys
import os
sys.path.append(os.path.dirname(__file__))

from database import SessionLocal
from models import User
from auth import get_password_hash

def create_test_user():
    db = SessionLocal()
    try:
        # Check if test user already exists
        existing = db.query(User).filter(User.email == "test@voicerag.ai").first()
        if existing:
            print("[OK] Test user already exists!")
            print("\n=== TEST CREDENTIALS ===")
            print("Email: test@voicerag.ai")
            print("Password: Test1234")
            print("========================\n")
            return

        # Create test user
        password_hash = get_password_hash("Test1234")
        test_user = User(
            email="test@voicerag.ai",
            password_hash=password_hash,
            name="Test User",
            account_type="individual",
            email_verified=True
        )
        db.add(test_user)
        db.commit()

        print("[OK] Test user created successfully!")
        print("\n=== TEST CREDENTIALS ===")
        print("Email: test@voicerag.ai")
        print("Password: Test1234")
        print("========================\n")

    except Exception as e:
        print(f"Error creating test user: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    create_test_user()
