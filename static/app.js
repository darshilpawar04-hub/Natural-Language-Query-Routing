// Intelligent Customer Support Agent - Frontend Controller
let ws = null;
let reconnectTimer = null;
let currentConfig = { confidence_threshold: 0.35 };
const isVercel = window.location.hostname.includes("vercel.app") || window.location.protocol === "file:";

document.addEventListener("DOMContentLoaded", () => {
  initConnection();
  setupEventListeners();
  loadMetricsAndConfig();
});

// -------------------------------------------------------------
// Connection Management (WebSocket on Local, REST on Cloud/Vercel)
// -------------------------------------------------------------
function initConnection() {
  const wsStatusEl = document.getElementById("wsStatus");
  const wsTextEl = wsStatusEl.querySelector(".status-text");

  if (isVercel) {
    wsStatusEl.className = "connection-status connected";
    wsTextEl.textContent = "Cloud API Ready";
    return;
  }

  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const wsUrl = `${protocol}//${window.location.host}/ws`;

  try {
    ws = new WebSocket(wsUrl);

    ws.onopen = () => {
      wsStatusEl.className = "connection-status connected";
      wsTextEl.textContent = "Live WS Connected";
      if (reconnectTimer) {
        clearTimeout(reconnectTimer);
        reconnectTimer = null;
      }
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        handleWebSocketMessage(data);
      } catch (e) {
        console.error("Failed to parse WS message:", e);
      }
    };

    ws.onclose = () => {
      wsStatusEl.className = "connection-status connected";
      wsTextEl.textContent = "REST API Active";
    };

    ws.onerror = () => {
      wsStatusEl.className = "connection-status connected";
      wsTextEl.textContent = "REST API Active";
    };
  } catch (err) {
    wsStatusEl.className = "connection-status connected";
    wsTextEl.textContent = "REST API Active";
  }
}

function handleWebSocketMessage(data) {
  const progressBar = document.getElementById("pipelineProgress");
  const progressText = document.getElementById("pipelineProgressText");

  if (data.type === "stage_update") {
    progressBar.style.display = "flex";
    progressText.textContent = data.message;
  } else if (data.type === "pipeline_complete") {
    progressBar.style.display = "none";
    renderPipelineResult(data.result);
  } else if (data.type === "error") {
    progressBar.style.display = "none";
    alert("Error: " + data.error);
  }
}

// -------------------------------------------------------------
// UI Event Handlers
// -------------------------------------------------------------
function setupEventListeners() {
  const chatForm = document.getElementById("chatForm");
  const chatInput = document.getElementById("chatInput");
  const clearBtn = document.getElementById("clearChatBtn");
  const toggleMetricsBtn = document.getElementById("toggleMetricsBtn");
  const closeMetricsBtn = document.getElementById("closeMetricsBtn");
  const metricsModal = document.getElementById("metricsModal");
  const saveThresholdBtn = document.getElementById("saveThresholdBtn");
  const thresholdSlider = document.getElementById("thresholdSlider");
  const thresholdValue = document.getElementById("thresholdValue");

  // Chat submit
  chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const text = chatInput.value.trim();
    if (!text) return;
    sendMessage(text);
    chatInput.value = "";
  });

  // Enter key in textarea (without shift) submits
  chatInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      chatForm.dispatchEvent(new Event("submit"));
    }
  });

  // Quick Preset Pills
  document.querySelectorAll(".preset-pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      const presetText = pill.getAttribute("data-text");
      if (presetText) {
        chatInput.value = presetText;
        sendMessage(presetText);
      }
    });
  });

  // Clear Chat
  clearBtn.addEventListener("click", () => {
    const container = document.getElementById("messagesContainer");
    container.innerHTML = `
      <div class="message-bubble bot-message intro-msg">
        <div class="msg-author">Support Agent</div>
        <p>Conversation cleared. Type a new message to test the NLP pipeline.</p>
      </div>
    `;
    document.getElementById("emptyInspector").style.display = "flex";
    document.getElementById("pipelineStepsView").style.display = "none";
    document.getElementById("latencyBadge").style.display = "none";
  });

  // Metrics Modal
  toggleMetricsBtn.addEventListener("click", () => {
    metricsModal.style.display = "flex";
    loadMetricsAndConfig();
  });

  closeMetricsBtn.addEventListener("click", () => {
    metricsModal.style.display = "none";
  });

  metricsModal.addEventListener("click", (e) => {
    if (e.target === metricsModal) {
      metricsModal.style.display = "none";
    }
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
      alert(`Routing threshold updated to ${Math.round(data.confidence_threshold * 100)}%!`);
    } catch (e) {
      alert("Failed to update config: " + e.message);
    }
  });
}

