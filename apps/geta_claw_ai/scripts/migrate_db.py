import psycopg2
import os
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '..', '..', '.env'))

DB_URL = os.getenv("DATABASE_URL", "postgresql://postiz-local:postiz-local-pwd@localhost:5432/postiz-db-local")
url_sync = DB_URL.replace("postgresql://", "postgres://")

def migrate():
    conn = psycopg2.connect(url_sync)
    cursor = conn.cursor()
    
    print("Running migration...")
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS subagent_logs (
        id SERIAL PRIMARY KEY,
        agent_type VARCHAR(50) NOT NULL,
        action VARCHAR(255) NOT NULL,
        status VARCHAR(50) NOT NULL,
        details TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    conn.commit()
    cursor.close()
    conn.close()
    print("Migration completed successfully!")

if __name__ == "__main__":
    migrate()
