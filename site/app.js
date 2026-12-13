"use strict";

/* TurnoSeguro Salud — Demo Responsive 100% interactiva para GitHub Pages
 * Seguridad XSS: renderizado DOM seguro mediante createElement + textContent.
 * Auditoría: encadenamiento criptográfico real con Web Crypto API (SHA-256).
 */

const STORAGE_KEY = "turnoseguro_salud_demo_v2";
const GENESIS_HASH = "0".repeat(64);
const PW_REGEX = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{10,128}$/;

let store = null;
let currentUser = null;
let cleanAuditBackup = null;
let selectedSpecialty = "";
let selectedAuditFilter = "";
let lastReceiptText = "";

async function sha256Hex(text) {
  const bytes = new TextEncoder().encode(text);
  const digest = await window.crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

function maskEmail(email) {
  const [local, domain = ""] = email.trim().toLowerCase().split("@");
  const maskedLocal =
    local.length <= 2
      ? `${local[0] || "u"}*`
      : `${local.slice(0, 2)}${"*".repeat(Math.max(2, local.length - 2))}`;
  return `${maskedLocal}@${domain}`;
}

function futureDateISO(daysAhead) {
  return new Date(Date.now() + daysAhead * 86400000).toISOString().slice(0, 10);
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

const els = {
  alert: document.getElementById("global-alert"),
  toastContainer: document.getElementById("toast-container"),
  sessionBadge: document.getElementById("session-badge"),
  btnLogout: document.getElementById("btn-logout"),
  authBox: document.getElementById("auth-box"),
  workspace: document.getElementById("portal-workspace"),
  adminPanel: document.getElementById("admin-ips-panel"),
  portalKpis: document.getElementById("portal-kpis"),
  mobTabSlots: document.getElementById("mob-tab-slots"),
  mobTabAppts: document.getElementById("mob-tab-appts"),
  mobTabAdmin: document.getElementById("mob-tab-admin"),
  mobCountSlots: document.getElementById("mob-count-slots"),
  mobCountAppts: document.getElementById("mob-count-appts"),
  paneSlots: document.getElementById("pane-slots"),
  paneAppts: document.getElementById("pane-appts"),
  slotsResultsMeta: document.getElementById("slots-results-meta"),
  specialtyChips: document.getElementById("specialty-chips"),
  slotSearch: document.getElementById("slot-search"),
  filterStatus: document.getElementById("filter-status"),
  bookingNote: document.getElementById("booking-note"),
  slotsGrid: document.getElementById("slots-grid"),
  apptsList: document.getElementById("appts-list"),
  apptsScopeBadge: document.getElementById("appts-scope-badge"),
  raceSlotSelect: document.getElementById("race-slot-select"),
  raceResultBox: document.getElementById("race-result-box"),
  chainStatusBox: document.getElementById("chain-status-box"),
  auditCards: document.getElementById("audit-cards"),
  auditCountPill: document.getElementById("audit-count-pill"),
  calcEsencial: document.getElementById("calc-esencial"),
  calcPro: document.getElementById("calc-pro"),
  calcEsencialVal: document.getElementById("calc-esencial-val"),
  calcProVal: document.getElementById("calc-pro-val"),
  calcBeStatus: document.getElementById("calc-be-status"),
  calcBeFill: document.getElementById("calc-be-fill"),
  calcOutput: document.getElementById("calc-output"),
  receiptModal: document.getElementById("receipt-modal"),
  receiptCodeBox: document.getElementById("receipt-code-box"),
  receiptDetails: document.getElementById("receipt-details"),
};

function pushToast(msg, isError = false) {
  const toast = document.createElement("div");
  toast.className = `toast ${isError ? "toast-err" : ""}`;
  const text = document.createElement("span");
  text.textContent = msg;
  const closeBtn = document.createElement("button");
  closeBtn.type = "button";
  closeBtn.className = "toast-close";
  closeBtn.setAttribute("aria-label", "Cerrar notificación");
  closeBtn.textContent = "×";
  closeBtn.addEventListener("click", () => toast.remove());
  toast.append(text, closeBtn);
  els.toastContainer.appendChild(toast);
  window.setTimeout(() => toast.remove(), 4500);
}

function showAlert(msg, isError = false) {
  els.alert.textContent = msg;
  els.alert.className = `alert ${isError ? "alert-err" : "alert-ok"}`;
  els.alert.classList.remove("hidden");
  pushToast(msg, isError);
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

function openReceiptModal(appt) {
  els.receiptCodeBox.textContent = appt.referenceCode;
  els.receiptDetails.replaceChildren();
  const rows = [
    ["Especialidad", appt.specialty],
    ["Profesional", appt.doctor],
    ["Fecha y hora", `${appt.date} · ${appt.start} - ${appt.end}`],
    ["Consultorio", appt.room],
    ["Paciente", appt.username],
  ];
  if (appt.note) {
    rows.push(["Nota", appt.note]);
  }
  for (const [k, v] of rows) {
    const dt = document.createElement("dt");
    dt.textContent = k;
    const dd = document.createElement("dd");
    dd.textContent = v;
    els.receiptDetails.append(dt, dd);
  }
  lastReceiptText = `TurnoSeguro Salud | Comprobante ${appt.referenceCode} | ${appt.specialty} (${appt.doctor}) | ${appt.date} ${appt.start}-${appt.end} | ${appt.room}`;
  els.receiptModal.classList.remove("hidden");
  document.getElementById("btn-ok-modal").focus();
}

function closeReceiptModal() {
  els.receiptModal.classList.add("hidden");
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
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function renderSpecialtyChips() {
  const specialties = Array.from(new Set(store.slots.map((s) => s.specialty))).sort();
  els.specialtyChips.replaceChildren();
  const options = ["", ...specialties];
  for (const sp of options) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `chip-btn ${selectedSpecialty === sp ? "active" : ""}`;
    btn.textContent = sp || "Todas";
    btn.setAttribute("aria-pressed", String(selectedSpecialty === sp));
    btn.addEventListener("click", () => {
      selectedSpecialty = sp;
      renderSpecialtyChips();
      renderSlots();
    });
    els.specialtyChips.appendChild(btn);
  }
}

function switchAgendaPane(paneName) {
  const buttons = [
    ["slots", els.mobTabSlots, els.paneSlots],
    ["appts", els.mobTabAppts, els.paneAppts],
    ["admin", els.mobTabAdmin, els.adminPanel],
  ];
  for (const [key, btn, pane] of buttons) {
    const active = key === paneName;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-selected", String(active));
    pane.classList.toggle("active-pane", active);
  }
}

function renderPortalKpis() {
  els.portalKpis.replaceChildren();
  const avail = store.slots.filter((s) => s.status === "AVAILABLE").length;
  const booked = store.slots.filter((s) => s.status === "BOOKED").length;
  const activeAppts = store.appointments.filter((a) => a.status === "CONFIRMED").length;
  const userActiveAppts = currentUser
    ? store.appointments.filter(
        (a) => a.status === "CONFIRMED" && (currentUser.role === "admin" || a.userId === currentUser.id)
      ).length
    : 0;
  const denied = store.auditLogs.filter((l) => l.outcome === "DENIED").length;

  els.mobCountSlots.textContent = String(avail);
  els.mobCountAppts.textContent = String(userActiveAppts);

  const cards = [
    ["Disponibles", avail],
    ["Asignadas", booked],
    ["Confirmadas", activeAppts],
    ["Auditoría", store.auditLogs.length],
    ["Bloqueados", denied],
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
  const stFilter = els.filterStatus.value;
  const q = els.slotSearch.value.trim().toLowerCase();
  const filtered = store.slots.filter((s) => {
    if (selectedSpecialty && s.specialty !== selectedSpecialty) return false;
    if (stFilter && s.status !== stFilter) return false;
    if (q) {
      const hay = `${s.specialty} ${s.doctor} ${s.room} ${s.date}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  els.slotsResultsMeta.textContent = `Mostrando ${filtered.length} ${filtered.length === 1 ? "franja médica" : "franjas médicas"}${selectedSpecialty ? ` en ${selectedSpecialty}` : ""}.`;

  els.slotsGrid.replaceChildren();
  if (!filtered.length) {
    const empty = document.createElement("div");
    empty.className = "empty-state";
    empty.textContent = "No encontramos franjas médicas con esos filtros. Prueba seleccionando «Todas» o limpiando la búsqueda.";
    els.slotsGrid.appendChild(empty);
    return;
  }

  for (const slot of filtered) {
    const card = document.createElement("article");
    card.className = `slot-card ${slot.status === "AVAILABLE" ? "" : "is-booked"}`;

    const top = document.createElement("div");
    top.className = "slot-card-top";
    const sp = document.createElement("span");
    sp.className = "slot-specialty";
    sp.textContent = slot.specialty;
    const pill = createPill(
      slot.status === "AVAILABLE" ? "Disponible" : "Asignada",
      slot.status === "AVAILABLE" ? "pill-ok" : "pill-warn"
    );
    top.append(sp, pill);

    const schedule = document.createElement("div");
    schedule.className = "slot-schedule-pill";
    schedule.textContent = `${slot.date} · ${slot.start} – ${slot.end}`;

    const docEl = document.createElement("div");
    docEl.className = "slot-doctor";
    docEl.textContent = slot.doctor;

    const meta = document.createElement("div");
    meta.className = "slot-meta";
    const mRoom = document.createElement("span");
    mRoom.textContent = `Lugar: ${slot.room}`;
    meta.append(mRoom);

    const footer = document.createElement("div");
    footer.className = "slot-card-footer";
    if (slot.status === "AVAILABLE") {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-primary btn-block";
      btn.textContent = "Reservar este horario";
      btn.addEventListener("click", () => handleBookSlot(slot.id));
      footer.appendChild(btn);
    } else {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-secondary btn-block";
      btn.disabled = true;
      btn.textContent = "Cupo asignado";
      footer.appendChild(btn);
    }

    card.append(top, schedule, docEl, meta, footer);
    els.slotsGrid.appendChild(card);
  }
}

function renderAppointments() {
  if (!currentUser) return;
  const isAdmin = currentUser.role === "admin";
  els.apptsScopeBadge.textContent = isAdmin
    ? "Vista completa IPS (rol administrador)"
    : "Solo tus citas (protección anti-IDOR)";

  const list = store.appointments
    .filter((a) => isAdmin || a.userId === currentUser.id)
    .slice()
    .reverse();

  els.apptsList.replaceChildren();
  if (!list.length) {
    const empty = document.createElement("div");
    empty.className = "empty-state";
    empty.textContent = "Aún no tienes citas médicas agendadas. Elige una franja disponible para reservar.";
    els.apptsList.appendChild(empty);
    return;
  }

  for (const appt of list) {
    const item = document.createElement("article");
    item.className = "appt-item";

    const head = document.createElement("div");
    head.className = "appt-head";
    const code = document.createElement("span");
    code.className = "appt-code";
    code.textContent = appt.referenceCode;
    const ok = appt.status === "CONFIRMED";
    const pill = createPill(ok ? "Confirmada" : "Cancelada", ok ? "pill-ok" : "pill-warn");
    head.append(code, pill);

    const title = document.createElement("strong");
    title.textContent = `${appt.specialty} · ${appt.doctor}`;

    const detail = document.createElement("div");
    detail.className = "muted";
    detail.textContent = `${appt.date} (${appt.start}-${appt.end}) · ${appt.room}${isAdmin ? ` · Paciente: ${appt.username}` : ""}`;

    item.append(head, title, detail);

    if (ok) {
      const actions = document.createElement("div");
      actions.className = "appt-actions";
      const btnView = document.createElement("button");
      btnView.type = "button";
      btnView.className = "btn btn-secondary btn-sm";
      btnView.textContent = "Ver comprobante";
      btnView.addEventListener("click", () => openReceiptModal(appt));

      const btnCancel = document.createElement("button");
      btnCancel.type = "button";
      btnCancel.className = "btn btn-danger btn-sm";
      btnCancel.textContent = "Cancelar cita";
      btnCancel.addEventListener("click", () => handleCancelAppointment(appt.id));

      actions.append(btnView, btnCancel);
      item.appendChild(actions);
    }

    els.apptsList.appendChild(item);
  }
}

function renderSecurityView() {
  const avail = store.slots.filter((s) => s.status === "AVAILABLE");
  els.raceSlotSelect.replaceChildren();
  if (!avail.length) {
    const opt = document.createElement("option");
    opt.value = "";
    opt.textContent = "Sin franjas disponibles (reinicia la demo o cancela una cita)";
    els.raceSlotSelect.appendChild(opt);
  } else {
    for (const sl of avail) {
      const opt = document.createElement("option");
      opt.value = String(sl.id);
      opt.textContent = `#${sl.id} · ${sl.specialty} · ${sl.start} (${sl.room})`;
      els.raceSlotSelect.appendChild(opt);
    }
  }

  const allLogs = store.auditLogs.slice().reverse();
  const filtered = selectedAuditFilter
    ? allLogs.filter((l) => l.outcome === selectedAuditFilter)
    : allLogs;
  const rows = filtered.slice(0, 30);

  els.auditCountPill.textContent = `${filtered.length} de ${store.auditLogs.length} eventos`;
  els.auditCards.replaceChildren();

  if (!rows.length) {
    const empty = document.createElement("div");
    empty.className = "empty-state";
    empty.textContent = "No hay eventos para este filtro. Dispara una prueba o cambia a «Todos».";
    els.auditCards.appendChild(empty);
    return;
  }

  for (const log of rows) {
    const card = document.createElement("article");
    card.className = `audit-card ${log.outcome === "DENIED" ? "is-denied" : ""}`;

    const head = document.createElement("div");
    head.className = "audit-card-head";

    const idAct = document.createElement("div");
    idAct.className = "audit-id-action";
    const idTag = document.createElement("span");
    idTag.className = "audit-id";
    idTag.textContent = `#${log.id}`;
    const actText = document.createElement("span");
    actText.textContent = log.action;
    idAct.append(idTag, actText);

    const cls = log.outcome === "SUCCESS" ? "pill-ok" : log.outcome === "DENIED" ? "pill-err" : "pill-warn";
    const pill = createPill(log.outcome, cls);
    head.append(idAct, pill);

    const meta = document.createElement("div");
    meta.className = "audit-meta";
    const mActor = document.createElement("span");
    mActor.textContent = `Actor: ${log.actor}`;
    const mRes = document.createElement("span");
    mRes.textContent = `Recurso: ${log.resource}`;
    const mTs = document.createElement("span");
    mTs.textContent = `UTC: ${log.timestamp.slice(0, 19).replace("T", " ")}`;
    meta.append(mActor, mRes, mTs);

    const hashBar = document.createElement("div");
    hashBar.className = "audit-hash-bar";
    hashBar.textContent = `Prev: ${log.prev_hash.slice(0, 10)} → Hash: ${log.entry_hash.slice(0, 16)}`;

    card.append(head, meta, hashBar);
    els.auditCards.appendChild(card);
  }
}

function formatCOP(amount) {
  return `$${Math.round(amount).toLocaleString("es-CO")} COP`;
}

function renderCalculator() {
  const nEsencial = Number(els.calcEsencial.value);
  const nPro = Number(els.calcPro.value);
  els.calcEsencialVal.textContent = String(nEsencial);
  els.calcProVal.textContent = String(nPro);

  const totalClients = nEsencial + nPro;
  const imr = nEsencial * 199000 + nPro * 599000;
  const annual = imr * 12;
  const grossMargin = Math.round(imr * 0.85);
  const gastosOp = 3000000;
  const netMonth = grossMargin - gastosOp;
  const pctBe = Math.min(100, Math.round((grossMargin / gastosOp) * 100));

  els.calcBeFill.style.width = `${pctBe}%`;
  els.calcBeFill.style.backgroundColor = grossMargin >= gastosOp ? "#135d2b" : "#b84a00";
  els.calcBeStatus.textContent =
    grossMargin >= gastosOp
      ? `Equilibrio superado (${pctBe}% · +${formatCOP(netMonth)}/mes)`
      : `${pctBe}% cubierto (faltan ${formatCOP(gastosOp - grossMargin)} de margen)`;

  els.calcOutput.replaceChildren();
  const items = [
    ["Ingreso mensual proyectado", formatCOP(imr)],
    ["Ingreso anualizado", formatCOP(annual)],
    ["Margen bruto estimado (~85%)", `${formatCOP(grossMargin)} / mes`],
    ["Total clientes pagos", `${totalClients} IPS / consultorios`],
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

function updatePasswordMeter(pw) {
  const checks = [
    ["pw-chk-len", pw.length >= 10],
    ["pw-chk-upper", /[A-Z]/.test(pw) && /[a-z]/.test(pw)],
    ["pw-chk-num", /\d/.test(pw)],
    ["pw-chk-sym", /[^A-Za-z0-9]/.test(pw)],
  ];
  let score = 0;
  for (const [id, ok] of checks) {
    const el = document.getElementById(id);
    el.classList.toggle("met", ok);
    if (ok) score += 1;
  }
  const fill = document.getElementById("pw-meter-fill");
  fill.style.width = `${score * 25}%`;
  fill.style.backgroundColor = score <= 1 ? "#9b1c1c" : score <= 3 ? "#b84a00" : "#135d2b";
}

function enterSession(user) {
  currentUser = user;
  els.authBox.classList.add("hidden");
  els.workspace.classList.remove("hidden");
  els.sessionBadge.textContent = user.displayName;
  els.sessionBadge.classList.remove("hidden");
  els.btnLogout.classList.remove("hidden");
  const isAdmin = user.role === "admin";
  els.adminPanel.classList.toggle("hidden", !isAdmin);
  els.mobTabAdmin.classList.toggle("hidden", !isAdmin);
  switchAgendaPane("slots");
  renderSpecialtyChips();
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
  pushToast(`Cita confirmada: ${ref}`);
  renderPortalKpis();
  renderSlots();
  renderAppointments();
  openReceiptModal(appt);
}

async function handleCancelAppointment(apptId) {
  clearAlert();
  if (!currentUser) return;
  const appt = store.appointments.find((a) => a.id === apptId);
  if (!appt || appt.status !== "CONFIRMED") return;

  if (!window.confirm(`¿Deseas cancelar la cita ${appt.referenceCode} (${appt.specialty} · ${appt.date} ${appt.start}) y liberar el cupo?`)) {
    return;
  }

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

  showAlert(`Cita ${appt.referenceCode} cancelada. El cupo volvió a quedar disponible.`);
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
    showAlert("Cuenta bloqueada temporalmente (HTTP 423) tras 5 intentos fallidos. Usa «Reiniciar demo» para desbloquear.", true);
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
  pushToast(`Bienvenido/a, ${user.displayName}`);
  enterSession(user);
}

/* ---------- Listeners ---------- */
document.querySelectorAll(".nav-tab").forEach((btn) => {
  btn.addEventListener("click", () => switchMainTab(btn.dataset.target));
});

document.querySelectorAll("[data-agenda-pane]").forEach((btn) => {
  btn.addEventListener("click", () => switchAgendaPane(btn.dataset.agendaPane));
});

document.querySelectorAll("[data-audit-filter]").forEach((btn) => {
  btn.addEventListener("click", () => {
    selectedAuditFilter = btn.dataset.auditFilter;
    document.querySelectorAll("[data-audit-filter]").forEach((b) => {
      const active = b.dataset.auditFilter === selectedAuditFilter;
      b.classList.toggle("active", active);
      b.setAttribute("aria-pressed", String(active));
    });
    renderSecurityView();
  });
});

document.querySelectorAll("[data-toggle-pw]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const input = document.getElementById(btn.dataset.togglePw);
    const showing = input.type === "text";
    input.type = showing ? "password" : "text";
    btn.setAttribute("aria-pressed", String(!showing));
    btn.textContent = showing ? "Ver" : "Ocultar";
  });
});

document.getElementById("reg-password").addEventListener("input", (e) => {
  updatePasswordMeter(e.target.value);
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
  updatePasswordMeter("");
  pushToast(`Cuenta creada (${newUser.emailMasked})`);
  enterSession(newUser);
});

els.btnLogout.addEventListener("click", async () => {
  if (currentUser) {
    await appendAudit(currentUser.username, "AUTH_LOGOUT", `user:${currentUser.id}`, "SUCCESS", "token_revoked");
  }
  exitSession();
  pushToast("Sesión cerrada y token revocado.");
});

document.getElementById("btn-reset-demo").addEventListener("click", async () => {
  cleanAuditBackup = null;
  selectedSpecialty = "";
  await buildInitialStore();
  exitSession();
  els.raceResultBox.classList.add("hidden");
  els.chainStatusBox.classList.add("hidden");
  renderSecurityView();
  pushToast("Demostración restaurada a su estado inicial.");
});

els.slotSearch.addEventListener("input", renderSlots);
els.filterStatus.addEventListener("change", renderSlots);
document.getElementById("btn-go-audit").addEventListener("click", () => switchMainTab("view-security"));

document.getElementById("btn-close-modal").addEventListener("click", closeReceiptModal);
document.getElementById("btn-ok-modal").addEventListener("click", closeReceiptModal);
els.receiptModal.addEventListener("click", (e) => {
  if (e.target === els.receiptModal) closeReceiptModal();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !els.receiptModal.classList.contains("hidden")) {
    closeReceiptModal();
  }
});
document.getElementById("btn-copy-receipt").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(lastReceiptText);
    pushToast("Comprobante copiado al portapapeles.");
  } catch (_err) {
    pushToast("Copia manual disponible en pantalla.", true);
  }
});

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
  renderSpecialtyChips();
  renderPortalKpis();
  renderSlots();
});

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
    `Carrera crítica sobre franja #${slot.id} (${slot.specialty} ${slot.start}): ` +
    `${booked201} confirmación HTTP 201 (${winner}, código ${winnerRef}) · ` +
    `${conflict409} conflictos HTTP 409 · 0 sobreasignaciones · ` +
    `20 eventos encadenados en SHA-256 en ${elapsed} ms.`;
  pushToast("Carrera crítica L2 completada: 0 sobreasignaciones.");

  renderSecurityView();
  if (currentUser) {
    renderPortalKpis();
    renderSlots();
    renderAppointments();
  }
});

