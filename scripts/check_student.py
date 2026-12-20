import sqlite3

conn = sqlite3.connect("data/academy.db")
print(conn.execute("SELECT id, student_code, full_name FROM students WHERE email LIKE '%test.student%' OR id = 13").fetchall())
print("count", conn.execute("SELECT COUNT(*) FROM students").fetchone()[0])
