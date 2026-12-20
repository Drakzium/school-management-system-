const state = {
  user: null,
  settings: {},
  page: "dashboard",
  courses: [],
  confirmResolve: null,
};

const icons = {
  dashboard: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 11.5 12 4l9 7.5"/><path d="M6 10.5V20h12v-9.5"/></svg>',
  attendance: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="9" cy="8" r="3"/><path d="M3 19c.6-3 2.8-5 6-5s5.4 2 6 5"/><path d="m16 11 2 2 4-4"/></svg>',
  students: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="9" cy="8" r="3"/><circle cx="17" cy="9" r="2.4"/><path d="M3 19c.6-3 2.8-5 6-5s5.4 2 6 5"/><path d="M16 19c.3-1.8 1.5-3 3.4-3 1.2 0 2.2.5 2.8 1.4"/></svg>',
  teachers: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="8" r="3"/><path d="M5 19c.8-3.2 3.2-5 7-5s6.2 1.8 7 5"/></svg>',
  courses: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M4 4.5A2.5 2.5 0 0 1 6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5z"/></svg>',
  cap: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M2 10 12 5l10 5-10 5L2 10z"/><path d="M6 12v5c0 1.5 2.7 3 6 3s6-1.5 6-3v-5"/></svg>',
  fees: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="8"/><path d="M12 7v10M9.5 9.5c.6-1 4.4-1 4.4 1.2 0 2.4-4.4 1.6-4.4 4 0 2 3.8 2.2 4.6 1"/></svg>',
  reports: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 19V5"/><path d="M4 19h16"/><path d="M8 15v-4"/><path d="M12 15V8"/><path d="M16 15v-6"/></svg>',
  settings: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9c.3.6.9 1 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg>',
  code: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m8 8-4 4 4 4"/><path d="m16 8 4 4-4 4"/></svg>',
  calc: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 7h8M8 12h2M12 12h2M16 12h0M8 16h2M12 16h2"/></svg>',
};

