const $ = (s) => document.querySelector(s);

async function api(path, opts) {
  const res = await fetch(path, opts);
  return res.json();
}

function showToast(msg, type = "info") {
  const c = $("#toast-container");
  const t = document.createElement("div");
  t.className = "toast";
  t.textContent = msg;
  c.appendChild(t);
  setTimeout(() => t.remove(), 3000);
}

// --- State ---
let currentWallet = null;
let pastedAddress = null;
let lastPreview = null;

// --- Load Wallet ---
async function loadWallet() {
  const w = await api("/api/wallet/info");
  if (w.error) {
    $("#balance").textContent = "0.00000000 BTC";
    $("#balance-sats").textContent = "No wallet — click Create Wallet";
    $("#wallet-fp").textContent = "No wallet";
    $("#addresses").innerHTML = '<div style="color:#94a3b8;font-size:12px;">No addresses</div>';
    $("#receive").textContent = "Create a wallet first";
    $("#tx-history").innerHTML = '<div style="color:#94a3b8;font-size:12px;">No transactions</div>';
    return;
  }
  currentWallet = w;
  $("#balance").textContent = w.total_balance_btc + " BTC";
  $("#balance-sats").textContent = w.total_balance_sats.toLocaleString() + " satoshis";
  $("#wallet-fp").textContent = "Fingerprint: " + w.wallet.fingerprint;

  // Addresses
  const addrList = $("#addresses");
  addrList.innerHTML = "";
  w.addresses.forEach(a => {
    const div = document.createElement("div");
    div.className = "addr-item";
    div.innerHTML = `<span class="addr">${a.address}</span><span class="bal">${a.balance_btc} BTC</span>`;
    addrList.appendChild(div);
  });

  // Receive (first address)
  if (w.addresses.length > 0) {
    $("#receive").textContent = w.addresses[0].address;
  }

  // Transaction history
  const txList = $("#tx-history");
  if (w.transactions && w.transactions.length > 0) {
    txList.innerHTML = w.transactions.map(t => {
      const sev = t.severity || "INFO";
      return `<div class="tx-row">
        <span>#${t.id} <span class="sev ${sev}">${sev}</span> ${t.verdict || ""}</span>
        <span>${t.amount_sats ? (t.amount_sats/1e8).toFixed(4) + " BTC" : ""}</span>
      </div>`;
    }).join("");
  } else {
    txList.innerHTML = '<div style="color:#94a3b8;font-size:12px;">No transactions yet</div>';
  }
}

// --- Create Wallet ---
async function createWallet() {
  const r = await api("/api/wallet/create", { method: "POST" });
  if (r.error) {
    showToast("Error: " + r.error);
    return;
  }
  showToast("Wallet created: " + r.fingerprint);
  // Auto-faucet
  await api("/api/wallet/faucet", { method: "POST" });
  showToast("Faucet: +10 tBTC credited");
  await loadWallet();
  await refreshState();
}

// --- Paste Capture ---
async function pasteCapture() {
  try {
    const text = await navigator.clipboard.readText();
    pastedAddress = text.trim();
    $("#recipient").value = pastedAddress;
    showToast("Pasted: " + pastedAddress.substring(0, 20) + "...");
  } catch (e) {
    showToast("Clipboard access denied — paste manually");
  }
}

// --- Preview Transaction ---
async function previewTx() {
  const recipient = $("#recipient").value.trim();
  const amount = parseInt($("#amount").value) || 0;
  const fee = parseInt($("#fee").value) || 1000;

  if (!recipient || amount <= 0) {
    showToast("Enter recipient and amount");
    return;
  }

  const preview = $("#preview");
  preview.style.display = "block";
  preview.innerHTML = '<div style="color:#94a3b8;">Building transaction...</div>';

  const r = await api("/api/tx/build", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ recipient, amount_sats: amount, fee_sats: fee, paste_address: pastedAddress })
  });

  if (r.error) {
    preview.innerHTML = `<div style="color:#f87171;">Error: ${r.error}</div>`;
    return;
  }

  lastPreview = r;
  let html = `<div class="preview-row"><span class="preview-label">Recipient:</span><span class="preview-value">${recipient}</span></div>`;
  html += `<div class="preview-row"><span class="preview-label">Amount:</span><span class="preview-value">${amount.toLocaleString()} sat (${(amount/1e8).toFixed(8)} BTC)</span></div>`;
  html += `<div class="preview-row"><span class="preview-label">Fee:</span><span class="preview-value">${fee.toLocaleString()} sat</span></div>`;
  html += `<div class="preview-row"><span class="preview-label">TX ID:</span><span class="preview-value">${r.tx_id || "pending"}</span></div>`;
  preview.innerHTML = html;

  // Run evaluation
  await evaluateTx(r.tx_id, { recipient, amount_sats: amount, fee_sats: fee, paste_address: pastedAddress });
}

