const state = {
  schema: {},
  lookups: {},
  activeView: "overview",
  activeTable: null,
  rows: [],
  editingPk: null,
};

const el = (id) => document.getElementById(id);

function escapeHtml(val) {
  if (val === null || val === undefined) return "";
  return String(val)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function showToast(msg) {
  const toast = el("toast");
  toast.textContent = msg;
  toast.classList.remove("hidden");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => toast.classList.add("hidden"), 2800);
}

const API_BASE =
  window.location.protocol === "file:" || ["5500", "5501", "5502"].includes(window.location.port)
    ? "http://127.0.0.1:8000"
    : "";

const SINGULAR_LABELS = {
  TEAMS: "Team",
  PLAYERS: "Player",
  COACHES: "Coach",
  VENUES: "Venue",
  TOURNAMENT: "Tournament",
  SERIES: "Series",
  MATCHES: "Match",
  INNINGS: "Innings",
  BATTING_STATS: "Batting Stat",
  BOWLING_STATS: "Bowling Stat",
  FIELDING_STATS: "Fielding Stat",
  TEAM_MATCHES: "Team Match",
  PLAYER_SERIES: "Player Series",
  PLAYER_MATCHES: "Player Match",
};

async function api(url, options = {}) {
  const res = await fetch(`${API_BASE}${url}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `Request failed (${res.status})`);
  }
  return data;
}

async function loadSchemaAndSidebar() {
  const data = await api("/api/schema");
  state.schema = data.tables;
  state.lookups = data.lookups;

  const groups = {
    core: el("navCore"),
    stats: el("navStats"),
    relations: el("navRelations"),
  };

  Object.values(groups).forEach((container) => (container.innerHTML = ""));

  Object.entries(state.schema).forEach(([tableName, cfg]) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "nav-item";
    btn.dataset.table = tableName;
    if (state.activeView === "table" && state.activeTable === tableName) {
      btn.classList.add("active");
    }
    btn.innerHTML = `<span>${escapeHtml(cfg.label)}</span>`;
    btn.addEventListener("click", () => openTable(tableName));
    groups[cfg.group].appendChild(btn);
  });
}

const SECTION_BACKGROUNDS = {
  overview: { image: "/images/bg-overview.jpg", pos: "center 65%" },
  TEAMS: { image: "/images/bg-teams.jpg", pos: "center 65%" },
  PLAYERS: { image: "/images/bg-squad.jpg", pos: "right 70%" },
  COACHES: { image: "/images/bg-coaches.jpg", pos: "right 65%" },
  VENUES: { image: "/images/bg-venues.jpg", pos: "center 65%" },
  TOURNAMENT: { image: "/images/bg-tournament.jpg", pos: "right 60%" },
  SERIES: { image: "/images/bg-series.jpg", pos: "right 68%" },
  MATCHES: { image: "/images/bg-matches.jpg", pos: "center 72%" },
  INNINGS: { image: "/images/bg-innings.svg", pos: "center bottom" },
  BATTING_STATS: { image: "/images/bg-stats.jpg", pos: "right 75%" },
  BOWLING_STATS: { image: "/images/bg-bowling.jpg", pos: "right 65%" },
  FIELDING_STATS: { image: "/images/bg-fielding.svg", pos: "center bottom" },
  TEAM_MATCHES: { image: "/images/bg-team-matches.jpg", pos: "center 62%" },
  PLAYER_SERIES: { image: "/images/bg-player-series.jpg", pos: "right 68%" },
  PLAYER_MATCHES: { image: "/images/bg-relations.jpg", pos: "center 70%" },
};

function applySectionBackground(key) {
  const main = document.querySelector(".main-content");
  if (!main) return;
  const theme = SECTION_BACKGROUNDS[key] || SECTION_BACKGROUNDS.overview;
  main.style.setProperty("--section-bg", `url("${theme.image}")`);
  main.style.setProperty("--section-pos", theme.pos);
}

function setActiveNav({ view, table = null }) {
  document.querySelectorAll(".nav-item").forEach((btn) => {
    const match =
      (view !== "table" && btn.dataset.view === view) ||
      (view === "table" && btn.dataset.table === table);
    btn.classList.toggle("active", match);
  });

  el("overviewView").classList.toggle("active", view === "overview");
  el("tableView").classList.toggle("active", view === "table");
  state.activeView = view;
  state.activeTable = table;
  applySectionBackground(view === "table" && table ? table : view);
}

async function loadOverview() {
  setActiveNav({ view: "overview" });
  const summary = await api("/api/summary");

  const kpis = [
    { key: "TEAMS", label: "Teams", value: summary.counts.TEAMS },
    { key: "PLAYERS", label: "Players", value: summary.counts.PLAYERS },
    { key: "MATCHES", label: "Matches", value: summary.counts.MATCHES },
    { key: "VENUES", label: "Venues", value: summary.counts.VENUES },
    { key: "TOURNAMENT", label: "Tournaments", value: summary.counts.TOURNAMENT },
    { key: "SERIES", label: "Series", value: summary.counts.SERIES },
  ];

  el("kpiGrid").innerHTML = kpis
    .map(
      (item) => `
      <div class="kpi-card" data-jump="${item.key}">
        <div class="kpi-label">${item.label}</div>
        <div class="kpi-value">${item.value}</div>
      </div>`
    )
    .join("");

  document.querySelectorAll("[data-jump]").forEach((node) => {
    node.addEventListener("click", () => openTable(node.dataset.jump));
  });

  el("topBattersTable").querySelector("tbody").innerHTML = summary.top_batters.length
    ? summary.top_batters
        .map(
          (b) => `
        <tr>
          <td><strong>${escapeHtml(b.Player_Name)}</strong></td>
          <td>${escapeHtml(b.Team_Name || "-")}</td>
          <td><span class="pill pill-gold">${b.Total_Runs}</span></td>
          <td>${b.Total_Sixes}</td>
          <td>${b.Avg_SR}</td>
        </tr>`
        )
        .join("")
    : `<tr><td colspan="5" class="muted">No batting stats recorded yet.</td></tr>`;

  el("topBowlersTable").querySelector("tbody").innerHTML = summary.top_bowlers.length
    ? summary.top_bowlers
        .map(
          (bw) => `
        <tr>
          <td><strong>${escapeHtml(bw.Player_Name)}</strong></td>
          <td>${escapeHtml(bw.Team_Name || "-")}</td>
          <td><span class="pill pill-crimson">${bw.Total_Wickets}</span></td>
          <td>${bw.Maidens}</td>
          <td>${bw.Runs_Conceded}</td>
        </tr>`
        )
        .join("")
    : `<tr><td colspan="5" class="muted">No bowling stats recorded yet.</td></tr>`;

  el("recentMatchesTable").querySelector("tbody").innerHTML = summary.recent_matches.length
    ? summary.recent_matches
        .map(
          (m) => `
        <tr>
          <td>#${m.Match_Id}</td>
          <td>${escapeHtml(m.Match_Date || "-")}</td>
          <td><span class="pill">${escapeHtml(m.Match_Type || "-")}</span></td>
          <td>${escapeHtml(m.Teams_Playing || "TBD")}</td>
          <td>${escapeHtml(m.Stadium_Name ? `${m.Stadium_Name}, ${m.City}` : "-")}</td>
          <td>${escapeHtml(m.Result_Status || "-")}</td>
        </tr>`
        )
        .join("")
    : `<tr><td colspan="6" class="muted">No matches scheduled yet.</td></tr>`;
}

function formatCellValue(col, row) {
  const val = row[col.name];
  if (col.fk) {
    // Prefer friendly joined label if returned by list_sql
    const joinedMap = {
      Team_Id: row._Team_Name,
      Coach_Id: row._Linked_Coach,
      Tournament_Id: row._Tournament_Name,
      Venue_Id: row._Venue_Name,
      Player_Id: row._Player_Name,
      Match_Id: row._Match_Label || row._Match_Info,
      Series_Id: row._Series_Name,
    };
    const label = joinedMap[col.name];
    if (label) {
      return `${escapeHtml(label)} <span class="muted">(#${escapeHtml(val)})</span>`;
    }
  }
  if (val === null || val === undefined || val === "") {
    return `<span class="muted">-</span>`;
  }
  if (col.name === "Role" || col.name === "Match_Type" || col.name === "Series_Type") {
    return `<span class="pill">${escapeHtml(val)}</span>`;
  }
  if (col.name === "Result_Status" && String(val).toLowerCase().includes("abandoned")) {
    return `<span class="pill pill-crimson">${escapeHtml(val)}</span>`;
  }
  return escapeHtml(val);
}

