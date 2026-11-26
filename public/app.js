// Statistical NLP Query Normalization & Routing Workbench

let ws = null;
const isStaticHost = window.location.hostname.includes("vercel.app") || window.location.protocol === "file:";

document.addEventListener("DOMContentLoaded", () => {
  initWebSocket();
  setupHandlers();
  loadMetricsAndConfig();
});

function initWebSocket() {
  if (isStaticHost) return;

  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const wsUrl = `${protocol}//${window.location.host}/ws`;

  try {
    ws = new WebSocket(wsUrl);
    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === "stage_update") {
          setStatus(true, data.message);
        } else if (data.type === "pipeline_complete") {
          setStatus(false);
          setSubmitEnabled(true);
          renderPipelineResult(data.result);
        } else if (data.type === "error") {
          setStatus(true, "Error: " + data.error);
          setSubmitEnabled(true);
        }
      } catch (err) {
        console.error("WebSocket payload parse error:", err);
      }
    };
    ws.onclose = () => {
      ws = null;
    };
    ws.onerror = () => {
      ws = null;
    };
  } catch (err) {
    ws = null;
  }
}

function setupHandlers() {
  const form = document.getElementById("nlpForm");
  const input = document.getElementById("queryInput");
  const clearBtn = document.getElementById("clearInputBtn");
  const jumpBtn = document.getElementById("jumpAnalyzerBtn");
  const thresholdSlider = document.getElementById("thresholdSlider");
  const thresholdValue = document.getElementById("thresholdValue");
  const saveThresholdBtn = document.getElementById("saveThresholdBtn");
  const copyResponseBtn = document.getElementById("copyResponseBtn");
  const sampleButtons = document.querySelectorAll(".sample-btn");

  if (copyResponseBtn) {
    copyResponseBtn.addEventListener("click", async () => {
      const text = document.getElementById("generatedResponseBody").textContent || "";
      if (!text) return;
      try {
        await navigator.clipboard.writeText(text);
        copyResponseBtn.textContent = "Copied";
        setTimeout(() => { copyResponseBtn.textContent = "Copy"; }, 1200);
      } catch {
        copyResponseBtn.textContent = "Copy";
      }
    });
  }

  if (jumpBtn) {
    jumpBtn.addEventListener("click", () => {
      setTimeout(() => input.focus(), 150);
    });
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text) return;
    runPipeline(text);
  });

  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      form.dispatchEvent(new Event("submit"));
    }
  });

  sampleButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      sampleButtons.forEach((b) => b.classList.remove("is-active"));
      btn.classList.add("is-active");
      const preset = btn.getAttribute("data-text") || "";
      input.value = preset;
      runPipeline(preset);
    });
  });

  clearBtn.addEventListener("click", () => {
    input.value = "";
    sampleButtons.forEach((b) => b.classList.remove("is-active"));
    setStatus(false);
    document.getElementById("emptyState").style.display = "block";
    document.getElementById("resultsView").style.display = "none";
    document.getElementById("latencyMeta").style.display = "none";
  });

  thresholdSlider.addEventListener("input", (e) => {
    thresholdValue.textContent = Math.round(e.target.value * 100) + "%";
  });

  saveThresholdBtn.addEventListener("click", async () => {
    const threshold = parseFloat(thresholdSlider.value);
    const note = document.getElementById("thresholdNote");
    try {
      const res = await fetch("/api/config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ threshold })
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      const pct = Math.round(data.confidence_threshold * 100);
      thresholdValue.textContent = pct + "%";
      note.textContent = `Active escalation threshold updated to ${pct}%. Re-run a query to evaluate with the new threshold.`;
    } catch (err) {
      note.textContent = "Failed to update threshold: " + err.message;
    }
  });
}

function setStatus(visible, text = "") {
  const line = document.getElementById("statusLine");
  const label = document.getElementById("statusText");
  line.style.display = visible ? "flex" : "none";
  if (text) label.textContent = text;
}

function setSubmitEnabled(enabled) {
  const btn = document.getElementById("analyzeBtn");
  btn.disabled = !enabled;
  btn.textContent = enabled ? "Run Pipeline →" : "Processing...";
}

