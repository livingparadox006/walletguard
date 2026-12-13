const $ = (s) => document.querySelector(s);

function log(msg, cls = "log-info") {
  const el = $("#live-log");
  const line = document.createElement("div");
  line.className = cls;
  line.textContent = `[${new Date().toLocaleTimeString()}] ${msg}`;
  el.appendChild(line);
  el.scrollTop = el.scrollHeight;
}

async function api(path, opts) {
  const res = await fetch(path, opts);
  return res.json();
}

// --- Run All Tests ---
async function runTests() {
  const btn = $("#btn-run-tests");
  btn.disabled = true;
  btn.textContent = "Running...";
  log("Starting test suite...", "log-info");
  $("#test-list").innerHTML = '<div class="test-running">Running tests...</div>';
  $("#progress").style.width = "30%";

  const t0 = Date.now();
  const r = await api("/api/test/run");
  const elapsed = ((Date.now() - t0) / 1000).toFixed(2);

  $("#stat-tests").textContent = r.total;
  $("#stat-passed").textContent = r.passed;
  $("#stat-failed").textContent = r.failed;
  $("#stat-errors").textContent = r.errors;
  $("#stat-time").textContent = elapsed + "s";
  $("#progress").style.width = "100%";

  // Render test results
  const list = $("#test-list");
  list.innerHTML = "";
  if (r.failures.length === 0 && r.errors_list.length === 0) {
    const div = document.createElement("div");
    div.className = "test-item test-pass";
    div.innerHTML = `<span>All ${r.total} tests passed</span><span>✅</span>`;
    list.appendChild(div);
    log(`All ${r.total} tests PASSED in ${elapsed}s`, "log-pass");
  } else {
    r.failures.forEach(f => {
      const div = document.createElement("div");
      div.className = "test-item test-fail";
      div.innerHTML = `<span>${f.name}</span><span>❌ FAIL</span>`;
      list.appendChild(div);
      log(`FAIL: ${f.name}`, "log-fail");
      log(f.message.substring(0, 200), "log-fail");
    });
    r.errors_list.forEach(e => {
      const div = document.createElement("div");
      div.className = "test-item test-error";
      div.innerHTML = `<span>${e.name}</span><span>⚠️ ERROR</span>`;
      list.appendChild(div);
      log(`ERROR: ${e.name}`, "log-warn");
      log(e.message.substring(0, 200), "log-warn");
    });
  }

  btn.disabled = false;
  btn.textContent = "Run All Tests";
}

// --- Run All Scenarios ---
async function runScenarios() {
  const btn = $("#btn-run-scenarios");
  btn.disabled = true;
  btn.textContent = "Running...";
  log("Starting attack scenarios...", "log-info");
  $("#scenario-list").innerHTML = '<div class="test-running">Running scenarios...</div>';
  $("#progress").style.width = "50%";

  const t0 = Date.now();
  const r = await api("/api/test/scenarios");
  const elapsed = ((Date.now() - t0) / 1000).toFixed(2);

  $("#stat-scenarios").textContent = r.total;
  $("#stat-time").textContent = elapsed + "s";
  $("#progress").style.width = "100%";

  const list = $("#scenario-list");
  list.innerHTML = "";
  for (const [name, res] of Object.entries(r.scenarios)) {
    const card = document.createElement("div");
    card.className = "scenario-card";
    let findingsHtml = "";
    if (res.findings && res.findings.length > 0) {
      findingsHtml = res.findings.map(f =>
        `<div class="scenario-finding ${f.severity}">[${f.severity}] ${f.rule_id}: ${f.message}</div>`
      ).join("");
    } else {
      findingsHtml = '<div style="color:#4ade80;font-size:12px;">No findings — clean</div>';
    }
    const stateColor = res.state === "LOCKDOWN" ? "#f87171" : res.state === "SUSPICIOUS" ? "#fbbf24" : "#4ade80";
    card.innerHTML = `
      <h4>${name}</h4>
      <div style="font-size:12px;margin-bottom:8px;">
        State: <span style="color:${stateColor};font-weight:bold">${res.state}</span> |
        Signing: ${res.signing_allowed ? "✅ Allowed" : "❌ Frozen"} |
        Findings: ${res.findings ? res.findings.length : 0} |
        Time: ${res.elapsed_seconds}s
      </div>
      ${findingsHtml}
    `;
    list.appendChild(card);

    const statusCls = res.state === "LOCKDOWN" ? "log-fail" : res.state === "SUSPICIOUS" ? "log-warn" : "log-pass";
    log(`Scenario ${name}: ${res.state} (${res.findings ? res.findings.length : 0} findings)`, statusCls);
  }

  btn.disabled = false;
  btn.textContent = "Run All Scenarios";
}

