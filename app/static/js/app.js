/**
 * Smart Meeting Room Booking System — Frontend Application
 *
 * Responsibilities:
 *  • Live clock and dashboard stats
 *  • Room availability cards (updated on filter or auto-refresh)
 *  • Bookings table with date / room filters
 *  • Booking creation modal
 *  • Delete confirmation modal
 *  • Toast notifications
 *  • 30-second auto-refresh cycle
 */

"use strict";

// ============================================================
// State
// ============================================================
const state = {
  filterDate:        "",
  filterStartTime:   "",
  filterEndTime:     "",
  filterAttendees:   1,
  selectedRoomId:    null,
  selectedRoomCap:   0,
  deleteTargetId:    null,
  refreshTimer:      null,
};

// ============================================================
// Initialisation
// ============================================================
document.addEventListener("DOMContentLoaded", () => {
  setDefaultFilters();
  populateRoomDropdown();
  startClock();
  Promise.all([loadRoomCards(), loadStats(), loadBookingsTable()]);
  startAutoRefresh();
});

// ============================================================
// Clock
// ============================================================
function startClock() {
  const tick = () => {
    const now  = new Date();
    const time = now.toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
    const date = now.toLocaleDateString("en-US", { weekday: "long", year: "numeric", month: "long", day: "numeric" });
    setEl("liveClock", time);
    setEl("liveDate",  date);
  };
  tick();
  setInterval(tick, 1000);
}

// ============================================================
// Default filter values
// ============================================================
function setDefaultFilters() {
  const today = todayStr();
  state.filterDate = today;

  const now = new Date();
  let h = now.getHours();
  let m = now.getMinutes();

  // Round up to next 30-minute boundary
  if (m > 0 && m <= 30)      { m = 30; }
  else if (m > 30)            { m = 0; h++; }

  // Clamp to office hours (09:00 – 17:30 for start, 18:00 for end)
  if (h < 9)                  { h = 9;  m = 0; }
  if (h > 17 || (h === 17 && m > 30)) { h = 17; m = 30; }

  const startH = h;
  const startM = m;
  let endH = h + 1;
  let endM = m;
  if (endH > 18 || (endH === 18 && endM > 0)) { endH = 18; endM = 0; }

  state.filterStartTime = pad2(startH) + ":" + pad2(startM);
  state.filterEndTime   = pad2(endH)   + ":" + pad2(endM);
  state.filterAttendees = 1;

  setVal("filterDate",      today);
  setVal("filterStartTime", state.filterStartTime);
  setVal("filterEndTime",   state.filterEndTime);
  setVal("filterAttendees", 1);
  setVal("tableDate",       today);
}

// ============================================================
// Stats
// ============================================================
async function loadStats() {
  try {
    const [rooms, bookings] = await Promise.all([
      fetchJSON("/api/rooms/status"),
      fetchJSON("/api/bookings?booking_date=" + todayStr()),
    ]);
    const available = rooms.filter(r => r.is_available).length;
    setEl("statTotal",     rooms.length);
    setEl("statAvailable", available);
    setEl("statOccupied",  rooms.length - available);
    setEl("statToday",     bookings.length);
  } catch (_) { /* stats are non-critical */ }
}

// ============================================================
// Room cards
// ============================================================
async function loadRoomCards() {
  const container = qs("#roomCardsContainer");
  container.innerHTML = spinnerRow();

  const params = new URLSearchParams({
    booking_date:    state.filterDate,
    start_time:      state.filterStartTime,
    end_time:        state.filterEndTime,
    attendees_count: state.filterAttendees,
  });

  try {
    const rooms = await fetchJSON("/api/available?" + params);
    renderRoomCards(rooms);

    const avail = rooms.filter(r => r.is_available).length;
    setEl("availableCount", avail + " / " + rooms.length + " available");
  } catch (err) {
    container.innerHTML =
      `<div class="col-12"><div class="alert alert-danger">
        <i class="bi bi-exclamation-triangle me-2"></i>${esc(err.message)}
       </div></div>`;
  }
}

