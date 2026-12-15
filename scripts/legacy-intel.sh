# The Objective-C implementation uses Apple Clang directly. No project generator is required.
legacy_sources="$root/platforms/legacy-intel"

compile_legacy() {
    compile_arch=$1
    shift
    if [ "$profile" = legacy-leopard ]; then
        compile_leopard "$compile_arch" "$@"
        return
    fi
    if [ "$sdk_startup" = yes ]; then
        compile_tiger "$compile_arch" "$@"
        return
    fi
    optimization=-O2
    if [ "$configuration" = Debug ]; then optimization=-O0; fi
    if [ "$compile_arch" != i386 ] && [ -f "$sdk_path/System/Library/Frameworks/Metal.framework/Headers/Metal.h" ]; then
        set -- -weak_framework Metal "$@"
    else
        set -- -DMI_DISABLE_METAL=1 "$@"
    fi
    legacy_clang=${legacy_clang:-$(xcrun --sdk "$sdk_name" -f clang)}
    if [ "$profile" = legacy-snow-leopard ]; then
        set -- -fno-objc-arc "$@"
    else
        set -- -fobjc-arc "$@"
    fi
    "$legacy_clang" -arch "$compile_arch" -isysroot "$sdk_path" -mmacosx-version-min="$deployment" \
        -std=gnu11 -Wall -Wextra -Werror=unguarded-availability \
        "$optimization" -g -framework Cocoa -framework IOKit -framework CoreGraphics \
        -framework DiskArbitration -framework OpenGL \
        "$legacy_sources/Models/Snapshot.m" "$legacy_sources/Providers/SystemProvider.m" "$@"
}

assemble_generic_ppc() (
    object=$1
    # XTools upgrades one-field mtcrf to a PowerPC 970 instruction.
    # Preserve the classic encoding requested by GCC for generic PowerPC.
    awk '
        $1 == "mtcrf" {
            operands = $0
            sub(/^[[:space:]]*mtcrf[[:space:]]+/, "", operands)
            sub(/[[:space:]]+#.*$/, "", operands)
            if (operands !~ /^[0-9]+,[[:space:]]*r[0-9]+[[:space:]]*$/) exit 1
            split(operands, fields, /,[[:space:]]*r/)
            printf "\t.long 0x7c000120 + (%d << 12) + (%d << 21)\n", fields[1], fields[2]
            next
        }
        { print }
    ' "$object.s" >"$object.generic.s"
    "$MACINFO_PPC_XTOOLS/ppc/as" -arch ppc -o "$object" "$object.generic.s"
)

compile_leopard() (
    case "$1" in
        i386|x86_64)
            intel_arch=$1
            shift
            historical_optimization=-O2
            if [ "$configuration" = Debug ]; then historical_optimization=-O0; fi
            "$legacy_clang" -arch "$intel_arch" -isysroot "$sdk_path" -mmacosx-version-min="$deployment" \
                -std=gnu99 -fno-objc-arc -DMI_LEOPARD=1 "$historical_optimization" \
                "$legacy_sources/Models/Snapshot.m" "$legacy_sources/Providers/SystemProvider.m" \
                "$@" -framework Cocoa -framework IOKit -framework ApplicationServices -framework DiskArbitration -framework OpenGL
            return ;;
        ppc) bits=32; cpu=powerpc; runtime=$MACINFO_PPC_GCC ;;
        ppc64) bits=64; cpu=powerpc64; runtime="$MACINFO_PPC_GCC/ppc64" ;;
    esac
    shift
    optimization=-O2
    if [ "$configuration" = Debug ]; then optimization=-O0; fi
    if [ "$bits" = 32 ]; then
        for output do :; done
        objects=$(mktemp -d "${output}.objects.XXXXXX")
        trap 'rm -rf -- "$objects"' EXIT
        for source in "$legacy_sources/Models/Snapshot.m" "$legacy_sources/Providers/SystemProvider.m" "$@"; do
            [ "$source" != -o ] || break
            object="$objects/$(basename "$source").o"
            "$MACINFO_PPC_GCC/xgcc" -B"$MACINFO_PPC_GCC/" -B"$MACINFO_PPC_XTOOLS/" \
                -m32 -mcpu=powerpc -mno-altivec -isysroot "$sdk_path" -mmacosx-version-min="$deployment" \
                -std=gnu99 -fnext-runtime -DMI_LEOPARD=1 "$optimization" -S "$source" -o "$object.s"
            assemble_generic_ppc "$object"
        done
        set -- "$objects/"*.o -o "$output"
    else
        set -- "$legacy_sources/Models/Snapshot.m" "$legacy_sources/Providers/SystemProvider.m" "$@"
    fi
    # Keep CRT initialization and GCC end-file helpers with the generic startup object.
    "$MACINFO_PPC_GCC/xgcc" -B"$MACINFO_PPC_GCC/" -B"$MACINFO_PPC_XTOOLS/" \
        -m"$bits" -mcpu="$cpu" -mno-altivec -isysroot "$sdk_path" -mmacosx-version-min="$deployment" \
        -std=gnu99 -fnext-runtime -DMI_LEOPARD=1 "$optimization" -static-libgcc -nostartfiles -nodefaultrpaths \
        "$sdk_path/usr/lib/crt1.o" \
        "$@" -framework Cocoa -framework IOKit -framework ApplicationServices -framework DiskArbitration -framework OpenGL \
        "$runtime/libef_ppc.a"
)