async function runPipeline(text) {
  setSubmitEnabled(false);
  setStatus(true, "Executing 6-stage NLP pipeline...");

  if (!isStaticHost && ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({ message: text }));
    return;
  }

  try {
    const res = await fetch("/api/process", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text })
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}: ${res.statusText}`);
    const result = await res.json();
    setStatus(false);
    renderPipelineResult(result);
  } catch (err) {
    setStatus(true, "Pipeline error: " + err.message);
  } finally {
    setSubmitEnabled(true);
  }
}

function renderPipelineResult(result) {
  document.getElementById("emptyState").style.display = "none";
  document.getElementById("resultsView").style.display = "block";

  const latencyMeta = document.getElementById("latencyMeta");
  latencyMeta.style.display = "inline";
  document.getElementById("latencyValue").textContent = result.metadata.processing_time_ms;

  const s1 = result.step_1_clean;
  const s2 = result.step_2_spelling;
  const s3 = result.step_3_linguistics;
  const s4 = result.step_4_clauses;
  const s5 = result.step_5_classification;
  const s6 = result.step_6_routing;
  const s7 = result.step_7_response;

  // Summary strip
  document.getElementById("summaryCategory").textContent = s5.predicted_category;
  document.getElementById("summaryDepartment").textContent = s6.target_department;
  document.getElementById("summaryConfidence").textContent = s5.confidence_percentage;
  document.getElementById("summaryStatus").textContent = s6.route_status;
  document.getElementById("summaryReduction").textContent = `${s4.reduction.word_reduction_percent}%`;

  // Stage 7: Generated Support Response
  if (s7) {
    const responseCard = document.getElementById("responseCard");
    responseCard.className = s6.is_low_confidence ? "response-card is-escalated" : "response-card";
    document.getElementById("ticketRefBadge").textContent = s7.ticket_reference || "";
    document.getElementById("generatedResponseBody").textContent = s7.generated_response || "";

    const tagsEl = document.getElementById("responseTags");
    const queueClass = s6.is_low_confidence ? "is-escalated" : "is-routed";
    const typosFixed = s2.stats ? s2.stats.corrected_count : 0;
    tagsEl.innerHTML = `
      <span class="resp-tag ${queueClass}">Queue: ${escapeHtml(s6.target_department)}</span>
      <span class="resp-tag is-intent">Intent: ${escapeHtml(s5.predicted_category)} (${escapeHtml(s5.confidence_percentage)})</span>
      ${typosFixed > 0 ? `<span class="resp-tag is-typo">${typosFixed} typos fixed</span>` : ""}
    `;
    document.getElementById("responseMeta").textContent =
      `Latency: ${result.metadata.processing_time_ms}ms · Status: ${s6.route_status}`;
  }

  // Stage 1: Normalization
  document.getElementById("step1Tokens").textContent = `${s1.tokens_count} tokens`;
  document.getElementById("step1Cleaned").textContent = s1.cleaned_text;

  // Stage 2: Bigram Spelling Correction
  document.getElementById("typoBadge").textContent = `${s2.stats.corrected_count} fixed`;
  document.getElementById("step2Corrected").textContent = s2.corrected_text;

  const typosList = document.getElementById("typosList");
  typosList.innerHTML = "";
  if (s2.corrections && s2.corrections.length > 0) {
    s2.corrections.forEach((c) => {
      const chip = document.createElement("span");
      chip.className = "edit-chip";
      if (c.status === "corrected") {
        chip.innerHTML = `<span class="orig">${escapeHtml(c.original)}</span> &rarr; <span class="fixed">${escapeHtml(c.corrected)}</span> <span class="dist">d=${c.edit_distance}</span>`;
      } else {
        chip.innerHTML = `<span>${escapeHtml(c.original)}</span> <span class="dist">(OOV)</span>`;
      }
      typosList.appendChild(chip);
    });
  } else {
    typosList.innerHTML = `<span class="token-pill muted">No out-of-vocabulary typos detected</span>`;
  }

  // Stage 3: POS & Lemmas
  const densityPct = Math.round(s3.content_density * 100);
  document.getElementById("densityBadge").textContent = `Density: ${densityPct}%`;

  renderTokenPills("nounsContainer", s3.nouns, "None");
  renderTokenPills("verbsContainer", s3.verbs, "None");

  const lemmasContainer = document.getElementById("lemmasContainer");
  lemmasContainer.innerHTML = "";
  if (s3.sample_lemmas && s3.sample_lemmas.length > 0) {
    s3.sample_lemmas.forEach((item) => {
      const pill = document.createElement("span");
      pill.className = "token-pill";
      pill.textContent = `${item.word} → ${item.lemma} [${item.pos}]`;
      lemmasContainer.appendChild(pill);
    });
  } else {
    lemmasContainer.innerHTML = `<span class="token-pill muted">None</span>`;
  }

  // Stage 4: Clause Extraction
  document.getElementById("reductionBadge").textContent = `${s4.reduction.word_reduction_percent}% reduced`;
  document.getElementById("step4Query").textContent = s4.critical_query;

  const clauseTableBody = document.getElementById("clauseTableBody");
  clauseTableBody.innerHTML = "";
  const selected = s4.selected_clauses || [];
  if (s4.scored_clauses && s4.scored_clauses.length > 0) {
    s4.scored_clauses.forEach((sc) => {
      const isSelected = selected.includes(sc.text);
      const tr = document.createElement("tr");
      if (isSelected) tr.className = "is-selected";
      tr.innerHTML = `
        <td title="${escapeHtml(sc.text)}">${escapeHtml(truncate(sc.text, 40))}</td>
        <td>${sc.ngram_score}</td>
        <td>${sc.tfidf_score}</td>
        <td>${sc.combined_score}${isSelected ? " *" : ""}</td>
      `;
      clauseTableBody.appendChild(tr);
    });
  } else {
    clauseTableBody.innerHTML = `<tr><td colspan="4">Single-clause input (retained intact).</td></tr>`;
  }

  // Stage 5: Classification Probabilities
  const probContainer = document.getElementById("probBarsContainer");
  probContainer.innerHTML = "";
  const topCategory = s5.predicted_category;
  for (const [cat, prob] of Object.entries(s5.all_probabilities)) {
    const pct = (prob * 100).toFixed(1);
    const isTop = cat === topCategory;
    const row = document.createElement("div");
    row.className = "prob-item";
    row.innerHTML = `
      <div class="prob-header">
        <span class="prob-name">${escapeHtml(cat)}</span>
        <span class="prob-pct">${pct}%</span>
      </div>
      <div class="prob-bar-bg">
        <div class="prob-bar-fill ${isTop ? "is-top" : ""}" style="width: ${Math.min(100, prob * 100)}%"></div>
      </div>
    `;
    probContainer.appendChild(row);
  }

  // Stage 6: Routing Decision
  const routingBox = document.getElementById("routingAlert");
  routingBox.className = s6.is_low_confidence ? "routing-box is-escalated" : "routing-box";
  document.getElementById("routingStatusBadge").textContent = s6.route_status;
  document.getElementById("routingDeptName").textContent = s6.target_department;
  document.getElementById("routingReason").textContent = s6.routing_reason;
}

function renderTokenPills(containerId, items, emptyLabel) {
  const el = document.getElementById(containerId);
  el.innerHTML = "";
  if (items && items.length > 0) {
    items.forEach((word) => {
      const span = document.createElement("span");
      span.className = "token-pill";
      span.textContent = word;
      el.appendChild(span);
    });
  } else {
    el.innerHTML = `<span class="token-pill muted">${emptyLabel}</span>`;
  }
}

async function loadMetricsAndConfig() {
  try {
    const cfgRes = await fetch("/api/config");
    if (cfgRes.ok) {
      const cfg = await cfgRes.json();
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
  } catch (err) {
    console.warn("Unable to load evaluation metrics:", err);
  }
}

function renderConfusionMatrix(cmData) {
  const tbody = document.getElementById("cmTableBody");
  if (!tbody) return;

  const labels = cmData.labels;
  const matrix = cmData.matrix;

  let html = `<tr><th>Actual \\ Pred</th>`;
  labels.forEach((l) => {
    html += `<th>${escapeHtml(l.substring(0, 7))}</th>`;
  });
  html += `</tr>`;

  for (let i = 0; i < labels.length; i++) {
    html += `<tr><th style="text-align: left;">${escapeHtml(labels[i])}</th>`;
    for (let j = 0; j < labels.length; j++) {
      const val = matrix[i][j];
      const isDiag = i === j;
      const bg = isDiag && val > 0 ? "rgba(180, 232, 23, 0.14)" : "transparent";
      const color = isDiag && val > 0 ? "#b4e817" : "#a3a3a3";
      html += `<td style="background: ${bg}; color: ${color}; font-weight: ${isDiag ? "600" : "400"}">${val}</td>`;
    }
    html += `</tr>`;
  }

  tbody.innerHTML = html;
}

function escapeHtml(str) {
  if (!str) return "";
  return String(str)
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
