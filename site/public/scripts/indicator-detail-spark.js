/** Larger sparklines on /indicators/{id}/ detail pages (data from inline JSON). */
(function () {
  const el = document.getElementById("detail-spark-json");
  if (!el?.textContent) return;
  let series;
  try {
    series = JSON.parse(el.textContent);
  } catch {
    return;
  }
  const id = el.dataset.indicatorId;
  const card = document.querySelector(`.indicator-box[data-indicator-id="${id}"]`);
  if (!card || !series) return;

  function path(pts) {
    if (!pts?.length) return "";
    const vals = pts.map((p) => p.value);
    const lo = Math.min(...vals);
    const hi = Math.max(...vals);
    const w = 480;
    const h = 120;
    return pts
      .map((p, i) => {
        const x = (i / (pts.length - 1)) * w;
        const y = h - ((p.value - lo) / (hi - lo || 1)) * h;
        return `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(" ");
  }

  card.querySelectorAll(".indicator-window[data-window]").forEach((pane) => {
    const wk = pane.dataset.window;
    const pts = series[wk];
    const svg = pane.querySelector("svg.indicator-box__spark");
    if (!pts?.length || !svg) return;
    svg.setAttribute("viewBox", "0 0 480 120");
    svg.classList.add("indicator-box__spark--detail");
    const pth = svg.querySelector("path");
    if (pth) pth.setAttribute("d", path(pts));
  });
})();