compile_tiger() (
    tiger_arch=$1
    shift
    tiger_target=$(slice_deployment "$tiger_arch")
    optimization=-O2
    if [ "$configuration" = Debug ]; then optimization=-O0; fi

    # Compile separately so the original Clang driver cannot pick the linker or runtime.
    for output do :; done
    objects=$(mktemp -d "${output}.objects.XXXXXX")
    trap 'rm -rf -- "$objects"' EXIT
    frontend="$MACINFO_PPC_GCC"
    if [ "$profile" = legacy-puma ] || [ "$profile" = legacy-cheetah ]; then
        frontend="$objects/frontend"
        mkdir "$frontend"
        ln -s "$MACINFO_PPC_GCC/cc1" "$MACINFO_PPC_GCC/cc1obj" "$frontend/"
    fi
    for source in "$legacy_sources/Models/Snapshot.m" "$legacy_sources/Providers/SystemProvider.m" "$@"; do
        [ "$source" != -o ] && [ "$source" != "$output" ] || break
        object="$objects/$(basename "$source").o"
        set --
        case "$source" in *.m) set -- -fnext-runtime ;; esac
        if [ "$pre_tiger" = yes ]; then
            set -- "$@" -mlong-double-64 -DMI_PRE_TIGER=1
            case "$profile" in
                legacy-jaguar) set -- "$@" -DMI_JAGUAR=1 ;;
                legacy-puma|legacy-cheetah)
                    set -- "$@" -DMI_JAGUAR=1 -DMI_PUMA=1 -U__STDC_VERSION__ -nostdinc \
                        -isystem "$MACINFO_PPC_GCC/include" -isystem "$sdk_path/usr/include" \
                        -F"$sdk_path/System/Library/Frameworks"
                    if [ "$profile" = legacy-cheetah ]; then
                        set -- "$@" -DMI_CHEETAH=1 -mno-constant-cfstrings -include "$legacy_sources/Models/CheetahIntegerTypes.h"
                    fi ;;
            esac
        fi
        case "$tiger_arch" in
            ppc)
                "$MACINFO_PPC_GCC/xgcc" -B"$frontend/" -B"$MACINFO_PPC_XTOOLS/" \
                    -m32 -mcpu=powerpc -mno-altivec "$@" -std=gnu99 -DMI_LEOPARD=1 -DMI_TIGER=1 \
                    -isysroot "$sdk_path" -mmacosx-version-min="$tiger_target" "$optimization" -S "$source" -o "$object.s"
                assemble_generic_ppc "$object" ;;
            i386)
                "$legacy_clang" -arch i386 -fno-objc-arc -std=gnu99 -DMI_LEOPARD=1 -DMI_TIGER=1 \
                    -isysroot "$sdk_path" -mmacosx-version-min="$tiger_target" "$optimization" -c "$source" -o "$object" ;;
        esac
    done
    case "$tiger_arch" in
        ppc)
            tiger_linker=$MACINFO_TIGER_PPC_LD
            set -- "$MACINFO_PPC_GCC/libef_ppc.a" "$MACINFO_PPC_GCC/libgcc.a" ;;
        i386)
            tiger_linker="$MACINFO_PPC_XTOOLS/ld"
            tiger_libgcc="$sdk_path/usr/lib/gcc/i686-apple-darwin8/4.0.1/libgcc_static.a"
            [ -f "$tiger_libgcc" ] || fail "Missing original Tiger i386 libgcc_static.a in 10.4u SDK."
            set -- "$tiger_libgcc" ;;
    esac
    if [ "$pre_tiger" = yes ]; then
        set -- "$@" -no_uuid
    else
        set -- "$@" -framework DiskArbitration
    fi
    if [ "$profile" != legacy-puma ]; then set -- "$@" -framework OpenGL; fi
    if [ "$profile" = legacy-cheetah ]; then
        # Bind the original crt1 commons to libSystem for the flat-namespace dyld.
        set -- "$@" -flat_namespace -commons use_dylibs
    fi
    "$tiger_linker" -arch "$tiger_arch" -macosx_version_min "$tiger_target" \
        -syslibroot "$sdk_path" "$sdk_path/usr/lib/crt1.o" "$objects/"*.o "$@" \
        -framework Cocoa -framework IOKit -framework ApplicationServices \
        -lSystem -map "$output.map" -o "$output"
)