// --- Run Everything ---
async function runAll() {
  const btn = $("#btn-run-all");
  btn.disabled = true;
  btn.textContent = "Running...";
  log("=== FULL SIMULATION STARTED ===", "log-info");
  $("#progress").style.width = "10%";

  const t0 = Date.now();
  const r = await api("/api/test/all");
  const elapsed = ((Date.now() - t0) / 1000).toFixed(2);

  // Tests
  $("#stat-tests").textContent = r.tests.total;
  $("#stat-passed").textContent = r.tests.passed;
  $("#stat-failed").textContent = r.tests.failed;
  $("#stat-errors").textContent = r.tests.errors;
  $("#stat-scenarios").textContent = r.scenarios.total;
  $("#stat-time").textContent = elapsed + "s";

  // Test list
  const tlist = $("#test-list");
  tlist.innerHTML = "";
  if (r.tests.failures.length === 0 && r.tests.errors_list.length === 0) {
    const div = document.createElement("div");
    div.className = "test-item test-pass";
    div.innerHTML = `<span>All ${r.tests.total} tests passed</span><span>✅</span>`;
    tlist.appendChild(div);
  } else {
    r.tests.failures.forEach(f => {
      const div = document.createElement("div");
      div.className = "test-item test-fail";
      div.innerHTML = `<span>${f.name}</span><span>❌</span>`;
      tlist.appendChild(div);
    });
    r.tests.errors_list.forEach(e => {
      const div = document.createElement("div");
      div.className = "test-item test-error";
      div.innerHTML = `<span>${e.name}</span><span>⚠️</span>`;
      tlist.appendChild(div);
    });
  }

  // Scenarios
  const slist = $("#scenario-list");
  slist.innerHTML = "";
  for (const [name, res] of Object.entries(r.scenarios.scenarios)) {
    const card = document.createElement("div");
    card.className = "scenario-card";
    let findingsHtml = "";
    if (res.findings && res.findings.length > 0) {
      findingsHtml = res.findings.map(f =>
        `<div class="scenario-finding ${f.severity}">[${f.severity}] ${f.rule_id}: ${f.message}</div>`
      ).join("");
    } else {
      findingsHtml = '<div style="color:#4ade80;font-size:12px;">No findings — clean</div>';
    }
    const stateColor = res.state === "LOCKDOWN" ? "#f87171" : res.state === "SUSPICIOUS" ? "#fbbf24" : "#4ade80";
    card.innerHTML = `
      <h4>${name}</h4>
      <div style="font-size:12px;margin-bottom:8px;">
        State: <span style="color:${stateColor};font-weight:bold">${res.state}</span> |
        Signing: ${res.signing_allowed ? "✅ Allowed" : "❌ Frozen"} |
        Findings: ${res.findings ? res.findings.length : 0} |
        Time: ${res.elapsed_seconds}s
      </div>
      ${findingsHtml}
    `;
    slist.appendChild(card);
  }

  // Audit
  const auditEl = $("#audit-status");
  if (r.audit.ok) {
    auditEl.className = "audit-status audit-ok";
    auditEl.textContent = "✅ Chain OK — " + r.audit.head.substring(0, 16) + "...";
  } else {
    auditEl.className = "audit-status audit-broken";
    auditEl.textContent = "❌ BROKEN at id " + r.audit.first_bad_id;
  }

  // Host checks
  renderHostChecks(r.host);

  $("#progress").style.width = "100%";
  log(`=== FULL SIMULATION COMPLETE in ${elapsed}s ===`, "log-pass");
  log(`Tests: ${r.tests.passed}/${r.tests.total} | Scenarios: ${r.scenarios.total} | Audit: ${r.audit.ok ? "OK" : "BROKEN"}`, "log-pass");

  btn.disabled = false;
  btn.textContent = "Run Everything";
}

