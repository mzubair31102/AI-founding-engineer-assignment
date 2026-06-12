// ---- Sample data ---------------------------------------------------------
const SAMPLES = {
  "aeo-good": {
    mode: "text",
    text: `<h1>What Is Answer Engine Optimization?</h1>
<p>Answer Engine Optimization is the practice of structuring content so AI search engines can extract clean, direct answers. It focuses on clear headings, concise opening statements, and readable prose.</p>
<h2>Why It Matters</h2>
<p>AI systems like ChatGPT Search and Perplexity reward content that answers questions directly. Pages that lead with a crisp answer get cited more often.</p>
<h3>Key Signals</h3>
<p>Short opening answers, a clean heading hierarchy, and grade 7 to 9 readability all help. These signals make passages easy to lift into an AI overview.</p>
<h2>Getting Started</h2>
<p>Start each article with a one sentence answer. Then expand with supporting detail under well ordered headings.</p>`,
  },
  "aeo-bad": {
    mode: "text",
    text: `<h3>Some Thoughts</h3>
<p>Well, it depends on a great many interdependent and multifaceted considerations, because the answer to whether a particular optimization methodology will yield demonstrably superior outcomes is contingent upon numerous variables that may vary considerably across heterogeneous deployment contexts and organizational circumstances, generally speaking.</p>
<h1>Introduction</h1>
<h3>Details</h3>
<p>Heuristically speaking, the syntactic and morphological complexity of contemporary content necessitates a rigorous epistemological framework.</p>`,
  },
  "aeo-url": {
    mode: "url",
    text: "https://en.wikipedia.org/wiki/Search_engine_optimization",
  },
};

const FANOUT_SAMPLES = {
  "fo-seo": { query: "best AI writing tool for SEO", content: "" },
  "fo-crm": { query: "best CRM software", content: "" },
  "fo-content": {
    query: "best AI writing tool for SEO",
    content: `Our AI writing platform helps marketers create SEO content faster. It includes keyword clustering, real-time SERP analysis, and an AI editor that suggests improvements. Teams at agencies use it to scale blog production. We offer a free trial and publish customer case studies from 2025 showing ranking gains. The tool integrates with WordPress and supports content briefs.`,
  },
};

// ---- Tab switching -------------------------------------------------------
document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById(btn.dataset.tab).classList.add("active");
  });
});

// ---- Sample chips --------------------------------------------------------
document.querySelectorAll(".chip[data-sample]").forEach((chip) => {
  chip.addEventListener("click", () => {
    const key = chip.dataset.sample;
    if (SAMPLES[key]) {
      const s = SAMPLES[key];
      document.querySelector(`input[name="aeo-mode"][value="${s.mode}"]`).checked = true;
      document.getElementById("aeo-input").value = s.text;
    } else if (FANOUT_SAMPLES[key]) {
      const s = FANOUT_SAMPLES[key];
      document.getElementById("fo-query").value = s.query;
      if (s.content) document.getElementById("fo-content").value = s.content;
    }
  });
});

// ---- Helpers -------------------------------------------------------------
function scoreColor(score) {
  if (score >= 85) return "#2ea043";
  if (score >= 65) return "#d29922";
  if (score >= 40) return "#f0883e";
  return "#f85149";
}
function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

// ---- Feature 1: AEO ------------------------------------------------------
document.getElementById("aeo-run").addEventListener("click", async () => {
  const mode = document.querySelector('input[name="aeo-mode"]:checked').value;
  const value = document.getElementById("aeo-input").value.trim();
  const out = document.getElementById("aeo-result");
  const btn = document.getElementById("aeo-run");

  if (!value) {
    out.classList.remove("hidden");
    out.innerHTML = `<div class="error-box">Please enter some ${mode === "url" ? "URL" : "content"} first.</div>`;
    return;
  }

  btn.disabled = true;
  out.classList.remove("hidden");
  out.innerHTML = `<div class="check-card"><span class="spinner"></span>Analyzing content...</div>`;

  try {
    const res = await fetch("/api/aeo/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ input_type: mode, input_value: value }),
    });
    const data = await res.json();
    if (!res.ok) {
      out.innerHTML = `<div class="error-box"><strong>${data.error || "Error"}:</strong> ${escapeHtml(data.message || "")}<br/><small>${escapeHtml(data.detail || "")}</small></div>`;
      return;
    }
    out.innerHTML = renderAEO(data);
  } catch (e) {
    out.innerHTML = `<div class="error-box">Request failed: ${escapeHtml(e.message)}</div>`;
  } finally {
    btn.disabled = false;
  }
});