function renderRoomCards(rooms) {
  const container = qs("#roomCardsContainer");
  if (!rooms?.length) {
    container.innerHTML =
      `<div class="col-12 text-center py-5 text-muted">
         <i class="bi bi-building fs-2 d-block mb-2 opacity-25"></i>No rooms found.
       </div>`;
    return;
  }

  container.innerHTML = rooms.map((room, idx) => {
    const avail      = room.is_available;
    const statusCls  = avail ? "available" : "occupied";
    const badgeCls   = avail ? "bg-success" : "bg-danger";
    const statusText = avail ? "Available"  : "Occupied";
    const btnCls     = avail ? "btn-success" : "btn-secondary";
    const btnLabel   = avail ? "Book Now"    : "Currently Occupied";
    const animDelay  = (idx * 0.05).toFixed(2) + "s";

    const bookingInfo = !avail && room.current_booking
      ? `<div class="alert alert-danger mb-3">
           <div class="fw-semibold mb-1">
             <i class="bi bi-calendar-event me-1"></i>${esc(room.current_booking.title)}
           </div>
           <small>
             <i class="bi bi-clock me-1"></i>${fmt12h(room.current_booking.start_time)} – ${fmt12h(room.current_booking.end_time)}<br>
             <i class="bi bi-person me-1"></i>${esc(room.current_booking.organizer)}
           </small>
         </div>`
      : "";

    const bookAction = avail
      ? `onclick="openBookingModal(${room.id},'${esc(room.name).replace(/'/g,"\\'")}',${room.capacity})"`
      : "disabled";

    return `
      <div class="col-sm-6 col-lg-4">
        <div class="room-card card h-100 ${statusCls}" style="animation-delay:${animDelay}">
          <div class="card-body d-flex flex-column p-4">
            <div class="d-flex justify-content-between align-items-start mb-3">
              <span class="badge ${badgeCls} status-badge">${statusText}</span>
              <div class="room-icon-wrapper">
                <i class="bi ${room.icon || "bi-door-open"} fs-4"></i>
              </div>
            </div>
            <h5 class="card-title mb-1 fw-bold">${esc(room.name)}</h5>
            <p class="card-text text-muted small mb-3 flex-grow-1">${esc(room.description || "")}</p>
            <div class="capacity-badge mb-3">
              <span class="badge bg-light text-dark border">
                <i class="bi bi-people-fill me-1"></i>Up to ${room.capacity} people
              </span>
            </div>
            ${bookingInfo}
            <button class="btn ${btnCls} w-100 mt-auto" ${bookAction}>
              <i class="bi bi-calendar-plus me-1"></i>${btnLabel}
            </button>
          </div>
        </div>
      </div>`;
  }).join("");
}

// ============================================================
// Check Availability (filter button)
// ============================================================
async function checkAvailability() {
  const date  = getVal("filterDate");
  const start = getVal("filterStartTime");
  const end   = getVal("filterEndTime");
  const att   = parseInt(getVal("filterAttendees")) || 1;

  if (!date || !start || !end) {
    showToast("warning", "Please fill in all filter fields.");
    return;
  }
  if (start >= end) {
    showToast("warning", "End time must be after start time.");
    return;
  }
  if (start < "09:00" || end > "18:00") {
    showToast("warning", "Please keep times within office hours (09:00 – 18:00).");
    return;
  }

  state.filterDate        = date;
  state.filterStartTime   = start;
  state.filterEndTime     = end;
  state.filterAttendees   = att;

  await Promise.all([loadRoomCards(), loadStats()]);
}

