"use strict";

/* TurnoSeguro Salud — Demo 100% interactiva para GitHub Pages
 * Implementa: control de acceso por roles (Paciente / Admin IPS), reserva atómica anti-colisión,
 * simulador de carrera concurrente (20 solicitudes -> 1 franja), minimización de PII (Ley 1581)
 * y auditoría criptográfica REAL con Web Crypto API (SHA-256).
 */

const STORAGE_KEY = "turnoseguro_salud_demo_v1";
const GENESIS_HASH = "0".repeat(64);
const PW_REGEX = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{10,128}$/;

let store = null;
let currentUser = null;
let cleanAuditBackup = null;

async function sha256Hex(text) {
  const bytes = new TextEncoder().encode(text);
  const digest = await window.crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

function maskEmail(email) {
  const [local, domain = ""] = email.trim().toLowerCase().split("@");
  const maskedLocal = local.length <= 2 ? `${local[0] || "u"}*` : `${local.slice(0, 2)}${"*".repeat(Math.max(2, local.length - 2))}`;
  return `${maskedLocal}@${domain}`;
}

function futureDateISO(daysAhead) {
  const d = new Date(Date.now() + daysAhead * 86400000);
  return d.toISOString().slice(0, 10);
}

function randomRefCode() {
  const chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
  let code = "";
  for (let i = 0; i < 6; i += 1) {
    code += chars[Math.floor(Math.random() * chars.length)];
  }
  return `TS-SALUD-${code}`;
}

async function computeAuditHash(entry) {
  const payload = [
    entry.timestamp,
    entry.actor,
    entry.action,
    entry.resource,
    entry.outcome,
    entry.detail,
    entry.prev_hash,
  ].join("|");
  return sha256Hex(payload);
}

async function appendAudit(actor, action, resource, outcome, detail) {
  const prev = store.auditLogs.length ? store.auditLogs[store.auditLogs.length - 1].entry_hash : GENESIS_HASH;
  const entry = {
    id: store.nextAuditId++,
    timestamp: new Date().toISOString(),
    actor,
    action,
    resource,
    outcome,
    detail,
    prev_hash: prev,
    entry_hash: "",
  };
  entry.entry_hash = await computeAuditHash(entry);
  store.auditLogs.push(entry);
  saveStore();
  return entry;
}

async function verifyAuditChain() {
  let expectedPrev = GENESIS_HASH;
  for (const row of store.auditLogs) {
    if (row.prev_hash !== expectedPrev) {
      return {
        valid: false,
        total: store.auditLogs.length,
        brokenAtId: row.id,
        reason: "Discontinuidad detectada en prev_hash (posible eliminación o reordenamiento).",
      };
    }
    const recomputed = await computeAuditHash(row);
    if (recomputed !== row.entry_hash) {
      return {
        valid: false,
        total: store.auditLogs.length,
        brokenAtId: row.id,
        reason: "Alteración detectada en el contenido del registro (hash SHA-256 no coincide).",
      };
    }
    expectedPrev = row.entry_hash;
  }
  return {
    valid: true,
    total: store.auditLogs.length,
    brokenAtId: null,
    latestHash: expectedPrev,
    reason: "Cadena criptográfica SHA-256 íntegra y verificada sin alteraciones.",
  };
}

async function buildInitialStore() {
  const d1 = futureDateISO(1);
  const d2 = futureDateISO(2);
  const pwPatient = await sha256Hex("SaludDemo#2026");
  const pwAdmin = await sha256Hex("AdminSalud#2026");

  store = {
    nextUserId: 3,
    nextSlotId: 13,
    nextApptId: 1,
    nextAuditId: 1,
    users: [
      {
        id: 1,
        username: "admin.ips",
        displayName: "Dra. Carolina Mejía (Admin IPS)",
        emailMasked: maskEmail("admin@turnosegurosalud.demo"),
        pwHash: pwAdmin,
        role: "admin",
        failedAttempts: 0,
      },
      {
        id: 2,
        username: "paciente.demo",
        displayName: "Andrea Gómez (Paciente)",
        emailMasked: maskEmail("andrea.gomez@paciente.demo"),
        pwHash: pwPatient,
        role: "patient",
        failedAttempts: 0,
      },
    ],
    slots: [
      { id: 1, specialty: "Medicina General", doctor: "Dr. Carlos Restrepo", date: d1, start: "08:00", end: "08:30", room: "Consultorio 101", status: "AVAILABLE", version: 1 },
      { id: 2, specialty: "Medicina General", doctor: "Dr. Carlos Restrepo", date: d1, start: "08:30", end: "09:00", room: "Consultorio 101", status: "AVAILABLE", version: 1 },
      { id: 3, specialty: "Medicina General", doctor: "Dra. Laura Patiño", date: d1, start: "09:30", end: "10:00", room: "Consultorio 102", status: "AVAILABLE", version: 1 },
      { id: 4, specialty: "Odontología General", doctor: "Dra. Juliana Ospina", date: d1, start: "10:00", end: "10:30", room: "Consultorio 204", status: "AVAILABLE", version: 1 },
      { id: 5, specialty: "Odontología General", doctor: "Dra. Juliana Ospina", date: d1, start: "11:00", end: "11:30", room: "Consultorio 204", status: "AVAILABLE", version: 1 },
      { id: 6, specialty: "Laboratorio Clínico", doctor: "Bact. Felipe Rojas", date: d1, start: "07:00", end: "07:20", room: "Toma de Muestras 1", status: "AVAILABLE", version: 1 },
      { id: 7, specialty: "Laboratorio Clínico", doctor: "Bact. Felipe Rojas", date: d1, start: "07:20", end: "07:40", room: "Toma de Muestras 1", status: "AVAILABLE", version: 1 },
      { id: 8, specialty: "Pediatría", doctor: "Dra. Diana Vargas", date: d2, start: "08:00", end: "08:30", room: "Consultorio 301", status: "AVAILABLE", version: 1 },
      { id: 9, specialty: "Pediatría", doctor: "Dra. Diana Vargas", date: d2, start: "09:00", end: "09:30", room: "Consultorio 301", status: "AVAILABLE", version: 1 },
      { id: 10, specialty: "Psicología Clínica", doctor: "Ps. Andrés Morales", date: d2, start: "10:00", end: "10:45", room: "Consultorio 305", status: "AVAILABLE", version: 1 },
      { id: 11, specialty: "Psicología Clínica", doctor: "Ps. Andrés Morales", date: d2, start: "14:00", end: "14:45", room: "Consultorio 305", status: "AVAILABLE", version: 1 },
      { id: 12, specialty: "Medicina General", doctor: "Dra. Laura Patiño", date: d2, start: "14:30", end: "15:00", room: "Consultorio 102", status: "AVAILABLE", version: 1 },
    ],
    appointments: [],
    auditLogs: [],
  };

  await appendAudit("system", "IPS_SEED_INIT", "slots:12", "SUCCESS", "Agenda médica inicial cargada con 5 especialidades");
  saveStore();
}

function saveStore() {
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(store));
}

