# Reconstruct the Cheetah 4Q12 link sysroot

Use the original inputs below. Keep the output outside the checkout.
The resulting tree supplies headers and link inputs for MacInfo.

| Owner-supplied media | Bytes | SHA-256 |
| --- | ---: | --- |
| Developer Tools 10.0.dmg, March 2001 Developer Tools | 246304768 | `89ecc3d542d571269b29b4930b3bc4f72ad509c0624caa1745fcf517fa446dd2` |
| osx_100_4k78_install.iso, Cheetah retail 4K78 | 592859136 | `d393e5369dcfc68fb5b1e4b5999978d7c4601ac7cbaa17645b89dc4b502e015b` |
| Mac_OS_X_10.0.4_UpdateCom.dmg.bin, Apple Combo Update | 20295936 | `021369a87bd67928bc8595f2d1f8d33b2c75dc7e84331fccecb8baf0131710c2` |

The procedure uses Python 3, 7z and native macOS archive tools. Use fresh
mount and output directories. Run these commands from the repository root.

```sh
media="$HOME/Downloads/MacInfo-toolchains"
mounts="$media/cheetah-mounts"
mkdir -p "$mounts/retail" "$mounts/developer"
hdiutil attach -readonly -nobrowse -mountpoint "$mounts/retail" "$media/osx_100_4k78_install.iso"
hdiutil attach -readonly -nobrowse -mountpoint "$mounts/developer" "$media/Developer Tools 10.0.dmg"
sh experiments/cheetah/reconstruct.sh "$mounts/retail" "$mounts/developer" \
  "$media/Mac_OS_X_10.0.4_UpdateCom.dmg.bin" "$media/cheetah-local"
hdiutil detach "$mounts/developer"
hdiutil detach "$mounts/retail"
export MACINFO_CHEETAH_SYSROOT="$media/cheetah-local/4Q12"
./scripts/build.sh legacy-cheetah Release
```

The script inventories BOMs, extracts selected paths from the original
packages and overlays the corresponding paths from the Combo Update.
The UFS reader accepts the single audited update digest and copies only
fixed package entries. Installer helpers and scripts are retained as
data for inspection. The output contains no installed receipt state.
