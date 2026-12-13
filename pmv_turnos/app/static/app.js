"use strict";

const state = {
  user: null,
};

const els = {
  alert: document.getElementById("global-alert"),
  authSection: document.getElementById("auth-section"),
  appSection: document.getElementById("app-section"),
  adminSection: document.getElementById("admin-section"),
  userBadge: document.getElementById("session-user-badge"),
  btnLogout: document.getElementById("btn-logout"),
  tabLogin: document.getElementById("tab-login"),
  tabRegister: document.getElementById("tab-register"),
  panelLogin: document.getElementById("panel-login"),
  panelRegister: document.getElementById("panel-register"),
  formLogin: document.getElementById("form-login"),
  formRegister: document.getElementById("form-register"),
  filterStatus: document.getElementById("filter-status"),
  bookingNotes: document.getElementById("booking-notes"),
  slotsTbody: document.getElementById("slots-tbody"),
  apptsTbody: document.getElementById("appts-tbody"),
  metricsGrid: document.getElementById("metrics-grid"),
  auditTbody: document.getElementById("audit-tbody"),
  auditIntegrityBox: document.getElementById("audit-integrity-box"),
  formCreateSlot: document.getElementById("form-create-slot"),
};

function showAlert(message, type = "success") {
  els.alert.textContent = message;
  els.alert.className = `alert ${type === "error" ? "alert-error" : "alert-success"}`;
  els.alert.classList.remove("hidden");
}

function clearAlert() {
  els.alert.classList.add("hidden");
  els.alert.textContent = "";
}

async function apiRequest(url, options = {}) {
  const headers = Object.assign(
    {
      "Content-Type": "application/json",
      "X-Requested-With": "TurnoSeguroUI",
    },
    options.headers || {}
  );
  const response = await fetch(url, Object.assign({}, options, { headers, credentials: "same-origin" }));
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || "Error al procesar la solicitud.");
  }
  return data;
}

function switchTab(mode) {
  const isLogin = mode === "login";
  els.tabLogin.classList.toggle("active", isLogin);
  els.tabRegister.classList.toggle("active", !isLogin);
  els.tabLogin.setAttribute("aria-selected", String(isLogin));
  els.tabRegister.setAttribute("aria-selected", String(!isLogin));
  els.panelLogin.classList.toggle("hidden", !isLogin);
  els.panelRegister.classList.toggle("hidden", isLogin);
  clearAlert();
}

function createStatusPill(text, cssClass) {
  const span = document.createElement("span");
  span.className = `status-pill ${cssClass}`;
  span.textContent = text;
  return span;
}

function renderSlots(slots) {
  els.slotsTbody.replaceChildren();
  if (!slots.length) {
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = 6;
    td.textContent = "No hay franjas para el filtro seleccionado.";
    tr.appendChild(td);
    els.slotsTbody.appendChild(tr);
    return;
  }

  for (const slot of slots) {
    const tr = document.createElement("tr");

    const tdService = document.createElement("td");
    tdService.textContent = slot.service_name;

    const tdDate = document.createElement("td");
    tdDate.textContent = slot.slot_date;

    const tdTime = document.createElement("td");
    tdTime.textContent = `${slot.start_time} - ${slot.end_time}`;

    const tdLoc = document.createElement("td");
    tdLoc.textContent = slot.location;

    const tdStatus = document.createElement("td");
    const pillClass = slot.status === "AVAILABLE" ? "status-available" : "status-booked";
    tdStatus.appendChild(createStatusPill(slot.status === "AVAILABLE" ? "Disponible" : "Asignado", pillClass));

    const tdAction = document.createElement("td");
    if (slot.status === "AVAILABLE") {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-primary btn-sm";
      btn.textContent = "Reservar";
      btn.addEventListener("click", () => handleBookSlot(slot.id));
      tdAction.appendChild(btn);
    } else {
      tdAction.textContent = "—";
    }

    tr.append(tdService, tdDate, tdTime, tdLoc, tdStatus, tdAction);
    els.slotsTbody.appendChild(tr);
  }
}