function $(id) { return document.getElementById(id); }
function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[ch]));
}
function toast(message, ok = true) {
  const el = document.createElement("div");
  el.className = `toast ${ok ? "ok" : "err"}`;
  el.textContent = message;
  $("toasts").appendChild(el);
  setTimeout(() => el.remove(), 3200);
}
function money(n) { return `Rs. ${Number(n || 0).toLocaleString()}`; }
function timeAgo(value) {
  const d = new Date(String(value).replace(" ", "T") + "Z");
  const diff = (Date.now() - d.getTime()) / 1000;
  if (Number.isNaN(diff)) return value;
  if (diff < 3600) return `${Math.max(1, Math.round(diff / 60))} min ago`;
  if (diff < 86400) return `${Math.round(diff / 3600)} hours ago`;
  return `${Math.round(diff / 86400)} days ago`;
}
function growthLabel(value) {
  const n = Number(value || 0);
  const cls = n < 0 ? "down" : "up";
  const arrow = n < 0 ? "↓" : "↑";
  return `<div class="growth ${cls}">${arrow} ${Math.abs(n)}%</div>`;
}
function route() {
  const path = location.pathname.replace(/^\//, "") || "dashboard";
  return path.split("/")[0] || "dashboard";
}
function go(path) {
  history.pushState({}, "", path);
  render();
}
function skeleton() {
  return `<div class="panel"><div class="skeleton" style="height:22px;width:40%;margin-bottom:12px"></div>
    <div class="skeleton" style="height:120px"></div></div>`;
}
function activityIcon(type) {
  if (type === "fee") return icons.fees;
  if (type === "attendance") return icons.attendance;
  if (type === "course") return icons.courses;
  if (type === "teacher") return icons.teachers;
  return icons.students;
}
function courseIcon(name) {
  if (/web/i.test(name)) return icons.code;
  if (/math/i.test(name)) return icons.calc;
  if (/english/i.test(name)) return icons.courses;
  return icons.cap;
}
function navItems() {
  const role = state.user.role;
  const items = [
    ["dashboard", "Dashboard"],
    ["attendance", "Attendance"],
    ["students", role === "student" ? "My Profile" : "Students"],
    ["teachers", "Teachers"],
    ["courses", "Courses"],
    ["fees", "Fees"],
    ["reports", "Reports"],
    ["settings", "Settings"],
  ];
  return items.filter(([key]) => {
    if (role === "teacher") return !["fees"].includes(key);
    if (role === "student") return !["teachers", "reports"].includes(key);
    return true;
  });
}
function renderNav() {
  const current = route();
  $("nav").innerHTML = navItems().map(([key, label]) =>
    `<a href="/${key}" data-link class="${current === key ? "active" : ""}">${icons[key] || ""}<span>${label}</span></a>`
  ).join("");
}
function openModal(html) {
  $("modal").innerHTML = html;
  $("modalBack").classList.add("open");
  const focusable = $("modal").querySelector("input, select, textarea, button");
  if (focusable) focusable.focus();
}
function closeModal() {
  $("modalBack").classList.remove("open");
  if (state.confirmResolve) {
    state.confirmResolve(false);
    state.confirmResolve = null;
  }
}
function confirmDialog(message) {
  return new Promise((resolve) => {
    state.confirmResolve = resolve;
    openModal(`
      <h3>Please confirm</h3>
      <p>${escapeHtml(message)}</p>
      <div class="modal-actions">
        <button class="btn btn-ghost" type="button" id="confirmNo">Cancel</button>
        <button class="btn btn-danger" type="button" id="confirmYes">Confirm</button>
      </div>`);
    $("confirmNo").onclick = () => { state.confirmResolve = null; $("modalBack").classList.remove("open"); resolve(false); };
    $("confirmYes").onclick = () => { state.confirmResolve = null; $("modalBack").classList.remove("open"); resolve(true); };
  });
}
function roleAvatar() {
  if (state.user?.avatar) return state.user.avatar;
  if (state.user?.role === "teacher") return "/assets/teacher-avatar.png";
  if (state.user?.role === "student") return "/assets/student-avatar.png";
  return "/assets/admin-avatar.png";
}

async function boot() {
  try {
    const me = await API.get("/api/auth/me");
    state.user = me.data.user;
    const settings = await API.get("/api/settings");
    state.settings = settings.data.settings;
    $("app").hidden = false;
    $("profileName").textContent = state.user.full_name;
    $("profileRole").textContent = state.user.role === "admin" ? "Administrator" : state.user.role[0].toUpperCase() + state.user.role.slice(1);
    $("avatar").src = roleAvatar();
    renderNav();
    await loadNotifications();
    await render();
  } catch {
    location.href = "/login";
  }
}

async function loadNotifications() {
  const res = await API.get("/api/notifications");
  $("notifyDot").hidden = !res.data.unread;
  $("notifyPanel").innerHTML = `
    <div style="display:flex;justify-content:space-between;padding:6px 8px">
      <strong>Notifications</strong>
      <button class="linkish" id="readAllBtn">Mark all read</button>
    </div>
    ${res.data.items.length ? res.data.items.map(n => `
      <button class="notify-item ${n.is_read ? "" : "unread"}" data-nid="${n.id}">
        <strong>${escapeHtml(n.title)}</strong><br><small>${escapeHtml(n.message)}</small>
      </button>`).join("") : '<div class="empty">No notifications</div>'}
  `;
  $("readAllBtn").onclick = async () => {
    await API.post("/api/notifications/read-all");
    await loadNotifications();
  };
  $("notifyPanel").querySelectorAll("[data-nid]").forEach(btn => {
    btn.onclick = async () => {
      await API.post(`/api/notifications/${btn.dataset.nid}/read`);
      await loadNotifications();
    };
  });
}

async function render() {
  renderNav();
  const page = route();
  state.page = page;
  $("view").innerHTML = skeleton();
  try {
    if (page === "dashboard") await renderDashboard();
    else if (page === "students") await renderStudents();
    else if (page === "teachers") await renderTeachers();
    else if (page === "courses") await renderCourses();
    else if (page === "attendance") await renderAttendance();
    else if (page === "fees") await renderFees();
    else if (page === "reports") await renderReports();
    else if (page === "settings") await renderSettings();
    else if (page === "activity") await renderActivity();
    else await renderDashboard();
  } catch (err) {
    $("view").innerHTML = `<div class="error-box">${escapeHtml(err.message)}</div>`;
  }
}

function lineChart(points) {
  const w = 640, h = 240, pad = 34;
  const max = Math.max(5, ...points.flatMap(p => [p.present, p.late, p.absent]));
  const x = i => pad + (i * (w - pad * 2)) / Math.max(points.length - 1, 1);
  const y = v => h - pad - (v / max) * (h - pad * 2);
  const path = key => points.map((p, i) => `${i ? "L" : "M"}${x(i)},${y(p[key])}`).join(" ");
  const dots = (key, color) => points.map((p, i) => `<circle cx="${x(i)}" cy="${y(p[key])}" r="3.5" fill="${color}"/>`).join("");
  const step = points.length > 12 ? Math.ceil(points.length / 8) : 1;
  const labels = points.map((p, i) => i % step === 0 ? `<text x="${x(i)}" y="${h - 8}" fill="#A0ACB8" font-size="11" text-anchor="middle">${escapeHtml(p.label)}</text>` : "").join("");
  const grid = [0, 0.25, 0.5, 0.75, 1].map(t => {
    const yy = y(max * t);
    return `<line x1="${pad}" y1="${yy}" x2="${w - pad}" y2="${yy}" stroke="rgba(255,255,255,.06)"/>
            <text x="4" y="${yy + 4}" fill="#A0ACB8" font-size="10">${Math.round(max * t)}</text>`;
  }).join("");
  return `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none">
    ${grid}${labels}
    <path class="draw" d="${path("present")}" fill="none" stroke="#39FF00" stroke-width="2.5" style="filter:drop-shadow(0 0 6px #39FF00)"/>
    <path class="draw" d="${path("late")}" fill="none" stroke="#008CFF" stroke-width="2.5" style="filter:drop-shadow(0 0 6px #008CFF)"/>
    <path class="draw" d="${path("absent")}" fill="none" stroke="#ff4d6d" stroke-width="2.5" style="filter:drop-shadow(0 0 6px #ff4d6d)"/>
    ${dots("present", "#39FF00")}${dots("late", "#008CFF")}${dots("absent", "#ff4d6d")}
  </svg>`;
}

async function renderDashboard() {
  const [dash, chart] = await Promise.all([
    API.get("/api/dashboard"),
    API.get("/api/dashboard/attendance-chart?period=week"),
  ]);
  const s = dash.data.stats;
  const labels = s.labels || {
    students: "Total Students",
    teachers: "Total Teachers",
    courses: "Total Courses",
    attendance: "Today's Attendance",
  };
  const name = (state.settings.academy_name || "Fakhir Academy");
  const first = state.user.full_name.split(" ")[0].toUpperCase();
  $("view").innerHTML = `
    <section class="hero">
      <div class="hero-art"><img src="/assets/hero-banner.jpg" alt="Fakhir Academy campus" /></div>
      <div class="hero-character"><img src="/assets/hero-character.png" alt="" /></div>
      <div class="hero-copy">
        <p>Welcome back,</p>
        <h1>${escapeHtml(first)}!</h1>
        <span>Here's what's happening at <em>${escapeHtml(name)}</em> today.</span>
      </div>
    </section>
    <section class="stats">
      <article class="stat-card blue"><div class="stat-ico">${icons.cap}</div><div><h3>${s.students}</h3><p>${escapeHtml(labels.students)}</p></div>${growthLabel(s.students_growth)}</article>
      <article class="stat-card green"><div class="stat-ico">${icons.teachers}</div><div><h3>${s.teachers}</h3><p>${escapeHtml(labels.teachers)}</p></div>${growthLabel(s.teachers_growth)}</article>
      <article class="stat-card blue"><div class="stat-ico">${icons.courses}</div><div><h3>${s.courses}</h3><p>${escapeHtml(labels.courses)}</p></div>${growthLabel(s.courses_growth)}</article>
      <article class="stat-card green"><div class="stat-ico">${icons.attendance}</div><div><h3>${s.attendance}</h3><p>${escapeHtml(labels.attendance)}</p></div>${growthLabel(s.attendance_growth)}</article>
    </section>
    <section class="dash-mid">
      <article class="panel">
        <div class="panel-h">
          <h2>${icons.reports} Attendance Overview</h2>
          <div class="legend"><span><i style="background:#39FF00"></i>Present</span><span><i style="background:#008CFF"></i>Late</span><span><i style="background:#ff4d6d"></i>Absent</span></div>
          <select id="periodSelect"><option value="week">This Week</option><option value="month">This Month</option><option value="30d">Last 30 Days</option></select>
        </div>
        <div class="chart-wrap" id="chartBox">${chart.data.points.length ? lineChart(chart.data.points) : '<div class="empty">No attendance records for this period.</div>'}</div>
      </article>
      <article class="panel">
        <div class="panel-h"><h2>Quick Actions</h2></div>
        <div class="actions">
          ${state.user.role === "admin" ? `
            <button class="action-card green" data-action="add-student">${icons.students}<span>Add Student</span></button>
            <button class="action-card blue" data-action="add-teacher">${icons.teachers}<span>Add Teacher</span></button>
            <button class="action-card blue" data-action="add-course">${icons.courses}<span>Add Course</span></button>
            <button class="action-card green" data-action="mark-attendance">${icons.attendance}<span>Mark Attendance</span></button>
          ` : state.user.role === "teacher" ? `
            <button class="action-card green" data-action="mark-attendance">${icons.attendance}<span>Mark Attendance</span></button>
            <button class="action-card blue" data-go="/students">${icons.students}<span>My Students</span></button>
            <button class="action-card blue" data-go="/courses">${icons.courses}<span>My Courses</span></button>
            <button class="action-card green" data-go="/reports">${icons.reports}<span>Class Reports</span></button>
          ` : `
            <button class="action-card green" data-go="/attendance">${icons.attendance}<span>My Attendance</span></button>
            <button class="action-card blue" data-go="/courses">${icons.courses}<span>My Courses</span></button>
            <button class="action-card blue" data-go="/fees">${icons.fees}<span>Fee Status</span></button>
            <button class="action-card green" data-go="/settings">${icons.settings}<span>My Account</span></button>
          `}
        </div>
      </article>
    </section>
    <section class="dash-bot">
      <article class="panel">
        <div class="panel-h"><h2>Recent Activity</h2><button class="linkish" data-go="/activity">View All →</button></div>
        <div class="activity-list">
          ${dash.data.activity.slice(0, 5).map(a => `
            <div class="activity-item">
              <div class="dot">${activityIcon(a.type)}</div>
              <div>${escapeHtml(a.description)}</div>
              <small>${escapeHtml(timeAgo(a.created_at))}</small>
            </div>`).join("") || '<div class="empty">No activity yet</div>'}
        </div>
      </article>
      <article class="panel">
        <div class="panel-h"><h2>Our Courses</h2><button class="linkish" data-go="/courses">View All →</button></div>
        <div class="course-row">
          ${dash.data.courses.slice(0, 4).map(c => `
            <div class="course-mini">
              <div class="mini-ico">${courseIcon(c.name)}</div>
              <h4>${escapeHtml(c.name)}</h4>
              <p>${money(c.fee)}</p>
              <p>${escapeHtml(c.duration || "—")} · ${escapeHtml(c.status)}</p>
            </div>`).join("") || '<div class="empty">No courses yet</div>'}
        </div>
      </article>
      <article class="quote-card">
        <div class="mark">“</div>
        <p>Education is the key to a brighter future.</p>
        <small>— Fakhir Academy</small>
        <img src="/assets/quote-book.png" alt="" />
      </article>
    </section>
  `;
  $("periodSelect").onchange = async (e) => {
    $("chartBox").innerHTML = '<div class="loading">Updating chart...</div>';
    const next = await API.get(`/api/dashboard/attendance-chart?period=${e.target.value}`);
    $("chartBox").innerHTML = next.data.points.length ? lineChart(next.data.points) : '<div class="empty">No attendance records for this period.</div>';
  };
}

async function courseOptions(selected) {
  const res = await API.get("/api/courses");
  state.courses = res.data;
  return res.data.map(c => `<option value="${c.id}" ${Number(selected) === c.id ? "selected" : ""}>${escapeHtml(c.name)}</option>`).join("");
}

async function renderStudents() {
  if (state.user.role === "student") {
    const me = await API.get("/api/auth/me");
    const sid = me.data.student.id;
    const detail = await API.get(`/api/students/${sid}`);
    return renderStudentProfile(detail.data);
  }
  const q = $("studentSearch")?.value || "";
  const status = $("studentStatus")?.value || "";
  const courseId = $("studentCourse")?.value || "";
  const page = Number($("studentPage")?.dataset.page || 1);
  const courses = (await API.get("/api/courses")).data;
  const courseQuery = courseId ? `&course_id=${encodeURIComponent(courseId)}` : "";
  const res = await API.get(`/api/students?q=${encodeURIComponent(q)}&status=${encodeURIComponent(status)}${courseQuery}&page=${page}`);
  const pages = Math.max(1, Math.ceil(res.data.total / res.data.page_size));
  $("view").innerHTML = `
    <div class="page-head"><div><h1>Students</h1><p>Manage enrollments, profiles and academic records.</p></div>
      ${state.user.role === "admin" ? '<button class="btn btn-green" id="addStudentBtn">Add Student</button>' : ""}</div>
    <div class="toolbar">
      <input class="field" id="studentSearch" placeholder="Search students" value="${escapeHtml(q)}" />
      <select class="field" id="studentStatus"><option value="">All statuses</option><option value="active" ${status==="active"?"selected":""}>active</option><option value="inactive" ${status==="inactive"?"selected":""}>inactive</option><option value="graduated" ${status==="graduated"?"selected":""}>graduated</option></select>
      <select class="field" id="studentCourse"><option value="">All courses</option>${courses.map(c => `<option value="${c.id}" ${String(courseId)===String(c.id)?"selected":""}>${escapeHtml(c.name)}</option>`).join("")}</select>
      <button class="btn btn-ghost" id="studentFilterBtn">Filter</button>
    </div>
    <div class="table-wrap"><table>
      <thead><tr><th>Student ID</th><th>Name</th><th>Email</th><th>Phone</th><th>Course</th><th>Enrollment date</th><th>Status</th><th>Actions</th></tr></thead>
      <tbody>
        ${res.data.items.map(s => `<tr>
          <td>${escapeHtml(s.student_code)}</td><td>${escapeHtml(s.full_name)}</td><td>${escapeHtml(s.email)}</td><td>${escapeHtml(s.phone || "")}</td>
          <td>${escapeHtml(s.course_name || "—")}</td><td>${escapeHtml(s.enrolled_at)}</td><td><span class="pill ${escapeHtml(s.status)}">${escapeHtml(s.status)}</span></td>
          <td class="row-actions">
            <button class="btn btn-ghost" data-view-student="${s.id}">View</button>
            ${state.user.role === "admin" ? `<button class="btn btn-ghost" data-edit-student="${s.id}">Edit</button>
            <button class="btn btn-danger" data-del-student="${s.id}">Delete</button>` : ""}
          </td>
        </tr>`).join("") || '<tr><td colspan="8">No students found</td></tr>'}
      </tbody>
    </table></div>
    <div class="pager">
      <button class="btn btn-ghost" id="prevStudents" ${page<=1?"disabled":""}>Prev</button>
      <span>Page ${page} / ${pages}</span>
      <button class="btn btn-ghost" id="nextStudents" ${page>=pages?"disabled":""}>Next</button>
      <span id="studentPage" data-page="${page}" hidden></span>
    </div>
  `;
  $("studentFilterBtn").onclick = () => { $("studentPage").dataset.page = "1"; renderStudents(); };
  $("studentSearch").onkeydown = (e) => { if (e.key === "Enter") { $("studentPage").dataset.page = "1"; renderStudents(); } };
  $("prevStudents").onclick = () => { $("studentPage").dataset.page = String(page - 1); renderStudents(); };
  $("nextStudents").onclick = () => { $("studentPage").dataset.page = String(page + 1); renderStudents(); };
  if ($("addStudentBtn")) $("addStudentBtn").onclick = () => studentForm();
}

function renderStudentProfile(data) {
  const s = data.student;
  $("view").innerHTML = `
    <div class="page-head"><div><h1>${escapeHtml(s.full_name)}</h1><p>${escapeHtml(s.student_code)} · ${escapeHtml(s.email)}</p></div>
      ${state.user.role === "student" ? "" : '<button class="btn btn-ghost" data-go="/students">Back</button>'}</div>
    <div class="grid-3">
      <div class="panel"><h2>Attendance</h2><p class="metric">${data.attendance_percentage}%</p></div>
      <div class="panel"><h2>Courses</h2><p>${data.enrollments.map(e => escapeHtml(e.course_name)).join(", ") || "None"}</p></div>
      <div class="panel"><h2>Fee status</h2><p>${data.fees.map(f => `${escapeHtml(f.course_name)}: ${escapeHtml(f.status)} · ${money(f.amount - f.paid_amount)} due`).join("<br>") || "None"}</p></div>
    </div>
    <div class="panel" style="margin-top:14px"><h2>Recent attendance</h2>
      <div class="table-wrap"><table><thead><tr><th>Date</th><th>Course</th><th>Status</th></tr></thead>
      <tbody>${data.attendance.map(a => `<tr><td>${escapeHtml(a.date)}</td><td>${escapeHtml(a.course_name)}</td><td><span class="pill ${escapeHtml(a.status)}">${escapeHtml(a.status)}</span></td></tr>`).join("") || '<tr><td colspan="3">No attendance records</td></tr>'}</tbody></table></div>
    </div>
  `;
}

async function studentForm(existing) {
  const options = await courseOptions(existing?.course_id);
  openModal(`
    <h3>${existing ? "Edit Student" : "Add Student"}</h3>
    <form id="studentForm" class="form-grid">
      <label>Full name<input class="field" name="full_name" required value="${escapeHtml(existing?.full_name || "")}" /></label>
      <label>Email<input class="field" name="email" type="email" required value="${escapeHtml(existing?.email || "")}" /></label>
      <label>Phone<input class="field" name="phone" required value="${escapeHtml(existing?.phone || "")}" /></label>
      <label>Course<select class="field" name="course_id">${options}</select></label>
      <label>Status<select class="field" name="status"><option ${existing?.status==="active"?"selected":""}>active</option><option ${existing?.status==="inactive"?"selected":""}>inactive</option><option ${existing?.status==="graduated"?"selected":""}>graduated</option></select></label>
      <div class="modal-actions full"><button class="btn btn-ghost" type="button" id="cancelModal">Cancel</button><button class="btn btn-green" type="submit">Save</button></div>
    </form>
  `);
  $("cancelModal").onclick = closeModal;
  $("studentForm").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const payload = {
      full_name: fd.get("full_name"), email: fd.get("email"), phone: fd.get("phone"),
      course_id: Number(fd.get("course_id")), status: fd.get("status"),
    };
    try {
      if (existing) await API.put(`/api/students/${existing.id}`, payload);
      else {
        const res = await API.post("/api/students", payload);
        toast(`Student created. Default password: ${res.data.default_password}`);
      }
      closeModal();
      await render();
    } catch (err) { toast(err.message, false); }
  };
}

