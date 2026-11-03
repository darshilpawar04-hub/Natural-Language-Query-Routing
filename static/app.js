// TriageFlow Enterprise Client Controller
let ws = null;
let reconnectTimer = null;
let currentConfig = { confidence_threshold: 0.35 };
let ticketCounter = 8921;

const isVercel = window.location.hostname.includes("vercel.app") || window.location.protocol === "file:";

document.addEventListener("DOMContentLoaded", () => {
  initGatewayConnection();
  setupEventHandlers();
  fetchTelemetryConfig();
});

// -------------------------------------------------------------
// Gateway Connection (WebSocket for Localhost, Cloud REST for Vercel)
// -------------------------------------------------------------
function initGatewayConnection() {
  const wsStatusEl = document.getElementById("wsStatus");
  const wsTextEl = wsStatusEl.querySelector(".status-label");

  if (isVercel) {
    wsStatusEl.className = "status-indicator";
    wsTextEl.textContent = "Cloud Gateway Active";
    return;
  }

  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const wsUrl = `${protocol}//${window.location.host}/ws`;

  try {
    ws = new WebSocket(wsUrl);

    ws.onopen = () => {
      wsStatusEl.className = "status-indicator";
      wsTextEl.textContent = "Live WS Gateway Connected";
      if (reconnectTimer) {
        clearTimeout(reconnectTimer);
        reconnectTimer = null;
      }
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        handleStreamPayload(data);
      } catch (e) {
        console.error("Payload parse error:", e);
      }
    };

    ws.onclose = () => {
      wsStatusEl.className = "status-indicator";
      wsTextEl.textContent = "REST Microservice Active";
    };

    ws.onerror = () => {
      wsStatusEl.className = "status-indicator";
      wsTextEl.textContent = "REST Microservice Active";
    };
  } catch (err) {
    wsStatusEl.className = "status-indicator";
    wsTextEl.textContent = "REST Microservice Active";
  }
}

function handleStreamPayload(data) {
  const progressBar = document.getElementById("pipelineProgress");
  const progressText = document.getElementById("pipelineProgressText");

  if (data.type === "stage_update") {
    progressBar.style.display = "flex";
    progressText.textContent = data.message;
  } else if (data.type === "pipeline_complete") {
    progressBar.style.display = "none";
    renderProcessedTicket(data.result);
  } else if (data.type === "error") {
    progressBar.style.display = "none";
    appendConsoleError(data.error);
  }
}

// -------------------------------------------------------------
// Event Handlers
// -------------------------------------------------------------
function setupEventHandlers() {
  const chatForm = document.getElementById("chatForm");
  const chatInput = document.getElementById("chatInput");
  const clearBtn = document.getElementById("clearChatBtn");
  const toggleMetricsBtn = document.getElementById("toggleMetricsBtn");
  const closeMetricsBtn = document.getElementById("closeMetricsBtn");
  const metricsModal = document.getElementById("metricsModal");
  const saveThresholdBtn = document.getElementById("saveThresholdBtn");
  const thresholdSlider = document.getElementById("thresholdSlider");
  const thresholdValue = document.getElementById("thresholdValue");

  chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const text = chatInput.value.trim();
    if (!text) return;
    submitTicket(text);
    chatInput.value = "";
  });

  chatInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      chatForm.dispatchEvent(new Event("submit"));
    }
  });

  document.querySelectorAll(".scenario-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      const presetText = chip.getAttribute("data-text");
      if (presetText) {
        chatInput.value = presetText;
        submitTicket(presetText);
      }
    });
  });

  clearBtn.addEventListener("click", () => {
    const container = document.getElementById("messagesContainer");
    ticketCounter++;
    document.getElementById("currentTicketId").textContent = `#TCK-${ticketCounter}`;
    container.innerHTML = `
      <div class="thread-entry bot-entry system-intro">
        <div class="entry-header">
          <span class="entry-sender">TriageFlow Dispatcher</span>
          <span class="entry-time">Console Reset</span>
        </div>
        <div class="entry-body">
          <p>Console cleared. Inbound ticket stream ready for next simulation.</p>
        </div>
      </div>
    `;
    document.getElementById("emptyInspector").style.display = "flex";
    document.getElementById("pipelineStepsView").style.display = "none";
    document.getElementById("latencyBadge").style.display = "none";
  });

  toggleMetricsBtn.addEventListener("click", () => {
    metricsModal.style.display = "flex";
    fetchTelemetryConfig();
  });

  closeMetricsBtn.addEventListener("click", () => {
    metricsModal.style.display = "none";
  });

  metricsModal.addEventListener("click", (e) => {
    if (e.target === metricsModal) metricsModal.style.display = "none";
  });

  thresholdSlider.addEventListener("input", (e) => {
    thresholdValue.textContent = Math.round(e.target.value * 100) + "%";
  });

  saveThresholdBtn.addEventListener("click", async () => {
    const newThresh = parseFloat(thresholdSlider.value);
    try {
      const res = await fetch("/api/config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ threshold: newThresh })
      });
      const data = await res.json();
      currentConfig.confidence_threshold = data.confidence_threshold;
      alert(`Escalation threshold updated to ${Math.round(data.confidence_threshold * 100)}%`);
    } catch (e) {
      alert("Configuration update failed: " + e.message);
    }
  });
}