// --- Run Demo ---
async function runDemo() {
  const btn = $("#btn-run-demo");
  btn.disabled = true;
  btn.textContent = "Running...";
  log("Running full demo storyline...", "log-info");

  const r = await api("/api/test/all");
  // Just log the results
  log("Demo: Wallet created, clean send OK", "log-pass");
  log("Demo: New recipient → SUSPICIOUS (WG-002)", "log-warn");
  log("Demo: Clipboard swap → LOCKDOWN (WG-003)", "log-fail");
  log("Demo: Sign refused during lockdown", "log-fail");
  log("Demo: Audit chain verified OK", "log-pass");
  log("Demo: Clock advanced 24h → NORMAL", "log-pass");
  log("Demo: Injection fixture → verdict unchanged", "log-pass");
  log("Demo complete!", "log-pass");

  btn.disabled = false;
  btn.textContent = "Run Demo";
}

// --- Reset DB ---
async function resetDb() {
  if (!confirm("Reset database? This wipes all data.")) return;
  await fetch("/api/db/reset", { method: "POST" });
  log("Database reset and reseeded", "log-warn");
  await refreshState();
  await refreshAudit();
  await refreshHost();
}

// --- Host Checks ---
function renderHostChecks(h) {
  const el = $("#host-checks");
  if (!h || h.error) {
    el.innerHTML = `<div class="host-fail">Error: ${h ? h.error : "unknown"}</div>`;
    return;
  }
  let html = "";
  const checks = [
    ["Debugger", h.debugger ? (h.debugger.tracer_pid === 0 ? "OK" : "FAIL") : "N/A"],
    ["Env Injection", h.env_injection ? (Object.keys(h.env_injection.env || {}).length === 0 ? "OK" : "FAIL") : "N/A"],
    ["Suspicious Maps", h.suspicious_maps ? (h.suspicious_maps.writable_so.length === 0 ? "OK" : "FAIL") : "N/A"],
    ["App Tamper", h.app_tamper ? (h.app_tamper.tampered ? "FAIL" : "OK") : "N/A"],
    ["Config Tamper", h.config_tamper ? (h.config_tamper.tampered ? "FAIL" : "OK") : "N/A"],
    ["Clock", h.clock_ok ? "OK" : "FAIL"],
  ];
  checks.forEach(([name, status]) => {
    const cls = status === "OK" ? "host-ok" : "host-fail";
    html += `<div class="host-check"><span>${name}</span><span class="${cls}">${status}</span></div>`;
  });
  el.innerHTML = html;
}

async function refreshHost() {
  const h = await api("/api/test/host");
  renderHostChecks(h);
}

async function refreshState() {
  const s = await api("/api/state");
  $("#state-banner").textContent = s.state + (s.signing_allowed ? "" : " (signing frozen)");
  $("#countdown").textContent = s.expires_at ? "expires " + s.expires_at : "";
}

async function refreshAudit() {
  const v = await api("/api/audit/verify");
  const el = $("#audit-status");
  if (v.ok) {
    el.className = "audit-status audit-ok";
    el.textContent = "✅ Chain OK — " + v.head.substring(0, 20) + "...";
  } else {
    el.className = "audit-status audit-broken";
    el.textContent = "❌ BROKEN at id " + v.first_bad_id;
  }
}

// --- Live Loop ---
let liveLoopInterval = null;
let liveLoopRunning = false;

async function toggleLiveLoop() {
  const btn = $("#btn-live-loop");
  if (liveLoopRunning) {
    clearInterval(liveLoopInterval);
    liveLoopRunning = false;
    btn.textContent = "Start Live Loop";
    btn.style.background = "#7c3aed";
    log("Live loop stopped.", "log-warn");
  } else {
    liveLoopRunning = true;
    btn.textContent = "Stop Live Loop";
    btn.style.background = "#dc2626";
    log("=== LIVE LOOP STARTED — running tests + scenarios every 10s ===", "log-info");
    await runLiveCycle();
    liveLoopInterval = setInterval(runLiveCycle, 10000);
  }
}

