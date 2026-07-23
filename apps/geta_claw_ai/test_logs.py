import psycopg2
import os
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

DB_URL = os.getenv("DATABASE_URL", "postgresql://postiz-local:postiz-local-pwd@localhost:5432/postiz-db-local")
url_sync = DB_URL.replace("postgresql://", "postgres://")

def insert_fake_logs():
    conn = psycopg2.connect(url_sync)
    cursor = conn.cursor()
    
    logs = [
        ("FACEBOOK_POSTER", "Đăng bài nhóm Hội mua bán áo thun", "SUCCESS", "URL: https://fb.com/groups/aothun/123"),
        ("FACEBOOK_POSTER", "Đăng bài nhóm Chợ Sài Gòn", "SUCCESS", "URL: https://fb.com/groups/saigon/456"),
        ("FACEBOOK_POSTER", "Đăng bài nhóm Việc làm HN", "ERROR", "Lỗi: Tài khoản bị khóa tạm thời"),
        ("CSKH_AGENT", "Trả lời tin nhắn khách hàng A", "SUCCESS", ""),
        ("CSKH_AGENT", "Trả lời tin nhắn khách hàng B", "SUCCESS", "")
    ]
    
    for log in logs:
        cursor.execute(
            "INSERT INTO subagent_logs (agent_type, action, status, details) VALUES (%s, %s, %s, %s)",
            log
        )
    
    conn.commit()
    cursor.close()
    conn.close()
    print("Inserted fake logs!")

if __name__ == "__main__":
    insert_fake_logs()
