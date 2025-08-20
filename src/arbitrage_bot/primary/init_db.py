import sqlite3

def create_tables(db_path="trading.db"):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Activar claves foráneas en SQLite
    cursor.execute("PRAGMA foreign_keys = ON;")

    # Tabla Orders
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Orders (
        order_id    INTEGER PRIMARY KEY,
        ticker      TEXT NOT NULL,
        datetime    TEXT NOT NULL,
        action      TEXT NOT NULL,
        quantity    INTEGER NOT NULL,
        price       REAL NOT NULL,
        cost        REAL
    );
    """)

    # Tabla Orders_State
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Orders_State (
        order_id    INTEGER PRIMARY KEY,
        status      TEXT NOT NULL,
        text        TEXT,
        FOREIGN KEY (order_id) REFERENCES Orders(order_id)
            ON DELETE CASCADE
            ON UPDATE CASCADE
    );
    """)

    # Tabla Execution
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Execution (
        execution_id INTEGER,
        order_id     INTEGER NOT NULL,
        PRIMARY KEY (execution_id, order_id),
        FOREIGN KEY (order_id) REFERENCES Orders(order_id)
            ON DELETE CASCADE
            ON UPDATE CASCADE
    );
    """)

    conn.commit()
    conn.close()

if __name__ == "__main__":
    create_tables()
    print("Tablas creadas en trading.db")
