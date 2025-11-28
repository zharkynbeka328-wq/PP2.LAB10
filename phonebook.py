# phonebook.py
import csv
import json
from db import get_cursor
import psycopg2

def insert_from_csv(csv_path):
    """
    Uses COPY to load CSV quickly. CSV should have headers: first_name,last_name,phone,email,notes
    """
    with get_cursor(commit=True) as (conn, cur):
        with open(csv_path, 'r', encoding='utf8') as f:
            # We'll create a temp table to safely COPY then insert ignoring duplicates
            cur.execute("""
                CREATE TEMP TABLE tmp_phonebook (
                  first_name text,
                  last_name text,
                  phone text,
                  email text,
                  notes text
                ) ON COMMIT DROP;
            """)
            # COPY from file to temp table
            cur.copy_expert("COPY tmp_phonebook (first_name,last_name,phone,email,notes) FROM STDIN WITH CSV HEADER", f)
            # Insert into real table using ON CONFLICT DO NOTHING (phone unique)
            cur.execute("""
                INSERT INTO phonebook (first_name, last_name, phone, email, notes)
                SELECT first_name, last_name, phone, email, notes FROM tmp_phonebook
                ON CONFLICT (phone) DO UPDATE
                SET first_name = EXCLUDED.first_name,
                    last_name = EXCLUDED.last_name,
                    email = EXCLUDED.email,
                    notes = EXCLUDED.notes
                ;
            """)
    print("CSV import finished.")

def insert_from_console():
    first = input("First name: ").strip()
    last = input("Last name (optional): ").strip() or None
    phone = input("Phone (required): ").strip()
    email = input("Email (optional): ").strip() or None
    notes = input("Notes (optional): ").strip() or None

    sql = """
    INSERT INTO phonebook (first_name, last_name, phone, email, notes)
    VALUES (%s, %s, %s, %s, %s)
    ON CONFLICT (phone) DO UPDATE
      SET first_name = EXCLUDED.first_name,
          last_name = EXCLUDED.last_name,
          email = EXCLUDED.email,
          notes = EXCLUDED.notes;
    """
    with get_cursor(commit=True) as (conn, cur):
        cur.execute(sql, (first, last, phone, email, notes))
    print("Inserted/updated contact.")

def update_contact_by_phone(phone, new_first=None, new_phone=None):
    parts = []
    params = []
    if new_first is not None:
        parts.append("first_name = %s"); params.append(new_first)
    if new_phone is not None:
        parts.append("phone = %s"); params.append(new_phone)
    if not parts:
        print("Nothing to update.")
        return
    sql = "UPDATE phonebook SET " + ", ".join(parts) + " WHERE phone = %s"
    params.append(phone)
    with get_cursor(commit=True) as (conn, cur):
        cur.execute(sql, params)
    print("Updated.")

def query_contacts(name=None, phone=None, email_like=None, limit=50):
    sql = "SELECT * FROM phonebook WHERE 1=1"
    params = []
    if name:
        sql += " AND (first_name ILIKE %s OR last_name ILIKE %s)"
        p = f"%{name}%"
        params.extend([p, p])
    if phone:
        sql += " AND phone ILIKE %s"
        params.append(f"%{phone}%")
    if email_like:
        sql += " AND email ILIKE %s"
        params.append(f"%{email_like}%")
    sql += " ORDER BY created_at DESC LIMIT %s"
    params.append(limit)
    with get_cursor() as (conn, cur):
        cur.execute(sql, params)
        rows = cur.fetchall()
    return rows

def delete_by_username_or_phone(name=None, phone=None):
    if name:
        with get_cursor(commit=True) as (conn, cur):
            cur.execute("DELETE FROM phonebook WHERE first_name ILIKE %s OR last_name ILIKE %s", (name, name))
            print(f"Deleted rows by name '{name}'.")
    if phone:
        with get_cursor(commit=True) as (conn, cur):
            cur.execute("DELETE FROM phonebook WHERE phone = %s", (phone,))
            print(f"Deleted rows by phone '{phone}'.")

# quick CLI
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--csv', help='CSV path to import')
    parser.add_argument('--console', action='store_true', help='Insert one entry from console')
    args = parser.parse_args()

    if args.csv:
        insert_from_csv(args.csv)
    elif args.console:
        insert_from_console()
    else:
        print("Run with --csv <file> or --console")