// ============================================================
// Bookings table
// ============================================================
async function loadBookingsTable() {
  const date    = getVal("tableDate") || todayStr();
  const roomId  = getVal("tableRoomFilter");
  const history = qs("#includeHistory").checked;

  const params = new URLSearchParams({ booking_date: date });
  if (roomId)  params.append("room_id",          roomId);
  if (history) params.append("include_inactive", "true");

  const tbody = qs("#bookingsTableBody");
  tbody.innerHTML = `<tr><td colspan="9" class="text-center py-4 text-muted">
    <span class="spinner-border spinner-border-sm text-primary me-2" role="status"></span>Loading…
  </td></tr>`;

  try {
    const bookings = await fetchJSON("/api/bookings?" + params);
    renderBookingsTable(bookings);
  } catch (err) {
    tbody.innerHTML =
      `<tr><td colspan="9" class="text-center text-danger py-3">
         <i class="bi bi-exclamation-triangle me-1"></i>${esc(err.message)}
       </td></tr>`;
  }
}

function renderBookingsTable(bookings) {
  const tbody = qs("#bookingsTableBody");
  setEl("bookingsCount", bookings.length);

  if (!bookings?.length) {
    tbody.innerHTML = `
      <tr><td colspan="9">
        <div class="empty-state text-center">
          <i class="bi bi-calendar-x d-block mb-2"></i>
          No bookings found for the selected criteria.
        </div>
      </td></tr>`;
    return;
  }

  const now         = new Date();
  const currentDate = todayStr();
  const currentTime = pad2(now.getHours()) + ":" + pad2(now.getMinutes());

  tbody.innerHTML = bookings.map((b, idx) => {
    const { label, cls, pulse } = bookingStatus(b, currentDate, currentTime);
    const rowCls = !b.is_active ? "table-secondary opacity-75" : "";

    return `
      <tr class="${rowCls}">
        <td class="ps-3 text-muted">${idx + 1}</td>
        <td><span class="badge bg-primary bg-opacity-10 text-primary border border-primary border-opacity-25 fw-normal">${esc(b.room_name)}</span></td>
        <td class="fw-semibold">${esc(b.title)}</td>
        <td>${esc(b.organizer)}</td>
        <td><i class="bi bi-people me-1 text-muted"></i>${b.attendees_count}</td>
        <td class="text-nowrap">${fmtDate(b.booking_date)}</td>
        <td class="text-nowrap"><i class="bi bi-clock me-1 text-muted"></i>${fmt12h(b.start_time)} – ${fmt12h(b.end_time)}</td>
        <td><span class="${cls}${pulse ? " pulse" : ""}">${label}</span></td>
        <td>
          ${b.is_active
            ? `<button class="btn btn-outline-danger btn-sm"
                 title="Cancel booking"
                 onclick="confirmDeleteBooking(${b.id},'${esc(b.room_name).replace(/'/g,"\\'")}','${esc(b.title).replace(/'/g,"\\'")}')">
                 <i class="bi bi-trash"></i>
               </button>`
            : `<span class="text-muted">—</span>`
          }
        </td>
      </tr>`;
  }).join("");
}

function bookingStatus(b, currentDate, currentTime) {
  if (!b.is_active)           return { label: "Completed",   cls: "status-completed"  };
  if (b.booking_date > currentDate) return { label: "Scheduled",   cls: "status-scheduled"  };
  if (b.booking_date < currentDate) return { label: "Past",        cls: "status-completed"  };
  // Same day
  if (currentTime < b.start_time)   return { label: "Upcoming",    cls: "status-upcoming"   };
  if (currentTime < b.end_time)     return { label: "In Progress",  cls: "status-inprogress", pulse: true };
  return                                   { label: "Ended",        cls: "status-ended"      };
}

// ============================================================
// Populate room dropdown (bookings filter)
// ============================================================
async function populateRoomDropdown() {
  try {
    const rooms = await fetchJSON("/api/rooms");
    const sel   = qs("#tableRoomFilter");
    rooms.forEach(r => {
      const opt     = document.createElement("option");
      opt.value     = r.id;
      opt.textContent = r.name.split("–")[0].trim();   // short name
      sel.appendChild(opt);
    });
  } catch (_) {}
}

