import sqlite3

#Create a datbase connection adn return it
def get_connection(db_file):
    try:
        conn = sqlite3.connect(db_file)

        # Allows accessing columns by name instead of index
        conn.row_factory = sqlite3.Row

        # Enable foreign key enforcement
        conn.execute("PRAGMA foreign_keys = ON")

        return conn

    except sqlite3.Error as e:
        print("Database connection error:", e)

        return None

