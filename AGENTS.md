# MacInfo development

- Accuracy comes first. Use real, documented native APIs and preserve the distinction between absent, inapplicable and failed readings. Never invent hardware values or APIs.
- Prioritize historical compatibility in product design. Document build and runtime evidence separately and never claim unverified compatibility.
- Use native controls and materials for each era. Do not imitate another operating system's interface.
- Keep external dependencies minimal and architecture proportional to the product. Obtain agreement for material changes to scope, security, product direction or dependencies.
- Verify builds after substantial changes. Record architectural decisions and keep documentation and the compatibility matrix current.
- Use Codex context and limits economically. Avoid rereading large files without a concrete reason.
- Keep changes within the approved phase. Later phases and historical packaging require separate approval.
- Manage the MacInfo repository within the approved phase. You may commit, push, create branches and pull requests, run or retry GitHub Actions, inspect logs, repair CI and verify artifacts, and create and push version tags after a phase is complete.
- Name phase branches neutrally as `phase-<major>.<minor>` (for example, `phase-6.2`, `phase-6.3`, or `phase-7.0`). Do not include agent or tool names or append `astra`, `atlas`, `codex`, or `ai`.
- Use logical Conventional Commits. Direct work on master is allowed. Check the remote branch and run applicable local tests before pushing.
- Obtain separate approval for force pushes, published history rewrites, deleting others’ work, important branches or published tags, official GitHub Releases, repository visibility or security changes, global system settings, paid resources, and large installations on the owner’s Mac. Changes to the project concept or phase require separate approval.
- Keep toolchain selection command-local with DEVELOPER_DIR. Use separate profile build and test outputs and record source, build, runtime, functionality and UI evidence separately.
- MacInfo code and project-owned resources use the MIT License, Copyright (c) 2026 Rarmash. Obtain approval for license changes. Check the separate terms of third-party resources and historical SDKs, compilers and tools. Keep non-redistributable Apple SDKs, ROM images and system libraries out of the repository. Include LICENSE in distributed archives.