// -------------------------------------------------------------
// Message Sending (WebSocket or REST API)
// -------------------------------------------------------------
async function sendMessage(text) {
  appendUserMessage(text);

  const progressBar = document.getElementById("pipelineProgress");
  const progressText = document.getElementById("pipelineProgressText");
  progressBar.style.display = "flex";
  progressText.textContent = "Processing message through 6-step NLP pipeline...";

  // If local WebSocket is open, use WS
  if (!isVercel && ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({ message: text }));
  } else {
    // REST API call (Vercel serverless / HTTP fallback)
    try {
      const response = await fetch("/api/process", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      const result = await response.json();
      progressBar.style.display = "none";
      renderPipelineResult(result);
    } catch (err) {
      progressBar.style.display = "none";
      appendBotError("Failed to process message: " + err.message);
    }
  }
}

function appendUserMessage(text) {
  const container = document.getElementById("messagesContainer");
  const bubble = document.createElement("div");
  bubble.className = "message-bubble user-message";
  bubble.textContent = text;
  container.appendChild(bubble);
  container.scrollTop = container.scrollHeight;
}

function appendBotError(errorText) {
  const container = document.getElementById("messagesContainer");
  const bubble = document.createElement("div");
  bubble.className = "message-bubble bot-message";
  bubble.style.borderColor = "var(--danger)";
  bubble.textContent = "⚠️ " + errorText;
  container.appendChild(bubble);
  container.scrollTop = container.scrollHeight;
}

