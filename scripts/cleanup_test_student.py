import json
import urllib.request

BASE = "http://127.0.0.1:8000"


def req(path, method="GET", data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = None if data is None else json.dumps(data).encode()
    request = urllib.request.Request(BASE + path, data=body, headers=headers, method=method)
    with urllib.request.urlopen(request) as resp:
        return json.loads(resp.read())


login = req("/api/auth/login", "POST", {"identifier": "admin", "password": "Admin@123"})
token = login["data"]["token"]
students = req("/api/students?q=test.student@fakhir.academy", token=token)
for item in students["data"]["items"]:
    req(f"/api/students/{item['id']}", "DELETE", token=token)
    print("deleted", item["id"], item["full_name"])
print("done")
