#!/usr/bin/env python3
"""
Script to initialize VoiceRAG database tables
"""
import psycopg2
from pathlib import Path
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

def init_tables():
    """Initialize database tables from SQL schema file"""
    try:
        print("=" * 60)
        print("VoiceRAG Database Table Initialization")
        print("=" * 60)

        # Connect to the voicerag database
        print(f"\nConnecting to database '{DB_NAME}'...")
        conn = psycopg2.connect(
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            host=DB_HOST,
            port=DB_PORT
        )

        cursor = conn.cursor()

        # Read SQL schema file
        schema_file = Path(__file__).parent / "init_schema.sql"
        print(f"Reading schema from: {schema_file}")

        with open(schema_file, 'r', encoding='utf-8') as f:
            schema_sql = f.read()

        # Execute schema
        print("\nCreating tables...")
        cursor.execute(schema_sql)
        conn.commit()

        # Verify tables were created
        cursor.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """)

        tables = cursor.fetchall()

        print("\n[OK] Tables created successfully!")
        print("\nCreated tables:")
        for table in tables:
            print(f"  - {table[0]}")

        cursor.close()
        conn.close()

        print("\n[SUCCESS] Database initialization complete!")
        print(f"\nYour VoiceRAG database is ready to use.")
        print(f"Connection: postgresql://{DB_USER}:****@{DB_HOST}:{DB_PORT}/{DB_NAME}")

        return True

    except FileNotFoundError:
        print("[ERROR] Schema file 'init_schema.sql' not found!")
        print("Make sure the file exists in the backend directory.")
        return False

    except psycopg2.Error as e:
        print(f"[ERROR] Database error: {e}")
        return False

    except Exception as e:
        print(f"[ERROR] Unexpected error: {e}")
        return False

if __name__ == "__main__":
    init_tables()
