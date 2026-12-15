# Historical Darwin entry probes

Run `python3 probes.py out` and `python3 check.py out/*` (the latter
uses the system LLVM 19 shared library). These are deterministic,
dependency-free Darwin static diagnostics only. They are not MacInfo
bootstraps, do not implement fallback selection or errors, and must
not be shipped as product slices. Apple QA1118 does not offer static
linking as a supported application ABI.

Run an executable from a matching historical Darwin shell and check
its raw exit status: PPC=41, PPC64=42, i386=43, x86_64=44. No Finder,
CRT, dynamic loader, SDK, signing, or payload conclusion can be drawn
even from a passing runtime. Run separate probes for those layers.
No guest was run in this lane.

## ABI references

- Apple XNU 1228.15.4 mach/ppc and mach/i386 thread-state definitions:
  https://github.com/apple-oss-distributions/xnu/tree/xnu-1228.15.4/osfmk/mach
- Early Mac OS X kernel places the original launch path as the
  first apple-vector entry immediately after envp's NULL:
  https://github.com/apple-oss-distributions/xnu/blob/xnu-123.5/bsd/kern/kern_exec.c#L575-L652
- Apple's old libSystem CRT computes the apple vector and passes
  it as the fourth argument to main; match the exact CRT in release
  builds rather than generalizing this to any C main:
  https://github.com/apple-oss-distributions/Csu/blob/main/crt.c
- Apple advertises _NSGetExecutablePath starting at 10.2. Do not
  import it strongly in a 10.0/10.1 launcher. argv[0] is not a trusted
  substitute. Prefer the actual apple-vector path in early CRTs.
- Early FAT consumer expects only the first 512 bytes and ordinary
  big-endian fat_arch entries; FAT64 is not justified by 64-bit slices:
  https://github.com/apple-oss-distributions/xnu/blob/xnu-123.5/bsd/kern/mach_fat.c#L87-L138
- Apple QA1118: https://leopard-adc.pepas.com/qa/qa2001/qa1118.html