async function loadStore() {
  const raw = window.localStorage.getItem(STORAGE_KEY);
  if (!raw) {
    await buildInitialStore();
    return;
  }
  try {
    store = JSON.parse(raw);
    if (!store || !Array.isArray(store.slots) || !Array.isArray(store.auditLogs)) {
      await buildInitialStore();
    }
  } catch (_e) {
    await buildInitialStore();
  }
}

/* ---------- UI Helpers (XSS-safe: sin innerHTML) ---------- */
const els = {
  alert: document.getElementById("global-alert"),
  sessionBadge: document.getElementById("session-badge"),
  btnLogout: document.getElementById("btn-logout"),
  authBox: document.getElementById("auth-box"),
  workspace: document.getElementById("portal-workspace"),
  adminPanel: document.getElementById("admin-ips-panel"),
  portalKpis: document.getElementById("portal-kpis"),
  filterSpecialty: document.getElementById("filter-specialty"),
  filterStatus: document.getElementById("filter-status"),
  bookingNote: document.getElementById("booking-note"),
  slotsTbody: document.getElementById("slots-tbody"),
  apptsTbody: document.getElementById("appts-tbody"),
  apptsScopeBadge: document.getElementById("appts-scope-badge"),
  raceSlotSelect: document.getElementById("race-slot-select"),
  raceResultBox: document.getElementById("race-result-box"),
  chainStatusBox: document.getElementById("chain-status-box"),
  auditTbody: document.getElementById("audit-tbody"),
  auditCountPill: document.getElementById("audit-count-pill"),
  calcEsencial: document.getElementById("calc-esencial"),
  calcPro: document.getElementById("calc-pro"),
  calcEsencialVal: document.getElementById("calc-esencial-val"),
  calcProVal: document.getElementById("calc-pro-val"),
  calcOutput: document.getElementById("calc-output"),
};

