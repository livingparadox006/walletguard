const $ = (s) => document.querySelector(s);

async function api(path, opts) {
  const res = await fetch(path, opts);
  return res.json();
}

function showToast(msg) {
  const c = $("#toast-container");
  const t = document.createElement("div");
  t.className = "toast";
  t.textContent = msg;
  c.appendChild(t);
  setTimeout(() => t.remove(), 3000);
}

let lastTxCount = 0;
let lastAlertCount = 0;
let lastState = "NORMAL";

// --- State ---
async function refreshState() {
  const s = await api("/api/state");
  const banner = $("#state-banner");
  const large = $("#state-banner-large");
  banner.textContent = s.state + (s.signing_allowed ? "" : " (frozen)");
  banner.className = "state state-" + s.state;
  large.textContent = s.state;
  large.className = "state-banner-large state-" + s.state;
  $("#countdown").textContent = s.expires_at ? "expires " + s.expires_at : "";
  $("#countdown-large").textContent = s.expires_at ? "⏱ Expires: " + s.expires_at : "";

  if (s.state !== lastState) {
    showToast("State changed: " + lastState + " → " + s.state);
    lastState = s.state;
  }
}

// --- Wallet / Balance ---
async function refreshWallet() {
  try {
    const w = await api("/api/wallet/info");
    if (w.error) {
      $("#stat-balance").textContent = "No wallet";
      return;
    }
    $("#stat-balance").textContent = parseFloat(w.total_balance_btc).toFixed(4) + " BTC";
    // Update activity feed with balance
    if (w.transactions && w.transactions.length > lastTxCount) {
      const newTxs = w.transactions.slice(0, w.transactions.length - lastTxCount);
      newTxs.forEach(t => {
        addActivity(`TX #${t.id}: ${t.severity || "INFO"} — ${t.verdict || "pending"}`, t.severity);
      });
      lastTxCount = w.transactions.length;
    }
  } catch (e) {}
}

// --- Alerts ---
async function refreshAlerts() {
  const alerts = await api("/api/alerts");
  const feed = $("#alert-feed");
  feed.innerHTML = "";
  let unread = 0;
  if (!alerts || alerts.length === 0) {
    feed.innerHTML = '<div style="color:#94a3b8;font-size:13px;">No alerts</div>';
  } else {
    alerts.slice(0, 10).forEach(a => {
      if (a.status === "unread") unread++;
      const div = document.createElement("div");
      div.className = "alert-item " + a.severity;
      div.innerHTML = `
        <div class="alert-title">${a.severity} — ${a.title || a.rule || "Alert"}</div>
        <div class="alert-body">${a.body || ""}</div>
        <div class="alert-meta">rule: ${a.rule_id || a.rule || ""} | tx: ${a.tx_id || ""} | ${a.created_at || ""}</div>
        ${a.status === "unread" ? `<button data-ack="${a.id}" style="margin-top:4px;font-size:11px;padding:2px 8px;">Acknowledge</button>` : ""}
      `;
      feed.appendChild(div);
    });
  }
  $("#unread-badge").textContent = unread;
  $("#stat-alerts").textContent = unread;
  feed.querySelectorAll("button[data-ack]").forEach(btn => {
    btn.addEventListener("click", async () => {
      await fetch("/api/alerts/" + btn.dataset.ack + "/ack", { method: "POST" });
      refreshAlerts();
      showToast("Alert acknowledged");
    });
  });

  if (alerts && alerts.length > lastAlertCount && lastAlertCount > 0) {
    const newAlerts = alerts.length - lastAlertCount;
    showToast(`${newAlerts} new alert(s)`);
  }
  lastAlertCount = alerts ? alerts.length : 0;
}

