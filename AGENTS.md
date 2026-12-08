# MacInfo development

- Accuracy comes first. Use real, documented native APIs and preserve the distinction between absent, inapplicable and failed readings. Never invent hardware values or APIs.
- Prioritize historical compatibility in product design. Document build and runtime evidence separately and never claim unverified compatibility.
- Use native controls and materials for each era. Do not imitate another operating system's interface.
- Keep external dependencies minimal and architecture proportional to the product. Obtain agreement for material changes to scope, security, product direction or dependencies.
- Verify builds after substantial changes. Record architectural decisions and keep documentation and the compatibility matrix current.
- Use Codex context and limits economically. Avoid rereading large files without a concrete reason.
- Keep changes within the approved phase. Later phases and historical packaging require separate approval.
- Obtain approval before altering global system settings, publishing, pushing to a remote or creating releases.
- Keep toolchain selection command-local with DEVELOPER_DIR. Use separate profile build and test outputs and record source, build, runtime, functionality and UI evidence separately.
