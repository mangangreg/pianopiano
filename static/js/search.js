/* Client-side search over the generated index. No dependencies, no build step:
   fetch the JSON once on first keystroke, then filter in memory. */
(function () {
  const input = document.getElementById("q");
  const panel = document.getElementById("results");
  if (!input || !panel) return;

  let index = null;
  let selected = -1;

  async function ensureIndex() {
    if (index) return index;
    const response = await fetch(input.dataset.index);
    index = await response.json();
    return index;
  }

  const normalise = (text) =>
    text.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");

  function score(item, query) {
    const target = normalise(item.t);
    const source = normalise(item.s || "");
    if (target === query) return 0;
    if (target.startsWith(query)) return 1;
    if (source.startsWith(query)) return 2;
    if (target.includes(query)) return 3;
    if (source.includes(query)) return 4;
    return -1;
  }

  function render(matches) {
    if (!matches.length) {
      panel.innerHTML = '<p class="empty">No matches.</p>';
    } else {
      panel.innerHTML = matches
        .map(
          (item) =>
            `<a href="${item.u}"><b>${item.t}</b><span>${item.s || ""}</span>` +
            `<em>${item.c || item.k}</em></a>`
        )
        .join("");
    }
    panel.hidden = false;
    selected = -1;
  }

  async function run() {
    const query = normalise(input.value.trim());
    if (query.length < 2) {
      panel.hidden = true;
      return;
    }
    const items = await ensureIndex();
    const matches = items
      .map((item) => [score(item, query), item])
      .filter(([rank]) => rank >= 0)
      .sort((a, b) => a[0] - b[0])
      .slice(0, 12)
      .map(([, item]) => item);
    render(matches);
  }

  function move(step) {
    const links = panel.querySelectorAll("a");
    if (!links.length) return;
    if (selected >= 0) links[selected].classList.remove("sel");
    selected = (selected + step + links.length) % links.length;
    links[selected].classList.add("sel");
    links[selected].scrollIntoView({ block: "nearest" });
  }

  input.addEventListener("input", run);
  input.addEventListener("focus", run);

  input.addEventListener("keydown", (event) => {
    if (event.key === "ArrowDown") { event.preventDefault(); move(1); }
    else if (event.key === "ArrowUp") { event.preventDefault(); move(-1); }
    else if (event.key === "Enter") {
      const links = panel.querySelectorAll("a");
      if (selected >= 0 && links[selected]) { event.preventDefault(); links[selected].click(); }
    } else if (event.key === "Escape") { panel.hidden = true; input.blur(); }
  });

  document.addEventListener("click", (event) => {
    if (!panel.contains(event.target) && event.target !== input) panel.hidden = true;
  });

  document.addEventListener("keydown", (event) => {
    if ((event.metaKey || event.ctrlKey) && event.key === "k") {
      event.preventDefault();
      input.focus();
      input.select();
    }
  });
})();
