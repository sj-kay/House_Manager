import psycopg2
import tomllib
from pathlib import Path

secrets = tomllib.loads(Path(".streamlit/secrets.toml").read_text())
url = secrets["database_url"]

try:
    conn = psycopg2.connect(url)
    cur = conn.cursor()
    cur.execute("SELECT version();")
    version = cur.fetchone()[0]
    print(f"SUCCESS: Connected to PostgreSQL")
    print(f"Version: {version[:50]}")
    conn.close()
except Exception as e:
    print(f"FAILED: {e}")