async function renderTeachers() {
  if (state.user.role === "student") { $("view").innerHTML = '<div class="error-box">Teachers pages are not available for students.</div>'; return; }
  const q = $("teacherSearch")?.value || "";
  const status = $("teacherStatus")?.value || "";
  const page = Number($("teacherPage")?.dataset.page || 1);
  const res = await API.get(`/api/teachers?q=${encodeURIComponent(q)}&status=${status}&page=${page}`);
  const pages = Math.max(1, Math.ceil(res.data.total / res.data.page_size));
  $("view").innerHTML = `
    <div class="page-head"><div><h1>Teachers</h1><p>Faculty records, assignments and class access.</p></div>
      ${state.user.role === "admin" ? '<button class="btn btn-green" id="addTeacherBtn">Add Teacher</button>' : ""}</div>
    <div class="toolbar">
      <input class="field" id="teacherSearch" placeholder="Search teachers" value="${escapeHtml(q)}" />
      <select class="field" id="teacherStatus"><option value="">All statuses</option><option value="active" ${status==="active"?"selected":""}>active</option><option value="inactive" ${status==="inactive"?"selected":""}>inactive</option></select>
      <button class="btn btn-ghost" id="teacherFilterBtn">Search</button>
    </div>
    <div class="table-wrap"><table>
      <thead><tr><th>ID</th><th>Name</th><th>Email</th><th>Phone</th><th>Qualification</th><th>Courses</th><th>Joined</th><th>Status</th><th>Actions</th></tr></thead>
      <tbody>${res.data.items.map(t => `<tr>
        <td>${escapeHtml(t.teacher_code)}</td><td>${escapeHtml(t.full_name)}</td><td>${escapeHtml(t.email)}</td><td>${escapeHtml(t.phone || "")}</td>
        <td>${escapeHtml(t.qualification || "")}</td><td>${escapeHtml(t.courses || "—")}</td><td>${escapeHtml(t.joined_at)}</td>
        <td><span class="pill ${escapeHtml(t.status)}">${escapeHtml(t.status)}</span></td>
        <td class="row-actions">
          <button class="btn btn-ghost" data-view-teacher="${t.id}">View</button>
          ${state.user.role === "admin" ? `<button class="btn btn-ghost" data-edit-teacher="${t.id}">Edit</button>
          <button class="btn btn-danger" data-del-teacher="${t.id}">Delete</button>` : ""}
        </td></tr>`).join("") || '<tr><td colspan="9">No teachers found</td></tr>'}</tbody>
    </table></div>
    <div class="pager">
      <button class="btn btn-ghost" id="prevTeachers" ${page<=1?"disabled":""}>Prev</button>
      <span>Page ${page} / ${pages}</span>
      <button class="btn btn-ghost" id="nextTeachers" ${page>=pages?"disabled":""}>Next</button>
      <span id="teacherPage" data-page="${page}" hidden></span>
    </div>
  `;
  $("teacherFilterBtn").onclick = () => { $("teacherPage").dataset.page = "1"; renderTeachers(); };
  $("prevTeachers").onclick = () => { $("teacherPage").dataset.page = String(page - 1); renderTeachers(); };
  $("nextTeachers").onclick = () => { $("teacherPage").dataset.page = String(page + 1); renderTeachers(); };
  if ($("addTeacherBtn")) $("addTeacherBtn").onclick = () => teacherForm();
}