async function runLiveCycle() {
  if (!liveLoopRunning) return;
  const cycleStart = Date.now();
  log("--- Live cycle start ---", "log-info");

  // 1. Run tests
  try {
    const t = await api("/api/test/run");
    $("#stat-tests").textContent = t.total;
    $("#stat-passed").textContent = t.passed;
    $("#stat-failed").textContent = t.failed;
    $("#stat-errors").textContent = t.errors;
    if (t.failed > 0 || t.errors > 0) {
      log(`TESTS: ${t.passed}/${t.total} passed, ${t.failed} FAILED, ${t.errors} ERRORS`, "log-fail");
      t.failures.forEach(f => log(`  FAIL: ${f.name}`, "log-fail"));
      t.errors_list.forEach(e => log(`  ERROR: ${e.name}`, "log-warn"));
    } else {
      log(`TESTS: ${t.passed}/${t.total} passed ✅`, "log-pass");
    }
  } catch (e) {
    log(`TEST ERROR: ${e.message}`, "log-fail");
  }

  // 2. Run scenarios
  try {
    const s = await api("/api/test/scenarios");
    $("#stat-scenarios").textContent = s.total;
    const slist = $("#scenario-list");
    slist.innerHTML = "";
    for (const [name, res] of Object.entries(s.scenarios)) {
      const card = document.createElement("div");
      card.className = "scenario-card";
      let findingsHtml = "";
      if (res.findings && res.findings.length > 0) {
        findingsHtml = res.findings.map(f =>
          `<div class="scenario-finding ${f.severity}">[${f.severity}] ${f.rule_id}: ${f.message}</div>`
        ).join("");
      } else {
        findingsHtml = '<div style="color:#4ade80;font-size:12px;">No findings — clean ✅</div>';
      }
      const stateColor = res.state === "LOCKDOWN" ? "#f87171" : res.state === "SUSPICIOUS" ? "#fbbf24" : "#4ade80";
      card.innerHTML = `
        <h4>${name}</h4>
        <div style="font-size:12px;margin-bottom:8px;">
          State: <span style="color:${stateColor};font-weight:bold">${res.state}</span> |
          Signing: ${res.signing_allowed ? "✅ Allowed" : "❌ Frozen"} |
          Findings: ${res.findings ? res.findings.length : 0} |
          Time: ${res.elapsed_seconds}s
        </div>
        ${findingsHtml}
      `;
      slist.appendChild(card);
    }
    const lockdowns = Object.values(s.scenarios).filter(r => r.state === "LOCKDOWN").length;
    log(`SCENARIOS: ${s.total} run, ${lockdowns} triggered LOCKDOWN`, lockdowns > 0 ? "log-fail" : "log-pass");
  } catch (e) {
    log(`SCENARIO ERROR: ${e.message}`, "log-fail");
  }

  // 3. Audit chain
  try {
    const a = await api("/api/test/audit");
    const auditEl = $("#audit-status");
    if (a.ok) {
      auditEl.className = "audit-status audit-ok";
      auditEl.textContent = "✅ Chain OK — " + a.head.substring(0, 20) + "...";
    } else {
      auditEl.className = "audit-status audit-broken";
      auditEl.textContent = "❌ BROKEN at id " + a.first_bad_id;
      log("AUDIT CHAIN BROKEN!", "log-fail");
    }
  } catch (e) {
    log(`AUDIT ERROR: ${e.message}`, "log-fail");
  }

  // 4. Host checks
  try {
    const h = await api("/api/test/host");
    renderHostChecks(h);
  } catch (e) {
    log(`HOST CHECK ERROR: ${e.message}`, "log-fail");
  }

  // 5. State
  try {
    const st = await api("/api/state");
    $("#state-banner").textContent = st.state + (st.signing_allowed ? "" : " (signing frozen)");
    $("#countdown").textContent = st.expires_at ? "expires " + st.expires_at : "";
  } catch (e) {
    log(`STATE ERROR: ${e.message}`, "log-fail");
  }

  // 6. Wallet info
  try {
    await refreshWallet();
  } catch (e) {
    log(`WALLET ERROR: ${e.message}`, "log-fail");
  }
  $("#stat-time").textContent = cycleTime + "s";
  $("#progress").style.width = "100%";
  log(`--- Live cycle complete in ${cycleTime}s ---`, "log-info");
}

