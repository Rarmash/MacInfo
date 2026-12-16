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
  if (chooser && typeof document.createElement("p").replaceChildren === "function" && typeof Array.from === "function") {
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
        result.textContent = "The Download Guide lists no dedicated build for this combination. See the Download Guide or All Builds below.";
        return;
      }
      result.append(document.createTextNode(
        classic ? `For ${row.cells[0].textContent}: ` :
          lookup !== arch ? `Use Tiger’s ${lookup} build on this hardware: ` : "The guide recommends: "));
      for (const node of cell.childNodes) result.append(node.cloneNode(true));
      result.append(document.createTextNode(` · ${cell.dataset.packageStatus}. This is a build target, not a verified configuration.`));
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
        get("release-snapshot").textContent = `The latest tag differs from the checked Download Guide. The download links still refer to ${release.dataset.guideTag}; see the latest release notes for this new tag’s assets.`;
      }
    }).catch(() => { /* Keep the complete static fallback. */ })
      .finally(() => clearTimeout(timeout));
  }
})();
