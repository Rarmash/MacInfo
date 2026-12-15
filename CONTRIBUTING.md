# Contributing to MacInfo

MacInfo is a native, read-only inspector for Macintosh systems. The Public
Preview targets many generations, but support depends on what has actually
been tested. A failed launch, a corrected source, or a clearer instruction is
as useful as a new feature.

## Reports and ideas

Use the [issue chooser](https://github.com/Rarmash/MacInfo/issues/new/choose).
Choose **Bug Report** for a reproducible problem, **Feature Request** for a new
idea, or **Documentation Issue** for unclear or inaccurate instructions. Search existing
issues first; add new evidence to an existing report if it describes the same
case. Do not add a +1 comment without new information.

## Test a build

1. Use the [Download Guide](DOWNLOAD-GUIDE.md) to choose the standalone package
   for the actual OS and architecture. Take special care to preserve Classic
   resource forks and Finder metadata. Compare the asset with the release's
   SHA-256 list when possible.
2. Run MacInfo from Finder. Note whether it opened, displayed usable values,
   could refresh and export a report, and quit cleanly. Record steps and error
   text if anything failed. Do not skip reporting a failure.
3. For a physical Macintosh use the
   [Hardware Compatibility Report](https://github.com/Rarmash/MacInfo/issues/new?template=hardware-test.yml).
   If you tested in an emulator or under translation, use the relevant
   discussion or Bug Report and label the environment explicitly. Do not
   present a modern host, an emulator, or a CI build as physical-machine evidence.

Useful evidence identifies the model and revision, CPU, exact OS and Finder or
OS build where known, the archive (or SHA-256), app version/build and profile,
application architecture, and physical/emulated/translated execution. Describe
what was checked and what wasn't. A compile or static check never proves a
Finder launch. A screenshot demonstrates only what it shows. Document known
issues separately from what was observed to work.

**Before sharing:** review diagnostic reports, log excerpts and screenshots.
Remove serial numbers, hardware UUIDs, account names, private paths, tokens
and anything identifiable or confidential. Do not distribute ROMs, operating
system disks, proprietary SDKs, or other material you cannot share.

## Documentation and discussion

For compatibility corrections, link the exact [matrix entry](docs/compatibility/matrix.md)
or test report and include a source. Separate Apple’s OS requirements from
what was actually tested in MacInfo. Use
[GitHub Discussions](https://github.com/Rarmash/MacInfo/discussions) for
questions, setup experiences and Macintosh history; use Issues for reports
that maintainers can act on.

## Prepare a pull request

Read [AGENTS.md](AGENTS.md), the [project charter](CHARTER.md), and the affected
guides first. Keep the change focused, use neutral branch names and concise
commit messages, and explain the change, its sources, verification and anything
untested. Run the tests relevant to the files you changed; for the site, follow
[website/README.md](website/README.md). Do not include generated build outputs
or proprietary materials. Separate hardware observations from architecture-
wide assumptions and preserve all existing profiles unless a maintainer has
agreed to a scoped change. No compatibility status is promoted automatically.