function getPkString(tableName, row) {
  const pkCols = state.schema[tableName].pk;
  return pkCols.map((c) => encodeURIComponent(row[c])).join(",");
}

async function openTable(tableName, search = "") {
  setActiveNav({ view: "table", table: tableName });
  if (search === "" && el("tableSearchInput").value) {
    el("tableSearchInput").value = "";
  }
  await refreshTable(tableName, search);
}

async function refreshTable(tableName, search = "") {
  const q = search ? `?q=${encodeURIComponent(search)}` : "";
  const data = await api(`/api/tables/${tableName}${q}`);
  state.rows = data.rows;
  state.lookups = data.lookups;

  el("tableTitle").textContent = `${data.label} (${tableName})`;
  el("tableMeta").textContent = `${data.rows.length} record(s) \u2022 Primary Key: ${data.pk.join(", ")}`;
  el("addRecordBtn").textContent = `+ Add ${SINGULAR_LABELS[tableName] || data.label}`;

  const thead = el("crudTable").querySelector("thead");
  const tbody = el("crudTable").querySelector("tbody");

  thead.innerHTML = `
    <tr>
      ${data.columns.map((c) => `<th>${escapeHtml(c.label)}</th>`).join("")}
      <th>Actions</th>
    </tr>
  `;

  if (!data.rows.length) {
    tbody.innerHTML = "";
    el("tableEmptyState").classList.remove("hidden");
    return;
  }

  el("tableEmptyState").classList.add("hidden");
  tbody.innerHTML = data.rows
    .map((row, index) => {
      const pkStr = getPkString(tableName, row);
      return `
        <tr>
          ${data.columns.map((c) => `<td>${formatCellValue(c, row)}</td>`).join("")}
          <td>
            <div class="row-actions">
              <button type="button" class="btn btn-sm btn-edit" data-edit-index="${index}">Edit</button>
              <button type="button" class="btn btn-sm btn-del" data-del-pk="${pkStr}">Delete</button>
            </div>
          </td>
        </tr>
      `;
    })
    .join("");

  tbody.querySelectorAll("[data-edit-index]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const row = state.rows[Number(btn.dataset.editIndex)];
      openRecordModal(tableName, row);
    });
  });

  tbody.querySelectorAll("[data-del-pk]").forEach((btn) => {
    btn.addEventListener("click", () => deleteRecord(tableName, btn.dataset.delPk));
  });
}

