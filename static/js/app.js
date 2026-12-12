"use strict";

const DAY_START = 8;
const DAY_END = 21;

const $ = (id) => document.getElementById(id);
const els = {
  minCapacity: $("minCapacity"), roomList: $("roomList"), form: $("bookingForm"), room: $("room"),
  date: $("date"), start: $("start_time"), end: $("end_time"), formAlert: $("formAlert"),
  calDate: $("calDate"), calendar: $("calendar"), rows: $("bookingRows"), empty: $("emptyBookings"), toast: $("toast"),
};
let rooms = [];
let allRooms = [];
function getCookie(name) {
  const m = document.cookie.split("; ").find((c) => c.startsWith(name + "="));
  return m ? decodeURIComponent(m.split("=")[1]) : "";
}

async function api(url, options = {}) {
  const opts = { headers: { "Content-Type": "application/json", "X-CSRFToken": getCookie("csrftoken") }, ...options };
  let res;
  try {
    res = await fetch(url, opts);
  } catch (e) {
    throw { status: 0, error: "Нет связи с сервером. Проверьте подключение и повторите." };
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw { status: res.status, ...data };
  return data;
}

function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  Object.assign(node, props);
  children.forEach((c) => node.append(c));
  return node;
}

let toastTimer;
function toast(message, kind = "ok") {
  els.toast.textContent = message;
  els.toast.className = "toast " + kind;
  els.toast.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (els.toast.hidden = true), 3500);
}

const toMinutes = (hhmm) => { const [h, m] = hhmm.split(":").map(Number); return h * 60 + m; };
const formatDate = (iso) => { const [y, m, d] = iso.split("-"); return `${d}.${m}.${y}`; };
async function loadRooms() {
  const q = els.minCapacity.value.trim();
  const url = "/api/rooms/" + (q !== "" ? "?min_capacity=" + encodeURIComponent(q) : "");
  try {
    const data = await api(url);
    rooms = data.rooms;
  } catch (e) {
    toast(e.error || "Не удалось загрузить аудитории.", "bad");
    return;
  }
  renderRooms();
}

function renderRooms() {
  els.roomList.replaceChildren();
  if (!rooms.length) {
    els.roomList.append(el("li", { className: "muted", textContent: "Нет аудиторий с такой вместимостью." }));
  }
  rooms.forEach((r) => {
    const li = el("li", { tabIndex: 0 },
      el("span", { className: "num", textContent: "Ауд. " + r.number }),
      el("span", { className: "cap", textContent: r.capacity + " мест" }),
      el("span", { className: "eq", textContent: r.equipment || "Без специального оборудования" }));
    if (String(r.id) === els.room.value) li.classList.add("selected");
    const pick = () => { els.room.value = String(r.id); renderRooms(); };
    li.addEventListener("click", pick);
    li.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(); } });
    els.roomList.append(li);
  });
  const previous = els.room.value;
  els.room.replaceChildren(el("option", { value: "", textContent: "— выберите аудиторию —" }));
  rooms.forEach((r) => els.room.append(el("option", { value: r.id, textContent: `${r.number} — ${r.capacity} мест` })));
  els.room.value = rooms.some((r) => String(r.id) === previous) ? previous : "";
}
function clearErrors() {
  els.formAlert.hidden = true;
  document.querySelectorAll(".err").forEach((s) => (s.textContent = ""));
  document.querySelectorAll(".field.invalid").forEach((f) => f.classList.remove("invalid"));
}

function showFieldError(field, message) {
  const slot = document.querySelector(`.err[data-for="${field}"]`);
  if (!slot) { showAlert(message); return; }
  slot.textContent = message;
  slot.closest(".field").classList.add("invalid");
}

function showAlert(message) {
  els.formAlert.textContent = message;
  els.formAlert.hidden = false;
}

function validateClient(data) {
  const errors = {};
  if (!data.room) errors.room = "Выберите аудиторию.";
  if (data.teacher_name.trim().split(/\s+/).filter(Boolean).length < 2) errors.teacher_name = "Введите фамилию и имя (ФИО полностью).";
  if (!data.date) errors.date = "Укажите дату.";
  if (!data.start_time) errors.start_time = "Укажите время начала.";
  if (!data.end_time) errors.end_time = "Укажите время окончания.";
  if (data.start_time && data.end_time && toMinutes(data.start_time) >= toMinutes(data.end_time)) {
    errors.end_time = "Время начала должно быть раньше времени окончания.";
  }
  return errors;
}

