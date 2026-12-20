from __future__ import annotations

from datetime import date, timedelta

from .auth import hash_password, log_activity, notify
from .database import db, ensure_db


def _code(prefix: str, n: int) -> str:
    return f"{prefix}-{n:04d}"


def seed_if_empty() -> None:
    ensure_db()
    with db() as conn:
        count = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
        if count:
            return

        admin_pw = hash_password("Admin@123")
        teacher_pw = hash_password("Teacher@123")
        student_pw = hash_password("Student@123")

        conn.execute(
            """INSERT INTO users (username, email, password_hash, role, full_name, phone, avatar)
               VALUES (?, ?, ?, 'admin', ?, ?, ?)""",
            ("admin", "admin@fakhir.academy", admin_pw, "Fakhir", "0300-0000001", "/assets/admin-avatar.png"),
        )
        admin_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]

        teachers = [
            ("ayesha", "ayesha.khan@fakhir.academy", "Ayesha Khan", "0300-1110001", "MSc Computer Science"),
            ("bilal", "bilal.ahmed@fakhir.academy", "Bilal Ahmed", "0300-1110002", "MPhil Mathematics"),
            ("sara", "sara.malik@fakhir.academy", "Sara Malik", "0300-1110003", "MA English Literature"),
        ]
        teacher_ids = []
        for i, (username, email, name, phone, qual) in enumerate(teachers, start=1):
            conn.execute(
                """INSERT INTO users (username, email, password_hash, role, full_name, phone, avatar)
                   VALUES (?, ?, ?, 'teacher', ?, ?, ?)""",
                (username, email, teacher_pw, name, phone, "/assets/teacher-avatar.png"),
            )
            user_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            conn.execute(
                """INSERT INTO teachers (user_id, teacher_code, full_name, email, phone, qualification, joined_at, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 'active')""",
                (user_id, _code("TCH", i), name, email, phone, qual, "2024-08-12"),
            )
            teacher_ids.append(conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"])

        courses = [
            ("Computer Science", "Core computing, algorithms and programming foundations.", 12000, "6 Months", teacher_ids[0], 40),
            ("Mathematics", "Algebra, calculus and problem-solving for academy students.", 10000, "6 Months", teacher_ids[1], 40),
            ("English", "Academic English, communication and writing skills.", 8000, "4 Months", teacher_ids[2], 35),
            ("Web Development", "Frontend, backend and full-stack web development.", 15000, "8 Months", teacher_ids[0], 30),
        ]
        course_ids = []
        for name, desc, fee, duration, teacher_id, max_students in courses:
            conn.execute(
                """INSERT INTO courses (name, description, fee, duration, teacher_id, max_students, status)
                   VALUES (?, ?, ?, ?, ?, ?, 'active')""",
                (name, desc, fee, duration, teacher_id, max_students),
            )
            course_ids.append(conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"])

        student_names = [
            ("Ahmed Khan", "ahmed.khan@student.academy", "0301-2000001"),
            ("Fatima Noor", "fatima.noor@student.academy", "0301-2000002"),
            ("Hassan Ali", "hassan.ali@student.academy", "0301-2000003"),
            ("Zainab Raza", "zainab.raza@student.academy", "0301-2000004"),
            ("Omar Sheikh", "omar.sheikh@student.academy", "0301-2000005"),
            ("Maryam Iqbal", "maryam.iqbal@student.academy", "0301-2000006"),
            ("Ali Raza", "ali.raza@student.academy", "0301-2000007"),
            ("Hira Shah", "hira.shah@student.academy", "0301-2000008"),
            ("Usman Tariq", "usman.tariq@student.academy", "0301-2000009"),
            ("Sana Javed", "sana.javed@student.academy", "0301-2000010"),
            ("Danish Qureshi", "danish.qureshi@student.academy", "0301-2000011"),
            ("Iqra Aslam", "iqra.aslam@student.academy", "0301-2000012"),
        ]
        student_ids = []
        for i, (name, email, phone) in enumerate(student_names, start=1):
            username = email.split("@")[0].replace(".", "")
            conn.execute(
                """INSERT INTO users (username, email, password_hash, role, full_name, phone, avatar)
                   VALUES (?, ?, ?, 'student', ?, ?, ?)""",
                (username, email, student_pw, name, phone, "/assets/student-avatar.png"),
            )
            user_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            enrolled = (date.today() - timedelta(days=40 + i * 3)).isoformat()
            conn.execute(
                """INSERT INTO students (user_id, student_code, full_name, email, phone, status, enrolled_at)
                   VALUES (?, ?, ?, ?, ?, 'active', ?)""",
                (user_id, _code("STU", i), name, email, phone, enrolled),
            )
            student_ids.append(conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"])

        for i, sid in enumerate(student_ids):
            primary = course_ids[i % 4]
            conn.execute(
                "INSERT INTO enrollments (student_id, course_id, enrolled_at, status) VALUES (?, ?, datetime('now'), 'enrolled')",
                (sid, primary),
            )
            if i % 3 == 0:
                secondary = course_ids[(i + 1) % 4]
                conn.execute(
                    "INSERT INTO enrollments (student_id, course_id, enrolled_at, status) VALUES (?, ?, datetime('now'), 'enrolled')",
                    (sid, secondary),
                )

        today = date.today()
        for day_offset in range(30):
            day = today - timedelta(days=day_offset)
            if day.weekday() == 6 and day != today:
                continue
            for course_id in course_ids:
                enrolled = conn.execute(
                    "SELECT student_id FROM enrollments WHERE course_id = ? AND status = 'enrolled'",
                    (course_id,),
                ).fetchall()
                for idx, row in enumerate(enrolled):
                    roll = (idx + day_offset + course_id) % 10
                    status = "present" if roll < 7 else "late" if roll < 9 else "absent"
                    conn.execute(
                        """INSERT INTO attendance (student_id, course_id, date, status, marked_by)
                           VALUES (?, ?, ?, ?, ?)""",
                        (row["student_id"], course_id, day.isoformat(), status, admin_id),
                    )

        for sid in student_ids:
            enrolls = conn.execute(
                "SELECT course_id FROM enrollments WHERE student_id = ?",
                (sid,),
            ).fetchall()
            for j, row in enumerate(enrolls):
                course = conn.execute("SELECT fee FROM courses WHERE id = ?", (row["course_id"],)).fetchone()
                amount = float(course["fee"])
                paid = amount if (sid + j) % 3 == 0 else (amount / 2 if (sid + j) % 3 == 1 else 0)
                status = "paid" if paid >= amount else "partial" if paid > 0 else "unpaid"
                conn.execute(
                    """INSERT INTO fees (student_id, course_id, amount, paid_amount, status, due_date)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (sid, row["course_id"], amount, paid, status, (today + timedelta(days=12)).isoformat()),
                )
                fee_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
                if paid > 0:
                    receipt = f"RCP-{sid:03d}-{row['course_id']:02d}"
                    conn.execute(
                        """INSERT INTO payments (fee_id, student_id, amount, method, receipt_no, recorded_by)
                           VALUES (?, ?, ?, 'cash', ?, ?)""",
                        (fee_id, sid, paid, receipt, admin_id),
                    )

        settings = {
            "academy_name": "Fakhir Academy",
            "tagline": "Learn. Build. Achieve.",
            "email": "info@fakhir.academy",
            "phone": "+92 300 0000000",
            "address": "Main Campus, Education District",
            "logo": "/assets/logo-mark.png",
            "theme": "dark",
            "notify_email": "1",
            "notify_attendance": "1",
            "notify_fees": "1",
        }
        for key, value in settings.items():
            conn.execute("INSERT INTO academy_settings (key, value) VALUES (?, ?)", (key, value))

        log_activity(conn, admin_id, "student", "New student enrolled: Ahmed Khan")
        log_activity(conn, admin_id, "attendance", "Attendance marked for Class 10-A")
        log_activity(conn, admin_id, "fee", "Fee received: Rs. 5,000")
        log_activity(conn, admin_id, "course", "Course registration updated for Web Development")
        log_activity(conn, admin_id, "teacher", "Teacher profile updated: Ayesha Khan")
        notify(conn, admin_id, "Welcome", "Fakhir Academy dashboard is ready.", "info")
        notify(conn, admin_id, "Fees", "Some student fee records are still outstanding.", "warning")
        notify(conn, admin_id, "Attendance", "Today's attendance can be reviewed from the Attendance page.", "info")