function openRecordModal(tableName, existingRow = null) {
  const cfg = state.schema[tableName];
  const isEdit = Boolean(existingRow);
  state.editingPk = isEdit ? getPkString(tableName, existingRow) : null;

  el("modalTitle").textContent = isEdit
    ? `Edit ${cfg.label}`
    : `Add New ${cfg.label}`;
  el("formError").classList.add("hidden");

  const container = el("formFields");
  container.innerHTML = cfg.columns
    .map((col) => {
      const val = isEdit && existingRow[col.name] !== null && existingRow[col.name] !== undefined
        ? existingRow[col.name]
        : "";
      const isPk = cfg.pk.includes(col.name);
      const disabled = isEdit && isPk ? "disabled" : "";
      const req = col.required ? "required" : "";

      let control = "";
      if (col.fk) {
        const opts = state.lookups[col.fk.table] || [];
        control = `
          <select name="${col.name}" ${req} ${disabled}>
            <option value="">-- Select ${escapeHtml(col.label)} --</option>
            ${opts
              .map(
                (o) =>
                  `<option value="${escapeHtml(o.value)}" ${String(o.value) === String(val) ? "selected" : ""}>${escapeHtml(o.label)}</option>`
              )
              .join("")}
          </select>
        `;
      } else if (col.options && col.options.length) {
        control = `
          <select name="${col.name}" ${req} ${disabled}>
            <option value="">-- Select --</option>
            ${col.options
              .map(
                (opt) =>
                  `<option value="${escapeHtml(opt)}" ${String(opt) === String(val) ? "selected" : ""}>${escapeHtml(opt)}</option>`
              )
              .join("")}
          </select>
        `;
      } else {
        const inputType =
          col.type === "int" || col.type === "float"
            ? "number"
            : col.type === "date"
            ? "date"
            : "text";
        const step = col.type === "float" ? 'step="any"' : col.type === "int" ? 'step="1"' : "";
        const placeholder = col.auto_pk && !isEdit ? "Auto-assigned if blank" : "";
        control = `<input type="${inputType}" ${step} name="${col.name}" value="${escapeHtml(val)}" placeholder="${placeholder}" ${req} ${disabled} />`;
      }

      let hint = "";
      if (col.auto_pk && !isEdit) {
        hint = `<span class="field-hint">Optional: leave blank for auto ID</span>`;
      } else if (tableName === "BATTING_STATS" && col.name === "Strike_Rate") {
        hint = `<span class="field-hint">Auto-calculated from Runs &amp; Balls if blank</span>`;
      }

      return `
        <div class="field">
          <label>${escapeHtml(col.label)}${col.required ? " *" : ""}</label>
          ${control}
          ${hint}
        </div>
      `;
    })
    .join("");

  el("recordModal").classList.remove("hidden");
}