function renderAEO(data) {
  const color = scoreColor(data.aeo_score);
  let html = `
    <div class="score-hero">
      <div class="score-circle" style="background:${color}22;color:${color};border:3px solid ${color}">${data.aeo_score}</div>
      <div>
        <div class="band-label">${escapeHtml(data.band)}</div>
        <div class="band-sub">AEO Readiness Score · ${data.aeo_score}/100</div>
      </div>
    </div>`;

  data.checks.forEach((c) => {
    const d = c.details || {};
    let detailHtml = "";
    if (c.check_id === "direct_answer") {
      detailHtml = `Word count: <code>${d.word_count}</code> (≤ ${d.threshold}) · Declarative: <code>${d.is_declarative}</code> · Hedging: <code>${d.has_hedge_phrase}</code>`;
    } else if (c.check_id === "htag_hierarchy") {
      detailHtml = `Headings found: <code>${(d.h_tags_found || []).join(", ") || "none"}</code>`;
      if ((d.violations || []).length) {
        detailHtml += `<ul class="complex-list">${d.violations.map((v) => `<li>${escapeHtml(v)}</li>`).join("")}</ul>`;
      }
    } else if (c.check_id === "readability") {
      detailHtml = `FK Grade Level: <code>${d.fk_grade_level}</code> · Target: <code>${d.target_range}</code>`;
      if ((d.complex_sentences || []).length) {
        detailHtml += `<div style="margin-top:6px">Most complex sentences:</div><ul class="complex-list">${d.complex_sentences.map((s) => `<li>${escapeHtml(s.slice(0, 140))}${s.length > 140 ? "…" : ""}</li>`).join("")}</ul>`;
      }
    }
    html += `
      <div class="check-card ${c.passed ? "pass" : "fail"}">
        <div class="check-head">
          <span class="check-name">${escapeHtml(c.name)}<span class="badge ${c.passed ? "pass" : "fail"}">${c.passed ? "PASS" : "NEEDS WORK"}</span></span>
          <span class="check-score">${c.score} / ${c.max_score}</span>
        </div>
        <div class="details">${detailHtml}</div>
        ${c.recommendation ? `<div class="rec">💡 ${escapeHtml(c.recommendation)}</div>` : ""}
      </div>`;
  });
  return html;
}

// ---- Feature 2: Fan-out --------------------------------------------------
document.getElementById("fo-run").addEventListener("click", async () => {
  const query = document.getElementById("fo-query").value.trim();
  const content = document.getElementById("fo-content").value.trim();
  const out = document.getElementById("fo-result");
  const btn = document.getElementById("fo-run");

  if (!query) {
    out.classList.remove("hidden");
    out.innerHTML = `<div class="error-box">Please enter a target query.</div>`;
    return;
  }

  btn.disabled = true;
  out.classList.remove("hidden");
  out.innerHTML = `<div class="check-card"><span class="spinner"></span>Generating fan-out${content ? " + analyzing gaps" : ""}... (first run loads the embedding model)</div>`;

  try {
    const res = await fetch("/api/fanout/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ target_query: query, existing_content: content || null }),
    });
    const data = await res.json();
    if (!res.ok) {
      out.innerHTML = `<div class="error-box"><strong>${data.error || "Error"}:</strong> ${escapeHtml(data.message || "")}<br/><small>${escapeHtml(data.detail || "")}</small></div>`;
      return;
    }
    out.innerHTML = renderFanout(data);
  } catch (e) {
    out.innerHTML = `<div class="error-box">Request failed: ${escapeHtml(e.message)}</div>`;
  } finally {
    btn.disabled = false;
  }
});

function renderFanout(data) {
  let html = `<div class="gap-bar-wrap">
    <div><strong>${data.total_sub_queries}</strong> sub-queries generated · model <code>${escapeHtml(data.model_used)}</code></div>`;

  if (data.gap_summary) {
    const g = data.gap_summary;
    html += `
      <div style="margin-top:10px">Coverage: <strong>${g.covered}/${g.total}</strong> (${g.coverage_percent}%)</div>
      <div class="gap-bar"><div class="gap-fill" style="width:${g.coverage_percent}%"></div></div>
      <div class="type-pills">
        ${g.covered_types.map((t) => `<span class="pill covered">✓ ${escapeHtml(t)}</span>`).join("")}
        ${g.missing_types.map((t) => `<span class="pill missing">✗ ${escapeHtml(t)}</span>`).join("")}
      </div>`;
  } else {
    html += `<div class="band-sub" style="margin-top:8px">Add existing content to enable semantic gap analysis.</div>`;
  }
  html += `</div>`;

  data.sub_queries.forEach((s) => {
    const hasGap = s.similarity_score !== null && s.similarity_score !== undefined;
    const simClass = s.covered ? "covered" : "missing";
    html += `
      <div class="sq-row">
        <span class="sq-type">${escapeHtml(s.type)}</span>
        <span class="sq-query">${escapeHtml(s.query)}</span>
        ${hasGap ? `<span class="sq-sim ${simClass}">${s.covered ? "✓" : "✗"} ${s.similarity_score.toFixed(2)}</span>` : ""}
      </div>`;
  });
  return html;
}
