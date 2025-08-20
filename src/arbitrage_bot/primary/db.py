import sqlite3

def get_connection():
    conn = sqlite3.connect("sqlite.db")
    conn.row_factory = sqlite3.Row  # Para obtener dicts en vez de tuplas
    return conn