build_legacy_app() {
    mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
    if [ "$archive_arch" != x86_64 ]; then
        slice_dir="$derived/Slices/$configuration"
        mkdir -p "$slice_dir"
        for slice in $slices; do
            compile_legacy "$slice" "$legacy_sources/Application/main.m" "$legacy_sources/Views/Inspector.m" \
                -o "$slice_dir/MacInfo-$slice"
        done
        set --
        for slice in $slices; do set -- "$@" "$slice_dir/MacInfo-$slice"; done
        if [ "$pre_tiger" = yes ]; then
            cp "$1" "$app/Contents/MacOS/MacInfo"
        elif [ "$profile" = legacy-snow-leopard ]; then
            env -u DEVELOPER_DIR lipo -create "$@" -output "$app/Contents/MacOS/MacInfo"
        else
            lipo -create "$@" -output "$app/Contents/MacOS/MacInfo"
        fi
    else
        compile_legacy x86_64 "$legacy_sources/Application/main.m" "$legacy_sources/Views/Inspector.m" \
            -o "$app/Contents/MacOS/MacInfo"
    fi
    cp "$legacy_sources/Resources/AppIcon.icns" "$app/Contents/Resources/"
    version=$(sed -n 's/.*MARKETING_VERSION = "\([^"]*\)";/\1/p' "$project/project.pbxproj" | head -1)
    build=$(sed -n 's/.*CURRENT_PROJECT_VERSION = \([0-9]*\);/\1/p' "$project/project.pbxproj" | head -1)
    [ -n "$version" ] && [ -n "$build" ] || fail "Product version unavailable."
    minimum_by_arch=
    if [ "$profile" = legacy-tiger ]; then
        minimum_by_arch="<key>LSMinimumSystemVersionByArchitecture</key><dict>
<key>ppc</key><string>$(slice_deployment ppc)</string>
<key>i386</key><string>$(slice_deployment i386)</string>
</dict>"
    fi
    cat > "$app/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>MacInfo</string>
<key>CFBundleExecutable</key><string>MacInfo</string>
<key>CFBundleIdentifier</key><string>org.macinfo.MacInfo</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>$version</string>
<key>CFBundleVersion</key><string>$build</string>
<key>CFBundleIconFile</key><string>AppIcon</string>
<key>LSMinimumSystemVersion</key><string>$deployment</string>
$minimum_by_arch
<key>NSHighResolutionCapable</key><true/>
<key>DTXcodeBuild</key><string>$xcode_build</string>
<key>DTSDKName</key><string>macosx$sdk_version</string>
<key>MacInfoBuildProfile</key><string>$profile</string>
</dict></plist>
PLIST
    if [ "$powerpc_profile" = no ]; then codesign --force --sign - "$app"; fi
}

build_legacy_tests() {
    output="$root/build/$profile/TestDerivedData"
    mkdir -p "$output"
    if [ "$powerpc_profile" = yes ]; then
        for slice in $slices; do
            compile_legacy "$slice" "$legacy_sources/Tests/Tests.m" -o "$output/LegacyTests-$slice"
            "$root/scripts/verify-leopard-slice.sh" "$output/LegacyTests-$slice" "$slice" "$(slice_deployment "$slice")" >"$output/$slice-verification.txt"
        done
        if [ "$sdk_startup" = yes ]; then
            for slice in $slices; do
                compile_legacy "$slice" "$root/experiments/legacy-leopard/RuntimeProbe.c" -o "$output/RuntimeProbe-$slice"
                compile_legacy "$slice" "$root/experiments/tiger-startup/StartupProbe.c" -o "$output/StartupProbe-$slice"
                "$root/scripts/verify-leopard-slice.sh" "$output/StartupProbe-$slice" "$slice" \
                    "$(slice_deployment "$slice")" >"$output/$slice-startup-verification.txt"
                "$root/scripts/verify-leopard-slice.sh" "$output/RuntimeProbe-$slice" "$slice" \
                    "$(slice_deployment "$slice")" >"$output/$slice-runtime-verification.txt"
            done
        fi
        printf 'Linked tests for %s. Historical execution requires a compatible target host.\n' "$slices"
        return
    fi
    if [ "$profile" = legacy-snow-leopard ]; then
        compile_legacy i386 "$legacy_sources/Tests/Tests.m" -o "$output/LegacyTests-i386"
        printf 'Built i386 test executable. Run it on a macOS host with 32-bit support.\n'
    fi
    compile_legacy x86_64 "$legacy_sources/Tests/Tests.m" -o "$output/LegacyTests"
    arch -x86_64 "$output/LegacyTests"
}