function renderAppointments(appointments) {
  els.apptsTbody.replaceChildren();
  if (!appointments.length) {
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = 4;
    td.textContent = "Aún no tiene turnos registrados.";
    tr.appendChild(td);
    els.apptsTbody.appendChild(tr);
    return;
  }

  for (const appt of appointments) {
    const tr = document.createElement("tr");

    const tdCode = document.createElement("td");
    const codeEl = document.createElement("code");
    codeEl.textContent = appt.reference_code;
    tdCode.appendChild(codeEl);

    const tdInfo = document.createElement("td");
    const strong = document.createElement("strong");
    strong.textContent = appt.service_name;
    const br = document.createElement("br");
    const detail = document.createElement("span");
    detail.textContent = `${appt.slot_date} · ${appt.start_time}-${appt.end_time} (${appt.location})`;
    tdInfo.append(strong, br, detail);

    const tdStatus = document.createElement("td");
    const isConfirmed = appt.status === "CONFIRMED";
    tdStatus.appendChild(
      createStatusPill(isConfirmed ? "Confirmado" : "Cancelado", isConfirmed ? "status-confirmed" : "status-cancelled")
    );

    const tdAction = document.createElement("td");
    if (isConfirmed) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-danger btn-sm";
      btn.textContent = "Cancelar";
      btn.addEventListener("click", () => handleCancelAppointment(appt.id));
      tdAction.appendChild(btn);
    } else {
      tdAction.textContent = "—";
    }

    tr.append(tdCode, tdInfo, tdStatus, tdAction);
    els.apptsTbody.appendChild(tr);
  }
}

function renderMetrics(metrics) {
  els.metricsGrid.replaceChildren();
  const items = [
    ["Usuarios", metrics.users_total],
    ["Franjas disponibles", metrics.slots_available],
    ["Franjas asignadas", metrics.slots_booked],
    ["Reservas activas", metrics.appointments_confirmed],
    ["Eventos auditoría", metrics.audit_events_total],
    ["Intentos denegados", metrics.audit_events_denied],
    ["Integridad SHA-256", metrics.audit_chain_valid ? "Íntegra" : "Alterada"],
  ];

  for (const [label, value] of items) {
    const box = document.createElement("div");
    box.className = "metric-card";
    const lbl = document.createElement("div");
    lbl.className = "metric-label";
    lbl.textContent = label;
    const val = document.createElement("div");
    val.className = "metric-value";
    val.textContent = String(value);
    box.append(lbl, val);
    els.metricsGrid.appendChild(box);
  }
}

function renderAuditLogs(logs) {
  els.auditTbody.replaceChildren();
  for (const log of logs) {
    const tr = document.createElement("tr");
    const tdId = document.createElement("td");
    tdId.textContent = String(log.id);

    const tdTs = document.createElement("td");
    tdTs.textContent = log.timestamp.slice(0, 19).replace("T", " ");

    const tdActor = document.createElement("td");
    tdActor.textContent = log.actor_username;

    const tdAction = document.createElement("td");
    tdAction.textContent = log.action;

    const tdOutcome = document.createElement("td");
    const outcomeClass =
      log.outcome === "SUCCESS"
        ? "status-success"
        : log.outcome === "DENIED"
        ? "status-denied"
        : "status-failure";
    tdOutcome.appendChild(createStatusPill(log.outcome, outcomeClass));

    const tdHash = document.createElement("td");
    const code = document.createElement("code");
    code.textContent = log.entry_hash.slice(0, 12);
    tdHash.appendChild(code);

    tr.append(tdId, tdTs, tdActor, tdAction, tdOutcome, tdHash);
    els.auditTbody.appendChild(tr);
  }
}

async function loadSlots() {
  const status = els.filterStatus.value;
  const query = status ? `?status=${encodeURIComponent(status)}` : "";
  const data = await apiRequest(`/api/v1/slots${query}`);
  renderSlots(data.slots);
}

async function loadAppointments() {
  const data = await apiRequest("/api/v1/appointments");
  renderAppointments(data.appointments);
}

async function loadAdminData() {
  if (!state.user || state.user.role !== "admin") return;
  const [metrics, logsData] = await Promise.all([
    apiRequest("/api/v1/admin/metrics"),
    apiRequest("/api/v1/audit/logs?limit=20"),
  ]);
  renderMetrics(metrics);
  renderAuditLogs(logsData.logs);
}

async function enterAuthenticatedView(user) {
  state.user = user;
  els.authSection.classList.add("hidden");
  els.appSection.classList.remove("hidden");
  els.userBadge.textContent = `${user.display_name} (${user.role})`;
  els.userBadge.classList.remove("hidden");
  els.btnLogout.classList.remove("hidden");
  els.adminSection.classList.toggle("hidden", user.role !== "admin");
  await Promise.all([loadSlots(), loadAppointments(), loadAdminData()]);
}

function enterGuestView() {
  state.user = null;
  els.authSection.classList.remove("hidden");
  els.appSection.classList.add("hidden");
  els.adminSection.classList.add("hidden");
  els.userBadge.classList.add("hidden");
  els.btnLogout.classList.add("hidden");
}