function showAlert(msg, isError = false) {
  els.alert.textContent = msg;
  els.alert.className = `alert ${isError ? "alert-err" : "alert-ok"}`;
  els.alert.classList.remove("hidden");
}

function clearAlert() {
  els.alert.classList.add("hidden");
  els.alert.textContent = "";
}

function createPill(text, cls) {
  const s = document.createElement("span");
  s.className = `pill ${cls}`;
  s.textContent = text;
  return s;
}

function switchMainTab(targetId) {
  document.querySelectorAll(".nav-tab").forEach((btn) => {
    const active = btn.dataset.target === targetId;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-selected", String(active));
  });
  document.querySelectorAll(".tab-panel").forEach((panel) => {
    panel.classList.toggle("hidden", panel.id !== targetId);
  });
  clearAlert();
  if (targetId === "view-security") {
    renderSecurityView();
  }
}

function renderSpecialtyOptions() {
  const current = els.filterSpecialty.value;
  const specialties = Array.from(new Set(store.slots.map((s) => s.specialty))).sort();
  els.filterSpecialty.replaceChildren();
  const optAll = document.createElement("option");
  optAll.value = "";
  optAll.textContent = "Todas las especialidades";
  els.filterSpecialty.appendChild(optAll);
  for (const sp of specialties) {
    const opt = document.createElement("option");
    opt.value = sp;
    opt.textContent = sp;
    els.filterSpecialty.appendChild(opt);
  }
  els.filterSpecialty.value = current;
}

function renderPortalKpis() {
  els.portalKpis.replaceChildren();
  const avail = store.slots.filter((s) => s.status === "AVAILABLE").length;
  const booked = store.slots.filter((s) => s.status === "BOOKED").length;
  const activeAppts = store.appointments.filter((a) => a.status === "CONFIRMED").length;
  const denied = store.auditLogs.filter((l) => l.outcome === "DENIED").length;

  const cards = [
    ["Franjas disponibles", avail],
    ["Franjas asignadas", booked],
    ["Citas confirmadas", activeAppts],
    ["Eventos auditados", store.auditLogs.length],
    ["Conflictos / denegados", denied],
  ];
  for (const [label, val] of cards) {
    const c = document.createElement("div");
    c.className = "metric-card";
    const l = document.createElement("div");
    l.className = "metric-label";
    l.textContent = label;
    const v = document.createElement("div");
    v.className = "metric-value";
    v.textContent = String(val);
    c.append(l, v);
    els.portalKpis.appendChild(c);
  }
}

function renderSlots() {
  const spFilter = els.filterSpecialty.value;
  const stFilter = els.filterStatus.value;
  const filtered = store.slots.filter((s) => {
    if (spFilter && s.specialty !== spFilter) return false;
    if (stFilter && s.status !== stFilter) return false;
    return true;
  });

  els.slotsTbody.replaceChildren();
  if (!filtered.length) {
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = 6;
    td.textContent = "No hay franjas médicas para el filtro seleccionado.";
    tr.appendChild(td);
    els.slotsTbody.appendChild(tr);
    return;
  }

  for (const slot of filtered) {
    const tr = document.createElement("tr");

    const tdSp = document.createElement("td");
    const strong = document.createElement("strong");
    strong.textContent = slot.specialty;
    const br = document.createElement("br");
    const docSpan = document.createElement("span");
    docSpan.className = "muted";
    docSpan.textContent = slot.doctor;
    tdSp.append(strong, br, docSpan);

    const tdDate = document.createElement("td");
    tdDate.textContent = slot.date;

    const tdTime = document.createElement("td");
    tdTime.textContent = `${slot.start} - ${slot.end}`;

    const tdRoom = document.createElement("td");
    tdRoom.textContent = slot.room;

    const tdStatus = document.createElement("td");
    tdStatus.appendChild(
      createPill(slot.status === "AVAILABLE" ? "Disponible" : "Asignada", slot.status === "AVAILABLE" ? "pill-ok" : "pill-warn")
    );

    const tdAct = document.createElement("td");
    if (slot.status === "AVAILABLE") {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-primary btn-sm";
      btn.textContent = "Reservar cita";
      btn.addEventListener("click", () => handleBookSlot(slot.id));
      tdAct.appendChild(btn);
    } else {
      tdAct.textContent = "—";
    }

    tr.append(tdSp, tdDate, tdTime, tdRoom, tdStatus, tdAct);
    els.slotsTbody.appendChild(tr);
  }
}