// -------------------------------------------------------------
// Ticket Ingestion & Execution
// -------------------------------------------------------------
async function submitTicket(text) {
  ticketCounter++;
  const ticketId = `#TCK-${ticketCounter}`;
  document.getElementById("currentTicketId").textContent = ticketId;

  appendUserEntry(text, ticketId);

  const progressBar = document.getElementById("pipelineProgress");
  const progressText = document.getElementById("pipelineProgressText");
  progressBar.style.display = "flex";
  progressText.textContent = "Stage 1: Normalizing and evaluating lexical tokens...";

  if (!isVercel && ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({ message: text }));
  } else {
    try {
      const response = await fetch("/api/process", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      const result = await response.json();
      progressBar.style.display = "none";
      renderProcessedTicket(result);
    } catch (err) {
      progressBar.style.display = "none";
      appendConsoleError("Processing pipeline error: " + err.message);
    }
  }
}

function appendUserEntry(text, ticketId) {
  const container = document.getElementById("messagesContainer");
  const entry = document.createElement("div");
  entry.className = "thread-entry user-entry";
  entry.innerHTML = `
    <div class="entry-header">
      <span class="entry-sender">Inbound Query (${ticketId})</span>
      <span class="entry-time">${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
    </div>
    <div class="entry-body">${escapeHtml(text)}</div>
  `;
  container.appendChild(entry);
  container.scrollTop = container.scrollHeight;
}

function appendConsoleError(errorText) {
  const container = document.getElementById("messagesContainer");
  const entry = document.createElement("div");
  entry.className = "thread-entry bot-entry";
  entry.style.borderColor = "var(--danger)";
  entry.innerHTML = `
    <div class="entry-header">
      <span class="entry-sender" style="color: var(--danger)">System Exception</span>
    </div>
    <div class="entry-body">${escapeHtml(errorText)}</div>
  `;
  container.appendChild(entry);
  container.scrollTop = container.scrollHeight;
}