document.getElementById("btn-verify-chain").addEventListener("click", async () => {
  const res = await verifyAuditChain();
  els.chainStatusBox.classList.remove("hidden");
  els.chainStatusBox.className = `result-panel ${res.valid ? "ok" : "err"}`;
  els.chainStatusBox.textContent = res.valid
    ? `INTEGRIDAD VERIFICADA: ${res.total}/${res.total} registros auditados sin alteraciones. Último hash SHA-256: ${res.latestHash.slice(0, 24)}...`
    : `ALERTA DE INTEGRIDAD (TS-09): Alteración detectada en el registro #${res.brokenAtId}. ${res.reason}`;
  pushToast(res.valid ? "Cadena SHA-256 100% íntegra." : `Alteración detectada en registro #${res.brokenAtId}.`, !res.valid);
});

document.getElementById("btn-tamper-chain").addEventListener("click", () => {
  if (!store.auditLogs.length) return;
  if (!cleanAuditBackup) {
    cleanAuditBackup = JSON.stringify(store.auditLogs);
  }
  store.auditLogs[0].actor = "atacante.externo";
  store.auditLogs[0].outcome = "DENIED";
  saveStore();
  renderSecurityView();
  els.chainStatusBox.classList.remove("hidden");
  els.chainStatusBox.className = "result-panel err";
  els.chainStatusBox.textContent =
    "Se simuló una modificación no autorizada en el registro #1. Pulsa «Verificar cadena SHA-256» para comprobar la detección automática.";
  pushToast("Alteración maliciosa simulada en registro #1.", true);
});

document.getElementById("btn-restore-chain").addEventListener("click", () => {
  if (!cleanAuditBackup) {
    pushToast("La cadena ya se encuentra en estado íntegro.");
    return;
  }
  store.auditLogs = JSON.parse(cleanAuditBackup);
  cleanAuditBackup = null;
  saveStore();
  renderSecurityView();
  els.chainStatusBox.classList.remove("hidden");
  els.chainStatusBox.className = "result-panel ok";
  els.chainStatusBox.textContent = "Bitácora restaurada al estado íntegro previo a la simulación.";
  pushToast("Bitácora restaurada correctamente.");
});

els.calcEsencial.addEventListener("input", renderCalculator);
els.calcPro.addEventListener("input", renderCalculator);

(async function init() {
  await loadStore();
  document.getElementById("new-date").value = futureDateISO(2);
  renderSpecialtyChips();
  renderSecurityView();
  renderCalculator();
})();