// ============================================================
// Booking Modal
// ============================================================
function openBookingModal(roomId, roomName, capacity) {
  state.selectedRoomId  = roomId;
  state.selectedRoomCap = capacity;

  setVal("bookRoomId",     roomId);
  setVal("bookRoomName",   roomName);
  setVal("bookDate",       state.filterDate);
  setVal("bookStartTime",  state.filterStartTime);
  setVal("bookEndTime",    state.filterEndTime);
  setVal("bookTitle",      "");
  setVal("bookOrganizer",  "");
  setVal("bookAttendees",  Math.min(state.filterAttendees, capacity));
  qs("#bookAttendees").max = capacity;
  setEl("capacityInfo",   "Max: " + capacity + " people");
  hideEl("bookingFormError");

  showModal("bookingModal");
}

async function submitBooking() {
  const btn   = qs("#submitBookingBtn");
  const errEl = qs("#bookingFormError");

  const roomId    = parseInt(getVal("bookRoomId"));
  const title     = getVal("bookTitle").trim();
  const organizer = getVal("bookOrganizer").trim();
  const date      = getVal("bookDate");
  const start     = getVal("bookStartTime");
  const end       = getVal("bookEndTime");
  const attendees = parseInt(getVal("bookAttendees"));

  // Client-side guard
  if (!title)     return showInlineError(errEl, "Meeting title is required.");
  if (!organizer) return showInlineError(errEl, "Organizer name is required.");
  if (!date || !start || !end) return showInlineError(errEl, "Please fill in all date/time fields.");
  if (start >= end) return showInlineError(errEl, "End time must be after start time.");
  if (start < "09:00" || end > "18:00")
    return showInlineError(errEl, "Bookings must be within office hours (09:00 AM – 06:00 PM).");
  if (attendees < 1 || attendees > state.selectedRoomCap)
    return showInlineError(errEl, `Attendees must be between 1 and ${state.selectedRoomCap}.`);

  btn.disabled  = true;
  btn.innerHTML = `<span class="spinner-border spinner-border-sm me-1"></span>Booking…`;
  hideEl("bookingFormError");

  try {
    const res = await fetch("/api/book", {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        room_id:         roomId,
        title,
        organizer,
        booking_date:    date,
        start_time:      start,
        end_time:        end,
        attendees_count: attendees,
      }),
    });

    if (res.ok) {
      const data = await res.json();
      hideModal("bookingModal");
      showToast("success", `✓ "${data.title}" booked in ${data.room_name}`);
      await refreshAll();
    } else {
      const err = await res.json();
      showInlineError(errEl, err.detail || "Failed to create booking.");
    }
  } catch (_) {
    showInlineError(errEl, "Network error — please try again.");
  } finally {
    btn.disabled  = false;
    btn.innerHTML = `<i class="bi bi-check-circle me-1"></i>Confirm Booking`;
  }
}

// ============================================================
// Delete Modal
// ============================================================
function confirmDeleteBooking(bookingId, roomName, title) {
  state.deleteTargetId = bookingId;
  setEl("deleteBookingLabel", `"${title}" in ${roomName}`);
  showModal("deleteModal");
}

async function executeDelete() {
  if (!state.deleteTargetId) return;

  const btn = qs("#confirmDeleteBtn");
  btn.disabled  = true;
  btn.innerHTML = `<span class="spinner-border spinner-border-sm me-1"></span>Cancelling…`;

  try {
    const res = await fetch(`/api/bookings/${state.deleteTargetId}`, { method: "DELETE" });

    if (res.ok) {
      const data = await res.json();
      hideModal("deleteModal");
      showToast("success", data.message || "Booking cancelled.");
      state.deleteTargetId = null;
      await refreshAll();
    } else {
      const err = await res.json();
      showToast("danger", err.detail || "Failed to cancel booking.");
    }
  } catch (_) {
    showToast("danger", "Network error — please try again.");
  } finally {
    btn.disabled  = false;
    btn.innerHTML = `<i class="bi bi-trash me-1"></i>Cancel Booking`;
  }
}