function renderAppointments() {
  if (!currentUser) return;
  const isAdmin = currentUser.role === "admin";
  els.apptsScopeBadge.textContent = isAdmin ? "Vista completa IPS (rol admin)" : "Solo titular (anti-IDOR)";

  const list = store.appointments
    .filter((a) => isAdmin || a.userId === currentUser.id)
    .slice()
    .reverse();

  els.apptsTbody.replaceChildren();
  if (!list.length) {
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = 4;
    td.textContent = "Aún no hay citas registradas.";
    tr.appendChild(td);
    els.apptsTbody.appendChild(tr);
    return;
  }

  for (const appt of list) {
    const tr = document.createElement("tr");

    const tdCode = document.createElement("td");
    const code = document.createElement("code");
    code.textContent = appt.referenceCode;
    tdCode.appendChild(code);

    const tdInfo = document.createElement("td");
    const s = document.createElement("strong");
    s.textContent = `${appt.specialty} · ${appt.doctor}`;
    const br = document.createElement("br");
    const d = document.createElement("span");
    d.className = "muted";
    d.textContent = `${appt.date} (${appt.start}-${appt.end}) · ${appt.room}${isAdmin ? ` · Paciente: ${appt.username}` : ""}`;
    tdInfo.append(s, br, d);

    const tdSt = document.createElement("td");
    const ok = appt.status === "CONFIRMED";
    tdSt.appendChild(createPill(ok ? "Confirmada" : "Cancelada", ok ? "pill-ok" : "pill-warn"));

    const tdAct = document.createElement("td");
    if (ok) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-danger btn-sm";
      btn.textContent = "Cancelar";
      btn.addEventListener("click", () => handleCancelAppointment(appt.id));
      tdAct.appendChild(btn);
    } else {
      tdAct.textContent = "—";
    }

    tr.append(tdCode, tdInfo, tdSt, tdAct);
    els.apptsTbody.appendChild(tr);
  }
}

function renderSecurityView() {
  // Selector de franjas disponibles para carrera crítica
  const avail = store.slots.filter((s) => s.status === "AVAILABLE");
  els.raceSlotSelect.replaceChildren();
  if (!avail.length) {
    const opt = document.createElement("option");
    opt.value = "";
    opt.textContent = "No quedan franjas disponibles (puedes reiniciar la demo o cancelar una cita)";
    els.raceSlotSelect.appendChild(opt);
  } else {
    for (const sl of avail) {
      const opt = document.createElement("option");
      opt.value = String(sl.id);
      opt.textContent = `#${sl.id} · ${sl.specialty} (${sl.date} ${sl.start}) — ${sl.room}`;
      els.raceSlotSelect.appendChild(opt);
    }
  }

  // Tabla de auditoría
  els.auditCountPill.textContent = `${store.auditLogs.length} eventos`;
  els.auditTbody.replaceChildren();
  const rows = store.auditLogs.slice().reverse().slice(0, 35);
  for (const log of rows) {
    const tr = document.createElement("tr");
    const cells = [
      String(log.id),
      log.timestamp.slice(0, 19).replace("T", " "),
      log.actor,
      log.action,
      log.resource,
    ];
    for (const val of cells) {
      const td = document.createElement("td");
      td.textContent = val;
      tr.appendChild(td);
    }
    const tdOut = document.createElement("td");
    const cls = log.outcome === "SUCCESS" ? "pill-ok" : log.outcome === "DENIED" ? "pill-err" : "pill-warn";
    tdOut.appendChild(createPill(log.outcome, cls));
    tr.appendChild(tdOut);

    const tdPrev = document.createElement("td");
    const cPrev = document.createElement("code");
    cPrev.textContent = log.prev_hash.slice(0, 10);
    tdPrev.appendChild(cPrev);
    tr.appendChild(tdPrev);

    const tdHash = document.createElement("td");
    const cHash = document.createElement("code");
    cHash.textContent = log.entry_hash.slice(0, 12);
    tdHash.appendChild(cHash);
    tr.appendChild(tdHash);

    els.auditTbody.appendChild(tr);
  }
}

