# Historical build inputs

All Apple media and extracted files stay on the owner’s Mac. The SHA-256 values identify the original media used by this project. A disk-image or archive hash applies to every SDK in that row. Extract into a fresh local directory, preserving symlinks, permissions and tool-relative paths. Do not run installers or change the global Xcode selection.

| Original Apple media | SDKs and relevant payloads | SHA-256 of original media |
| --- | --- | --- |
| Xcode 9.4.1 (9F2000), `Xcode_9.4.1.xip` | 10.13, original Clang/ld, `libarclite_macosx.a`, startup objects, frameworks and system libraries | `7a338620ed3d225f675a74eb41925937fb90478b510b65b2b32e89c26be23124` |
| Xcode 3.1.4 (9M2809), `xcode314_2809_developerdvd.dmg` | 10.5, 10.4u, respective `crt1.o` files, GCC 4.0/4.2, cctools, PPC/PPC64 runtime references | `9c612cb6809c05956f82012ee47254bfb80082f8277b75ffd90b2a5804fc16ad` |
| Xcode 2.5 (8M2558), `xcode25_8m2558_developerdvd.dmg` | 10.3.9, 10.2.8, original PPC `crt1.o` for each, GCC 3.3/4.0 and DeveloperToolsCLI | `c59d5a5cc82adbe6363c3e807f3aa276af65acc39516206e2a7af693e9d9ab2e` |
| Xcode 1.5 (7K571), `xcode_tools_1.5_cd.dmg.bin` | 10.1.5, original PPC `crt1.o`, GCC 2.95.2 and DeveloperTools | `72daaadccb000f7f5527a8ce07b33a5c8ff4e4450093592c03cece732899cb85` |

For 9.4.1, expand the XIP inside the isolated directory and select the extracted bundle with command-local `DEVELOPER_DIR`. The SDK is under `Platforms/MacOSX.platform/Developer/SDKs`. For 3.1.4 and 2.5, use `hdiutil attach -readonly -nobrowse`, list the relevant package BOMs with `lsbom`, and unpack their `Archive.pax.gz` payloads into a local tree with `pax -rzf`. For 1.5, decode the MacBinary data fork first, then mount and extract the same way. Detach images after extraction. [Original Intel linker experiment](../phases/phase-3.1-cross-compilation.md) · [Leopard and Tiger media](../phases/phase-4.0.md) · [Panther and Jaguar media](../phases/phase-4.2.md) · [Puma media](../phases/phase-4.3.md)

The **Cheetah 4Q12 link sysroot** is reconstructed locally from March 2001 Developer Tools, the retail 4K78 CD and the 4Q12 Combo Update. Developer Tools supplies headers and startup. The retail packages supply baseline dylibs and frameworks. The update supplies the 4Q12 versions where present. The reconstruction records the input SHA-256 and selected files. [Exact inputs, hashes and commands](../../experiments/cheetah/README.md)

## PowerPC host tooling

Use GCC for Darwin 16.1.0 at `576cb8311ed9b90f4346c01fa0557eb62aa73f61` and Darwin XTools at `7e5dec828d2197685950e4651643126e0cf13d36`. Build locally on ARM64 with Apple Clang and its host SDK, CMake, make, GMP 6.3.0, MPFR 4.2.2 and MPC 1.3.1. Keep the existing bootstrap when only auditing product builds. [Configure and compiler probes](../phases/phase-4.0-cross-compilation.md)

| Mechanism | Scope and evidence |
| --- | --- |
| Biarch static libgcc and register-save helpers | Architecture-specific division, remainder and ABI helper archives for PPC and PPC64. XTools `libtool -static -noflush` preserves historical archive construction and symbol indices. [Build recipe](../phases/phase-4.0-product.md) |
| Generic `mtcrf` | Generic 32-bit PPC slices use the classic encoding and exclude AltiVec. The instruction audit detects the upgraded encoding. [PPC product verification](../phases/phase-4.0-product.md) |
| Multiple stub sections | The patched linker resolves the original Tiger PPC startup relocations. Earlier profiles also select the patched linker. The project fixture reproduces failure with upstream ld and resolves the intended stub after patching. [Synthetic regression](../../experiments/tiger-startup/README.md) |
| Startup and long double | Each historical profile uses its corresponding original startup object. Cheetah through Panther use 64-bit long double. Tiger and Leopard link against their own SDK ABI. Early PPC outputs use `LC_UNIXTHREAD`. Their minimum target is established from build flags, startup and imports where a version load command is absent. |
| Cheetah loader and literals | Flat namespace avoids the later two-level loader format. Historical NSString constants use the compiler’s fragile Objective-C representation. Import verification checks runtime symbol names against the reconstructed inputs. [Cheetah evidence](../phases/phase-4.3.md) |

GCC is GPL-licensed. For a distributed application incorporating the covered `libgcc` objects, retain the applicable GCC notices and confirm the GCC Runtime Library Exception 3.1 eligibility, including the compilation-process conditions. The separately published XTools linker patch is APSL 2.0 and includes its license and change notice. MacInfo code and project-owned resources retain the MIT License. [GCC exception](https://www.gnu.org/licenses/gcc-exception-3.1.html) · [XTools patch notices](../../experiments/tiger-startup/README.md)
