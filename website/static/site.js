(() => {
  "use strict";
  const get = (id) => document.getElementById(id);
  const github = "https://github.com/Rarmash/MacInfo";
  const filter = get("matrix-filters");
  if (filter) {
    const rows = [...get("evidence").tBodies[0].rows];
    const update = () => {
      const arch = get("matrix-arch").value;
      const era = get("matrix-era").value;
      const status = get("matrix-status").value;
      let count = 0;
      for (const cell of get("evidence").querySelectorAll("[data-matrix-arch]")) {
        cell.hidden = Boolean(arch && cell.dataset.matrixArch !== arch);
      }
      for (const row of rows) {
        const match = (!era || row.dataset.epoch === era) &&
          (!status || [...row.cells].some((cell) => !cell.hidden &&
            cell.dataset.status?.split(" ").includes(status)));
        row.hidden = !match;
        if (match) count++;
      }
      get("matrix-count").textContent = count
        ? `${count} of ${rows.length} OS versions`
        : "No recorded rows match these filters.";
    };
    filter.hidden = false;
    filter.addEventListener("change", update);
  }

  const chooser = get("build-chooser");
  if (chooser) {
    chooser.hidden = false;
    chooser.addEventListener("submit", (event) => {
      event.preventDefault();
      const row = get(get("choose-os").value);
      const arch = get("choose-arch").value;
      const result = get("choose-result");
      const classic = row?.id.startsWith("classic-");
      // The guide notes G5-on-Tiger and early x86_64-capable Intel-on-Tiger
      // use the 32-bit slice. No other implicit fallbacks are offered.
      const tiger = row?.cells[0].textContent.startsWith("10.4.x Tiger");
      const lookup = tiger && arch === "PPC64" ? "PPC" : tiger && arch === "x86_64" ? "i386" : arch;
      const cell = classic
        ? (row.cells[1].textContent === arch ? row.cells[2] : null)
        : [...row.cells].find((item) => item.dataset.arch === lookup);
      result.replaceChildren();
      if (!cell || !cell.querySelector("a")) {
        result.textContent = "The Download Guide lists no dedicated build for this combination. Check the notes below.";
        return;
      }
      result.append(document.createTextNode(
        classic ? `For ${row.cells[0].textContent}: ` :
          lookup !== arch ? `Use Tiger’s ${lookup} build on this hardware: ` : "The guide recommends: "));
      for (const node of cell.childNodes) result.append(node.cloneNode(true));
      result.append(document.createTextNode(". Confirm the stated OS and hardware requirements before downloading."));
    });
  }

  const release = get("release-summary");
  if (release && typeof fetch === "function" && typeof AbortController === "function") {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 4500);
    // Public, read-only API. Do not fetch /latest: it omits pre-releases.
    fetch("https://api.github.com/repos/Rarmash/MacInfo/releases?per_page=30", {
      credentials: "omit", signal: controller.signal, referrerPolicy: "no-referrer",
      headers: { Accept: "application/vnd.github+json" },
    }).then((response) => {
      if (!response.ok) throw new Error("Release API unavailable");
      return response.json();
    }).then((data) => {
      if (!Array.isArray(data)) return;
      const sorted = data.filter((item) => item && item.draft === false &&
        typeof item.prerelease === "boolean" &&
        typeof item.tag_name === "string" && /^[\w][\w.+-]{0,80}$/.test(item.tag_name) &&
        Number.isFinite(Date.parse(item.published_at)) &&
        item.html_url === `${github}/releases/tag/${item.tag_name}`
      ).sort((a, b) => Date.parse(b.published_at) - Date.parse(a.published_at));
      if (!sorted.length) return;
      const item = sorted[0];
      get("release-version").textContent = item.tag_name;
      const date = document.createElement("time");
      date.dateTime = new Date(item.published_at).toISOString().slice(0, 10);
      date.textContent = date.dateTime;
      const state = get("release-state");
      state.replaceChildren(document.createTextNode(
        (item.prerelease ? "Pre-release" : "Release") + " · "), date);
      get("release-link").href = item.html_url;
      if (item.tag_name !== release.dataset.guideTag) {
        get("release-snapshot").textContent = `The latest tag differs from the checked Download Guide. Links below still refer to ${release.dataset.guideTag}; see the latest release notes for this new tag’s assets.`;
      }
    }).catch(() => { /* Keep the complete static fallback. */ })
      .finally(() => clearTimeout(timeout));
  }
})();

(() => {
  "use strict";
  const get = (id) => document.getElementById(id);
  const form = get("catalog-filters");
  if (!form) return;
  const cards = [...document.querySelectorAll("[data-model]")];
  const decades = [...document.querySelectorAll("[data-decade]")];
  const normalize = (s) => s.normalize("NFKC").toLowerCase().trim();
  const update = () => {
    const terms = normalize(get("catalog-search").value).split(/\s+/).filter(Boolean);
    const filters = ["family","year","arch","os","evidence"].map((key) => [key, get("catalog-" + key).value]);
    let count = 0;
    for (const card of cards) {
      const match = terms.every((part) => normalize(card.dataset.search).includes(part)) &&
        filters.every(([key,value]) => !value || (key === "os" || key === "evidence"
          ? card.dataset[key].split(" ").includes(value) : card.dataset[key] === value));
      card.hidden = !match;
      if (match) count++;
    }
    for (const group of decades) {
      group.hidden = !group.querySelector("[data-model]:not([hidden])");
      const jump = document.querySelector('.catalog-decades a[href="#' + group.id + '"]');
      if (jump) jump.hidden = group.hidden;
    }
    get("catalog-count").textContent = count
      ? `${count} of ${cards.length} model and revision records`
      : "No model records match. Try fewer filters.";
  };
  form.addEventListener("input", update);
  form.addEventListener("change", update);
  form.addEventListener("reset", () => requestAnimationFrame(update));
  form.addEventListener("submit", (event) => event.preventDefault());
  form.hidden = false;
  update();
})();

(() => {
  "use strict";
  const form = document.getElementById("model-build-picker");
  if (!form) return;
  const control = document.getElementById("model-installed-os");
  const result = document.getElementById("model-build-result");
  const choices = new Map([...document.querySelectorAll("[data-build-choice]")].map((row) =>
    [row.dataset.buildChoice, row.querySelector("[data-build-result]")]));
  const show = () => {
    result.replaceChildren();
    if (!control.value) return;
    if (control.value === "server") {
      result.textContent = "No automatic build is suggested for historical Mac OS X Server. The Download Guide covers desktop profiles; their launch under Server has not been established here.";
      return;
    }
    if (!choices.has(control.value)) {
      result.textContent = "No build is suggested without a listed OS. On OS X or macOS choose Apple menu → About This Mac. On Classic Mac OS look for About This Macintosh or About This Computer in the Apple menu.";
      return;
    }
    const option = choices.get(control.value);
    result.append(document.createTextNode("Build match, not a verified launch "));
    result.append(option.cloneNode(true));
  };
  form.addEventListener("submit", (event) => event.preventDefault());
  control.addEventListener("change", show);
  form.hidden = false;
  show();
})();