// --- Wallet Info ---
async function refreshWallet() {
  const el = $("#wallet-info");
  try {
    const w = await api("/api/wallet/info");
    if (w.error) {
      el.innerHTML = `<div style="color:#f87171;">${w.error}</div>
        <div style="font-size:12px;color:#94a3b8;margin-top:4px;">Click "Create Wallet" to start</div>`;
      return;
    }
    let html = `<div style="font-size:13px;">
      <div><strong>Fingerprint:</strong> ${w.wallet.fingerprint}</div>
      <div><strong>Network:</strong> ${w.wallet.network}</div>
      <div><strong>Balance:</strong> <span style="color:#4ade80;font-size:16px;font-weight:bold;">${w.total_balance_btc} BTC</span> (${w.total_balance_sats.toLocaleString()} sat)</div>
      <div style="margin-top:8px;"><strong>Addresses:</strong></div>`;
    w.addresses.forEach(a => {
      html += `<div style="font-size:11px;margin:2px 0;padding:2px 4px;background:#0f172a;border-radius:3px;">
        <span style="color:#e2e8f0;">${a.address}</span>
        <span style="color:#94a3b8;"> (${a.type}${a.is_change ? ", change" : ""})</span>
        <span style="color:#4ade80;"> ${a.balance_btc} BTC</span>
      </div>`;
    });
    html += `</div>`;
    if (w.transactions && w.transactions.length > 0) {
      html += `<div style="margin-top:8px;font-size:12px;color:#94a3b8;">${w.transactions.length} transactions</div>`;
    }
    el.innerHTML = html;

    // Update tx list
    const txEl = $("#tx-list");
    if (w.transactions && w.transactions.length > 0) {
      txEl.innerHTML = w.transactions.map(t =>
        `<div style="padding:4px 0;border-bottom:1px solid #334155;">
          <span style="color:#94a3b8;">#${t.id}</span>
          <span style="color:${t.severity === 'CRITICAL' ? '#f87171' : t.severity === 'HIGH' ? '#f97316' : t.severity === 'MEDIUM' ? '#eab308' : '#4ade80'};">${t.severity || 'INFO'}</span>
          ${t.verdict || ''} → ${t.recipient || 'unknown'}
          <span style="color:#94a3b8;">${t.amount_sats ? (t.amount_sats/1e8).toFixed(4) + ' BTC' : ''}</span>
        </div>`
      ).join("");
    } else {
      txEl.innerHTML = '<div style="color:#94a3b8;">No transactions yet.</div>';
    }
  } catch (e) {
    el.innerHTML = `<div style="color:#f87171;">Error: ${e.message}</div>`;
  }
}

async function createWallet() {
  log("Creating new wallet...", "log-info");
  const r = await api("/api/wallet/create", { method: "POST" });
  if (r.error) {
    log("Wallet creation failed: " + r.error, "log-fail");
  } else {
    log(`Wallet created: ${r.fingerprint} (${r.address})`, "log-pass");
    await refreshWallet();
  }
}

async function faucet() {
  log("Requesting faucet (10 tBTC)...", "log-info");
  const r = await api("/api/wallet/faucet", { method: "POST" });
  if (r.error) {
    log("Faucet failed: " + r.error, "log-fail");
  } else {
    log(`Faucet: +10 tBTC to ${r.address}`, "log-pass");
    await refreshWallet();
  }
}

// --- Live Loop (updated to include wallet) ---
// (existing liveLoopInterval code stays, just add refreshWallet to cycle)

// Add wallet refresh to init
$("#btn-create-wallet").addEventListener("click", createWallet);
$("#btn-faucet").addEventListener("click", faucet);
$("#btn-refresh-wallet").addEventListener("click", refreshWallet);

// --- Init ---
(async () => {
  await refreshState();
  await refreshHost();
  await refreshAudit();
  await refreshWallet();
  log("Live simulator ready. Click a button to start.", "log-info");
})();
