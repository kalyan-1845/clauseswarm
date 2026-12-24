(() => {
  const SVG_NS = "http://www.w3.org/2000/svg";
  let snapshot = null;
  let activeFilter = "all";
  let apiAvailable = false;

  const DOC_SHORT = {
    "01_github_copilot_terms.md": "Copilot",
    "02_cursor_terms_privacy.md": "Cursor",
    "03_windsurf_cognition_terms.md": "Windsurf",
    "04_anthropic_claude_code_terms.md": "Claude Code",
    "05_india_dpdp_act_rules_2025.md": "India DPDP",
  };

  function el(tag, attrs = {}, text = "") {
    const node = document.createElementNS(SVG_NS, tag);
    Object.entries(attrs).forEach(([k, v]) => node.setAttribute(k, v));
    if (text) node.textContent = text;
    return node;
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function relationColor(rel) {
    if (rel === "contradicts") return "#fb7185";
    if (rel === "supports") return "#34d399";
    if (rel === "supersedes") return "#fbbf24";
    return "#38bdf8";
  }

  async function loadData() {
    const badge = document.getElementById("runtimeBadge");
    const isLocalHost =
      location.hostname === "localhost" || location.hostname === "127.0.0.1";
    if (isLocalHost) {
      try {
        const apiRes = await fetch("/api/benchmark", { cache: "no-store" });
        if (apiRes.ok) {
          snapshot = await apiRes.json();
          apiAvailable = true;
          badge.textContent = "Live FastAPI Engine";
          renderAll();
          return;
        }
      } catch (_) {
        // Fall back gracefully to verified static snapshot.
      }
    }
    const res = await fetch("./data/benchmark_snapshot.json", { cache: "no-store" });
    if (!res.ok) throw new Error(`Failed to load snapshot (${res.status})`);
    snapshot = await res.json();
    badge.textContent = "Verified Static Snapshot";
    renderAll();
  }

  function renderKPIs() {
    const before = snapshot.before_vanilla.metrics;
    const after = snapshot.after_clauseswarm.metrics;
    const cost = snapshot.after_clauseswarm.cost_comparison;
    document.getElementById("kpiEdges").textContent = `${before.total_edges} → ${after.total_edges}`;
    document.getElementById("kpiEdgesDelta").textContent =
      `Coverage: ${before.crossref_coverage_pct}% → ${after.crossref_coverage_pct}%`;
    document.getElementById("kpiContradicts").textContent = String(after.contradict_edges);
    document.getElementById("kpiDisputedDelta").textContent =
      `Disputed: ${after.disputed_entries} · Supersedes: ${after.supersede_edges}`;
    document.getElementById("kpiStdev").textContent = after.confidence_stdev.toFixed(3);
    document.getElementById("kpiConfDelta").textContent =
      `Range [${after.confidence_min.toFixed(2)}, ${after.confidence_max.toFixed(2)}] vs 0.95`;
    document.getElementById("kpiSavings").textContent = `${cost.token_reduction_pct}%`;
    document.getElementById("kpiCostDelta").textContent =
      `${cost.savings_multiplier}x est. savings (${cost.num_audit_questions} queries)`;
  }

  function computeLayout(entries, docs) {
    const width = 980;
    const height = 560;
    const cols = docs.length || 1;
    const colW = (width - 120) / Math.max(cols, 1);
    const docIndex = {};
    docs.forEach((d, idx) => { docIndex[d.name] = idx; });

    const buckets = Array.from({ length: cols }, () => []);
    const claimEntries = entries.filter((e) => e.created_by.worker_id !== "system");
    claimEntries.forEach((entry) => {
      const dName = entry.source && entry.source.document ? entry.source.document : "";
      const col = docIndex[dName] !== undefined ? docIndex[dName] : 0;
      buckets[col].push(entry);
    });

    const positions = {};
    buckets.forEach((bucket, colIdx) => {
      const cx = 60 + colIdx * colW + colW / 2;
      const top = 86;
      const usableH = height - 135;
      const step = usableH / Math.max(bucket.length, 1);
      bucket.forEach((entry, rowIdx) => {
        const cy = top + step * rowIdx + step / 2;
        positions[entry.id] = { x: cx, y: cy, entry, colIdx };
      });
    });
    return { positions, colW, docs };
  }

  function renderGraph() {
    const svg = document.getElementById("graphSvg");
    svg.innerHTML = "";
    const cs = snapshot.after_clauseswarm;
    const { positions, colW, docs } = computeLayout(cs.entries, cs.documents);

    // Subtle column separators and doc headers
    docs.forEach((doc, idx) => {
      const xCenter = 60 + idx * colW + colW / 2;
      svg.appendChild(el("rect", {
        x: xCenter - colW * 0.44,
        y: 16,
        width: colW * 0.88,
        height: 44,
        rx: 10,
        fill: doc.name.includes("dpdp") ? "rgba(251,113,133,0.14)" : "rgba(56,189,248,0.10)",
        stroke: doc.name.includes("dpdp") ? "rgba(251,113,133,0.45)" : "rgba(56,189,248,0.28)",
      }));
      svg.appendChild(el("text", {
        x: xCenter,
        y: 42,
        "text-anchor": "middle",
        fill: "#f1f5f9",
        "font-family": "Outfit, sans-serif",
        "font-size": 13,
        "font-weight": 700,
      }, DOC_SHORT[doc.name] || doc.name.slice(0, 14)));
    });

    // Draw edges first
    const links = (cs.crossref_links || []).filter(
      (lk) => activeFilter === "all" || lk.relation === activeFilter
    );
    links.forEach((lk) => {
      const a = positions[lk.source_entry_id];
      const b = positions[lk.target_entry_id];
      if (!a || !b) return;
      const midX = (a.x + b.x) / 2;
      const arcLift = a.colIdx === b.colIdx ? 42 : -28;
      const dPath = `M ${a.x} ${a.y} Q ${midX} ${(a.y + b.y) / 2 + arcLift} ${b.x} ${b.y}`;
      const path = el("path", {
        d: dPath,
        class: "graph-edge",
        stroke: relationColor(lk.relation),
        "stroke-width": lk.relation === "contradicts" ? 2.1 : 1.6,
        "stroke-opacity": lk.relation === "contradicts" ? 0.85 : 0.55,
        "stroke-dasharray": lk.relation === "contradicts" ? "5 4" : "none",
      });
      path.addEventListener("click", () => inspectLink(lk));
      svg.appendChild(path);
    });

    // Draw nodes
    Object.values(positions).forEach(({ x, y, entry }) => {
      const isDisputed = entry.status === "disputed";
      const isSuperseded = entry.status === "superseded";
      const stroke = isDisputed ? "#fb7185" : isSuperseded ? "#fbbf24" : "#38bdf8";
      const fill = isDisputed ? "#2d0f1a" : isSuperseded ? "#2b2009" : "#0f172a";
      const g = el("g", { class: "graph-node" });
      g.appendChild(el("circle", {
        cx: x, cy: y, r: 16, fill, stroke, "stroke-width": isDisputed ? 2.4 : 1.7,
      }));
      g.appendChild(el("text", {
        x, y: y + 4, "text-anchor": "middle", fill: "#f8fafc",
        "font-family": "JetBrains Mono, monospace", "font-size": 10, "font-weight": 600,
      }, entry.id));
      g.appendChild(el("text", {
        x: x + 22, y: y + 4, fill: "#cbd5e1",
        "font-family": "JetBrains Mono, monospace", "font-size": 9.5,
      }, `${Math.round(entry.confidence * 100)}%`));
      g.addEventListener("click", () => inspectNode(entry));
      svg.appendChild(g);
    });
  }

  function findEntry(entryId) {
    return snapshot.after_clauseswarm.entries.find((e) => e.id === entryId);
  }

  function showInspector(html) {
    document.querySelector(".inspector-empty").hidden = true;
    const panel = document.getElementById("inspectorContent");
    panel.hidden = false;
    panel.innerHTML = html;
  }

  function inspectNode(entry) {
    const relLinks = (snapshot.after_clauseswarm.crossref_links || []).filter(
      (lk) => lk.source_entry_id === entry.id || lk.target_entry_id === entry.id
    );
    const linksHtml = relLinks.length
      ? relLinks.map((lk) => `
        <div class="quote-box ${lk.relation === "contradicts" ? "conflict" : ""}">
          <strong>${escapeHtml(lk.rule_name)}</strong> (${escapeHtml(lk.relation)})<br/>
          <span>${escapeHtml(lk.explanation)}</span>
        </div>`).join("")
      : `<p class="muted">No cross-document edges on this node.</p>`;

    showInspector(`
      <span class="pill ${entry.status === "disputed" ? "pill-red" : "pill-violet"}">${escapeHtml(entry.status)}</span>
      <h3 style="margin-top:8px">${escapeHtml(entry.id)} · ${escapeHtml(entry.source?.document || "")}</h3>
      <div class="meta-kv"><span>Section</span><code>${escapeHtml(entry.source?.section || "—")}</code></div>
      <div class="meta-kv"><span>Confidence</span><strong>${entry.confidence.toFixed(3)}</strong></div>
      <div class="meta-kv"><span>Authority</span><code>${escapeHtml(entry.epistemic?.credibility || "—")}</code></div>
      <div class="quote-box">${escapeHtml(entry.source?.evidence || entry.content)}</div>
      <p class="sub"><strong>Calibration rationale:</strong> ${escapeHtml(entry.epistemic?.motivation || "—")}</p>
      <h3 style="margin-top:12px;font-size:0.95rem">Connected Cross-Refs (${relLinks.length})</h3>
      ${linksHtml}
    `);
  }

  function inspectLink(lk) {
    const src = findEntry(lk.source_entry_id);
    const dst = findEntry(lk.target_entry_id);
    const pillClass = lk.relation === "contradicts" ? "pill-red" : lk.relation === "supports" ? "pill-emerald" : "pill-amber";
    showInspector(`
      <span class="pill ${pillClass}">${escapeHtml(lk.relation)} · ${escapeHtml(lk.severity)}</span>
      <h3 style="margin-top:8px">${escapeHtml(lk.rule_name)}</h3>
      <p class="muted">${escapeHtml(lk.explanation)}</p>
      <div class="meta-kv"><span>Source (${escapeHtml(lk.source_entry_id)})</span><code>${escapeHtml(src?.source?.document || "")}</code></div>
      <div class="quote-box conflict">${escapeHtml(src?.source?.evidence || "")}</div>
      <div class="meta-kv"><span>Target (${escapeHtml(lk.target_entry_id)})</span><code>${escapeHtml(dst?.source?.document || "")}</code></div>
      <div class="quote-box">${escapeHtml(dst?.source?.evidence || "")}</div>
    `);
  }

  function renderConflictCards() {
    const container = document.getElementById("conflictCards");
    const links = (snapshot.after_clauseswarm.crossref_links || []).filter(
      (lk) => activeFilter === "all" || lk.relation === activeFilter
    );
    document.getElementById("linksCountBadge").textContent = `${links.length} links`;
    container.innerHTML = links.map((lk, idx) => {
      const pillClass = lk.relation === "contradicts" ? "pill-red" : lk.relation === "supports" ? "pill-emerald" : "pill-amber";
      return `
        <article class="conflict-item ${escapeHtml(lk.relation)}" data-idx="${idx}">
          <span class="pill ${pillClass}">${escapeHtml(lk.relation)} · ${escapeHtml(lk.source_entry_id)} → ${escapeHtml(lk.target_entry_id)}</span>
          <div class="conflict-title">${escapeHtml(lk.rule_name)}</div>
          <p class="conflict-desc">${escapeHtml(lk.explanation)}</p>
        </article>`;
    }).join("");
    container.querySelectorAll(".conflict-item").forEach((card) => {
      card.addEventListener("click", () => inspectLink(links[Number(card.dataset.idx)]));
    });
  }

  function renderBenchmarkTab() {
    const b = snapshot.before_vanilla.metrics;
    const a = snapshot.after_clauseswarm.metrics;
    const rows = [
      ["Cross-Ref Edges", b.total_edges, a.total_edges, `+${a.total_edges - b.total_edges}`],
      ["Cross-Ref Coverage", `${b.crossref_coverage_pct}%`, `${a.crossref_coverage_pct}%`, `+${(a.crossref_coverage_pct - b.crossref_coverage_pct).toFixed(1)} pp`],
      ["Contradict Edges", b.contradict_edges, a.contradict_edges, `+${a.contradict_edges}`],
      ["Support Edges", b.support_edges, a.support_edges, `+${a.support_edges}`],
      ["Supersede Edges", b.supersede_edges, a.supersede_edges, `+${a.supersede_edges}`],
      ["Disputed Entries", b.disputed_entries, a.disputed_entries, `+${a.disputed_entries}`],
      ["Confidence Mean", b.confidence_mean.toFixed(3), a.confidence_mean.toFixed(3), (a.confidence_mean - b.confidence_mean).toFixed(3)],
      ["Confidence StdDev (σ)", b.confidence_stdev.toFixed(3), a.confidence_stdev.toFixed(3), `+${(a.confidence_stdev - b.confidence_stdev).toFixed(3)}`],
      ["Critical Open Signals", b.open_signals, a.open_signals, `+${a.open_signals}`],
    ];
    document.querySelector("#benchmarkTable tbody").innerHTML = rows
      .map(([k, v1, v2, d]) => `<tr><td>${k}</td><td><code>${v1}</code></td><td><strong>${v2}</strong></td><td><span class="pill pill-emerald">${d}</span></td></tr>`)
      .join("");

    // Confidence histogram
    const svg = document.getElementById("histogramSvg");
    svg.innerHTML = "";
    const bins = [0, 0, 0, 0, 0, 0];
    const labels = ["0.2–0.3", "0.3–0.45", "0.45–0.6", "0.6–0.75", "0.75–0.9", "0.9–1.0"];
    snapshot.after_clauseswarm.entries
      .filter((e) => e.created_by.worker_id !== "system")
      .forEach((e) => {
        const c = e.confidence;
        if (c < 0.3) bins[0]++;
        else if (c < 0.45) bins[1]++;
        else if (c < 0.6) bins[2]++;
        else if (c < 0.75) bins[3]++;
        else if (c < 0.9) bins[4]++;
        else bins[5]++;
      });
    const maxBin = Math.max(...bins, 1);
    bins.forEach((count, i) => {
      const barH = (count / maxBin) * 140;
      const x = 36 + i * 66;
      const y = 175 - barH;
      svg.appendChild(el("rect", {
        x, y, width: 46, height: barH, rx: 6,
        fill: i <= 1 ? "#fb7185" : i >= 4 ? "#34d399" : "#38bdf8",
      }));
      svg.appendChild(el("text", { x: x + 23, y: y - 6, "text-anchor": "middle", fill: "#f1f5f9", "font-size": 11, "font-family": "JetBrains Mono, monospace" }, String(count)));
      svg.appendChild(el("text", { x: x + 23, y: 196, "text-anchor": "middle", fill: "#94a3b8", "font-size": 9.5, "font-family": "JetBrains Mono, monospace" }, labels[i]));
    });
    svg.appendChild(el("text", { x: 230, y: 218, "text-anchor": "middle", fill: "#94a3b8", "font-size": 10 }, "ClauseSwarm calibrated buckets (Vanilla puts 100% of entries in 0.9–1.0)"));

    // Rule bars
    const rules = Object.entries(snapshot.findings_by_rule || {}).sort((a, b) => b[1] - a[1]);
    const maxR = Math.max(...rules.map((r) => r[1]), 1);
    document.getElementById("ruleBars").innerHTML = rules.map(([name, val]) => `
      <div>
        <div class="bar-row-head"><span>${escapeHtml(name)}</span><strong>${val}</strong></div>
        <div class="bar-track"><div class="bar-fill ${name.includes("Trap") || name.includes("Illusion") || name.includes("Blindspot") ? "red" : ""}" style="width:${(val / maxR) * 100}%"></div></div>
      </div>`).join("");

    // Cost bars
    const cost = snapshot.after_clauseswarm.cost_comparison;
    const maxTok = Math.max(cost.stateless_input_tokens, 1);
    document.getElementById("costVisual").innerHTML = `
      <div>
        <div class="bar-row-head"><span>Stateless Re-Read (10 turns)</span><strong>${cost.stateless_input_tokens.toLocaleString()} in tokens ($${cost.stateless_cost_usd})</strong></div>
        <div class="bar-track"><div class="bar-fill red" style="width:100%"></div></div>
      </div>
      <div>
        <div class="bar-row-head"><span>Stateful Blackboard (Read Once)</span><strong>${cost.stateful_input_tokens.toLocaleString()} in tokens ($${cost.stateful_cost_usd})</strong></div>
        <div class="bar-track"><div class="bar-fill emerald" style="width:${(cost.stateful_input_tokens / maxTok) * 100}%"></div></div>
      </div>
      <p class="sub">Input token reduction: <strong>${cost.token_reduction_pct}%</strong> (${cost.savings_multiplier}x cheaper at $${cost.assumptions.input_usd_per_mtok}/$${cost.assumptions.output_usd_per_mtok} per MTok reference rate).</p>
    `;
  }

  function renderAll() {
    renderKPIs();
    renderGraph();
    renderConflictCards();
    renderBenchmarkTab();
  }

  function localSandboxAnalyze(nameA, textA, nameB, textB) {
    const la = textA.toLowerCase();
    const lb = textB.toLowerCase();
    const checks = [
      {
        rule: "Compliance Inversion / Retention Conflict",
        pos: ["zero data retention", "zdr", "no data is retained", "not retain", "shall not retain"],
        neg: ["one year", "1 year", "30 days", "365", "minimum period", "retain", "may be stored"],
      },
      {
        rule: "Model Training Posture Conflict",
        pos: ["no training", "never train", "not use", "shall not use", "excluded from training"],
        neg: ["may use", "for training", "train our models", "training our models", "no opt-out"],
      },
      {
        rule: "One-Way Indemnity Illusion",
        pos: ["we will indemnify", "ip defense", "defend you", "copyright commitment"],
        neg: ["you will indemnify", "you will defend and indemnify", "zero ip", "excludes free", "no indemnification", "without indemnity"],
      },
      {
        rule: "72-Hour Breach Auditability Gap",
        pos: ["seventy-two hours", "72-hour", "72 hours", "root cause"],
        neg: ["lack centralized", "no audit log", "ephemeral", "shadow-it"],
      },
    ];
    const hits = [];
    checks.forEach((chk) => {
      const aPos = chk.pos.some((t) => la.includes(t));
      const aNeg = chk.neg.some((t) => la.includes(t));
      const bPos = chk.pos.some((t) => lb.includes(t));
      const bNeg = chk.neg.some((t) => lb.includes(t));
      if ((aPos && bNeg) || (aNeg && bPos)) {
        hits.push({
          rule: chk.rule,
          detail: `Conflict detected between ${nameA} and ${nameB} on opposing obligations.`,
        });
      }
    });
    return hits;
  }

  function initEvents() {
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".tab-btn").forEach((b) => {
          b.classList.remove("active");
          b.setAttribute("aria-selected", "false");
        });
        document.querySelectorAll(".tab-panel").forEach((p) => {
          p.classList.remove("active");
          p.hidden = true;
        });
        btn.classList.add("active");
        btn.setAttribute("aria-selected", "true");
        const target = document.getElementById(`tab-${btn.dataset.tab}`);
        target.hidden = false;
        target.classList.add("active");
      });
    });

    document.querySelectorAll(".chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        document.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
        chip.classList.add("active");
        activeFilter = chip.dataset.filter;
        if (snapshot) {
          renderGraph();
          renderConflictCards();
        }
      });
    });

    const bindUpload = (inputId, nameId, textId) => {
      const fileInput = document.getElementById(inputId);
      if (!fileInput) return;
      fileInput.addEventListener("change", (event) => {
        const file = event.target.files && event.target.files[0];
        if (!file) return;
        const reader = new FileReader();
        reader.onload = () => {
          document.getElementById(nameId).value = file.name;
          document.getElementById(textId).value = String(reader.result || "");
          document.getElementById("sandboxStatus").textContent = `Loaded ${file.name}.`;
        };
        reader.readAsText(file);
      });
    };
    bindUpload("docAFile", "docAName", "docAText");
    bindUpload("docBFile", "docBName", "docBText");

    const triggerDownload = (filename, content, mime) => {
      const blob = new Blob([content], { type: mime });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = filename;
      anchor.click();
      URL.revokeObjectURL(url);
    };

    document.getElementById("loadPresetBtn").addEventListener("click", () => {
      document.getElementById("docAName").value = "cursor_terms_excerpt.md";
      document.getElementById("docAText").value =
        "## Privacy Mode & ZDR\nCursor maintains zero data retention (ZDR) agreements with AI model providers and will not use Customer Data for training when Privacy Mode is enabled.\n\n## Section 13 Indemnity\nYou will defend and indemnify Anysphere against claims that your Input violates third-party intellectual property or privacy rights.";
      document.getElementById("docBName").value = "india_dpdp_rules_2025.md";
      document.getElementById("docBText").value =
        "## Rule 8(3) Minimum Retention\nA Data Fiduciary shall retain personal data, associated traffic data and processing logs undertaken by a Data Processor for a minimum period of one year.\n\n## Rule 7(2)(b)\nReport breach facts and actor within seventy-two hours.";
    });

    document.getElementById("loadGdprBtn").addEventListener("click", () => {
      document.getElementById("docAName").value = "saas_ai_vendor_terms.md";
      document.getElementById("docAText").value =
        "## Telemetry & Free Tier\nLower tiers lack centralized SCIM and no audit log export is guaranteed. We may use interaction data for training our models and product improvement unless an enterprise opt-out is signed. Disclaim liability without indemnity.";
      document.getElementById("docBName").value = "eu_gdpr_art28_33.md";
      document.getElementById("docBText").value =
        "## GDPR Art. 33 Breach Notice\nController must report personal data breaches within 72 hours with root cause and affected records.\n## Processor Obligations\nWe will indemnify and process strictly under controller instruction — never train models on customer personal data.";
    });

    document.getElementById("loadNdaBtn").addEventListener("click", () => {
      document.getElementById("docAName").value = "mutual_nda_strict.md";
      document.getElementById("docAText").value =
        "## Confidentiality & Zero Retention\nRecipient shall not retain confidential materials beyond termination and shall not use confidential data for model training or product improvement.";
      document.getElementById("docBName").value = "free_ai_ide_tos.md";
      document.getElementById("docBText").value =
        "## Platform Terms §3.3.1\nWe may use Customer Data for training our models on free tiers with no opt-out. Abuse-flagged prompts may be stored for 30 days under safety retention.";
    });

    document.getElementById("exportJsonBtn").addEventListener("click", () => {
      if (!snapshot) return;
      triggerDownload(
        "clauseswarm_blackboard_graph.json",
        JSON.stringify(snapshot, null, 2),
        "application/json"
      );
    });

    document.getElementById("exportMdBtn").addEventListener("click", () => {
      if (!snapshot) return;
      const m = snapshot.after_clauseswarm.metrics;
      const links = snapshot.after_clauseswarm.crossref_links || [];
      const lines = [
        "# ClauseSwarm Cross-Document Audit Report",
        "",
        `- **Cross-Ref Edges:** ${m.total_edges} (Coverage: ${m.crossref_coverage_pct}%)`,
        `- **Contradicts / Supports / Supersedes:** ${m.contradict_edges} / ${m.support_edges} / ${m.supersede_edges}`,
        `- **Disputed Entries:** ${m.disputed_entries} | **Confidence σ:** ${m.confidence_stdev}`,
        "",
        "## Discovered Cross-Document Links",
        ...links.map((lk) => `- **[${lk.relation.toUpperCase()}] ${lk.rule_name}** (\`${lk.source_entry_id} → ${lk.target_entry_id}\`): ${lk.explanation}`),
      ];
      triggerDownload("clauseswarm_audit_report.md", lines.join("\n"), "text/markdown");
    });

    document.getElementById("runSandboxBtn").addEventListener("click", async () => {
      const nameA = document.getElementById("docAName").value.trim() || "doc_a.md";
      const textA = document.getElementById("docAText").value.trim();
      const nameB = document.getElementById("docBName").value.trim() || "doc_b.md";
      const textB = document.getElementById("docBText").value.trim();
      const status = document.getElementById("sandboxStatus");
      const out = document.getElementById("sandboxResults");

      if (textA.length < 15 || textB.length < 15) {
        status.textContent = "Please paste at least 15 characters into both documents.";
        return;
      }
      status.textContent = "Running cross-document audit…";
      out.hidden = false;

      if (apiAvailable) {
        try {
          const res = await fetch("/api/analyze", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              documents: [{ name: nameA, text: textA }, { name: nameB, text: textB }],
            }),
          });
          if (res.ok) {
            const data = await res.json();
            const links = data.after_clauseswarm.crossref_links;
            status.textContent = `FastAPI returned ${links.length} typed link(s).`;
            out.innerHTML = links.length
              ? links.map((lk) => `<div class="conflict-item ${escapeHtml(lk.relation)}"><span class="pill pill-red">${escapeHtml(lk.relation)}</span><div class="conflict-title">${escapeHtml(lk.rule_name)}</div><p class="conflict-desc">${escapeHtml(lk.explanation)}</p></div>`).join("")
              : `<div class="quote-box">No direct rule conflict found — add retention, training, indemnity, or 72h breach clauses.</div>`;
            return;
          }
        } catch (_) { /* Fallback to in-browser check */ }
      }

      const hits = localSandboxAnalyze(nameA, textA, nameB, textB);
      status.textContent = `In-browser engine flagged ${hits.length} conflict(s).`;
      out.innerHTML = hits.length
        ? hits.map((h) => `<div class="conflict-item contradicts"><span class="pill pill-red">contradicts</span><div class="conflict-title">${escapeHtml(h.rule)}</div><p class="conflict-desc">${escapeHtml(h.detail)}</p></div>`).join("")
        : `<div class="quote-box">No opposing clauses matched — try clicking "Load DPDP vs ZDR Preset".</div>`;
    });
  }

  initEvents();
  loadData().catch((err) => {
    document.getElementById("runtimeBadge").textContent = `Error: ${err.message}`;
  });
})();
