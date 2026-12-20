import json
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"


def req(path, method="GET", data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = None if data is None else json.dumps(data).encode()
    request = urllib.request.Request(BASE + path, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request) as resp:
            raw = resp.read()
            ctype = resp.headers.get("content-type", "")
            if "json" in ctype:
                return resp.status, json.loads(raw)
            return resp.status, raw[:80]
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode()


print("login page", req("/login")[0])
print("dashboard unauth", req("/api/dashboard")[0])
st, login = req("/api/auth/login", "POST", {"identifier": "admin", "password": "Admin@123", "remember": True})
print("admin login", st, login.get("data", {}).get("user", {}).get("role") if isinstance(login, dict) else login)
token = login["data"]["token"]
st, dash = req("/api/dashboard", token=token)
print("dashboard", st, dash["data"]["stats"])
st, chart = req("/api/dashboard/attendance-chart?period=week", token=token)
print("chart points", st, len(chart["data"]["points"]), chart["data"]["points"][0] if chart["data"]["points"] else None)
st, students = req("/api/students", token=token)
print("students", st, students["data"]["total"])
st, teachers = req("/api/teachers", token=token)
print("teachers", st, teachers["data"]["total"])
st, courses = req("/api/courses", token=token)
print("courses", st, [c["name"] for c in courses["data"]])
st, fees = req("/api/fees", token=token)
print("fees", st, len(fees["data"]))
st, reports = req("/api/reports", token=token)
print("reports", st, reports["data"]["students"], reports["data"]["fees"])
st, search = req("/api/search?q=Ahmed", token=token)
print("search", st, search["data"]["students"])
st, notes = req("/api/notifications", token=token)
print("notifications", st, notes["data"]["unread"])

st, tlogin = req("/api/auth/login", "POST", {"identifier": "ayesha", "password": "Teacher@123"})
tt = tlogin["data"]["token"]
print("teacher fees", req("/api/fees", token=tt)[0])
print("teacher settings put", req("/api/settings", "PUT", {"academy_name": "Hack"}, token=tt)[0])

st, slogin = req("/api/auth/login", "POST", {"identifier": "ahmedkhan", "password": "Student@123"})
stoken = slogin["data"]["token"]
print("student me", req("/api/auth/me", token=stoken)[1]["data"]["student"]["student_code"])
print("student other profile", req("/api/students/2", token=stoken)[0])
print("student own profile", req("/api/students/1", token=stoken)[0])
print("student reports", req("/api/reports", token=stoken)[0])
print("student teachers", req("/api/teachers", token=stoken)[0])

print(
    "dup register",
    req(
        "/api/auth/register",
        "POST",
        {
            "full_name": "Ahmed Khan",
            "email": "ahmed.khan@student.academy",
            "phone": "0301-2000001",
            "password": "Student@123",
            "confirm_password": "Student@123",
            "course_id": 1,
        },
    )[0],
)

st, roster = req("/api/attendance/roster?course_id=1&date=2026-12-20", token=token)
print("roster", st, len(roster["data"]) if isinstance(roster, dict) else roster)
if isinstance(roster, dict) and roster["data"]:
    recs = [{"student_id": s["id"], "status": s["status"] or "present"} for s in roster["data"]]
    print("save att", req("/api/attendance", "POST", {"course_id": 1, "date": "2026-12-20", "records": recs}, token=token)[0])

print("public courses", req("/api/public/courses")[0])
print("assets", req("/assets/hero-scene.svg")[0], req("/css/app.css")[0], req("/js/app.js")[0])
print("OK")