async function teacherForm(existing) {
  const courses = (await API.get("/api/courses")).data;
  const selected = new Set((existing?.courses || "").split(", ").filter(Boolean));
  openModal(`
    <h3>${existing ? "Edit Teacher" : "Add Teacher"}</h3>
    <form id="teacherForm" class="form-grid">
      <label>Full name<input class="field" name="full_name" required value="${escapeHtml(existing?.full_name || "")}" /></label>
      <label>Email<input class="field" name="email" type="email" required value="${escapeHtml(existing?.email || "")}" /></label>
      <label>Phone<input class="field" name="phone" required value="${escapeHtml(existing?.phone || "")}" /></label>
      <label>Qualification<input class="field" name="qualification" value="${escapeHtml(existing?.qualification || "")}" /></label>
      <label class="full">Assigned courses
        <select class="field" name="course_ids" multiple size="4">
          ${courses.map(c => `<option value="${c.id}" ${selected.has(c.name) ? "selected" : ""}>${escapeHtml(c.name)}</option>`).join("")}
        </select>
      </label>
      <label>Status<select class="field" name="status"><option>active</option><option ${existing?.status==="inactive"?"selected":""}>inactive</option></select></label>
      <div class="modal-actions full"><button class="btn btn-ghost" type="button" id="cancelModal">Cancel</button><button class="btn btn-green">Save</button></div>
    </form>
  `);
  $("cancelModal").onclick = closeModal;
  $("teacherForm").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const payload = {
      full_name: fd.get("full_name"), email: fd.get("email"), phone: fd.get("phone"),
      qualification: fd.get("qualification"), status: fd.get("status"),
      course_ids: [...e.target.course_ids.selectedOptions].map(o => Number(o.value)),
    };
    try {
      if (existing) await API.put(`/api/teachers/${existing.id}`, payload);
      else {
        const res = await API.post("/api/teachers", payload);
        toast(`Teacher created. Default password: ${res.data.default_password}`);
      }
      closeModal();
      await render();
    } catch (err) { toast(err.message, false); }
  };
}

async function renderCourses() {
  const q = $("courseSearch")?.value || "";
  const status = $("courseStatus")?.value || "";
  const res = await API.get(`/api/courses?q=${encodeURIComponent(q)}&status=${status}`);
  $("view").innerHTML = `
    <div class="page-head"><div><h1>Courses</h1><p>Programs, fees, teachers and enrollment capacity.</p></div>
      ${state.user.role === "admin" ? '<button class="btn btn-green" id="addCourseBtn">Add Course</button>' : ""}</div>
    <div class="toolbar">
      <input class="field" id="courseSearch" placeholder="Search courses" value="${escapeHtml(q)}" />
      <select class="field" id="courseStatus"><option value="">All statuses</option><option value="active" ${status==="active"?"selected":""}>active</option><option value="inactive" ${status==="inactive"?"selected":""}>inactive</option></select>
      <button class="btn btn-ghost" id="courseFilterBtn">Search</button>
    </div>
    <div class="grid-3">
      ${res.data.map(c => `<article class="panel">
        <h2>${escapeHtml(c.name)}</h2>
        <p style="color:var(--muted)">${escapeHtml(c.description || "")}</p>
        <p>${money(c.fee)} · ${escapeHtml(c.duration || "—")}</p>
        <p>Teacher: ${escapeHtml(c.teacher_name || "Unassigned")}</p>
        <p>Enrolled: ${c.enrolled} / ${c.max_students}</p>
        <p><span class="pill ${escapeHtml(c.status)}">${escapeHtml(c.status)}</span></p>
        <div class="row-actions">
          <button class="btn btn-ghost" data-view-course="${c.id}">View students</button>
          ${state.user.role === "admin" ? `<button class="btn btn-ghost" data-edit-course="${c.id}">Edit</button>
          <button class="btn btn-danger" data-del-course="${c.id}">Delete</button>` : ""}
        </div>
      </article>`).join("") || '<div class="empty">No courses found</div>'}
    </div>
  `;
  $("courseFilterBtn").onclick = () => renderCourses();
  if ($("addCourseBtn")) $("addCourseBtn").onclick = () => courseForm();
}

