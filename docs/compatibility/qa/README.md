# Importing public QA Toolkit results

The importer is offline and uses only the Python standard library. The source of
truth for **accepted Toolkit observations** is [accepted-runs.json](accepted-runs.json).
Existing manually documented evidence stays outside the generated block. An
observation is not a support claim, and the website's main compatibility table,
download recommendations and statuses are not changed by intake.

## Review and accept individual runs

1. From Toolkit 1.1 export the **public** report.json, not a local run.json, logs,
   screenshots, or attached media. Keep the report outside the Git staging area.
2. Run the read-only preview from the repository root:

       python3 website/qa_results.py preview /absolute/path/to/report.json

   Inspect the complete allowlisted record for each candidate, including its
   artifact, environment and six independent statuses. Existing identical
   records are listed as unchanged. Duplicate inputs with different data
   for the same ID cause the entire transaction to stop. If someone later
   submits a different payload under an existing ID, do not edit the old record;
   review it manually and use a new retest ID to add a genuinely new observation.
3. For each row the owner explicitly approves, copy that row's exact approval
   token from preview. No batch wildcard or default acceptance is provided:

       python3 website/qa_results.py apply /absolute/path/to/report.json --accept RUN_ID=CONTENT_SHA256

   Repeat the option for each approved row. Approval binds the run ID and the
   canonical public contents, not the file name or JSON formatting. The ledger
   is rechecked under a cross-process lock, and accepted rows are appended atomically.
A malformed input or pre-replacement write failure does not alter the previous ledger. Applying
   identical approvals twice leaves the ledger byte-for-byte unchanged. No
   upload, commit or push takes place.
4. Regenerate and review both outputs:

       python3 website/qa_results.py render
       python3 website/qa_results.py render --check
       python3 -m unittest discover -s website -p 'test_qa_results.py'
       python3 website/build.py --out /absolute/path/to/new-preview
       python3 website/check.py /absolute/path/to/new-preview

   Only the marked block of the detailed Markdown matrix is generated. The site
   renders a separate accepted-run table from the same ledger. A site build
   rejects a stale Markdown block. Review the diff before committing; the site's
   existing owner-approved manual publication process is separate.

The importer keeps different artifact versions, failure results, blockers and
environment types as supplied. Physical hardware, virtualization, emulation and
Rosetta are distinct. A non-physical run cannot award physical verification; an
overall pass cannot contain untested applicable axes. No run can grant support
to another machine, OS build, profile or release, and old results are not merged
into a new verdict. Interrupted and in-progress runs appear in preview only.
Their IDs are not reserved; resume them in Toolkit and review the final export
when ready. Completed failures, blocks and partial tests can be accepted.

## Schema and privacy

Toolkit public schema **2** is the only supported input. Public schema 1
overwrote the application's build number with the build status, so it is
ambiguous: open the original journal in Toolkit 1.1 and re-export it. The
importer will not infer missing data or rewrite the local journal. Schema
upgrades are explicit and unknown versions are rejected.

Scenario rules are pinned from the Toolkit 1.1 test plan. They check the
expected provider, selected test profile, execution architecture, recorded OS
version, and exact model where the scenario names one. The hardware model is
the machine or guest in which the software runs, not an emulator's host. Blank
optional fields remain unknown. The custom scenario does not imply a plan
match and still has to pass the artifact and cross-field checks. It is not
checked against a named OS floor; this lets off-target failures remain
reportable without implying support. A small set of
known hardware families is cross-checked without generalizing from naming
patterns; see Apple's [Mac mini](https://support.apple.com/en-us/102852),
[Mac Pro](https://support.apple.com/en-us/102887) and
[MacBook Pro](https://support.apple.com/en-us/108052) identification tables.
A wrong Universal payload can be recorded when the observed payload is
possible on that architecture and the run explicitly records a functional
failure. It cannot be accepted as evidence of a successful route.

Only documented fields and their structured formats can enter the ledger.
Free-form notes, personal identifiers, private paths, raw evidence and private
exports are rejected, not silently copied. Model identifiers name a hardware
family, not an individual device. The owner should review even public fields
before approval. The importer validates assertions against a manifest; it
cannot prove that a machine was booted or a screenshot was created.

## Trusting another MacInfo release

The v0.7.2 checksum list is a verbatim copy of the published
[SHA256SUMS.txt](https://github.com/Rarmash/MacInfo/releases/download/v0.7.2/SHA256SUMS.txt).
The trust index pins the checksum file's own SHA-256, the release build number
and peeled tag commit. Add future releases only after separately obtaining and
verifying the checksum list from the official tagged Release and reviewing the
new pin in Git. Offline validation checks the mirror against the trusted pin,
not GitHub at import time. Never trust a checksum manifest supplied by the report. Keep
prior release pins so historical records remain verifiable. New profile naming
conventions or Toolkit scenarios need an explicit policy update. Local candidate
builds without an official release manifest are not accepted by this importer.