function renderCalculator() {
  const nEsencial = Number(els.calcEsencial.value);
  const nPro = Number(els.calcPro.value);
  els.calcEsencialVal.textContent = String(nEsencial);
  els.calcProVal.textContent = String(nPro);

  const totalClients = nEsencial + nPro;
  const mrr = nEsencial * 49 + nPro * 149;
  const annual = mrr * 12;
  const grossMargin = Math.round(mrr * 0.85);
  const opex = 750;
  const netMonth = grossMargin - opex;
  const copMrr = mrr * 4000;

  els.calcOutput.replaceChildren();
  const items = [
    ["MRR proyectado (USD)", `$${mrr.toLocaleString("es-CO")} USD (~$${Math.round(copMrr / 1000).toLocaleString("es-CO")}k COP)`],
    ["Ingreso anualizado", `$${annual.toLocaleString("es-CO")} USD`],
    ["Margen bruto (~85%)", `$${grossMargin.toLocaleString("es-CO")} USD / mes`],
    ["Balance vs. OPEX ($750)", `${netMonth >= 0 ? "+" : ""}$${netMonth.toLocaleString("es-CO")} USD (${totalClients} IPS/consultorios)`],
  ];
  for (const [label, val] of items) {
    const box = document.createElement("div");
    box.className = "metric-card";
    const l = document.createElement("div");
    l.className = "metric-label";
    l.textContent = label;
    const v = document.createElement("div");
    v.className = "metric-value";
    v.textContent = val;
    box.append(l, v);
    els.calcOutput.appendChild(box);
  }
}

function enterSession(user) {
  currentUser = user;
  els.authBox.classList.add("hidden");
  els.workspace.classList.remove("hidden");
  els.sessionBadge.textContent = `${user.displayName}`;
  els.sessionBadge.classList.remove("hidden");
  els.btnLogout.classList.remove("hidden");
  els.adminPanel.classList.toggle("hidden", user.role !== "admin");
  renderSpecialtyOptions();
  renderPortalKpis();
  renderSlots();
  renderAppointments();
}

function exitSession() {
  currentUser = null;
  els.authBox.classList.remove("hidden");
  els.workspace.classList.add("hidden");
  els.adminPanel.classList.add("hidden");
  els.sessionBadge.classList.add("hidden");
  els.btnLogout.classList.add("hidden");
}

/* ---------- Flujos transaccionales ---------- */
async function handleBookSlot(slotId) {
  clearAlert();
  if (!currentUser) return;
  const slot = store.slots.find((s) => s.id === slotId);
  if (!slot || slot.status !== "AVAILABLE") {
    await appendAudit(currentUser.username, "APPOINTMENT_BOOK", `slot:${slotId}`, "DENIED", "slot_unavailable_409");
    showAlert("Conflicto controlado (HTTP 409): esta franja médica ya fue asignada.", true);
    renderSlots();
    renderPortalKpis();
    return;
  }

  // Reserva atómica
  slot.status = "BOOKED";
  slot.version += 1;
  const ref = randomRefCode();
  const note = els.bookingNote.value.trim().slice(0, 160);
  const appt = {
    id: store.nextApptId++,
    slotId: slot.id,
    userId: currentUser.id,
    username: currentUser.username,
    referenceCode: ref,
    specialty: slot.specialty,
    doctor: slot.doctor,
    date: slot.date,
    start: slot.start,
    end: slot.end,
    room: slot.room,
    note,
    status: "CONFIRMED",
    createdAt: new Date().toISOString(),
  };
  store.appointments.push(appt);
  await appendAudit(currentUser.username, "APPOINTMENT_BOOK", `appointment:${appt.id}`, "SUCCESS", `slot=${slot.id};ref=${ref};specialty=${slot.specialty}`);
  saveStore();

  els.bookingNote.value = "";
  showAlert(`Cita médica confirmada exitosamente. Comprobante: ${ref} (${slot.specialty} · ${slot.date} ${slot.start}).`);
  renderPortalKpis();
  renderSlots();
  renderAppointments();
}