// --- Evaluate Transaction ---
async function evaluateTx(txId, ctx) {
  const findingsEl = $("#findings");
  findingsEl.innerHTML = '<div style="color:#94a3b8;">Evaluating rules...</div>';

  const r = await api(`/api/tx/${txId}/evaluate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ context: ctx })
  });

  if (r.error) {
    findingsEl.innerHTML = `<div style="color:#f87171;">Error: ${r.error}</div>`;
    return;
  }

  // Render findings
  findingsEl.innerHTML = "";
  if (r.findings && r.findings.length > 0) {
    r.findings.forEach(f => {
      const div = document.createElement("div");
      div.className = "finding-item " + f.severity;
      div.innerHTML = `<div class="finding-rule">${f.rule_id} v${f.rule_version}</div>
        <div class="finding-msg">${f.message}</div>
        <div style="font-size:11px;color:#94a3b8;">${JSON.stringify(f.evidence || {})}</div>`;
      findingsEl.appendChild(div);
    });
  } else {
    findingsEl.innerHTML = '<div style="color:#4ade80;padding:8px;">✅ No findings — transaction looks clean</div>';
  }

  // Verdict handling
  const verdict = r.verdict;
  const ackArea = $("#ack-area");
  const disabledReason = $("#disabled-reason");
  const confirmBtn = $("#btn-confirm");

  ackArea.innerHTML = "";
  disabledReason.style.display = "none";
  confirmBtn.disabled = true;

  if (verdict === "CRITICAL") {
    disabledReason.style.display = "block";
    disabledReason.textContent = "🔒 BLOCKED: CRITICAL finding — 24 hour panic lock activated";
    confirmBtn.disabled = true;
    // Trigger lockdown
    await api("/api/sim/clipboard_swap", { method: "POST" }).catch(() => {});
    await refreshState();
  } else if (verdict === "HIGH") {
    disabledReason.style.display = "block";
    disabledReason.textContent = "⛔ BLOCKED: HIGH severity — 15 minute cool-down required";
    confirmBtn.disabled = true;
  } else if (verdict === "MEDIUM") {
    ackArea.innerHTML = `<div class="ack-checkbox">
      <input type="checkbox" id="ack-check" />
      <label for="ack-check">I acknowledge the risk and want to proceed</label>
    </div>`;
    $("#ack-check").addEventListener("change", (e) => {
      confirmBtn.disabled = !e.target.checked;
    });
  } else {
    confirmBtn.disabled = false;
  }

  // Get LLM explanation
  if (txId) {
    const expl = await api(`/api/tx/${txId}/explain`);
    if (expl && expl.explanation) {
      const panel = $("#commentary-panel");
      panel.style.display = "block";
      $("#commentary-text").textContent = expl.explanation;
    }
  }
}

// --- Confirm & Sign ---
async function confirmSign() {
  if (!lastPreview || !lastPreview.tx_id) {
    showToast("No transaction to sign");
    return;
  }
  const txId = lastPreview.tx_id;
  const r = await api(`/api/tx/${txId}/sign`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ nonce: "valid" })
  });
  if (r.error) {
    showToast("Sign failed: " + r.error);
    return;
  }
  showToast("Transaction signed successfully!");
  // Broadcast
  const b = await api(`/api/tx/${txId}/broadcast`, { method: "POST" });
  if (b.txid) {
    showToast("Broadcast: " + b.txid.substring(0, 16) + "...");
  }
  await loadWallet();
}

// --- Request Clearance ---
async function requestClearance() {
  const code = $("#clearance-code").value;
  const reason = $("#clearance-reason").value;
  const r = await api("/api/state/clearance", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code, reason })
  });
  $("#clearance-result").textContent = r.ok ? "✅ " + r.message : "❌ " + r.message;
  if (r.ok) {
    await refreshState();
    $("#clearance-form").style.display = "none";
  }
}

// --- State Refresh ---
async function refreshState() {
  const s = await api("/api/state");
  $("#state-banner").textContent = s.state + (s.signing_allowed ? "" : " (signing frozen)");
  $("#countdown").textContent = s.expires_at ? "expires " + s.expires_at : "";

  const banner = $("#lockdown-banner");
  if (s.state === "LOCKDOWN") {
    banner.classList.add("active");
    $("#lockdown-countdown").textContent = s.expires_at ? "expires " + s.expires_at : "";
    $("#clearance-form").style.display = "block";
  } else {
    banner.classList.remove("active");
    $("#clearance-form").style.display = "none";
  }
}

// --- Event Listeners ---
$("#btn-new-addr").addEventListener("click", async () => {
  showToast("Address generation not yet implemented");
});

$("#btn-copy-addr").addEventListener("click", async () => {
  const addr = $("#receive").textContent;
  try {
    await navigator.clipboard.writeText(addr);
    showToast("Address copied!");
  } catch (e) {
    showToast("Copy failed — select manually");
  }
});

$("#btn-preview").addEventListener("click", previewTx);
$("#btn-confirm").addEventListener("click", confirmSign);
$("#btn-clear").addEventListener("click", () => {
  $("#recipient").value = "";
  $("#amount").value = "";
  $("#fee").value = "";
  $("#preview").style.display = "none";
  $("#findings").innerHTML = "";
  $("#ack-area").innerHTML = "";
  $("#disabled-reason").style.display = "none";
  $("#btn-confirm").disabled = true;
  $("#commentary-panel").style.display = "none";
  pastedAddress = null;
});

// --- Init ---
(async () => {
  await loadWallet();
  await refreshState();
  // Auto-refresh every 5s
  setInterval(async () => {
    await loadWallet();
    await refreshState();
  }, 5000);
})();