async function courseForm(existing) {
  const teachers = state.user.role === "admin" ? (await API.get("/api/teachers?page_size=100")).data.items : [];
  openModal(`
    <h3>${existing ? "Edit Course" : "Add Course"}</h3>
    <form id="courseForm" class="form-grid">
      <label>Course name<input class="field" name="name" required value="${escapeHtml(existing?.name || "")}" /></label>
      <label>Fee<input class="field" name="fee" type="number" min="0" required value="${existing?.fee || 0}" /></label>
      <label>Duration<input class="field" name="duration" value="${escapeHtml(existing?.duration || "")}" /></label>
      <label>Max students<input class="field" name="max_students" type="number" min="1" value="${existing?.max_students || 40}" /></label>
      <label>Teacher<select class="field" name="teacher_id"><option value="">Unassigned</option>
        ${teachers.map(t => `<option value="${t.id}" ${existing?.teacher_id===t.id?"selected":""}>${escapeHtml(t.full_name)}</option>`).join("")}
      </select></label>
      <label>Status<select class="field" name="status"><option>active</option><option ${existing?.status==="inactive"?"selected":""}>inactive</option></select></label>
      <label class="full">Description<textarea class="field" name="description">${escapeHtml(existing?.description || "")}</textarea></label>
      <div class="modal-actions full"><button class="btn btn-ghost" type="button" id="cancelModal">Cancel</button><button class="btn btn-green">Save</button></div>
    </form>
  `);
  $("cancelModal").onclick = closeModal;
  $("courseForm").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const payload = {
      name: fd.get("name"), description: fd.get("description"), fee: Number(fd.get("fee")),
      duration: fd.get("duration"), teacher_id: fd.get("teacher_id") ? Number(fd.get("teacher_id")) : null,
      max_students: Number(fd.get("max_students")), status: fd.get("status"),
    };
    try {
      if (existing) await API.put(`/api/courses/${existing.id}`, payload);
      else await API.post("/api/courses", payload);
      closeModal();
      toast("Course saved");
      await render();
    } catch (err) { toast(err.message, false); }
  };
}

async function renderAttendance() {
  if (state.user.role === "student") {
    const hist = await API.get("/api/attendance/history");
    const total = hist.data.length;
    const present = hist.data.filter(a => a.status === "present" || a.status === "late").length;
    const pct = total ? Math.round((present / total) * 1000) / 10 : 0;
    $("view").innerHTML = `
      <div class="page-head"><div><h1>My Attendance</h1><p>Your personal attendance history.</p></div></div>
      <div class="grid-3" style="margin-bottom:14px">
        <div class="panel"><h2>Attendance %</h2><p class="metric">${pct}%</p></div>
        <div class="panel"><h2>Present / Late</h2><p class="metric">${present}</p></div>
        <div class="panel"><h2>Records</h2><p class="metric">${total}</p></div>
      </div>
      <div class="table-wrap"><table><thead><tr><th>Date</th><th>Course</th><th>Status</th></tr></thead>
      <tbody>${hist.data.map(a => `<tr><td>${escapeHtml(a.date)}</td><td>${escapeHtml(a.course_name)}</td><td><span class="pill ${escapeHtml(a.status)}">${escapeHtml(a.status)}</span></td></tr>`).join("") || '<tr><td colspan="3">No attendance records</td></tr>'}</tbody></table></div>
    `;
    return;
  }
  const courses = (await API.get("/api/courses")).data;
  const now = new Date();
  const today = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
  $("view").innerHTML = `
    <div class="page-head"><div><h1>Attendance</h1><p>Mark, edit and review class attendance.</p></div></div>
    <div class="toolbar">
      <select class="field" id="attCourse">${courses.map(c => `<option value="${c.id}">${escapeHtml(c.name)}</option>`).join("")}</select>
      <input class="field" id="attDate" type="date" value="${today}" />
      <button class="btn btn-blue" id="loadRosterBtn">Load students</button>
      <button class="btn btn-green" id="saveAttBtn">Save attendance</button>
    </div>
    <div id="rosterBox" class="table-wrap"><div class="empty">Select a course and date to load students.</div></div>
    <div class="page-head" style="margin-top:18px"><div><h1 style="font-size:20px">History</h1></div></div>
    <div class="toolbar">
      <input class="field" id="histStart" type="date" />
      <input class="field" id="histEnd" type="date" />
      <button class="btn btn-ghost" id="histBtn">Filter history</button>
    </div>
    <div id="histBox"></div>
  `;
  $("loadRosterBtn").onclick = loadRoster;
  $("saveAttBtn").onclick = saveAttendance;
  $("histBtn").onclick = loadHistory;
  $("attCourse").onchange = loadRoster;
  $("attDate").onchange = loadRoster;
  await loadRoster();
  await loadHistory();
}

async function loadRoster() {
  const course_id = $("attCourse").value;
  const date = $("attDate").value;
  const res = await API.get(`/api/attendance/roster?course_id=${course_id}&date=${date}`);
  $("rosterBox").innerHTML = `<table><thead><tr><th>Student</th><th>ID</th><th>Present</th><th>Late</th><th>Absent</th></tr></thead>
    <tbody>${res.data.map(s => `<tr data-sid="${s.id}">
      <td>${escapeHtml(s.full_name)}</td><td>${escapeHtml(s.student_code)}</td>
      <td><input type="radio" name="st-${s.id}" value="present" ${!s.status || s.status==="present"?"checked":""} /></td>
      <td><input type="radio" name="st-${s.id}" value="late" ${s.status==="late"?"checked":""} /></td>
      <td><input type="radio" name="st-${s.id}" value="absent" ${s.status==="absent"?"checked":""} /></td>
    </tr>`).join("") || '<tr><td colspan="5">No enrolled students</td></tr>'}</tbody></table>`;
}

async function saveAttendance() {
  const records = [...$("rosterBox").querySelectorAll("tr[data-sid]")].map(tr => ({
    student_id: Number(tr.dataset.sid),
    status: tr.querySelector("input:checked").value,
  }));
  if (!records.length) { toast("No students to save.", false); return; }
  try {
    await API.post("/api/attendance", { course_id: Number($("attCourse").value), date: $("attDate").value, records });
    toast("Attendance saved");
    await loadHistory();
  } catch (err) { toast(err.message, false); }
}