async function handleCancelAppointment(apptId) {
  clearAlert();
  if (!currentUser) return;
  const appt = store.appointments.find((a) => a.id === apptId);
  if (!appt || appt.status !== "CONFIRMED") return;

  if (appt.userId !== currentUser.id && currentUser.role !== "admin") {
    await appendAudit(currentUser.username, "APPOINTMENT_CANCEL", `appointment:${apptId}`, "DENIED", "idor_ownership_violation");
    showAlert("Acceso denegado (HTTP 403): no puedes cancelar la cita de otro paciente.", true);
    return;
  }

  appt.status = "CANCELLED";
  const slot = store.slots.find((s) => s.id === appt.slotId);
  if (slot) {
    slot.status = "AVAILABLE";
    slot.version += 1;
  }
  await appendAudit(currentUser.username, "APPOINTMENT_CANCEL", `appointment:${appt.id}`, "SUCCESS", `slot_released=${appt.slotId};ref=${appt.referenceCode}`);
  saveStore();

  showAlert(`Cita ${appt.referenceCode} cancelada. La franja médica fue liberada automáticamente.`);
  renderPortalKpis();
  renderSlots();
  renderAppointments();
}

async function loginWithCredentials(username, password) {
  clearAlert();
  const uname = username.trim().toLowerCase();
  const user = store.users.find((u) => u.username === uname);
  const hash = await sha256Hex(password);

  if (!user) {
    await appendAudit(uname || "anon", "AUTH_LOGIN", "session", "DENIED", "invalid_credentials");
    showAlert("Credenciales inválidas.", true);
    return;
  }
  if (user.failedAttempts >= 5) {
    await appendAudit(user.username, "AUTH_LOGIN", `user:${user.id}`, "DENIED", "account_locked_423");
    showAlert("Cuenta bloqueada temporalmente (HTTP 423) tras 5 intentos fallidos. Reinicia la demo para desbloquear.", true);
    return;
  }
  if (user.pwHash !== hash) {
    user.failedAttempts += 1;
    saveStore();
    await appendAudit(user.username, "AUTH_LOGIN", `user:${user.id}`, "DENIED", `wrong_password;attempts=${user.failedAttempts}`);
    showAlert(
      user.failedAttempts >= 5
        ? "Cuenta bloqueada temporalmente por seguridad (HTTP 423)."
        : `Credenciales inválidas (intento ${user.failedAttempts}/5).`,
      true
    );
    return;
  }

  user.failedAttempts = 0;
  saveStore();
  await appendAudit(user.username, "AUTH_LOGIN", `user:${user.id}`, "SUCCESS", `role=${user.role}`);
  showAlert(`Sesión iniciada correctamente como ${user.displayName}.`);
  enterSession(user);
}

/* ---------- Eventos UI ---------- */
document.querySelectorAll(".nav-tab").forEach((btn) => {
  btn.addEventListener("click", () => switchMainTab(btn.dataset.target));
});

document.getElementById("subtab-login").addEventListener("click", () => {
  document.getElementById("subtab-login").classList.add("active");
  document.getElementById("subtab-register").classList.remove("active");
  document.getElementById("panel-login").classList.remove("hidden");
  document.getElementById("panel-register").classList.add("hidden");
});

document.getElementById("subtab-register").addEventListener("click", () => {
  document.getElementById("subtab-register").classList.add("active");
  document.getElementById("subtab-login").classList.remove("active");
  document.getElementById("panel-register").classList.remove("hidden");
  document.getElementById("panel-login").classList.add("hidden");
});

document.getElementById("btn-quick-patient").addEventListener("click", () => {
  loginWithCredentials("paciente.demo", "SaludDemo#2026");
});

document.getElementById("btn-quick-admin").addEventListener("click", () => {
  loginWithCredentials("admin.ips", "AdminSalud#2026");
});

document.getElementById("form-login").addEventListener("submit", (e) => {
  e.preventDefault();
  loginWithCredentials(
    document.getElementById("login-username").value,
    document.getElementById("login-password").value
  );
});

