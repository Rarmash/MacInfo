# Phase 7 prototype assembly

Run with Python 3.9+ from the repository root, supplying your own already
built files. No downloads, builds, signing, or notarization are performed.

```sh
python3 platforms/universal-macos/assemble.py assemble \
  --launcher /path/to/launcher/MacInfo --output ./MacInfoDispatcher.app \
  --license ./LICENSE --version 0.7.0 --build 24 \
  --payload modern=/path/to/modern/MacInfo.app \
  --payload big-sur=/path/to/big-sur/MacInfo.app
python3 platforms/universal-macos/assemble.py verify ./MacInfoDispatcher.app
python3 platforms/universal-macos/assemble.py archive \
  ./MacInfoDispatcher.app ./MacInfoDispatcher-prototype.zip
```

The outer executable is `Contents/MacOS/MacInfo`. Original native apps
are stored intact at `Contents/Helpers/<profile>.app`, keeping each
payload's bundle identifier, bundle version, executable name, resources
and existing signature bytes. Shared identifiers in the children are not
rewritten; the surrounding dispatcher uses a separate identifier. To
claim end-user app identity, independently verify Finder launch, Dock
activation and Apple event routing on each proposed system. Presence of
a child is not a claim that its architecture or minimum OS is launchable
on the current computer. The launcher owns OS/CPU routing; the manifest
is not read at launch and cannot direct a process to untrusted paths.

The packaging tool records supplied and missing OS X/macOS profiles
across the 11 release profiles; `legacy-intel-local` is a toolchain alias.
All four Classic profiles remain separate, in their original fork-aware
containers. Do not copy a Classic executable or FinderInfo/resource-fork
xattrs into a modern signed bundle. Plain archive bytes can preserve a
separate Classic artifact; they do not let an early Finder launch a
modern bundle. In particular, keep the compact 400 KiB MFS transfer path.

Input path components cannot be symlinks; where the OS provides aliases
such as macOS `/tmp` or `/var`, supply its physical path. Any symlink
or special file within a provided app, extended attribute, AppleDouble
sidecar or Unicode/case-insensitive filename collision is rejected
instead of silently changing bundle state. This conservative prototype
is intended for locally built, static input trees; it does not pack
untrusted extracted archives or safely arbitrate concurrent writes to
input paths. Assembly requires a new output path and stages locally
before publishing the result.

The pre-sign ZIP is deterministic with a fixed Python/zlib and input tree;
its internal checks verify modes and bytes. It is not a signed disk image.
The included SHA-256 inventory covers file data and modes and directory
modes. This is a reproducibility and accidental-tampering check, not an
authenticity mechanism; save an independent manifest/file hash for an
artifact witness. Compare only inventories from the same
inputs and build options; timestamps and archive metadata are not hashed.
Mach-O inspection checks executable headers and slices, not whether
dyld can load or an operating system can execute them. The pipeline
preserves existing signature data, not an assurance of validity;
`--verify-signed-inputs` explicitly asks native macOS codesign to verify
original and copied child apps.

Assembly's manifest is a **pre-sign inventory**. Signing or re-signing
the outer app changes its main binary or adds the outer seal and invalidates
that inventory as a byte-for-byte description; do not rewrite it after
signing (it is itself sealed once signed). A future signing pipeline should
export a separate digest of the final signed distribution and invoke
`verify-signature` on macOS, followed by Gatekeeper and notarization /
stapled-ticket checks if separately authorized. Nested code is signed
before the outer app; no historical signing or notarization promise
is made by this prototype.