function closeRecordModal() {
  el("recordModal").classList.add("hidden");
  state.editingPk = null;
}

async function handleFormSubmit(event) {
  event.preventDefault();
  const tableName = state.activeTable;
  const cfg = state.schema[tableName];
  const form = el("recordForm");
  const payload = {};

  cfg.columns.forEach((col) => {
    const input = form.elements[col.name];
    if (!input || input.disabled) return;
    payload[col.name] = input.value;
  });

  try {
    if (state.editingPk) {
      const res = await api(`/api/tables/${tableName}/${state.editingPk}`, {
        method: "PUT",
        body: JSON.stringify(payload),
      });
      showToast(res.message || "Record updated.");
    } else {
      const res = await api(`/api/tables/${tableName}`, {
        method: "POST",
        body: JSON.stringify(payload),
      });
      showToast(res.message || "Record added.");
    }
    closeRecordModal();
    await refreshTable(tableName, el("tableSearchInput").value.trim());
  } catch (err) {
    el("formError").textContent = err.message;
    el("formError").classList.remove("hidden");
  }
}

async function deleteRecord(tableName, pkStr) {
  if (!confirm(`Delete record (${decodeURIComponent(pkStr)}) from ${tableName}?`)) {
    return;
  }
  try {
    const res = await api(`/api/tables/${tableName}/${pkStr}`, { method: "DELETE" });
    showToast(res.message || "Record deleted.");
    await refreshTable(tableName, el("tableSearchInput").value.trim());
  } catch (err) {
    alert(err.message);
  }
}

async function init() {
  await loadSchemaAndSidebar();
  await loadOverview();

  document.querySelector('[data-view="overview"]').addEventListener("click", loadOverview);

  el("addRecordBtn").addEventListener("click", () => openRecordModal(state.activeTable));
  el("quickAddTeamBtn").addEventListener("click", async () => {
    await openTable("TEAMS");
    openRecordModal("TEAMS");
  });
  el("quickAddPlayerBtn").addEventListener("click", async () => {
    await openTable("PLAYERS");
    openRecordModal("PLAYERS");
  });
  el("quickAddMatchBtn").addEventListener("click", async () => {
    await openTable("MATCHES");
    openRecordModal("MATCHES");
  });

  el("tableSearchInput").addEventListener("input", (e) => {
    if (state.activeTable) {
      refreshTable(state.activeTable, e.target.value.trim());
    }
  });

  el("closeModalBtn").addEventListener("click", closeRecordModal);
  el("cancelModalBtn").addEventListener("click", closeRecordModal);
  el("recordModal").addEventListener("click", (e) => {
    if (e.target === el("recordModal")) closeRecordModal();
  });
  el("recordForm").addEventListener("submit", handleFormSubmit);

  el("resetDbBtn").addEventListener("click", async () => {
    if (!confirm("Reset SQLite database back to the initial demo cricket records?")) return;
    await api("/api/reset", { method: "POST", body: "{}" });
    showToast("SQLite database reset to demo seed data.");
    await loadSchemaAndSidebar();
    if (state.activeView === "table" && state.activeTable) {
      await refreshTable(state.activeTable);
    } else {
      await loadOverview();
    }
  });
}

init().catch((err) => {
  console.error(err);
  alert(`Failed to initialize app: ${err.message}`);
});