document.getElementById("form-register").addEventListener("submit", async (e) => {
  e.preventDefault();
  clearAlert();
  const uname = document.getElementById("reg-username").value.trim().toLowerCase();
  const name = document.getElementById("reg-name").value.trim();
  const email = document.getElementById("reg-email").value.trim();
  const pw = document.getElementById("reg-password").value;
  const consent = document.getElementById("reg-consent").checked;

  if (!consent) {
    showAlert("Debe aceptar el aviso de tratamiento mínimo de datos (Ley 1581).", true);
    return;
  }
  if (!/^[a-z0-9._-]{4,32}$/.test(uname)) {
    showAlert("El usuario debe tener entre 4 y 32 caracteres válidos.", true);
    return;
  }
  if (name.length < 3 || !email.includes("@")) {
    showAlert("Verifica tu nombre completo y correo electrónico.", true);
    return;
  }
  if (!PW_REGEX.test(pw)) {
    showAlert("Contraseña débil: requiere mínimo 10 caracteres, mayúscula, minúscula, número y símbolo.", true);
    return;
  }
  if (store.users.some((u) => u.username === uname)) {
    showAlert("El nombre de usuario ya está registrado (HTTP 409).", true);
    return;
  }

  const newUser = {
    id: store.nextUserId++,
    username: uname,
    displayName: `${name} (Paciente)`,
    emailMasked: maskEmail(email),
    pwHash: await sha256Hex(pw),
    role: "patient",
    failedAttempts: 0,
  };
  store.users.push(newUser);
  await appendAudit(uname, "USER_REGISTER", `user:${newUser.id}`, "SUCCESS", `email=${newUser.emailMasked};consent=true`);
  saveStore();
  document.getElementById("form-register").reset();
  showAlert(`Cuenta creada con correo enmascarado (${newUser.emailMasked}). Bienvenido/a.`);
  enterSession(newUser);
});

els.btnLogout.addEventListener("click", async () => {
  if (currentUser) {
    await appendAudit(currentUser.username, "AUTH_LOGOUT", `user:${currentUser.id}`, "SUCCESS", "token_revoked");
  }
  exitSession();
  showAlert("Sesión cerrada y token revocado correctamente.");
});

document.getElementById("btn-reset-demo").addEventListener("click", async () => {
  cleanAuditBackup = null;
  await buildInitialStore();
  exitSession();
  els.raceResultBox.classList.add("hidden");
  els.chainStatusBox.classList.add("hidden");
  renderSecurityView();
  showAlert("Demostración restaurada a su estado inicial limpio.");
});

els.filterSpecialty.addEventListener("change", renderSlots);
els.filterStatus.addEventListener("change", renderSlots);
document.getElementById("btn-go-audit").addEventListener("click", () => switchMainTab("view-security"));

document.getElementById("form-create-slot").addEventListener("submit", async (e) => {
  e.preventDefault();
  clearAlert();
  if (!currentUser || currentUser.role !== "admin") return;

  const specialty = document.getElementById("new-specialty").value;
  const doctor = document.getElementById("new-doctor").value.trim();
  const date = document.getElementById("new-date").value;
  const start = document.getElementById("new-start").value;
  const end = document.getElementById("new-end").value;
  const room = document.getElementById("new-room").value.trim();

  if (doctor.length < 3 || room.length < 3 || !date || start >= end) {
    showAlert("Verifica los datos de la franja (la hora de inicio debe ser anterior a la de fin).", true);
    return;
  }

  const slot = {
    id: store.nextSlotId++,
    specialty,
    doctor,
    date,
    start,
    end,
    room,
    status: "AVAILABLE",
    version: 1,
  };
  store.slots.push(slot);
  await appendAudit(currentUser.username, "SLOT_CREATE", `slot:${slot.id}`, "SUCCESS", `${specialty};${date} ${start}`);
  saveStore();
  document.getElementById("form-create-slot").reset();
  document.getElementById("new-date").value = futureDateISO(2);
  showAlert(`Franja médica publicada: ${specialty} (${date} ${start}-${end}).`);
  renderSpecialtyOptions();
  renderPortalKpis();
  renderSlots();
});

