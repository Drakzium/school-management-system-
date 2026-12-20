import sqlite3

conn = sqlite3.connect("data/academy.db")
print(conn.execute("SELECT username, full_name, role FROM users WHERE role='admin'").fetchall())
