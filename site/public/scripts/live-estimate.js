/** Client-side live portfolio estimate — never replaces official ledger numbers. */
(function () {
  const roots = document.querySelectorAll("[data-live-estimate]");
  if (!roots.length) return;

  const fmtSek = (n) =>
    n == null || Number.isNaN(n)
      ? "—"
      : `${Math.round(n).toLocaleString("sv-SE")} SEK`;

  function renderUnavailable(el, msg) {
    el.innerHTML =
      `<p class="live-estimate live-estimate--off muted"><strong>Live prices unavailable.</strong> ` +
      `${msg || ""} Official snapshot numbers below are unchanged.</p>`;
  }

  function renderOk(el, data) {
    const est = data.estimate || {};
    const when = data.fetched_at ? new Date(data.fetched_at).toLocaleString("sv-SE") : "";
    const src = (data.sources || []).map((s) => s.name).join("; ");
  const contrib = data.cumulative_contributions_sek || 1_000_000;

    const statsHtml = `
      <div class="card-grid">
        <article class="card"><div class="stat">${fmtSek(est.nav_sek)}</div><div class="stat-label">Estimated portfolio value (delayed)</div></article>
        <article class="card"><div class="stat">${est.portfolio_return_pct ?? "—"}%</div><div class="stat-label">Estimated return since launch vs ${fmtSek(contrib)} contributed</div></article>
        <article class="card"><div class="stat">${est.excess_return_pp ?? "—"} pp</div><div class="stat-label">Estimated vs benchmark (IUSQ) return gap</div></article>
      </div>`;

    const list = (est.holdings || [])
      .filter((h) => h.trigger_pct != null)
      .slice(0, 10)
      .map(
        (h) =>
          `<li><strong>${h.instrument_id}</strong>: ${h.drawdown_from_pinned_high_pct ?? "—"}% below pinned 52-week high` +
          (h.distance_to_trigger_pct != null
            ? ` · ${h.distance_to_trigger_pct} percentage points from drop trigger (${h.trigger_pct}%)`
            : "") +
          (h.status === "ledger_fallback"
            ? ` <span class="muted">(last ledger price ${h.ledger_fallback_date})</span>`
            : "") +
          `</li>`,
      )
      .join("");

    el.innerHTML = `
      <section class="live-estimate card" aria-labelledby="live-est-estimate-heading">
        <h2 id="live-est-estimate-heading">Live estimate (not the official ledger)</h2>
        <p class="muted live-estimate__lead">
          Delayed prices (about ${data.delay_minutes || 15} minutes) from ${src}. Fetched ${when}.
          Rough educational view only — not investment advice.
        </p>
        <p class="muted live-estimate__official">
          <strong>Official record</strong> (ledger snapshot ${data.official?.snapshot_date || ""}):
          portfolio ${fmtSek(data.official?.nav_sek)} · return ${data.official?.portfolio_twr_pct}% vs benchmark ${data.official?.benchmark_twr_pct}% (${data.official?.excess_return_pp} percentage points).
        </p>
        ${statsHtml}
        ${list ? `<h3 class="live-estimate__holdings-title">Drop triggers</h3><ul class="live-estimate__holdings">${list}</ul>` : ""}
        <p class="muted live-estimate__notice">${data.no_redistribution_notice || ""}</p>
      </section>`;
  }

  fetch("/api/live-quotes", { credentials: "same-origin" })
    .then((r) => r.json())
    .then((data) => {
      roots.forEach((el) => {
        if (data.status === "unavailable") renderUnavailable(el, data.reason);
        else renderOk(el, data);
      });
    })
    .catch(() => {
      roots.forEach((el) => renderUnavailable(el, "Could not reach the quote service."));
    });
})();