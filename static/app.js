const $ = (s) => document.querySelector(s);

async function api(path, opts) {
  const res = await fetch(path, opts);
  return res.json();
}

async function refreshState() {
  const s = await api("/api/state");
  $("#state-banner").textContent = s.state + (s.signing_allowed ? "" : " (signing frozen)");
  $("#countdown").textContent = s.expires_at ? "expires " + s.expires_at : "";
}

async function refreshAlerts() {
  const alerts = await api("/api/alerts");
  const feed = $("#alert-feed");
  feed.innerHTML = "";
  let unread = 0;
  alerts.forEach(a => {
    if (a.status === "unread") unread++;
    const div = document.createElement("div");
    div.className = "alert sev-" + a.severity;
    div.innerHTML = `<div class="title">${a.severity} — ${a.title}</div>
      <div>${a.body || ""}</div>
      <div><small>rule: ${a.rule || a.rule_id || ""} tx: ${a.tx_id || ""}</small></div>
      ${a.status === "unread" ? `<button data-ack="${a.id}">Acknowledge</button>` : ""}`;
    feed.appendChild(div);
  });
  $("#unread-badge").textContent = unread;
  feed.querySelectorAll("button[data-ack]").forEach(btn => {
    btn.addEventListener("click", async () => {
      await fetch("/api/alerts/" + btn.dataset.ack + "/ack", { method: "POST" });
      refreshAlerts();
      showToast("Alert acknowledged");
    });
  });
}

async function refreshAudit() {
  const rows = await api("/api/audit");
  if (Array.isArray(rows) && rows.length) {
    $("#audit-head").textContent = rows[rows.length-1].entry_hash || "-";
  }
  const v = await api("/api/audit/verify");
  $("#verify-result").textContent = v.ok ? "OK" : "BROKEN";
}

function showToast(msg) {
  const c = $("#toast-container");
  const t = document.createElement("div");
  t.className = "toast";
  t.textContent = msg;
  c.appendChild(t);
  setTimeout(() => t.remove(), 3000);
}

// countdown timer
setInterval(() => {
  const el = $("#countdown");
  // simple refresh handled by refreshState
}, 1000);

async function tick() {
  await refreshState();
  await refreshAlerts();
  await refreshAudit();
}
tick();
setInterval(tick, 5000);

$("#verify-chain").addEventListener("click", refreshAudit);
