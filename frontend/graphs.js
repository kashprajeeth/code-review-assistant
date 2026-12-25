// Score ring, category bar chart and score history. Load after script.js.
(() => {
  const KEY = "reviewScores";
  const style = document.createElement("style");
  style.textContent = `
    .graphs { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; }
    .graph { background: rgba(255,255,255,.75); border: 1px solid #fff; border-radius: 24px; padding: 20px; }
    .graph h3 { font-size: 1rem; margin-bottom: 8px; }
    .graph svg { display: block; width: 100%; height: 150px; }
    .graph text { fill: var(--ink); font-size: 12px; text-anchor: middle; }
    .graph .big { font-size: 30px; font-weight: 600; }
  `;
  document.head.appendChild(style);

  const box = document.createElement("div");
  box.className = "graphs";
  issuesList.before(box);

  const card = (title, label, body) =>
    `<div class="graph"><h3>${title}</h3><svg viewBox="0 0 220 150" role="img" aria-label="${label}">${body}</svg></div>`;

  function ring(score) {
    const length = 2 * Math.PI * 55;
    const color = score >= 75 ? "var(--low)" : score >= 50 ? "var(--medium)" : "var(--high)";
    return card("Quality score", `Score ${score} out of 100`,
      `<circle cx="110" cy="75" r="55" fill="none" stroke="var(--line)" stroke-width="12"/>
       <circle cx="110" cy="75" r="55" fill="none" stroke="${color}" stroke-width="12"
         stroke-dasharray="${length * score / 100} ${length}" transform="rotate(-90 110 75)"/>
       <text class="big" x="110" y="85">${score}</text>`);
  }

  function bars(issues) {
    const names = ["bug", "security", "performance", "style"];
    const counts = names.map((n) =>
      issues.filter((i) => String(i.category).toLowerCase() === n).length);
    const max = Math.max(1, ...counts);
    const body = names.map((name, i) => {
      const h = (counts[i] / max) * 100;
      const x = 12 + i * 52;
      return `<rect x="${x}" y="${122 - h}" width="36" height="${h}" rx="4" fill="var(--plum)"/>
        <text x="${x + 18}" y="${115 - h}">${counts[i]}</text>
        <text x="${x + 18}" y="140">${name === "performance" ? "speed" : name}</text>`;
    }).join("");
    const label = names.map((n, i) => `${n} ${counts[i]}`).join(", ");
    return card("Issues by category", label, body);
  }

  function history(scores) {
    const points = scores.map((s, i) => [
      scores.length === 1 ? 110 : 15 + (i * 190) / (scores.length - 1),
      120 - s,
    ]);
    const body =
      `<polyline points="${points.join(" ")}" fill="none" stroke="var(--plum)" stroke-width="3"/>` +
      points.map(([x, y]) => `<circle cx="${x}" cy="${y}" r="4" fill="var(--plum)"/>`).join("") +
      `<text x="110" y="142">Last ${scores.length} review${scores.length > 1 ? "s" : ""}</text>`;
    return card("Score history", `Scores: ${scores.join(", ")}`, body);
  }

  function loadScores() {
    try {
      const saved = JSON.parse(localStorage.getItem(KEY));
      return Array.isArray(saved) ? saved.filter(Number.isFinite) : [];
    } catch {
      return [];
    }
  }

  const original = renderResults;
  renderResults = (data) => {
    original(data);
    const issues = Array.isArray(data.issues) ? data.issues : [];
    const cost = { high: 20, medium: 10, low: 3 };
    const score = Math.max(0, issues.reduce(
      (total, i) => total - (cost[String(i.severity || "low").toLowerCase()] ?? 3), 100));
    const scores = [...loadScores(), score].slice(-10);
    try { localStorage.setItem(KEY, JSON.stringify(scores)); } catch {}
    box.innerHTML = ring(score) + bars(issues) + history(scores);
  };
})();