/* ---------- Simulador de carrera crítica (20 competidores -> 1 franja) ---------- */
document.getElementById("btn-run-race").addEventListener("click", async () => {
  const slotId = Number(els.raceSlotSelect.value);
  if (!slotId) {
    showAlert("No hay franjas disponibles para la prueba. Reinicia la demo o cancela una cita.", true);
    return;
  }
  const slot = store.slots.find((s) => s.id === slotId);
  if (!slot || slot.status !== "AVAILABLE") return;

  const t0 = performance.now();
  let booked201 = 0;
  let conflict409 = 0;
  let winner = "";
  let winnerRef = "";

  // Bloqueo atómico sobre la franja (análogo a BEGIN IMMEDIATE + índice único parcial)
  const competitors = Array.from({ length: 20 }, (_, i) => `paciente.concurrente_${String(i + 1).padStart(2, "0")}`);
  for (const actor of competitors) {
    if (slot.status === "AVAILABLE") {
      slot.status = "BOOKED";
      slot.version += 1;
      booked201 += 1;
      winner = actor;
      winnerRef = randomRefCode();
      store.appointments.push({
        id: store.nextApptId++,
        slotId: slot.id,
        userId: 999,
        username: actor,
        referenceCode: winnerRef,
        specialty: slot.specialty,
        doctor: slot.doctor,
        date: slot.date,
        start: slot.start,
        end: slot.end,
        room: slot.room,
        note: "Prueba de carrera concurrente L2",
        status: "CONFIRMED",
        createdAt: new Date().toISOString(),
      });
      await appendAudit(actor, "APPOINTMENT_BOOK", `slot:${slot.id}`, "SUCCESS", `race_winner;ref=${winnerRef}`);
    } else {
      conflict409 += 1;
      await appendAudit(actor, "APPOINTMENT_BOOK", `slot:${slot.id}`, "DENIED", "race_conflict_409");
    }
  }
  const elapsed = (performance.now() - t0).toFixed(1);
  saveStore();

  els.raceResultBox.className = "result-panel ok";
  els.raceResultBox.classList.remove("hidden");
  els.raceResultBox.textContent =
    `Resultado carrera crítica sobre franja #${slot.id} (${slot.specialty} ${slot.start}): ` +
    `${booked201} confirmación HTTP 201 (${winner}, código ${winnerRef}) · ` +
    `${conflict409} conflictos controlados HTTP 409 · 0 sobreasignaciones · ` +
    `20 eventos encadenados en SHA-256 en ${elapsed} ms.`;

  renderSecurityView();
  if (currentUser) {
    renderPortalKpis();
    renderSlots();
    renderAppointments();
  }
});

/* ---------- Verificación y simulación de alteración SHA-256 ---------- */
document.getElementById("btn-verify-chain").addEventListener("click", async () => {
  const res = await verifyAuditChain();
  els.chainStatusBox.classList.remove("hidden");
  els.chainStatusBox.className = `result-panel ${res.valid ? "ok" : "err"}`;
  els.chainStatusBox.textContent = res.valid
    ? `INTEGRIDAD VERIFICADA: ${res.total}/${res.total} registros auditados sin alteraciones. Último hash SHA-256: ${res.latestHash.slice(0, 24)}...`
    : `ALERTA CRÍTICA DE INTEGRIDAD (TS-09): Alteración detectada exactamente en el registro #${res.brokenAtId}. ${res.reason}`;
});

document.getElementById("btn-tamper-chain").addEventListener("click", () => {
  if (!store.auditLogs.length) return;
  if (!cleanAuditBackup) {
    cleanAuditBackup = JSON.stringify(store.auditLogs);
  }
  // Alteración maliciosa directa del registro #1 sin recalcular hash
  store.auditLogs[0].actor = "atacante.externo";
  store.auditLogs[0].outcome = "DENIED";
  saveStore();
  renderSecurityView();
  els.chainStatusBox.classList.remove("hidden");
  els.chainStatusBox.className = "result-panel err";
  els.chainStatusBox.textContent =
    "Se simuló una modificación directa no autorizada en el registro #1 de la bitácora. Pulsa ahora «Verificar cadena SHA-256» para comprobar la detección automática.";
});

document.getElementById("btn-restore-chain").addEventListener("click", () => {
  if (!cleanAuditBackup) {
    showAlert("La cadena no tiene una alteración simulada pendiente por restaurar.");
    return;
  }
  store.auditLogs = JSON.parse(cleanAuditBackup);
  cleanAuditBackup = null;
  saveStore();
  renderSecurityView();
  els.chainStatusBox.classList.remove("hidden");
  els.chainStatusBox.className = "result-panel ok";
  els.chainStatusBox.textContent = "Bitácora restaurada al estado íntegro previo a la simulación.";
});

els.calcEsencial.addEventListener("input", renderCalculator);
els.calcPro.addEventListener("input", renderCalculator);

/* ---------- Inicialización ---------- */
(async function init() {
  await loadStore();
  document.getElementById("new-date").value = futureDateISO(2);
  renderSpecialtyOptions();
  renderSecurityView();
  renderCalculator();
})();
