import sqlite3

def create_tables(conn):
    # Activar claves foráneas en SQLite
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")

    # Tabla Orders
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Orders (
    client_order_id TEXT PRIMARY KEY,
    order_id    INTEGER NOT NULL,
    execution_id TEXT NOT NULL,
    ticker      TEXT NOT NULL,
    datetime    TEXT NOT NULL,
    action      TEXT NOT NULL,
    quantity    INTEGER NOT NULL,
    price       REAL NOT NULL,
    cost        REAL,
    FOREIGN KEY (execution_id) REFERENCES Execution(execution_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
    );
    """)

    # Tabla Orders_State
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Orders_State (
    client_order_id TEXT PRIMARY KEY,
    order_id    INTEGER ,
    status      TEXT NOT NULL,
    text        TEXT,
    FOREIGN KEY (client_order_id) REFERENCES Orders(client_order_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
    );
    """)

    # Tabla Execution
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Execution (
    execution_id TEXT PRIMARY KEY,
    datetime     TEXT NOT NULL
    );
    """)

    conn.commit()

if __name__ == "__main__":
    # create_tables()
    print("Tablas creadas")



