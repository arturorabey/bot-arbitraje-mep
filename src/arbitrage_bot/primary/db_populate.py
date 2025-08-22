import sqlite3

def populate_db(db_path="arbitrage.db"):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Insertar datos de ejemplo
    cursor.executescript("""
    -- Ejecuciones
    INSERT INTO Execution (execution_id, datetime)
    VALUES
        (100, '2025-08-20 10:00:00'),
        (101, '2025-08-20 11:00:00');

    -- Órdenes ligadas a ejecuciones
    INSERT INTO Orders (order_id, execution_id, ticker, datetime, action, quantity, price, cost)
    VALUES
        (1, 100, 'AAPL', '2025-08-20 10:05:00', 'BUY', 10, 185.50, 1855.00),
        (2, 100, 'TSLA', '2025-08-20 10:10:00', 'SELL', 5, 720.00, 3600.00),
        (3, 101, 'MSFT', '2025-08-20 11:05:00', 'BUY', 15, 310.20, 4653.00);

    -- Estado de las órdenes
    INSERT INTO Orders_State (order_id, status, text)
    VALUES
        (1, 'FILLED', 'Order executed successfully'),
        (2, 'PENDING', 'Waiting for market conditions'),
        (3, 'CANCELLED', 'Order cancelled by user');
    """)

    conn.commit()
    conn.close()

if __name__ == "__main__":
    populate_db()
    print("Base de datos poblada con datos de ejemplo")