async function handleBookSlot(slotId) {
  clearAlert();
  try {
    const notes = els.bookingNotes.value.trim();
    const res = await apiRequest("/api/v1/appointments", {
      method: "POST",
      body: JSON.stringify({ slot_id: slotId, notes }),
    });
    els.bookingNotes.value = "";
    showAlert(`Turno reservado exitosamente. Código de confirmación: ${res.appointment.reference_code}`);
    await Promise.all([loadSlots(), loadAppointments(), loadAdminData()]);
  } catch (err) {
    showAlert(err.message, "error");
    await loadSlots();
  }
}

async function handleCancelAppointment(appointmentId) {
  clearAlert();
  try {
    await apiRequest(`/api/v1/appointments/${appointmentId}`, { method: "DELETE" });
    showAlert("Reserva cancelada. La franja ha sido liberada nuevamente.");
    await Promise.all([loadSlots(), loadAppointments(), loadAdminData()]);
  } catch (err) {
    showAlert(err.message, "error");
  }
}

els.tabLogin.addEventListener("click", () => switchTab("login"));
els.tabRegister.addEventListener("click", () => switchTab("register"));
els.filterStatus.addEventListener("change", loadSlots);
document.getElementById("btn-refresh-slots").addEventListener("click", loadSlots);
document.getElementById("btn-refresh-appts").addEventListener("click", loadAppointments);

els.formLogin.addEventListener("submit", async (e) => {
  e.preventDefault();
  clearAlert();
  try {
    const username = document.getElementById("login-username").value.trim();
    const password = document.getElementById("login-password").value;
    const data = await apiRequest("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
    els.formLogin.reset();
    showAlert(`Bienvenido/a, ${data.user.display_name}.`);
    await enterAuthenticatedView(data.user);
  } catch (err) {
    showAlert(err.message, "error");
  }
});

els.formRegister.addEventListener("submit", async (e) => {
  e.preventDefault();
  clearAlert();
  try {
    const payload = {
      username: document.getElementById("reg-username").value.trim(),
      display_name: document.getElementById("reg-display-name").value.trim(),
      email: document.getElementById("reg-email").value.trim(),
      password: document.getElementById("reg-password").value,
      consent_accepted: document.getElementById("reg-consent").checked,
    };
    await apiRequest("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    els.formRegister.reset();
    switchTab("login");
    showAlert("Cuenta creada correctamente. Ahora puede iniciar sesión.");
  } catch (err) {
    showAlert(err.message, "error");
  }
});

els.btnLogout.addEventListener("click", async () => {
  clearAlert();
  try {
    await apiRequest("/api/v1/auth/logout", { method: "POST" });
  } catch (_e) {
    // Ignorar error si la sesión ya expiró
  }
  enterGuestView();
  showAlert("Sesión cerrada correctamente.");
});

document.getElementById("btn-refresh-audit").addEventListener("click", loadAdminData);
document.getElementById("btn-verify-audit").addEventListener("click", async () => {
  try {
    const res = await apiRequest("/api/v1/audit/verify");
    els.auditIntegrityBox.classList.remove("hidden");
    els.auditIntegrityBox.className = `integrity-box ${res.valid ? "alert-success" : "alert-error"}`;
    els.auditIntegrityBox.textContent = res.valid
      ? `Verificación exitosa: ${res.total_entries} registros auditados sin alteraciones (hash final: ${res.latest_hash.slice(0, 16)}...).`
      : `ALERTA DE INTEGRIDAD en registro #${res.broken_at_id}: ${res.reason}`;
  } catch (err) {
    showAlert(err.message, "error");
  }
});

els.formCreateSlot.addEventListener("submit", async (e) => {
  e.preventDefault();
  clearAlert();
  try {
    const payload = {
      service_name: document.getElementById("slot-service").value.trim(),
      slot_date: document.getElementById("slot-date").value,
      start_time: document.getElementById("slot-start").value,
      end_time: document.getElementById("slot-end").value,
      location: document.getElementById("slot-location").value.trim(),
    };
    await apiRequest("/api/v1/slots", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    els.formCreateSlot.reset();
    showAlert("Nueva franja publicada y registrada en auditoría.");
    await Promise.all([loadSlots(), loadAdminData()]);
  } catch (err) {
    showAlert(err.message, "error");
  }
});

(async function bootstrap() {
  try {
    const data = await apiRequest("/api/v1/auth/me");
    await enterAuthenticatedView(data.user);
  } catch (_err) {
    enterGuestView();
  }
})();