async function loadHistory() {
  const start = $("histStart")?.value || "";
  const end = $("histEnd")?.value || "";
  const course = $("attCourse")?.value || "";
  const res = await API.get(`/api/attendance/history?course_id=${course}&start=${start}&end=${end}`);
  const total = res.data.length;
  const present = res.data.filter(a => a.status === "present" || a.status === "late").length;
  const pct = total ? Math.round((present / total) * 1000) / 10 : 0;
  $("histBox").innerHTML = `<p class="hint">Filtered attendance rate: ${pct}% (${present}/${total})</p>
    <div class="table-wrap"><table><thead><tr><th>Date</th><th>Student</th><th>Course</th><th>Status</th></tr></thead>
    <tbody>${res.data.slice(0, 80).map(a => `<tr><td>${escapeHtml(a.date)}</td><td>${escapeHtml(a.student_name)}</td><td>${escapeHtml(a.course_name)}</td><td><span class="pill ${escapeHtml(a.status)}">${escapeHtml(a.status)}</span></td></tr>`).join("") || '<tr><td colspan="4">No history found</td></tr>'}</tbody></table></div>`;
}

async function renderFees() {
  if (state.user.role === "teacher") { $("view").innerHTML = '<div class="error-box">Fee records are restricted to administrators and students.</div>'; return; }
  const q = $("feeSearch")?.value || "";
  const status = $("feeStatus")?.value || "";
  const [fees, payments] = await Promise.all([
    API.get(`/api/fees?q=${encodeURIComponent(q)}&status=${status}`),
    API.get("/api/payments"),
  ]);
  $("view").innerHTML = `
    <div class="page-head"><div><h1>Fees</h1><p>Track paid, partial and outstanding balances.</p></div></div>
    <div class="toolbar">
      <input class="field" id="feeSearch" placeholder="Search fees" value="${escapeHtml(q)}" />
      <select class="field" id="feeStatus"><option value="">All</option><option value="paid" ${status==="paid"?"selected":""}>paid</option><option value="unpaid" ${status==="unpaid"?"selected":""}>unpaid</option><option value="partial" ${status==="partial"?"selected":""}>partial</option></select>
      <button class="btn btn-ghost" id="feeFilterBtn">Filter</button>
    </div>
    <div class="table-wrap"><table>
      <thead><tr><th>Student</th><th>Course</th><th>Fee</th><th>Paid</th><th>Balance</th><th>Due date</th><th>Status</th><th>Actions</th></tr></thead>
      <tbody>${fees.data.map(f => `<tr>
        <td>${escapeHtml(f.student_name)} (${escapeHtml(f.student_code)})</td><td>${escapeHtml(f.course_name)}</td><td>${money(f.amount)}</td>
        <td>${money(f.paid_amount)}</td><td>${money(f.balance)}</td><td>${escapeHtml(f.due_date || "—")}</td><td><span class="pill ${escapeHtml(f.status)}">${escapeHtml(f.status)}</span></td>
        <td>${state.user.role === "admin" && f.status !== "paid" ? `<button class="btn btn-green" data-pay="${f.id}" data-balance="${f.balance}">Collect</button>` : "—"}</td>
      </tr>`).join("") || '<tr><td colspan="8">No fee records found</td></tr>'}</tbody>
    </table></div>
    <div class="page-head"><div><h1 style="font-size:20px">Payment history</h1></div></div>
    <div class="table-wrap"><table>
      <thead><tr><th>Receipt</th><th>Student</th><th>Course</th><th>Amount</th><th>Method</th><th>Date</th><th></th></tr></thead>
      <tbody>${payments.data.map(p => `<tr>
        <td>${escapeHtml(p.receipt_no)}</td><td>${escapeHtml(p.student_name)}</td><td>${escapeHtml(p.course_name)}</td><td>${money(p.amount)}</td><td>${escapeHtml(p.method)}</td><td>${escapeHtml(p.paid_at)}</td>
        <td><button class="btn btn-ghost" data-receipt="${p.id}">Print receipt</button></td>
      </tr>`).join("") || '<tr><td colspan="7">No payments yet</td></tr>'}</tbody>
    </table></div>
  `;
  $("feeFilterBtn").onclick = () => renderFees();
}

async function collectPayment(feeId, balance) {
  openModal(`
    <h3>Collect payment</h3>
    <form id="payForm" class="stack">
      <label>Amount<input class="field" name="amount" type="number" min="1" step="0.01" value="${Number(balance)}" required /></label>
      <label>Method<select class="field" name="method"><option>cash</option><option>card</option><option>bank</option></select></label>
      <p class="hint">Outstanding balance: ${money(balance)}</p>
      <div class="modal-actions"><button class="btn btn-ghost" type="button" id="cancelModal">Cancel</button><button class="btn btn-green">Record payment</button></div>
    </form>
  `);
  $("cancelModal").onclick = closeModal;
  $("payForm").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      const res = await API.post("/api/fees/pay", { fee_id: Number(feeId), amount: Number(fd.get("amount")), method: fd.get("method") });
      closeModal();
      toast(`Payment recorded: ${res.data.receipt_no}`);
      renderFees();
    } catch (err) { toast(err.message, false); }
  };
}

async function renderReports() {
  if (state.user.role === "student") { $("view").innerHTML = '<div class="error-box">Reports are not available for students.</div>'; return; }
  const res = await API.get("/api/reports");
  const d = res.data;
  $("view").innerHTML = `
    <div class="page-head"><div><h1>Reports</h1><p>Enrollment, attendance and collection summaries.</p></div>
      ${state.user.role === "admin" ? `<div class="row-actions">
        <button class="btn btn-ghost" id="expStudents">Export students</button>
        <button class="btn btn-ghost" id="expAtt">Export attendance</button>
        <button class="btn btn-ghost" id="expFees">Export fees</button>
      </div>` : ""}
    </div>
    <div class="grid-3">
      <div class="panel"><h2>Total students</h2><p class="metric">${d.students}</p></div>
      <div class="panel"><h2>Total teachers</h2><p class="metric">${d.teachers}</p></div>
      <div class="panel"><h2>Fee collected</h2><p class="metric">${d.fees ? money(d.fees.collected) : "Restricted"}</p></div>
    </div>
    <div class="grid-2" style="margin-top:14px">
      <div class="panel"><h2>Course enrollment</h2>
        <div class="table-wrap report-table"><table><thead><tr><th>Course</th><th>Enrolled</th><th>Capacity</th></tr></thead>
        <tbody>${d.enrollment.map(e => `<tr><td>${escapeHtml(e.name)}</td><td>${e.enrolled}</td><td>${e.max_students}</td></tr>`).join("")}</tbody></table></div>
      </div>
      <div class="panel"><h2>Attendance summary</h2>
        <div class="table-wrap report-table"><table><thead><tr><th>Course</th><th>Status</th><th>Total</th></tr></thead>
        <tbody>${d.attendance.map(a => `<tr><td>${escapeHtml(a.name)}</td><td><span class="pill ${escapeHtml(a.status)}">${escapeHtml(a.status)}</span></td><td>${a.total}</td></tr>`).join("") || '<tr><td colspan="3">No attendance data</td></tr>'}</tbody></table></div>
      </div>
    </div>
    ${d.unpaid?.length ? `<div class="panel" style="margin-top:14px"><h2>Unpaid fees</h2>
      <div class="table-wrap"><table><thead><tr><th>Student</th><th>Course</th><th>Balance</th><th>Status</th></tr></thead>
      <tbody>${d.unpaid.map(u => `<tr><td>${escapeHtml(u.full_name)}</td><td>${escapeHtml(u.course_name)}</td><td>${money(u.balance)}</td><td><span class="pill ${escapeHtml(u.status)}">${escapeHtml(u.status)}</span></td></tr>`).join("")}</tbody></table></div></div>` : ""}
    ${d.monthly?.length ? `<div class="panel" style="margin-top:14px"><h2>Monthly collection</h2>
      <div class="table-wrap"><table><thead><tr><th>Month</th><th>Collected</th></tr></thead>
      <tbody>${d.monthly.map(m => `<tr><td>${escapeHtml(m.month)}</td><td>${money(m.collected)}</td></tr>`).join("")}</tbody></table></div></div>` : ""}
  `;
  async function download(kind) {
    const blob = await API.get(`/api/reports/export?kind=${kind}`);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = `fakhir-${kind}.csv`; a.click();
    URL.revokeObjectURL(url);
  }
  if ($("expStudents")) $("expStudents").onclick = () => download("students");
  if ($("expAtt")) $("expAtt").onclick = () => download("attendance");
  if ($("expFees")) $("expFees").onclick = () => download("fees");
}

