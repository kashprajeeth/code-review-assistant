// Line numbers beside the code box. Load after script.js.
(() => {
  const input = document.getElementById("code-input");

  const style = document.createElement("style");
  style.textContent = `
    .code-wrap { display: flex; margin: 16px 0; background: #2a2339; border-radius: 16px; overflow: hidden; }
    .code-wrap textarea { flex: 1; min-width: 0; margin: 0; padding-left: 12px; border-radius: 0; white-space: pre; }
    .gutter { flex: none; min-width: 52px; padding: 18px 10px; overflow: hidden; text-align: right;
      white-space: pre; user-select: none; color: #8d82a8; border-right: 1px solid #443a58;
      font: 14px/1.7 "JetBrains Mono", Consolas, monospace; }
  `;
  document.head.appendChild(style);

  const wrap = document.createElement("div");
  wrap.className = "code-wrap";
  const gutter = document.createElement("div");
  gutter.className = "gutter";
  gutter.setAttribute("aria-hidden", "true");
  input.before(wrap);
  wrap.append(gutter, input);
  input.setAttribute("wrap", "off"); // long lines scroll, so numbers stay aligned

  function draw() {
    const count = input.value.split("\n").length;
    // Extra blank lines let the numbers scroll as far as the code does
    gutter.textContent =
      Array.from({ length: count }, (_, i) => i + 1).join("\n") + "\n\n\n";
    gutter.scrollTop = input.scrollTop;
  }

  function fit() {
    gutter.style.height = input.offsetHeight + "px";
    gutter.scrollTop = input.scrollTop;
  }

  input.addEventListener("input", draw);
  input.addEventListener("scroll", () => { gutter.scrollTop = input.scrollTop; });
  document.getElementById("sample-btn").addEventListener("click", draw);
  new ResizeObserver(fit).observe(input);
  draw();
  fit();
})();
