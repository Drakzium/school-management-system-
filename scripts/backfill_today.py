from datetime import date

from backend.database import db

today = date.today().isoformat()
with db() as conn:
    existing = conn.execute("SELECT COUNT(*) AS c FROM attendance WHERE date = ?", (today,)).fetchone()["c"]
    print("existing today", existing)
    admin_id = conn.execute("SELECT id FROM users WHERE role = 'admin'").fetchone()["id"]
    courses = conn.execute("SELECT id FROM courses").fetchall()
    inserted = 0
    for course in courses:
        enrolled = conn.execute(
            "SELECT student_id FROM enrollments WHERE course_id = ? AND status = 'enrolled'",
            (course["id"],),
        ).fetchall()
        for idx, row in enumerate(enrolled):
            roll = (idx + course["id"]) % 10
            status = "present" if roll < 7 else "late" if roll < 9 else "absent"
            conn.execute(
                """INSERT OR IGNORE INTO attendance (student_id, course_id, date, status, marked_by)
                   VALUES (?, ?, ?, ?, ?)""",
                (row["student_id"], course["id"], today, status, admin_id),
            )
            inserted += 1
    print("inserted", inserted)