async function renderSettings() {
  const res = await API.get("/api/settings");
  const s = res.data.settings;
  $("view").innerHTML = `
    <div class="page-head"><div><h1>Settings</h1><p>Academy profile, account security and preferences.</p></div></div>
    <div class="grid-2">
      <form class="panel stack" id="profileForm">
        <h2>Account settings</h2>
        <label>Full name<input class="field" name="full_name" value="${escapeHtml(state.user.full_name)}" /></label>
        <label>Email<input class="field" name="email" value="${escapeHtml(state.user.email)}" /></label>
        <label>Phone<input class="field" name="phone" value="${escapeHtml(state.user.phone || "")}" /></label>
        <button class="btn btn-green">Save profile</button>
      </form>
      <form class="panel stack" id="passwordForm">
        <h2>Password changes</h2>
        <label>Current password<input class="field" type="password" name="current_password" required /></label>
        <label>New password<input class="field" type="password" name="new_password" minlength="8" required /></label>
        <label>Confirm password<input class="field" type="password" name="confirm_password" minlength="8" required /></label>
        <button class="btn btn-blue">Update password</button>
      </form>
    </div>
    ${state.user.role === "admin" ? `
    <form class="panel stack" id="academyForm" style="margin-top:14px">
      <h2>Academy profile</h2>
      <div class="form-grid">
        <label>Academy name<input class="field" name="academy_name" value="${escapeHtml(s.academy_name || "")}" /></label>
        <label>Tagline<input class="field" name="tagline" value="${escapeHtml(s.tagline || "")}" /></label>
        <label>Logo path<input class="field" name="logo" value="${escapeHtml(s.logo || "")}" /></label>
        <label>Email<input class="field" name="email" value="${escapeHtml(s.email || "")}" /></label>
        <label>Phone<input class="field" name="phone" value="${escapeHtml(s.phone || "")}" /></label>
        <label class="full">Address<input class="field" name="address" value="${escapeHtml(s.address || "")}" /></label>
        <label>Theme<select class="field" name="theme"><option ${s.theme==="dark"?"selected":""}>dark</option></select></label>
        <label>Email notifications<select class="field" name="notify_email"><option value="1">Enabled</option><option value="0" ${s.notify_email==="0"?"selected":""}>Disabled</option></select></label>
        <label>Attendance alerts<select class="field" name="notify_attendance"><option value="1">Enabled</option><option value="0" ${s.notify_attendance==="0"?"selected":""}>Disabled</option></select></label>
        <label>Fee alerts<select class="field" name="notify_fees"><option value="1">Enabled</option><option value="0" ${s.notify_fees==="0"?"selected":""}>Disabled</option></select></label>
      </div>
      <button class="btn btn-green">Save academy settings</button>
    </form>
    <div class="panel" style="margin-top:14px">
      <h2>User management</h2>
      <div class="table-wrap"><table><thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Status</th><th></th></tr></thead>
      <tbody>${res.data.users.map(u => `<tr>
        <td>${escapeHtml(u.full_name)}</td><td>${escapeHtml(u.email)}</td><td>${escapeHtml(u.role)}</td><td>${u.is_active ? "active" : "inactive"}</td>
        <td><button class="btn btn-ghost" data-toggle-user="${u.id}" data-active="${u.is_active ? 1 : 0}">${u.is_active ? "Deactivate" : "Activate"}</button></td>
      </tr>`).join("")}</tbody></table></div>
    </div>` : `<div class="panel" style="margin-top:14px"><h2>Preferences</h2><p>Theme is locked to the Fakhir Academy dark neon system.</p>
      <p>Email alerts: ${s.notify_email === "0" ? "Disabled" : "Enabled"} · Attendance: ${s.notify_attendance === "0" ? "Disabled" : "Enabled"} · Fees: ${s.notify_fees === "0" ? "Disabled" : "Enabled"}</p></div>`}
  `;
  $("profileForm").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      const updated = await API.put("/api/auth/profile", { full_name: fd.get("full_name"), email: fd.get("email"), phone: fd.get("phone") });
      state.user = updated.data.user;
      $("profileName").textContent = state.user.full_name;
      toast("Profile saved");
    } catch (err) { toast(err.message, false); }
  };
  $("passwordForm").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await API.post("/api/auth/change-password", {
        current_password: fd.get("current_password"),
        new_password: fd.get("new_password"),
        confirm_password: fd.get("confirm_password"),
      });
      toast("Password updated");
      e.target.reset();
    } catch (err) { toast(err.message, false); }
  };
  if ($("academyForm")) $("academyForm").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const payload = Object.fromEntries(fd.entries());
    try {
      await API.put("/api/settings", payload);
      state.settings = { ...state.settings, ...payload };
      toast("Academy settings saved");
    } catch (err) { toast(err.message, false); }
  };
}

async function renderActivity() {
  const res = await API.get("/api/activity");
  $("view").innerHTML = `
    <div class="page-head"><div><h1>Activity</h1><p>Latest academy events from the database.</p></div></div>
    <div class="panel activity-list">
      ${res.data.map(a => `<div class="activity-item"><div class="dot">${activityIcon(a.type)}</div><div>${escapeHtml(a.description)}</div><small>${escapeHtml(a.created_at)}</small></div>`).join("") || '<div class="empty">No activity yet</div>'}
    </div>
  `;
}

async function logout() {
  try { await API.post("/api/auth/logout"); } catch {}
  API.setToken("");
  location.href = "/login";
}