// -------------------------------------------------------------
// Telemetry & Results Rendering
// -------------------------------------------------------------
function renderProcessedTicket(result) {
  const container = document.getElementById("messagesContainer");
  const botEntry = document.createElement("div");
  botEntry.className = "thread-entry bot-entry";

  const routing = result.step_6_routing;
  const classification = result.step_5_classification;
  const llm = result.step_7_llm_draft;
  const spelling = result.step_2_spelling;
  const reduction = result.step_4_clauses.reduction;

  const isEscalated = routing.is_low_confidence;
  const statusPillClass = isEscalated ? "pill-escalated" : "pill-routed";

  botEntry.innerHTML = `
    <div class="entry-header">
      <span class="entry-sender">TriageFlow Tier-1 Response</span>
      <span class="entry-time">${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
    </div>
    <div class="entry-body" style="white-space: pre-wrap;">${escapeHtml(llm.draft_reply)}</div>
    <div class="entry-pills">
      <span class="pill ${statusPillClass}">Queue: ${escapeHtml(routing.target_department)}</span>
      <span class="pill pill-category">Intent: ${escapeHtml(classification.predicted_category)} (${classification.confidence_percentage})</span>
      ${spelling.has_corrections ? `<span class="pill" style="color: #fbbf24;">${spelling.stats.corrected_count} typos fixed</span>` : ''}
      ${reduction.word_reduction_percent > 5 ? `<span class="pill" style="color: #34d399;">-${reduction.word_reduction_percent}% tokens</span>` : ''}
    </div>
    <div class="entry-telemetry-meta">Latency: ${result.metadata.processing_time_ms}ms &bull; Status: ${escapeHtml(routing.route_status)}</div>
  `;
  container.appendChild(botEntry);
  container.scrollTop = container.scrollHeight;

  // Reveal Telemetry Pane
  document.getElementById("emptyInspector").style.display = "none";
  document.getElementById("pipelineStepsView").style.display = "flex";

  // Latency Pill
  const latencyBadge = document.getElementById("latencyBadge");
  const latencyVal = document.getElementById("latencyValue");
  latencyBadge.style.display = "inline-flex";
  latencyVal.textContent = result.metadata.processing_time_ms;

  // Stage 1: Clean
  document.getElementById("step1Cleaned").textContent = result.step_1_clean.cleaned_text;
  document.getElementById("step1TokensCount").textContent = `${result.step_1_clean.tokens_count} tokens`;

  // Stage 2: Spelling
  const typoBadge = document.getElementById("typoBadge");
  const typosList = document.getElementById("typosList");
  const step2Corrected = document.getElementById("step2Corrected");

  typoBadge.textContent = `${spelling.stats.corrected_count} typos repaired`;
  step2Corrected.textContent = spelling.corrected_text;

  typosList.innerHTML = "";
  if (spelling.corrections && spelling.corrections.length > 0) {
    spelling.corrections.forEach((c) => {
      const item = document.createElement("span");
      item.className = "typo-item";
      item.innerHTML = `
        <span>${escapeHtml(c.original)}</span>
        <span class="typo-arrow">&rarr;</span>
        <span class="typo-fixed">${escapeHtml(c.corrected)}</span>
        <span class="typo-dist">(d=${c.edit_distance})</span>
      `;
      typosList.appendChild(item);
    });
  } else {
    typosList.innerHTML = `<span style="font-size: 0.74rem; color: var(--text-muted); font-family: var(--font-mono);">Zero lexical anomalies detected.</span>`;
  }

  // Stage 3: Syntactic POS
  const densityBadge = document.getElementById("densityBadge");
  const nounsContainer = document.getElementById("nounsContainer");
  const verbsContainer = document.getElementById("verbsContainer");

  const densityPct = Math.round(result.step_3_linguistics.content_density * 100);
  densityBadge.textContent = `Content Density: ${densityPct}%`;

  nounsContainer.innerHTML = "";
  result.step_3_linguistics.nouns.forEach((noun) => {
    const badge = document.createElement("span");
    badge.className = "pos-badge noun-badge";
    badge.textContent = noun;
    nounsContainer.appendChild(badge);
  });
  if (result.step_3_linguistics.nouns.length === 0) {
    nounsContainer.innerHTML = `<span style="color: var(--text-muted); font-size: 0.72rem;">None</span>`;
  }

  verbsContainer.innerHTML = "";
  result.step_3_linguistics.verbs.forEach((verb) => {
    const badge = document.createElement("span");
    badge.className = "pos-badge verb-badge";
    badge.textContent = verb;
    verbsContainer.appendChild(badge);
  });
  if (result.step_3_linguistics.verbs.length === 0) {
    verbsContainer.innerHTML = `<span style="color: var(--text-muted); font-size: 0.72rem;">None</span>`;
  }

  // Stage 4: Critical Clauses
  const reductionBadge = document.getElementById("reductionBadge");
  const step4Query = document.getElementById("step4Query");
  const clauseTableBody = document.getElementById("clauseTableBody");

  reductionBadge.textContent = `Token savings: ${reduction.word_reduction_percent}%`;
  step4Query.textContent = result.step_4_clauses.critical_query;

  clauseTableBody.innerHTML = "";
  const scoredClauses = result.step_4_clauses.scored_clauses;
  if (scoredClauses && scoredClauses.length > 0) {
    scoredClauses.forEach((sc) => {
      const isSelected = result.step_4_clauses.selected_clauses.includes(sc.text);
      const row = document.createElement("tr");
      if (isSelected) row.className = "selected-row";
      row.innerHTML = `
        <td title="${escapeHtml(sc.text)}">${escapeHtml(truncate(sc.text, 30))}</td>
        <td>${sc.ngram_score}</td>
        <td>${sc.tfidf_score}</td>
        <td><strong>${sc.combined_score}</strong> ${isSelected ? '✓' : ''}</td>
      `;
      clauseTableBody.appendChild(row);
    });
  } else {
    clauseTableBody.innerHTML = `<tr><td colspan="4" style="color: var(--text-muted);">Atomic single-clause message.</td></tr>`;
  }

  // Stage 5 & 6: Classification & Routing
  const routingAlert = document.getElementById("routingAlert");
  const routingDeptName = document.getElementById("routingDeptName");
  const routingReason = document.getElementById("routingReason");
  const routingStatusBadge = document.getElementById("routingStatusBadge");
  const probBarsContainer = document.getElementById("probBarsContainer");

  routingAlert.className = isEscalated ? "routing-decision-card escalated" : "routing-decision-card";
  routingStatusBadge.textContent = routing.route_status;
  routingDeptName.textContent = routing.target_department;
  routingReason.textContent = routing.routing_reason;

  probBarsContainer.innerHTML = "";
  const probs = classification.all_probabilities;
  const topCat = classification.predicted_category;

  for (const [cat, prob] of Object.entries(probs)) {
    const pct = Math.round(prob * 100);
    const isTop = cat === topCat;
    const row = document.createElement("div");
    row.className = "prob-line";
    row.innerHTML = `
      <div class="prob-meta">
        <span class="prob-class">${escapeHtml(cat)}</span>
        <span class="prob-val">${pct}%</span>
      </div>
      <div class="prob-track">
        <div class="prob-fill ${isTop ? 'is-winner' : ''}" style="width: ${pct}%"></div>
      </div>
    `;
    probBarsContainer.appendChild(row);
  }

  // Stage 7: LLM Synthesis
  const llmReplyBox = document.getElementById("llmReplyBox");
  const llmSourceBadge = document.getElementById("llmSourceBadge");
  const promptText = document.getElementById("promptText");

  llmReplyBox.textContent = llm.draft_reply;
  llmSourceBadge.textContent = llm.source.includes("gemini") ? "Gemini 1.5 Flash" : "Deterministic Engine";
  promptText.textContent = llm.prompt_used;
}

