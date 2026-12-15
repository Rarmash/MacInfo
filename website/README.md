# MacInfo website

Static GitHub Pages site for `Rarmash/MacInfo`. No dependencies beyond Python
3.12+ for the build; the browser needs no JavaScript to read the pages, use the
download tables, or open any screenshot. No third-party fonts, tracking, cookies
or backend. The only background request is the Downloads page's optional
credential-free lookup against the public GitHub Releases API.

## Preview locally

From the repository root:

```sh
preview="$(mktemp -d)"
python3 website/build.py --out "$preview/MacInfo" --online
python3 website/check.py "$preview/MacInfo"
python3 -m http.server 8000 --bind 127.0.0.1 --directory "$preview"
```

Open `http://127.0.0.1:8000/MacInfo/`. Omit `--online` for an offline build,
or provide a recorded GitHub list-releases response with `--release-json file.json`.
Output must be absent or empty. Without `--out`, the build writes to the ignored
`website/dist/` directory. The check script verifies local targets, page
metadata, source-table counts and original screenshot bytes without a network.

## Sources and updates

- `README.md`: Testing Matrix, evidence notes, gallery order and captions.
- `DOWNLOAD-GUIDE.md`: supported download routes, version/build and tagged
  asset links. The chooser selects the same guide row with the same caveats.
  It does not infer a recommendation for an unpublished OS or infer runtime
  compatibility. The sole architecture aliases are the documented Tiger cases.
- `docs/screenshots/`: copied byte for byte to the site artifact. No historical
  image is resampled or retouched. CSS scales only the rendered previews.
- `ROADMAP.md` and `docs/phases/`: linked roadmap milestones and full records.
- GitHub Releases list API: newest published non-draft record by publication
  date, including pre-releases. The build validates the guide's URLs against
  the assets for its tag online. If a newer release exists, the current guide's
  links still use their documented tag; the site never mixes assets across tags.

`release-cache.json` is a small API snapshot for the guide's tagged release,
not a new source of truth. Refresh it when updating the Download Guide:
`gh api repos/Rarmash/MacInfo/releases/tags/<guide-tag> --jq '{tag_name, published_at, prerelease, html_url}' > website/release-cache.json`.
A cache for a different tag is ignored. Static links, release status and the
profile table remain available during an API outage; when the current guide
has no matching cache, the build omits the date rather than guessing it.

## Publish only after owner approval

1. In GitHub, open **Settings → Pages**, then set **Build and deployment →
   Source** to **GitHub Actions**. Do not select branch publishing.
2. Open **Actions → MacInfo website → Run workflow**, using `master`. Keep
   **publish** off for a build-only check.
3. After the owner explicitly approves public deployment, rerun with
   **publish** on. Only this manual run on `master` can deploy. Verify the
   workflow and the published address `https://rarmash.github.io/MacInfo/`.

The repository has no Pages source or custom domain configured by these
files. For a future approved domain change, configure DNS and the custom
domain through GitHub Pages, then update the canonical origin using
`--base-url https://macinfo.rarmash.ru/` in the workflow. Internal navigation
already uses project-relative URLs. Do not add a CNAME file for now.

## Compatibility Explorer data

Build the site as above, then open `explorer.html`. Each stable model ID
maps to `model-<id>.html`; changing a display name does not break its link.

- `data/models/*.json`: schema version 1, each file has `schema_version`
  and a `models` array. Use unique stable lower-case IDs and keep Model
  Identifiers (e.g. `Mac17,9`) separate from case or regulatory model numbers
  (e.g. `A2337`). Identifiers may recur for different documented revisions.
  Use `null` for unverified facts, not an estimate. Include the exact
  technical specification or archive source; link to facts rather than
  redistributing a third-party database.
- `official_os`: shipping or bundled versions, documented minimum and
  maximum, and newest currently listed (not a final maximum) are separate.
  The OS filter matches explicit version families. It does not infer a full
  continuous range, use unofficial patches, or derive runtime status.
- `data/compatibility/*.json`: separate evidence records with a source,
  model ID, exact OS, app architecture, version/build, profile, environment
  and scope. No generic CI or build evidence is promoted to a model.
  The current inventory imports selected already-documented records only.
- The card's build picker and its no-JavaScript list use the existing
  Download Guide's cells for the recorded hardware architecture and the
  user-selected installed OS. This fallback works even with unknown OS facts.
  Sourced/observed endpoint examples are displayed separately. An unknown
  or out-of-guide OS or historical Server release gets no automatic match.
  Modern is preferred over the experimental Universal ZIP on Apple Silicon
  when the selected OS matches the Modern profile. Neither is evidence of
  MacInfo running on that model. When a documented model OS bound is
  known, inapplicable ranges are hidden or the bound is shown on the choice.
  Mac OS 8 on 68k requires a 68040-class CPU ([Apple Technical Note TN1102](https://leopard-adc.pepas.com/technotes/tn/tn1102.html)).
- Initial coverage is selective: early desktop, portable and regional
  variants; PowerPC board and clock revisions; and many Intel submodels and
  factory options remain incomplete. Some Apple Silicon identifiers share
  an Apple launch record without complete SKU-level specifications. Apple
  often does not publish a clock or exact minimum patch. Lisa is out of scope.