// --- Transactions ---
async function refreshTx() {
  try {
    const w = await api("/api/wallet/info");
    if (w.error) return;
    const tbody = $("#tx-table-body");
    tbody.innerHTML = "";
    if (w.transactions && w.transactions.length > 0) {
      w.transactions.slice(0, 15).forEach(t => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
          <td>#${t.id}</td>
          <td class="sev ${t.severity || 'INFO'}">${t.severity || "INFO"}</td>
          <td>${t.verdict || "-"}</td>
          <td>${t.amount_sats ? (t.amount_sats/1e8).toFixed(4) : "-"}</td>
          <td style="font-size:10px;color:#64748b;">${t.created_at || ""}</td>
        `;
        tbody.appendChild(tr);
      });
    } else {
      tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;color:#94a3b8;">No transactions</td></tr>';
    }
    $("#stat-txcount").textContent = w.transactions ? w.transactions.length : 0;
  } catch (e) {}
}

// --- Audit ---
async function refreshAudit() {
  const rows = await api("/api/audit");
  const container = $("#audit-rows");
  container.innerHTML = "";
  if (Array.isArray(rows) && rows.length > 0) {
    rows.slice(-5).forEach(r => {
      const div = document.createElement("div");
      div.className = "audit-row";
      div.innerHTML = `<span>${r.from_state} → ${r.to_state}</span><span class="audit-hash">${(r.entry_hash || "").substring(0, 12)}...</span>`;
      container.appendChild(div);
    });
    const last = rows[rows.length - 1];
    // no audit head element on new dashboard, store it
  }
  const v = await api("/api/audit/verify");
  const el = $("#stat-audit");
  if (v.ok) {
    el.textContent = "OK";
    el.style.color = "#4ade80";
  } else {
    el.textContent = "BROKEN";
    el.style.color = "#f87171";
  }
  $("#verify-result").textContent = v.ok ? "✅ OK" : "❌ BROKEN at " + v.first_bad_id;
}

// --- Host Checks ---
async function refreshHost() {
  try {
    const h = await api("/api/test/host");
    const grid = $("#host-checks");
    grid.innerHTML = "";
    const checks = [
      ["Debugger", h.debugger ? (h.debugger.tracer_pid === 0 ? "OK" : "FAIL") : "N/A"],
      ["Env Injection", h.env_injection ? (Object.keys(h.env_injection.env || {}).length === 0 ? "OK" : "FAIL") : "N/A"],
      ["Suspicious Maps", h.suspicious_maps ? (h.suspicious_maps.writable_so.length === 0 ? "OK" : "FAIL") : "N/A"],
      ["App Tamper", h.app_tamper ? (h.app_tamper.tampered ? "FAIL" : "OK") : "N/A"],
      ["Config Tamper", h.config_tamper ? (h.config_tamper.tampered ? "FAIL" : "OK") : "N/A"],
      ["Clock", h.clock_ok ? "OK" : "FAIL"],
    ];
    checks.forEach(([name, status]) => {
      const div = document.createElement("div");
      div.className = "host-item";
      const cls = status === "OK" ? "host-ok" : "host-fail";
      div.innerHTML = `<span>${name}</span><span class="${cls}">${status}</span>`;
      grid.appendChild(div);
    });
  } catch (e) {}
}

// --- Activity Feed ---
function addActivity(msg, severity = "INFO") {
  const feed = $("#activity-feed");
  if (feed.textContent === "No activity yet") feed.innerHTML = "";
  const div = document.createElement("div");
  div.className = "activity-item";
  const color = severity === "CRITICAL" ? "#f87171" : severity === "HIGH" ? "#f97316" : severity === "MEDIUM" ? "#eab308" : "#94a3b8";
  div.innerHTML = `<span style="color:${color}">${msg}</span><span class="activity-time">${new Date().toLocaleTimeString()}</span>`;
  feed.insertBefore(div, feed.firstChild);
  // Keep max 20 items
  while (feed.children.length > 20) feed.removeChild(feed.lastChild);
}

// --- Main Tick (2s interval for real-time feel) ---
async function tick() {
  await refreshState();
  await refreshWallet();
  await refreshAlerts();
  await refreshTx();
  await refreshAudit();
  await refreshHost();
}

// --- Event Listeners ---
$("#verify-chain").addEventListener("click", async () => {
  await refreshAudit();
  showToast("Audit chain verified");
});

// --- Init ---
(async () => {
  addActivity("Dashboard connected — live monitoring active", "INFO");
  await tick();
  setInterval(tick, 2000);
})();
