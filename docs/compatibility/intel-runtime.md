# Historical Intel runtime validation

No Snow Leopard guest or suitable historical installer was present on the Apple Silicon test Mac. UTM 4.7.5 and standalone QEMU 11.1.1 were installed. A published Apple Silicon UTM recipe establishes technical feasibility. It reports the Q35 family and an older pc-q35-6.1 machine model. Treat boot with the locally installed versions as unverified. [UTM](https://getutm.app/) · [Snow Leopard experiment](https://xadammr.au/blog/snow-leopard-utm) · [UTM configuration references](https://github.com/adespoton/utmconfigs)

## Prepare the environment

1. Supply a legitimately owned Snow Leopard installer DVD or a private image made from that disc, plus the 10.6.8 update appropriate to its edition. Verify the terms shipped with that specific media before using it as a guest. Client and Server terms differ. Apple hardware alone does not establish permission to virtualize either edition. Use compatible physical Intel hardware if the applicable terms do not allow your proposed guest. [Apple licensing index](https://www.apple.com/legal/sla/) · [Snow Leopard client terms](https://www.apple.com/legal/sla/docs/osx_snow_leopard_sec_upd.pdf)
2. After VM approval, in UTM choose **Emulate** and **x86_64**. Start with Q35/ICH9, TCG, Penryn, one vCPU, 2 GiB RAM, 24 GiB sparse SATA disk and VMware SVGA without acceleration. Reserve roughly 40 GiB host space for media, disk and a backup. Use UEFI with a locally prepared, reviewed boot configuration appropriate for the licensed media. The reference recipe used OpenCore with a compatible HFS driver. Build or obtain those components from their official sources and keep the installer, firmware and boot media private. Do not import downloadable prebuilt OS or EFI images. Keep networking disabled during validation.
3. Attach the owned installer as removable media. Install to the virtual disk as GUID/HFS+ and apply the edition-matched update. Check that `sw_vers` reports 10.6.8, then shut down and take an offline copy of the complete VM bundle or a supported snapshot. Record QEMU machine version and firmware configuration with the snapshot. If the published machine alias is missing, test the available Q35 default first and record its actual version.
4. On the host, create a small read-only transfer ISO or disk image with the verified Snow Leopard ZIP, its checksum and both standalone test binaries from `build/legacy-snow-leopard/TestDerivedData/`. Attach it separately. Copy contents to the guest with Xcode absent. Verify SHA-256 on the host before transfer and again inside the guest using an available SHA-256 tool. On a working x86_64 guest with a 64-bit-capable virtual CPU, run each slice explicitly. The kernel architecture and selected application slice are separate observations.

## Run and record

```sh
sw_vers
uname -m
sysctl hw.model hw.optional.x86_64 hw.memsize
system_profiler SPHardwareDataType SPDisplaysDataType SPPowerDataType
diskutil list
vm_stat
arch -i386 ./LegacyTests-i386
arch -x86_64 ./LegacyTests
arch -i386 ./MacInfo.app/Contents/MacOS/MacInfo
# Quit the first instance before starting the other slice.
arch -x86_64 ./MacInfo.app/Contents/MacOS/MacInfo
```

Also test Finder launch. For each slice record startup and quit, native Aqua, resize, sidebar and all seven sections (Power may be absent without an internal battery), About, Command-R, Copy Value, normal and diagnostic clipboard summaries. Refresh repeatedly and record any crash, wrong selection or stale value. Match process architecture from diagnostics and CPU and RAM to sysctl, volumes to diskutil and displays and power to System Profiler. Record guest and process architecture separately, emulator hardware, signature behavior and any missing readings. Virtual hardware evidence does not establish behavior on physical Intel Macs.