// -------------------------------------------------------------
// Telemetry & Config Retrieval
// -------------------------------------------------------------
async function fetchTelemetryConfig() {
  try {
    const configRes = await fetch("/api/config");
    if (configRes.ok) {
      const cfg = await configRes.json();
      currentConfig = cfg;
      const slider = document.getElementById("thresholdSlider");
      const valLabel = document.getElementById("thresholdValue");
      if (slider && cfg.confidence_threshold !== undefined) {
        slider.value = cfg.confidence_threshold;
        valLabel.textContent = Math.round(cfg.confidence_threshold * 100) + "%";
      }
    }

    const metricsRes = await fetch("/api/metrics");
    if (metricsRes.ok) {
      const data = await metricsRes.json();
      if (data.training_metrics) {
        document.getElementById("metricAccuracy").textContent =
          (data.training_metrics.cv_accuracy * 100).toFixed(1) + "%";
        document.getElementById("metricPrecision").textContent =
          (data.training_metrics.cv_f1 * 100).toFixed(1) + "%";
      }
      if (data.evaluation_report) {
        const er = data.evaluation_report;
        if (er.typo_evaluation) {
          document.getElementById("metricTypoAcc").textContent =
            er.typo_evaluation.typo_accuracy_percent + "%";
        }
        if (er.routing_evaluation) {
          document.getElementById("metricRoutingAcc").textContent =
            er.routing_evaluation.routing_accuracy_percent + "%";
        }
        if (er.confusion_matrix) {
          renderConfusionMatrix(er.confusion_matrix);
        }
      }
    }
  } catch (e) {
    console.warn("Telemetry fetch error:", e);
  }
}

function renderConfusionMatrix(cmData) {
  const tableBody = document.getElementById("cmTableBody");
  if (!tableBody) return;

  const labels = cmData.labels;
  const matrix = cmData.matrix;

  let html = `<tr><th>Actual \\ Predicted</th>`;
  labels.forEach((l) => {
    html += `<th>${escapeHtml(l.substring(0, 7))}</th>`;
  });
  html += `</tr>`;

  for (let i = 0; i < labels.length; i++) {
    html += `<tr><th style="text-align: left;">${escapeHtml(labels[i])}</th>`;
    for (let j = 0; j < labels.length; j++) {
      const val = matrix[i][j];
      const isDiag = i === j;
      const bg = isDiag && val > 0 ? "rgba(16, 185, 129, 0.15)" : "";
      html += `<td style="background: ${bg}; font-weight: ${isDiag ? '600' : 'normal'}">${val}</td>`;
    }
    html += `</tr>`;
  }

  tableBody.innerHTML = html;
}

// -------------------------------------------------------------
// String Utilities
// -------------------------------------------------------------
function escapeHtml(str) {
  if (!str) return "";
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function truncate(str, len) {
  if (!str) return "";
  return str.length > len ? str.substring(0, len) + "..." : str;
}
