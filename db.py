import os
import psycopg2
from contextlib import contextmanager

# Postgres параметрлері (өзгерту керек)
DB_CONFIG = {
    'host': os.getenv('PGHOST', 'localhost'),
    'port': int(os.getenv('PGPORT', 5432)),
    'database': os.getenv('PGDATABASE', 'phonebook'),
    'user': os.getenv('PGUSER', 'postgres'),
    'password': os.getenv('PGPASSWORD', '1234'),
}

def connect():
    """PostgreSQL серверіне қосылу"""
    return psycopg2.connect(**DB_CONFIG)

@contextmanager
def get_cursor(commit=False):
    """Cursor алу үшін контекст менеджер"""
    conn = connect()
    try:
        cur = conn.cursor()
        yield conn, cur
        if commit:
            conn.commit()
    finally:
        cur.close()
        conn.close()

def create_tables():
    """PhoneBook және Snake Game кестелерін құру"""
    sql = """
    -- PhoneBook кестесі
    CREATE TABLE IF NOT EXISTS phonebook (
      id SERIAL PRIMARY KEY,
      first_name TEXT NOT NULL,
      last_name TEXT,
      phone VARCHAR(30) UNIQUE NOT NULL,
      email VARCHAR(255),
      notes TEXT,
      created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
    );

    -- Snake Game қолданушысы
    CREATE TABLE IF NOT EXISTS users (
      id SERIAL PRIMARY KEY,
      username TEXT UNIQUE NOT NULL,
      created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
    );

    -- Snake Game ұпайлары мен сақталған күйі
    CREATE TABLE IF NOT EXISTS user_score (
      id SERIAL PRIMARY KEY,
      user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      score INTEGER NOT NULL DEFAULT 0,
      level TEXT NOT NULL,
      game_state JSONB,
      saved_at TIMESTAMP WITH TIME ZONE DEFAULT now()
    );
    """
    with get_cursor(commit=True) as (conn, cur):
        cur.execute(sql)
    print("Кестелер сәтті құрылды!")

# Скрипт ретінде іске қосу үшін
if __name__ == "__main__":
    create_tables()