// -------------------------------------------------------------
// Render Results in Chat & Pipeline Inspector
// -------------------------------------------------------------
function renderPipelineResult(result) {
  const container = document.getElementById("messagesContainer");
  const botBubble = document.createElement("div");
  botBubble.className = "message-bubble bot-message";

  const routing = result.step_6_routing;
  const classification = result.step_5_classification;
  const llm = result.step_7_llm_draft;
  const spelling = result.step_2_spelling;
  const reduction = result.step_4_clauses.reduction;

  const isEscalated = routing.is_low_confidence;
  const statusBadgeClass = isEscalated ? "tag-escalate" : "tag-dept";

  botBubble.innerHTML = `
    <div class="msg-author">Support Assistant</div>
    <p style="white-space: pre-wrap;">${escapeHtml(llm.draft_reply)}</p>
    <div class="meta-tags">
      <span class="tag-badge ${statusBadgeClass}">🏢 ${escapeHtml(routing.target_department)}</span>
      <span class="tag-badge tag-cat">🏷️ ${escapeHtml(classification.predicted_category)} (${classification.confidence_percentage})</span>
      ${spelling.has_corrections ? `<span class="tag-badge" style="background: rgba(245,158,11,0.2); color: #fbbf24;">✏️ ${spelling.stats.corrected_count} typos fixed</span>` : ''}
      ${reduction.word_reduction_percent > 5 ? `<span class="tag-badge" style="background: rgba(16,185,129,0.2); color: #34d399;">✂️ -${reduction.word_reduction_percent}% tokens</span>` : ''}
    </div>
    <div class="msg-meta">Processed in ${result.metadata.processing_time_ms}ms &bull; Routed: ${escapeHtml(routing.route_status)}</div>
  `;
  container.appendChild(botBubble);
  container.scrollTop = container.scrollHeight;

  // Update Inspector Column
  document.getElementById("emptyInspector").style.display = "none";
  document.getElementById("pipelineStepsView").style.display = "flex";

  // Latency Badge
  const latencyBadge = document.getElementById("latencyBadge");
  const latencyVal = document.getElementById("latencyValue");
  latencyBadge.style.display = "inline-flex";
  latencyVal.textContent = result.metadata.processing_time_ms;

  // Step 1: Clean
  document.getElementById("step1Cleaned").textContent = result.step_1_clean.cleaned_text;

  // Step 2: Spelling
  const typoBadge = document.getElementById("typoBadge");
  const typosList = document.getElementById("typosList");
  const step2Corrected = document.getElementById("step2Corrected");

  typoBadge.textContent = `${spelling.stats.corrected_count} typos fixed`;
  step2Corrected.textContent = spelling.corrected_text;

  typosList.innerHTML = "";
  if (spelling.corrections && spelling.corrections.length > 0) {
    spelling.corrections.forEach((c) => {
      const chip = document.createElement("span");
      chip.className = "typo-chip";
      chip.innerHTML = `
        <span class="typo-orig">${escapeHtml(c.original)}</span>
        <span class="typo-arrow">&rarr;</span>
        <span class="typo-fixed">${escapeHtml(c.corrected)}</span>
        <span class="typo-tag">d=${c.edit_distance}</span>
      `;
      typosList.appendChild(chip);
    });
  } else {
    typosList.innerHTML = `<span style="font-size: 0.78rem; color: var(--text-muted);">No spelling errors detected.</span>`;
  }

  // Step 3: Lemmas & POS
  const densityBadge = document.getElementById("densityBadge");
  const nounsContainer = document.getElementById("nounsContainer");
  const verbsContainer = document.getElementById("verbsContainer");

  const densityPct = Math.round(result.step_3_linguistics.content_density * 100);
  densityBadge.textContent = `Content Density: ${densityPct}%`;

  nounsContainer.innerHTML = "";
  result.step_3_linguistics.nouns.forEach((noun) => {
    const chip = document.createElement("span");
    chip.className = "pos-chip noun-chip";
    chip.textContent = noun;
    nounsContainer.appendChild(chip);
  });
  if (result.step_3_linguistics.nouns.length === 0) {
    nounsContainer.innerHTML = `<span style="color: var(--text-muted); font-size: 0.75rem;">None</span>`;
  }

  verbsContainer.innerHTML = "";
  result.step_3_linguistics.verbs.forEach((verb) => {
    const chip = document.createElement("span");
    chip.className = "pos-chip verb-chip";
    chip.textContent = verb;
    verbsContainer.appendChild(chip);
  });
  if (result.step_3_linguistics.verbs.length === 0) {
    verbsContainer.innerHTML = `<span style="color: var(--text-muted); font-size: 0.75rem;">None</span>`;
  }

  // Step 4: Critical Clauses
  const reductionBadge = document.getElementById("reductionBadge");
  const step4Query = document.getElementById("step4Query");
  const clauseTableBody = document.getElementById("clauseTableBody");

  reductionBadge.textContent = `Tokens reduced: ${reduction.word_reduction_percent}%`;
  step4Query.textContent = result.step_4_clauses.critical_query;

  clauseTableBody.innerHTML = "";
  const scoredClauses = result.step_4_clauses.scored_clauses;
  if (scoredClauses && scoredClauses.length > 0) {
    scoredClauses.forEach((sc) => {
      const isSelected = result.step_4_clauses.selected_clauses.includes(sc.text);
      const row = document.createElement("tr");
      if (isSelected) row.className = "selected-row";
      row.innerHTML = `
        <td title="${escapeHtml(sc.text)}">${escapeHtml(truncate(sc.text, 35))}</td>
        <td>${sc.ngram_score}</td>
        <td>${sc.tfidf_score}</td>
        <td><strong>${sc.combined_score}</strong> ${isSelected ? '✓' : ''}</td>
      `;
      clauseTableBody.appendChild(row);
    });
  } else {
    clauseTableBody.innerHTML = `<tr><td colspan="4" style="color: var(--text-muted);">Single clause message.</td></tr>`;
  }

  // Step 5 & 6: Classification & Routing
  const routingAlert = document.getElementById("routingAlert");
  const routingDeptName = document.getElementById("routingDeptName");
  const routingReason = document.getElementById("routingReason");
  const probBarsContainer = document.getElementById("probBarsContainer");

  routingAlert.className = isEscalated ? "routing-alert escalated" : "routing-alert";
  routingDeptName.textContent = routing.target_department;
  routingReason.textContent = routing.routing_reason;

  probBarsContainer.innerHTML = "";
  const probs = classification.all_probabilities;
  const topCat = classification.predicted_category;

  for (const [cat, prob] of Object.entries(probs)) {
    const pct = Math.round(prob * 100);
    const isTop = cat === topCat;
    const row = document.createElement("div");
    row.className = "prob-row";
    row.innerHTML = `
      <div class="prob-info">
        <span class="prob-name">${escapeHtml(cat)} ${isTop ? '★' : ''}</span>
        <span class="prob-pct">${pct}%</span>
      </div>
      <div class="prob-bar-track">
        <div class="prob-bar-fill ${isTop ? 'top-fill' : ''}" style="width: ${pct}%"></div>
      </div>
    `;
    probBarsContainer.appendChild(row);
  }

  // Step 7: LLM Draft
  const llmReplyBox = document.getElementById("llmReplyBox");
  const llmSourceBadge = document.getElementById("llmSourceBadge");
  const promptText = document.getElementById("promptText");

  llmReplyBox.textContent = llm.draft_reply;
  llmSourceBadge.textContent = llm.source;
  promptText.textContent = llm.prompt_used;
}

// -------------------------------------------------------------
// Load Metrics & Config from Server
// -------------------------------------------------------------
async function loadMetricsAndConfig() {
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
    console.warn("Could not fetch metrics:", e);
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
      const bg = isDiag && val > 0 ? "rgba(16, 185, 129, 0.2)" : "";
      html += `<td style="background: ${bg}; font-weight: ${isDiag ? 'bold' : 'normal'}">${val}</td>`;
    }
    html += `</tr>`;
  }

  tableBody.innerHTML = html;
}

// -------------------------------------------------------------
// Utilities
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
