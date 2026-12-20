const API = {
  token: localStorage.getItem("fakhir_token") || "",
  async request(path, options = {}) {
    const headers = { ...(options.headers || {}) };
    if (!(options.body instanceof FormData) && options.body && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }
    if (this.token) headers.Authorization = `Bearer ${this.token}`;
    const res = await fetch(path, { credentials: "include", ...options, headers });
    const isCsv = (res.headers.get("content-type") || "").includes("text/csv");
    if (isCsv) {
      if (!res.ok) throw new Error("Export failed");
      return res.blob();
    }
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const detail = data.detail || data.message || "Request failed";
      throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
    }
    return data;
  },
  get(path) { return this.request(path); },
  post(path, body) { return this.request(path, { method: "POST", body: JSON.stringify(body || {}) }); },
  put(path, body) { return this.request(path, { method: "PUT", body: JSON.stringify(body || {}) }); },
  del(path) { return this.request(path, { method: "DELETE" }); },
  setToken(token) {
    this.token = token || "";
    if (token) localStorage.setItem("fakhir_token", token);
    else localStorage.removeItem("fakhir_token");
  },
};