els.form.addEventListener("submit", async (e) => {
  e.preventDefault();
  clearErrors();
  const data = Object.fromEntries(new FormData(els.form).entries());
  const clientErrors = validateClient(data);
  if (Object.keys(clientErrors).length) {
    Object.entries(clientErrors).forEach(([f, m]) => showFieldError(f, m));
    return;
  }
  const button = els.form.querySelector("button[type=submit]");
  button.disabled = true;
  try {
    await api("/api/bookings/", { method: "POST", body: JSON.stringify(data) });
    toast("Бронирование создано.");
    els.form.teacher_name.value = "";
    els.form.purpose.value = "";
    els.calDate.value = data.date;
    await refreshBookings();
  } catch (err) {
    if (err.errors) {
      Object.entries(err.errors).forEach(([f, msgs]) => (f === "__all__" ? showAlert(msgs[0]) : showFieldError(f, msgs[0])));
    } else {
      showAlert(err.error || "Не удалось создать бронирование.");
    }
    if (err.status === 409) await refreshBookings();
  } finally {
    button.disabled = false;
  }
});
async function renderCalendar() {
  const date = els.calDate.value;
  els.calendar.replaceChildren();
  if (!date) return;
  let bookings;
  try {
    bookings = (await api("/api/bookings/?date=" + encodeURIComponent(date))).bookings;
  } catch (e) {
    els.calendar.append(el("p", { className: "muted", textContent: e.error || "Не удалось загрузить занятость." }));
    return;
  }
  const hours = DAY_END - DAY_START;
  const total = hours * 60;
  els.calendar.style.setProperty("--hours", hours);

  const ticks = el("div", { className: "cal-ticks" });
  for (let h = DAY_START; h <= DAY_END; h++) {
    const s = el("span", { textContent: String(h).padStart(2, "0") + ":00" });
    s.style.left = ((h - DAY_START) / hours) * 100 + "%";
    ticks.append(s);
  }
  els.calendar.append(el("div", { className: "cal-row" }, el("div"), ticks));

  allRooms.forEach((r) => {
    const track = el("div", { className: "cal-track" });
    bookings.filter((b) => b.room_id === r.id).forEach((b) => {
      const from = Math.max(toMinutes(b.start_time), DAY_START * 60);
      const to = Math.min(toMinutes(b.end_time), DAY_END * 60);
      if (to <= from) return;
      const slot = el("div", { className: "slot", title: `${b.start_time}–${b.end_time}, ${b.teacher_name}${b.purpose ? " — " + b.purpose : ""}` },
        el("b", { textContent: `${b.start_time}–${b.end_time}` }), b.teacher_name);
      slot.style.left = ((from - DAY_START * 60) / total) * 100 + "%";
      slot.style.width = ((to - from) / total) * 100 + "%";
      track.append(slot);
    });
    els.calendar.append(el("div", { className: "cal-row" },
      el("div", { className: "cal-label" }, "Ауд. " + r.number, el("small", { textContent: r.capacity + " мест" })), track));
  });
}
async function renderBookingList() {
  let bookings;
  try {
    bookings = (await api("/api/bookings/")).bookings;
  } catch (e) {
    toast(e.error || "Не удалось загрузить бронирования.", "bad");
    return;
  }
  els.rows.replaceChildren();
  els.empty.hidden = bookings.length > 0;
  bookings.forEach((b) => {
    const cancel = el("button", { className: "danger", type: "button", textContent: "Отменить" });
    cancel.addEventListener("click", () => cancelBooking(b));
    els.rows.append(el("tr", {},
      el("td", { textContent: formatDate(b.date) }),
      el("td", { className: "time", textContent: `${b.start_time}–${b.end_time}` }),
      el("td", { textContent: b.room_number }),
      el("td", { textContent: b.teacher_name }),
      el("td", { textContent: b.purpose }),
      el("td", {}, cancel)));
  });
}

async function cancelBooking(b) {
  if (!confirm(`Отменить бронирование ауд. ${b.room_number}, ${formatDate(b.date)} ${b.start_time}–${b.end_time} (${b.teacher_name})?`)) return;
  try {
    await api(`/api/bookings/${b.id}/`, { method: "DELETE" });
    toast("Бронирование отменено.");
  } catch (e) {
    toast(e.error || "Не удалось отменить бронирование.", "bad");
  }
  await refreshBookings();
}

const refreshBookings = () => Promise.all([renderBookingList(), renderCalendar()]);
let filterTimer;
els.minCapacity.addEventListener("input", () => { clearTimeout(filterTimer); filterTimer = setTimeout(loadRooms, 250); });
els.calDate.addEventListener("change", renderCalendar);
els.date.addEventListener("change", () => { if (els.date.value) { els.calDate.value = els.date.value; renderCalendar(); } });

(async function init() {
  try { allRooms = (await api("/api/rooms/")).rooms; } catch (e) { toast(e.error || "Ошибка загрузки.", "bad"); }
  await loadRooms();
  await refreshBookings();
})();
