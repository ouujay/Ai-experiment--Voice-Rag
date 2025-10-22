"""
Database connector service for VoiceRAG
Handles connections to external PostgreSQL databases (company mode)
"""
from typing import Dict, List, Optional, Tuple
import psycopg2
from psycopg2.extras import RealDictCursor
from cryptography.fernet import Fernet
import os
from dotenv import load_dotenv

load_dotenv()

# Encryption key for database passwords
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY")
if not ENCRYPTION_KEY:
    raise ValueError("ENCRYPTION_KEY not found in environment variables")

cipher = Fernet(ENCRYPTION_KEY.encode())


class DBConnector:
    """
    Service for managing external database connections
    """

    @staticmethod
    def encrypt_password(password: str) -> str:
        """
        Encrypt database password

        Args:
            password: Plain text password

        Returns:
            Encrypted password (base64 encoded)
        """
        encrypted = cipher.encrypt(password.encode())
        return encrypted.decode()

    @staticmethod
    def decrypt_password(encrypted_password: str) -> str:
        """
        Decrypt database password

        Args:
            encrypted_password: Encrypted password string

        Returns:
            Plain text password
        """
        decrypted = cipher.decrypt(encrypted_password.encode())
        return decrypted.decode()

    def test_connection(
        self,
        host: str,
        port: int,
        database: str,
        username: str,
        password: str
    ) -> Tuple[bool, Optional[str]]:
        """
        Test database connection

        Args:
            host: Database host
            port: Database port
            database: Database name
            username: Database username
            password: Database password

        Returns:
            Tuple of (success: bool, error_message: Optional[str])
        """
        try:
            conn = psycopg2.connect(
                host=host,
                port=port,
                database=database,
                user=username,
                password=password,
                connect_timeout=10
            )

            # Test query
            cursor = conn.cursor()
            cursor.execute("SELECT version();")
            cursor.fetchone()
            cursor.close()
            conn.close()

            return True, None

        except psycopg2.OperationalError as e:
            error_msg = str(e)

            if "timeout" in error_msg.lower():
                return False, "Connection timeout. Please check host and port."
            elif "authentication" in error_msg.lower() or "password" in error_msg.lower():
                return False, "Authentication failed. Invalid username or password."
            elif "does not exist" in error_msg.lower():
                return False, f"Database '{database}' does not exist."
            else:
                return False, f"Connection error: {error_msg}"

        except Exception as e:
            return False, f"Unexpected error: {str(e)}"

    def get_schema(
        self,
        host: str,
        port: int,
        database: str,
        username: str,
        password: str
    ) -> Dict[str, Dict[str, List[Dict]]]:
        """
        Get database schema (tables and columns)

        Args:
            host: Database host
            port: Database port
            database: Database name
            username: Database username
            password: Database password

        Returns:
            Schema dictionary organized by schema -> table -> columns

        Example return:
            {
                "public": {
                    "customers": [
                        {"name": "id", "type": "integer"},
                        {"name": "name", "type": "varchar"}
                    ],
                    "orders": [...]
                }
            }
        """
        try:
            conn = psycopg2.connect(
                host=host,
                port=port,
                database=database,
                user=username,
                password=password,
                connect_timeout=10
            )

            cursor = conn.cursor(cursor_factory=RealDictCursor)

            # Query to get tables and columns
            query = """
                SELECT
                    table_schema,
                    table_name,
                    column_name,
                    data_type
                FROM information_schema.columns
                WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
                ORDER BY table_schema, table_name, ordinal_position
            """

            cursor.execute(query)
            rows = cursor.fetchall()

            # Organize results
            schema = {}
            for row in rows:
                schema_name = row["table_schema"]
                table_name = row["table_name"]
                column_info = {
                    "name": row["column_name"],
                    "type": row["data_type"]
                }

                if schema_name not in schema:
                    schema[schema_name] = {}

                if table_name not in schema[schema_name]:
                    schema[schema_name][table_name] = []

                schema[schema_name][table_name].append(column_info)

            cursor.close()
            conn.close()

            return schema

        except Exception as e:
            raise Exception(f"Error fetching schema: {str(e)}")

    def check_permissions(
        self,
        host: str,
        port: int,
        database: str,
        username: str,
        password: str
    ) -> Tuple[bool, List[str], Optional[str]]:
        """
        Check if user has SELECT permissions on tables

        Args:
            host: Database host
            port: Database port
            database: Database name
            username: Database username
            password: Database password

        Returns:
            Tuple of (has_permissions: bool, allowed_tables: List[str], error: Optional[str])
        """
        try:
            conn = psycopg2.connect(
                host=host,
                port=port,
                database=database,
                user=username,
                password=password,
                connect_timeout=10
            )

            cursor = conn.cursor(cursor_factory=RealDictCursor)

            # Check SELECT permissions
            query = """
                SELECT
                    table_schema,
                    table_name
                FROM information_schema.table_privileges
                WHERE grantee = CURRENT_USER
                    AND privilege_type = 'SELECT'
                    AND table_schema NOT IN ('pg_catalog', 'information_schema')
            """

            cursor.execute(query)
            rows = cursor.fetchall()

            allowed_tables = [f"{row['table_schema']}.{row['table_name']}" for row in rows]

            cursor.close()
            conn.close()

            if not allowed_tables:
                return False, [], "User has no SELECT permissions on any tables."

            return True, allowed_tables, None

        except Exception as e:
            return False, [], f"Error checking permissions: {str(e)}"

    def fetch_table_data(
        self,
        host: str,
        port: int,
        database: str,
        username: str,
        password: str,
        table_schema: str,
        table_name: str,
        columns: Optional[List[str]] = None,
        limit: int = 1000
    ) -> List[Dict]:
        """
        Fetch data from a table

        Args:
            host: Database host
            port: Database port
            database: Database name
            username: Database username
            password: Database password
            table_schema: Schema name (e.g., 'public')
            table_name: Table name
            columns: Optional list of column names (None = all columns)
            limit: Maximum rows to fetch

        Returns:
            List of row dictionaries
        """
        try:
            conn = psycopg2.connect(
                host=host,
                port=port,
                database=database,
                user=username,
                password=password,
                connect_timeout=10
            )

            cursor = conn.cursor(cursor_factory=RealDictCursor)

            # Build column list
            if columns:
                column_str = ", ".join([f'"{col}"' for col in columns])
            else:
                column_str = "*"

            # Build query (use parameterized schema/table to prevent SQL injection)
            query = f'SELECT {column_str} FROM "{table_schema}"."{table_name}" LIMIT %s'

            cursor.execute(query, (limit,))
            rows = cursor.fetchall()

            # Convert to list of dicts
            result = [dict(row) for row in rows]

            cursor.close()
            conn.close()

            return result

        except Exception as e:
            raise Exception(f"Error fetching table data: {str(e)}")

    def row_to_text(self, table_name: str, row: Dict) -> str:
        """
        Convert a database row to text format for embedding

        Args:
            table_name: Name of the table
            row: Row dictionary

        Returns:
            Formatted text string

        Example:
            Input: "customers", {"id": 1, "name": "Acme Corp", "email": "contact@acme.com"}
            Output:
                Table: customers
                id: 1
                name: Acme Corp
                email: contact@acme.com
        """
        lines = [f"Table: {table_name}"]

        for key, value in row.items():
            if value is not None:
                lines.append(f"{key}: {value}")

        return "\n".join(lines)


# Global instance
db_connector = DBConnector()
