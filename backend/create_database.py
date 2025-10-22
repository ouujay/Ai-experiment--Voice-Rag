#!/usr/bin/env python3
"""
Script to create the VoiceRAG database
"""
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Database credentials from environment
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "voicerag")

if not DB_PASSWORD:
    raise ValueError("DB_PASSWORD environment variable is required")

def create_database():
    """Create the voicerag database if it doesn't exist"""
    try:
        # Connect to PostgreSQL server (default postgres database)
        print(f"Connecting to PostgreSQL at {DB_HOST}:{DB_PORT}...")
        conn = psycopg2.connect(
            dbname="postgres",
            user=DB_USER,
            password=DB_PASSWORD,
            host=DB_HOST,
            port=DB_PORT
        )

        # Set isolation level to allow database creation
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()

        # Check if database already exists
        cursor.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (DB_NAME,)
        )
        exists = cursor.fetchone()

        if exists:
            print(f"[OK] Database '{DB_NAME}' already exists!")
        else:
            # Create the database
            print(f"Creating database '{DB_NAME}'...")
            cursor.execute(f'CREATE DATABASE {DB_NAME}')
            print(f"[OK] Database '{DB_NAME}' created successfully!")

        cursor.close()
        conn.close()

        # Test connection to the new database
        print(f"\nTesting connection to '{DB_NAME}' database...")
        test_conn = psycopg2.connect(
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            host=DB_HOST,
            port=DB_PORT
        )
        test_cursor = test_conn.cursor()
        test_cursor.execute("SELECT version();")
        version = test_cursor.fetchone()
        print(f"[OK] Connected successfully!")
        print(f"PostgreSQL version: {version[0].split(',')[0]}")

        test_cursor.close()
        test_conn.close()

        print("\n[SUCCESS] Database setup complete!")
        print(f"\nConnection string: postgresql://{DB_USER}:****@{DB_HOST}:{DB_PORT}/{DB_NAME}")

        return True

    except psycopg2.OperationalError as e:
        print(f"[ERROR] Connection error: {e}")
        print("\nPlease check:")
        print("  1. PostgreSQL is running")
        print("  2. Username and password are correct")
        print("  3. PostgreSQL is listening on localhost:5432")
        return False

    except Exception as e:
        print(f"[ERROR] Error: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("VoiceRAG Database Setup")
    print("=" * 60)
    create_database()
