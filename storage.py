import os
import sqlite3

DB_FILE = os.path.join(os.path.expanduser("~"), ".show_manager.db")


def get_conn():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS shows (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            date TEXT NOT NULL,
            venue TEXT NOT NULL,
            type TEXT NOT NULL,
            capacity INTEGER NOT NULL
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS ticket_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            show_id INTEGER NOT NULL REFERENCES shows(id),
            name TEXT NOT NULL,
            price INTEGER NOT NULL,
            qty INTEGER NOT NULL,
            remaining INTEGER NOT NULL,
            UNIQUE(show_id, name)
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            show_id INTEGER NOT NULL REFERENCES shows(id),
            ticket_type_id INTEGER NOT NULL REFERENCES ticket_types(id),
            ticket_type_name TEXT NOT NULL,
            qty INTEGER NOT NULL,
            buyer TEXT NOT NULL,
            phone TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()


def atomic_deduct_inventory(ticket_type_id, qty):
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "UPDATE ticket_types SET remaining = remaining - ? WHERE id = ? AND remaining >= ?",
        (qty, ticket_type_id, qty)
    )
    affected = c.rowcount
    conn.commit()
    conn.close()
    return affected == 1