document.addEventListener("click", async (e) => {
  const link = e.target.closest("[data-link], [data-go]");
  if (link) {
    e.preventDefault();
    go(link.getAttribute("href") || link.dataset.go);
    $("sidebar").classList.remove("open");
    $("sidebarScrim").hidden = true;
  }
  if (e.target.closest("[data-action]")) {
    const action = e.target.closest("[data-action]").dataset.action;
    if (action === "add-student") studentForm();
    if (action === "add-teacher") teacherForm();
    if (action === "add-course") courseForm();
    if (action === "mark-attendance") go("/attendance");
  }
  const viewStudent = e.target.closest("[data-view-student]");
  if (viewStudent) {
    const detail = await API.get(`/api/students/${viewStudent.dataset.viewStudent}`);
    renderStudentProfile(detail.data);
  }
  const editStudent = e.target.closest("[data-edit-student]");
  if (editStudent) {
    const detail = await API.get(`/api/students/${editStudent.dataset.editStudent}`);
    studentForm({ ...detail.data.student, course_id: detail.data.enrollments[0]?.course_id });
  }
  const delStudent = e.target.closest("[data-del-student]");
  if (delStudent && await confirmDialog("Delete this student and related records?")) {
    await API.del(`/api/students/${delStudent.dataset.delStudent}`);
    toast("Student deleted");
    renderStudents();
  }
  const viewTeacher = e.target.closest("[data-view-teacher]");
  if (viewTeacher) {
    const d = (await API.get(`/api/teachers/${viewTeacher.dataset.viewTeacher}`)).data;
    $("view").innerHTML = `<div class="page-head"><div><h1>${escapeHtml(d.teacher.full_name)}</h1><p>${escapeHtml(d.teacher.qualification || "")}</p></div>
      <button class="btn btn-ghost" data-go="/teachers">Back</button></div>
      <div class="grid-2"><div class="panel"><h2>Assigned courses</h2>${d.courses.map(c => `<p>${escapeHtml(c.name)}</p>`).join("") || "None"}</div>
      <div class="panel"><h2>Assigned students</h2>${d.students.map(s => `<p>${escapeHtml(s.full_name)}</p>`).join("") || "None"}</div></div>
      <div class="panel" style="margin-top:14px"><h2>Attendance records</h2>${d.attendance.map(a => `<p>${escapeHtml(a.date)} · ${escapeHtml(a.status)}: ${a.total}</p>`).join("") || "None"}</div>`;
  }
  const editTeacher = e.target.closest("[data-edit-teacher]");
  if (editTeacher) {
    const d = (await API.get(`/api/teachers/${editTeacher.dataset.editTeacher}`)).data;
    teacherForm({ ...d.teacher, courses: d.courses.map(c => c.name).join(", ") });
  }
  const delTeacher = e.target.closest("[data-del-teacher]");
  if (delTeacher && await confirmDialog("Delete this teacher?")) {
    await API.del(`/api/teachers/${delTeacher.dataset.delTeacher}`);
    toast("Teacher deleted");
    renderTeachers();
  }
  const viewCourse = e.target.closest("[data-view-course]");
  if (viewCourse) {
    const d = (await API.get(`/api/courses/${viewCourse.dataset.viewCourse}`)).data;
    openModal(`<h3>${escapeHtml(d.course.name)} students</h3>${d.students.map(s => `<p>${escapeHtml(s.student_code)} · ${escapeHtml(s.full_name)}</p>`).join("") || "No enrolled students"}
      <div class="modal-actions"><button class="btn btn-ghost" id="cancelModal">Close</button></div>`);
    $("cancelModal").onclick = closeModal;
  }
  const editCourse = e.target.closest("[data-edit-course]");
  if (editCourse) {
    const d = (await API.get(`/api/courses/${editCourse.dataset.editCourse}`)).data;
    courseForm(d.course);
  }
  const delCourse = e.target.closest("[data-del-course]");
  if (delCourse && await confirmDialog("Delete this course?")) {
    await API.del(`/api/courses/${delCourse.dataset.delCourse}`);
    toast("Course deleted");
    renderCourses();
  }
  const pay = e.target.closest("[data-pay]");
  if (pay) collectPayment(pay.dataset.pay, pay.dataset.balance);
  const receipt = e.target.closest("[data-receipt]");
  if (receipt) {
    const d = (await API.get(`/api/receipts/${receipt.dataset.receipt}`)).data;
    const w = window.open("", "_blank");
    w.document.write(`<html><body style="font-family:sans-serif;padding:24px">
      <h1>${escapeHtml(d.settings.academy_name || "Fakhir Academy")}</h1>
      <h2>Payment Receipt</h2>
      <p>Receipt: ${escapeHtml(d.receipt.receipt_no)}</p>
      <p>Student: ${escapeHtml(d.receipt.student_name)} (${escapeHtml(d.receipt.student_code)})</p>
      <p>Course: ${escapeHtml(d.receipt.course_name)}</p>
      <p>Amount: Rs. ${escapeHtml(d.receipt.amount)}</p>
      <p>Date: ${escapeHtml(d.receipt.paid_at)}</p>
      <p>Status: ${escapeHtml(d.receipt.fee_status)}</p>
      <script>window.print()<\/script>
    </body></html>`);
  }
  const toggleUser = e.target.closest("[data-toggle-user]");
  if (toggleUser) {
    await API.put(`/api/users/${toggleUser.dataset.toggleUser}`, { is_active: toggleUser.dataset.active !== "1" });
    toast("User updated");
    renderSettings();
  }
  if ($("notifyPanel") && !$("notifyPanel").contains(e.target) && e.target.id !== "notifyBtn" && !$("notifyBtn")?.contains(e.target)) {
    $("notifyPanel").classList.remove("open");
  }
  if ($("profileBtn") && !$("profileBtn").contains(e.target)) $("profileMenu").classList.remove("open");
  if ($("searchResults") && !$("searchResults").contains(e.target) && e.target.id !== "searchInput") $("searchResults").classList.remove("open");
});

$("modalBack").addEventListener("click", (e) => { if (e.target.id === "modalBack") closeModal(); });
$("logoutBtn").onclick = logout;
$("logoutMenu").onclick = logout;
$("menuBtn").onclick = () => {
  $("sidebar").classList.toggle("open");
  $("sidebarScrim").hidden = !$("sidebar").classList.contains("open");
};
$("sidebarScrim").onclick = () => { $("sidebar").classList.remove("open"); $("sidebarScrim").hidden = true; };
$("notifyBtn").onclick = () => $("notifyPanel").classList.toggle("open");
$("profileBtn").onclick = (e) => { e.stopPropagation(); $("profileMenu").classList.toggle("open"); };
$("profileBtn").addEventListener("keydown", (e) => {
  if (e.key === "Enter" || e.key === " ") { e.preventDefault(); $("profileMenu").classList.toggle("open"); }
});
$("searchInput").addEventListener("input", async (e) => {
  const q = e.target.value.trim();
  if (!q) { $("searchResults").classList.remove("open"); return; }
  const res = await API.get(`/api/search?q=${encodeURIComponent(q)}`);
  const items = [
    ...res.data.students.map(s => ({ label: `Student: ${s.full_name}`, go: "/students" })),
    ...res.data.teachers.map(t => ({ label: `Teacher: ${t.full_name}`, go: "/teachers" })),
    ...res.data.courses.map(c => ({ label: `Course: ${c.name}`, go: "/courses" })),
  ];
  $("searchResults").innerHTML = items.map(i => `<button data-go="${i.go}">${escapeHtml(i.label)}</button>`).join("") || "<div class='empty'>No matches</div>";
  $("searchResults").classList.add("open");
});
document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    $("searchInput").focus();
  }
  if (e.key === "Escape") {
    closeModal();
    $("notifyPanel").classList.remove("open");
    $("profileMenu").classList.remove("open");
    $("searchResults").classList.remove("open");
  }
});
window.addEventListener("popstate", render);

function startParticles() {
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const canvas = $("particles");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  let w, h, parts, raf;
  function resize() {
    w = canvas.width = window.innerWidth;
    h = canvas.height = window.innerHeight;
    parts = Array.from({ length: 28 }, () => ({
      x: Math.random() * w, y: Math.random() * h, r: Math.random() * 1.5 + .3,
      vx: (Math.random() - .5) * .22, vy: (Math.random() - .5) * .22,
      c: Math.random() > .5 ? "rgba(0,140,255,.32)" : "rgba(57,255,0,.24)",
    }));
  }
  function tick() {
    ctx.clearRect(0, 0, w, h);
    parts.forEach(p => {
      p.x += p.vx; p.y += p.vy;
      if (p.x < 0 || p.x > w) p.vx *= -1;
      if (p.y < 0 || p.y > h) p.vy *= -1;
      ctx.beginPath(); ctx.fillStyle = p.c; ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.fill();
    });
    raf = requestAnimationFrame(tick);
  }
  resize(); tick();
  window.addEventListener("resize", resize);
}

startParticles();
boot();
