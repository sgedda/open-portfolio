/** Lazy-load per-group sparkline points for indicator cards. */
(function () {
  const cache = new Map();

  function sparkPath(pts) {
    if (!pts?.length) return "";
    const vals = pts.map((p) => p.value);
    const lo = Math.min(...vals);
    const hi = Math.max(...vals);
    const w = 120;
    const h = 28;
    return pts
      .map((p, i) => {
        const x = (i / (pts.length - 1)) * w;
        const y = h - ((p.value - lo) / (hi - lo || 1)) * h;
        return `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(" ");
  }

  async function loadGroup(url) {
    if (cache.has(url)) return cache.get(url);
    const p = fetch(url).then((r) => r.json());
    cache.set(url, p);
    return p;
  }

  function applyToCard(card, groupData) {
    const id = card.dataset.indicatorId;
    const series = groupData[id];
    if (!series) return;
    card.querySelectorAll(".indicator-window[data-window]").forEach((pane) => {
      const wk = pane.dataset.window;
      const pts = series[wk];
      const svg = pane.querySelector("svg.indicator-box__spark");
      if (!pts?.length || !svg) return;
      const path = svg.querySelector("path");
      if (path) path.setAttribute("d", sparkPath(pts));
    });
  }

  function homeSparkMap() {
    const el = document.getElementById("home-indicator-sparklines");
    if (!el?.textContent) return null;
    try {
      return JSON.parse(el.textContent);
    } catch {
      return null;
    }
  }

  function init() {
    const cards = document.querySelectorAll(".indicator-box[data-sparklines-url][data-indicator-id]");
    if (!cards.length) return;
    const home = homeSparkMap();
    const byUrl = new Map();
    cards.forEach((card) => {
      const url = card.dataset.sparklinesUrl;
      if (!url) return;
      if (!byUrl.has(url)) byUrl.set(url, []);
      byUrl.get(url).push(card);
    });
    const io =
      "IntersectionObserver" in window
        ? new IntersectionObserver(
            (entries) => {
              entries.forEach((e) => {
                if (!e.isIntersecting) return;
                const card = e.target;
                io.unobserve(card);
                const url = card.dataset.sparklinesUrl;
                loadGroup(url).then((data) => applyToCard(card, data));
              });
            },
            { rootMargin: "120px" }
          )
        : null;

    byUrl.forEach((cardList, url) => {
      if (home) {
        cardList.forEach((c) => {
          const id = c.dataset.indicatorId;
          if (home[id]) applyToCard(c, { [id]: home[id] });
        });
        return;
      }
      if (!io) {
        loadGroup(url).then((data) => cardList.forEach((c) => applyToCard(c, data)));
        return;
      }
      cardList.forEach((c) => io.observe(c));
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();