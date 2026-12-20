/** Client-side live portfolio estimate — never replaces official ledger numbers. */
(function () {
  const roots = document.querySelectorAll("[data-live-estimate]");
  if (!roots.length) return;

  const fmtSek = (n) =>
    n == null || Number.isNaN(n)
      ? "—"
      : `${Math.round(n).toLocaleString("sv-SE")} SEK`;

  function formatTradeSession(isoUtc) {
    if (!isoUtc) return "trade time unknown";
    const d = new Date(isoUtc);
    const now = new Date();
    const sameDay =
      d.getUTCFullYear() === now.getUTCFullYear() &&
      d.getUTCMonth() === now.getUTCMonth() &&
      d.getUTCDate() === now.getUTCDate();
    const dayFmt = new Intl.DateTimeFormat("en-GB", {
      weekday: "short",
      day: "numeric",
      month: "short",
      year: "numeric",
      timeZone: "UTC",
    }).format(d);
    const timeFmt = new Intl.DateTimeFormat("sv-SE", {
      hour: "2-digit",
      minute: "2-digit",
      timeZone: "UTC",
    }).format(d);
    if (sameDay) return `last Xetra trade about ${timeFmt} UTC today (${dayFmt})`;
    const weekend = now.getUTCDay() === 0 || now.getUTCDay() === 6;
    if (weekend) {
      return `prices from the last trading session — ${dayFmt}, last trade ~${timeFmt} UTC (markets closed at weekend)`;
    }
    return `prices from the last trading session — ${dayFmt}, last trade ~${timeFmt} UTC`;
  }

  function renderUnavailable(el, msg) {
    el.innerHTML =
      `<p class="live-estimate live-estimate--off muted"><strong>Live prices unavailable.</strong> ` +
      `${msg || ""} Official snapshot numbers below are unchanged.</p>`;
  }

  function renderOk(el, data) {
    const est = data.estimate || {};
    const src = (data.sources || []).map((s) => s.name).join("; ");
    const session = formatTradeSession(est.latest_trade_time_utc);
    const fxDate = data.fx?.as_of
      ? `ECB reference FX date: ${data.fx.as_of} (EUR/SEK and EUR/USD; USD/SEK derived per ECB condition 3).`
      : "";

    const partialNote = est.partial_coverage
      ? `<p class="muted"><strong>Partial estimate:</strong> covers ${est.included_count} holding(s) with permitted delayed prices only. ` +
        `${est.excluded_count} excluded` +
        (est.excluded?.length
          ? ` (${est.excluded.map((e) => e.instrument_id).join(", ")})`
          : "") +
        `. Total below is <em>not</em> the full portfolio value.</p>`
      : "";

    const list = (est.holdings || [])
      .map((h) => {
        const t = h.price_time ? new Date(h.price_time).toISOString().replace("T", " ").slice(0, 19) + " UTC" : "";
        return (
          `<li><strong>${h.instrument_id}</strong>: ${h.drawdown_from_pinned_high_pct ?? "—"}% below pinned 52-week high` +
          (h.trigger_pct != null
            ? ` · ${h.distance_to_trigger_pct ?? "—"} pp from drop trigger (${h.trigger_pct}%)`
            : "") +
          (t ? ` <span class="muted">(trade ${t})</span>` : "") +
          `</li>`
        );
      })
      .join("");

    const excludedList =
      est.excluded?.length &&
      `<h3 class="live-estimate__holdings-title">Not in this live estimate</h3><ul class="live-estimate__holdings">${est.excluded
        .map((e) => `<li><strong>${e.instrument_id}</strong>: ${e.note || e.reason}</li>`)
        .join("")}</ul>`;

    el.innerHTML = `
      <section class="live-estimate card" aria-labelledby="live-est-estimate-heading">
        <h2 id="live-est-estimate-heading">Live estimate (not the official ledger)</h2>
        <p class="muted live-estimate__lead">
          Delayed exchange prices (about ${data.delay_minutes || 15} minutes after publication) from ${src}.
          ${session}. API checked at ${data.fetched_at ? new Date(data.fetched_at).toLocaleString("sv-SE") : "—"}.
          Educational only — not investment advice.
        </p>
        <p class="muted">${fxDate} ${est.fx_disclosure || ""}</p>
        ${partialNote}
        <p class="muted live-estimate__official">
          <strong>Official record</strong> (ledger snapshot ${data.official?.snapshot_date || ""}):
          portfolio ${fmtSek(data.official?.nav_sek)} · return ${data.official?.portfolio_twr_pct}% vs benchmark ${data.official?.benchmark_twr_pct}% (${data.official?.excess_return_pp} pp).
        </p>
        <div class="card-grid">
          <article class="card"><div class="stat">${fmtSek(est.nav_sek)}</div><div class="stat-label">Estimated value (included holdings only; excludes ${est.excluded?.map((e) => e.instrument_id).join(", ") || "some listings"})</div></article>
          ${
            est.partial_coverage
              ? `<article class="card"><div class="stat muted">—</div><div class="stat-label">Return vs contributions not shown — partial coverage (${est.excluded_count} holding(s) excluded, including any not on Xetra).</div></article>`
              : `<article class="card"><div class="stat">${est.portfolio_return_pct}%</div><div class="stat-label">Return on all holdings vs ${fmtSek(data.cumulative_contributions_sek || 1000000)} contributed</div></article>
          <article class="card"><div class="stat">${est.excess_return_pp} pp</div><div class="stat-label">Vs benchmark (IUSQ) on the same delayed-price basis</div></article>`
          }
        </div>
        ${list ? `<h3 class="live-estimate__holdings-title">Included holdings — drop triggers</h3><ul class="live-estimate__holdings">${list}</ul>` : ""}
        ${excludedList || ""}
        ${data.excluded_live_sources_note ? `<p class="muted">${data.excluded_live_sources_note}</p>` : ""}
        <p class="muted live-estimate__notice">${data.no_redistribution_notice || ""}</p>
      </section>`;
  }

  fetch("/api/live-quotes", { credentials: "same-origin" })
    .then((r) => r.json())
    .then((data) => {
      roots.forEach((el) => {
        if (data.status === "unavailable" || !(data.estimate?.included_count > 0)) {
          renderUnavailable(el, data.reason || "No live delayed prices available.");
        } else renderOk(el, data);
      });
    })
    .catch(() => {
      roots.forEach((el) => renderUnavailable(el, "Could not reach the quote service."));
    });
})();