// ============================================================
// Auto-refresh (every 30 s)
// ============================================================
function startAutoRefresh() {
  if (state.refreshTimer) clearInterval(state.refreshTimer);
  state.refreshTimer = setInterval(() => refreshAll(), 30_000);
}

async function refreshAll() {
  updateRefreshBadge();
  await Promise.all([loadRoomCards(), loadStats(), loadBookingsTable()]);
}

function updateRefreshBadge() {
  const el = qs("#lastRefreshed");
  if (el) {
    const t = new Date().toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit" });
    el.textContent = "Last updated: " + t;
  }
}

// ============================================================
// Toast notifications
// ============================================================
function showToast(type, message) {
  const colors = {
    success: "bg-success",
    danger:  "bg-danger",
    warning: "bg-warning text-dark",
    info:    "bg-info    text-dark",
  };
  const icons = {
    success: "bi-check-circle-fill",
    danger:  "bi-x-circle-fill",
    warning: "bi-exclamation-triangle-fill",
    info:    "bi-info-circle-fill",
  };

  const id  = "toast-" + Date.now();
  const cls = colors[type] || "bg-secondary";
  const ico = icons[type]  || "bi-bell-fill";

  qs("#toastContainer").insertAdjacentHTML("beforeend", `
    <div id="${id}" class="toast align-items-center text-white ${cls} border-0"
         role="alert" aria-live="assertive" aria-atomic="true">
      <div class="d-flex">
        <div class="toast-body"><i class="bi ${ico} me-2"></i>${message}</div>
        <button type="button" class="btn-close btn-close-white me-2 m-auto"
                data-bs-dismiss="toast" aria-label="Close"></button>
      </div>
    </div>`);

  const el    = qs("#" + id);
  const toast = new bootstrap.Toast(el, { autohide: true, delay: 4500 });
  toast.show();
  el.addEventListener("hidden.bs.toast", () => el.remove());
}

// ============================================================
// Utility helpers
// ============================================================
function fetchJSON(url) {
  return fetch(url).then(async res => {
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || `HTTP ${res.status}`);
    }
    return res.json();
  });
}

function todayStr() {
  return new Date().toISOString().split("T")[0];
}
function pad2(n) { return String(n).padStart(2, "0"); }

function fmt12h(t) {
  if (!t) return "";
  const [h, m] = t.split(":").map(Number);
  const ap   = h >= 12 ? "PM" : "AM";
  const h12  = h % 12 || 12;
  return `${h12}:${pad2(m)} ${ap}`;
}
function fmtDate(d) {
  if (!d) return "";
  // Parse as local date to avoid timezone offset issues
  const [y, mo, day] = d.split("-").map(Number);
  return new Date(y, mo - 1, day).toLocaleDateString("en-US",
    { month: "short", day: "numeric", year: "numeric" });
}
function esc(s) {
  return String(s ?? "")
    .replace(/&/g,"&amp;").replace(/</g,"&lt;")
    .replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#039;");
}

// DOM shortcuts
function qs(sel)        { return document.querySelector(sel); }
function getVal(id)     { return (document.getElementById(id)?.value ?? ""); }
function setVal(id, v)  { const el = document.getElementById(id); if (el) el.value = v; }
function setEl(id, v)   { const el = document.getElementById(id); if (el) el.textContent = v; }
function hideEl(id)     { document.getElementById(id)?.classList.add("d-none"); }
function showEl(id)     { document.getElementById(id)?.classList.remove("d-none"); }
function spinnerRow()   {
  return `<div class="col-12 text-center py-5">
    <div class="spinner-border text-primary" role="status">
      <span class="visually-hidden">Loading…</span>
    </div>
  </div>`;
}

function showInlineError(el, msg) {
  el.textContent = msg;
  el.classList.remove("d-none");
}
function showModal(id) {
  bootstrap.Modal.getOrCreateInstance(document.getElementById(id)).show();
}
function hideModal(id) {
  bootstrap.Modal.getInstance(document.getElementById(id))?.hide();
}
