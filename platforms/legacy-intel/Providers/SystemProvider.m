#define GL_SILENCE_DEPRECATION
#import "SystemProvider.h"
#import "../Models/Ownership.h"
#import <AppKit/AppKit.h>
#if !defined(MI_PRE_TIGER)
#import <DiskArbitration/DiskArbitration.h>
#endif
#import <IOKit/IOKitLib.h>
#if defined(MI_PRE_TIGER)
#import <IOKit/IOBSD.h>
#import <IOKit/storage/IOMedia.h>
#endif
#import <IOKit/graphics/IOGraphicsLib.h>
#import <IOKit/pwr_mgt/IOPM.h>
#if !defined(MI_PUMA)
#import <IOKit/ps/IOPowerSources.h>
#import <IOKit/ps/IOPSKeys.h>
#endif
#import <IOKit/pwr_mgt/IOPMLib.h>
#if !defined(MI_PRE_TIGER)
#import <IOKit/storage/IOStorageDeviceCharacteristics.h>
#endif
#if !defined(MI_LEOPARD)
#if __has_include(<Metal/Metal.h>) && !defined(MI_DISABLE_METAL)
#import <Metal/Metal.h>
#define MI_HAS_METAL_HEADERS 1
#endif
#endif
#import <OpenGL/OpenGL.h>
#import <OpenGL/CGLRenderers.h>
#import <OpenGL/gl.h>
#import <mach/mach.h>
#import <sys/mount.h>
#import <stddef.h>
#import <unistd.h>
#import <sys/sysctl.h>
#if defined(MI_LEOPARD)
#import <mach/machine.h>
#import <sys/time.h>

#if defined(__ppc__) || defined(__ppc64__)
static NSString *PowerPCProcessor(NSNumber *subtype) {
    if (!subtype) return nil;
    switch (subtype.intValue) {
        case CPU_SUBTYPE_POWERPC_750: return @"PowerPC G3";
        case CPU_SUBTYPE_POWERPC_7400:
        case CPU_SUBTYPE_POWERPC_7450: return @"PowerPC G4";
#if !defined(MI_JAGUAR)
        case CPU_SUBTYPE_POWERPC_970: return @"PowerPC G5";
#endif
        default: return @"PowerPC";
    }
}

#endif

static NSTimeInterval TimeSinceBoot(void) {
    struct timeval boot, now;
    size_t size = sizeof(boot);
    if (sysctlbyname("kern.boottime", &boot, &size, NULL, 0) || size != sizeof(boot) || gettimeofday(&now, NULL)) return -1;
    return difftime(now.tv_sec, boot.tv_sec) + (now.tv_usec - boot.tv_usec) / 1000000.0;
}
#endif

static id Sysctl(NSString *key, BOOL string, int *failure) {
    size_t size = 0;
    const char *name = key.UTF8String;
    if (sysctlbyname(name, NULL, &size, NULL, 0) != 0) { *failure = errno; return nil; }
    NSMutableData *data = [NSMutableData dataWithLength:size];
    if (!size) return nil;
    if (sysctlbyname(name, data.mutableBytes, &size, NULL, 0) != 0) { *failure = errno; return nil; }
    if (string) {
        const char *bytes = data.bytes;
        const char *end = memchr(bytes, 0, size);
        return MIAutorelease([[NSString alloc] initWithBytes:bytes length:end ? (size_t)(end - bytes) : size encoding:NSUTF8StringEncoding]);
    }
    if (size == sizeof(uint32_t)) { uint32_t value; memcpy(&value, data.bytes, size); return [NSNumber numberWithUnsignedLongLong:value]; }
    if (size == sizeof(uint64_t)) { uint64_t value; memcpy(&value, data.bytes, size); return [NSNumber numberWithUnsignedLongLong:value]; }
    *failure = EINVAL;
    return nil;
}

static MIReading *SysReading(NSString *label, NSString *key, BOOL string) {
    int failure = 0;
    id value = Sysctl(key, string, &failure);
    if (failure && failure != ENOENT && failure != ENOTSUP)
        return MIStatus(label, MIError, [NSString stringWithFormat:@"%@: %s", key, strerror(failure)]);
    return MIValue(label, value);
}

static NSNumber *Number(NSString *key) { int error = 0; return Sysctl(key, NO, &error); }
static NSString *String(NSString *key) { int error = 0; return Sysctl(key, YES, &error); }
static NSString *Bytes(NSNumber *value, BOOL memory) { return [value isKindOfClass:[NSNumber class]] ? MIBytes(value.unsignedLongLongValue, memory) : nil; }
static NSString *YesNo(BOOL value) { return value ? @"Yes" : @"No"; }

static NSNumber *AllocationBytes(uint64_t blocks, uint64_t blockSize) {
    if (!blockSize || blocks > UINT64_MAX / blockSize) return nil;
    return [NSNumber numberWithUnsignedLongLong:blocks * blockSize];
}

static NSDictionary *Volume(NSString *path) {
    struct statfs info;
    if (statfs(path.fileSystemRepresentation, &info) != 0) return nil;
    NSString *fileSystem = [NSString stringWithUTF8String:info.f_fstypename];
    NSNumber *total = info.f_blocks >= 0 && info.f_bsize > 0 ? AllocationBytes(info.f_blocks, info.f_bsize) : nil;
    NSNumber *available = info.f_bavail >= 0 && info.f_bsize > 0 ? AllocationBytes(info.f_bavail, info.f_bsize) : nil;
    return [NSDictionary
        dictionaryWithObjectsAndKeys:fileSystem ?: [NSNull null], @"fileSystem",
                                     [NSNumber numberWithBool:(info.f_flags & MNT_LOCAL) != 0], @"local",
                                     total ?: [NSNull null], @"total",
                                     available ?: [NSNull null], @"free",
                                     nil];
}

static NSArray *Memory(void) {
    NSMutableArray *rows = [NSMutableArray
        arrayWithArray:[NSArray
                           arrayWithObjects:MIValue(@"Physical memory", Bytes(Number(@"hw.memsize"), YES)),
                                            MIStatus(@"Memory type", MIUnavailable, nil), nil]];
#if defined(MI_LEOPARD)
    host_t host = mach_host_self();
    vm_size_t page = 0;
    vm_statistics_data_t stats;
    mach_msg_type_number_t count = HOST_VM_INFO_COUNT;
    kern_return_t pageStatus = host_page_size(host, &page);
    kern_return_t vmStatus = host_statistics(host, HOST_VM_INFO, (host_info_t)&stats, &count);
    mach_port_deallocate(mach_task_self(), host);
    if (pageStatus == KERN_SUCCESS && vmStatus == KERN_SUCCESS && page > 0 &&
        (size_t)count * sizeof(integer_t) >= offsetof(vm_statistics_data_t, wire_count) + sizeof(stats.wire_count)) {
        [rows addObject:MIValue(@"Free pages", MIBytes((uint64_t)stats.free_count * page, YES))];
        [rows addObject:MIValue(@"Wired", MIBytes((uint64_t)stats.wire_count * page, YES))];
        [rows addObject:MIValue(@"Active", MIBytes((uint64_t)stats.active_count * page, YES))];
        [rows addObject:MIValue(@"Inactive", MIBytes((uint64_t)stats.inactive_count * page, YES))];
    } else {
        [rows addObject:MIStatus(@"VM statistics", MIError, @"Mach VM counters unavailable")];
    }
    [rows addObject:MIStatus(@"Compressor footprint", MINotApplicable, nil)];
#else
    vm_statistics64_data_t stats = {0};
    vm_statistics_data_t legacy = {0};
    mach_msg_type_number_t count = HOST_VM_INFO64_COUNT;
    host_t host = mach_host_self();
    vm_size_t page = 0;
    kern_return_t pageStatus = host_page_size(host, &page);
    kern_return_t result = host_statistics64(host, HOST_VM_INFO64, (host_info64_t)&stats, &count);
    BOOL base64 = result == KERN_SUCCESS &&
        (size_t)count * sizeof(integer_t) >= offsetof(vm_statistics64_data_t, wire_count) + sizeof(stats.wire_count);
    mach_msg_type_number_t legacyCount = HOST_VM_INFO_COUNT;
    kern_return_t legacyResult = base64 ? KERN_SUCCESS :
        host_statistics(host, HOST_VM_INFO, (host_info_t)&legacy, &legacyCount);
    mach_port_deallocate(mach_task_self(), host);
    if (pageStatus == KERN_SUCCESS && page > 0 && (base64 || (legacyResult == KERN_SUCCESS &&
        (size_t)legacyCount * sizeof(integer_t) >= offsetof(vm_statistics_data_t, wire_count) + sizeof(legacy.wire_count)))) {
        [rows addObjectsFromArray:[NSArray arrayWithObjects:MIValue(@"Free pages",
                                                                    MIBytes((base64 ? stats.free_count
                                                                                    : legacy.free_count) *
                                                                                (uint64_t)page,
                                                                            YES)),
                                                            MIValue(@"Wired",
                                                                    MIBytes((base64 ? stats.wire_count
                                                                                    : legacy.wire_count) *
                                                                                (uint64_t)page,
                                                                            YES)),
                                                            MIValue(@"Active",
                                                                    MIBytes((base64 ? stats.active_count
                                                                                    : legacy.active_count) *
                                                                                (uint64_t)page,
                                                                            YES)),
                                                            MIValue(@"Inactive",
                                                                    MIBytes((base64 ? stats.inactive_count
                                                                                    : legacy.inactive_count) *
                                                                                (uint64_t)page,
                                                                            YES)),
                                                            nil]];
        if (@available(macOS 10.9, *)) {
            BOOL compressor = base64 && (size_t)count * sizeof(integer_t) >=
                offsetof(vm_statistics64_data_t, compressor_page_count) + sizeof(stats.compressor_page_count);
            [rows addObject:MIValue(@"Compressor footprint", compressor ? MIBytes(stats.compressor_page_count * (uint64_t)page, YES) : nil)];
        } else [rows addObject:MIStatus(@"Compressor footprint", MINotApplicable, nil)];
    } else [rows addObject:MIStatus(@"VM statistics", MIError,
        [NSString stringWithFormat:@"Mach page/VM64/VM status: %d/%d/%d", pageStatus, result, legacyResult])];
#endif
#if !defined(MI_PRE_TIGER)
    struct xsw_usage swap;
    size_t size = sizeof(swap);
    int status = sysctlbyname("vm.swapusage", &swap, &size, NULL, 0);
    int error = errno;
    [rows addObject:status == 0 && size == sizeof(swap) ? MIValue(@"Swap used", MIBytes(swap.xsu_used, YES)) :
        (error == ENOENT ? MIValue(@"Swap used", nil) :
         MIStatus(@"Swap used", MIError, status == 0 ? @"Unexpected vm.swapusage size" : [NSString stringWithUTF8String:strerror(error)]))];
#else
    [rows addObject:MIValue(@"Swap used", nil)];
#endif
    return rows;
}

#if !defined(MI_PUMA) || defined(MI_CHEETAH)
static NSString *RendererVendor(GLint renderer) {
#if defined(MI_CHEETAH)
    switch (renderer) {
        case kCGLRendererATIRadeonID:
        case kCGLRendererATIRage128ID:
        case kCGLRendererATIRageProID: return @"AMD / ATI";
        case kCGLRendererMesa3DFXID: return @"3dfx";
        case kCGLRendererAppleSWID:
        case kCGLRendererGenericID: return @"Apple software renderer";
        default: return nil;
    }
#else
#if defined(MI_LEOPARD)
    switch (renderer) {
        case kCGLRendererATIRadeonID:
        case kCGLRendererATIRadeon8500ID:
#if !defined(MI_JAGUAR)
        case kCGLRendererATIRadeon9700ID:
#endif
#if !defined(MI_PRE_TIGER)
        case kCGLRendererATIRadeonX1000ID:
#endif
#else
    switch (renderer & kCGLRendererIDMatchingMask) {
#endif
#if !defined(MI_LEOPARD)
        case kCGLRendererIntelHDID:
        case kCGLRendererIntelHD4000ID:
        case kCGLRendererIntelHD5000ID: return @"Intel";
#endif
#if !defined(MI_TIGER)
        case kCGLRendererATIRadeonX2000ID:
#endif
#if !defined(MI_LEOPARD)
        case kCGLRendererATIRadeonX3000ID:
        case kCGLRendererATIRadeonX4000ID:
#endif
            return @"AMD / ATI";
#if defined(MI_LEOPARD)
        case kCGLRendererGeForce2MXID:
        case kCGLRendererGeForce3ID:
#if !defined(MI_JAGUAR)
        case kCGLRendererGeForceFXID:
#endif
#else
        case kCGLRendererGeForceID:
#endif
#if !defined(MI_TIGER)
        case kCGLRendererGeForce8xxxID:
#endif
            return @"NVIDIA";
        case kCGLRendererAppleSWID:
#if defined(MI_JAGUAR)
        case kCGLRendererGenericID:
#else
        case kCGLRendererGenericFloatID:
#endif
            return @"Apple software renderer";
        default: return nil;
    }
#endif
}

static NSArray *Graphics(void) {
    NSMutableArray *rows = [NSMutableArray array];
#if defined(MI_LEOPARD)
    [rows addObject:MIStatus(@"Metal devices", MINotApplicable, nil)];
#elif MI_HAS_METAL_HEADERS
    if (@available(macOS 10.11, *)) {
        if (&MTLCopyAllDevices != NULL) {
            NSArray<id<MTLDevice>> *devices = MTLCopyAllDevices();
            [rows addObject:MIValue(@"Metal devices", @(devices.count))];
            for (id<MTLDevice> device in devices) {
                [rows addObject:MIValue(@"Metal device", device.name)];
#if __MAC_OS_X_VERSION_MAX_ALLOWED >= 101500
                if (@available(macOS 10.15, *)) {
                    [rows addObject:MIValue(@"Graphics memory", device.hasUnifiedMemory ? @"Shared" : @"Dedicated")];
                } else
#endif
                [rows addObject:MIValue(@"Graphics memory", nil)];
            }
        } else [rows addObject:MIValue(@"Metal devices", nil)];
    } else [rows addObject:MIStatus(@"Metal devices", MINotApplicable, nil)];
#else
    if (@available(macOS 10.11, *)) [rows addObject:MIStatus(@"Metal devices", MIUnavailable, nil)];
    else [rows addObject:MIStatus(@"Metal devices", MINotApplicable, nil)];
#endif
    CGLRendererInfoObj renderers = NULL;
#if defined(MI_CHEETAH)
    typedef long RendererProperty;
#else
    typedef GLint RendererProperty;
#endif
    RendererProperty count = 0;
    CGLError status = CGLQueryRendererInfo(UINT32_MAX, &renderers, &count);
    if (status == 0 && renderers) {
        [rows addObject:MIValue(@"OpenGL renderers", [NSNumber numberWithInt:count])];
        for (RendererProperty index = 0; index < count; index++) {
            RendererProperty renderer = 0, accelerated = 0;
            if (CGLDescribeRenderer(renderers, index, kCGLRPRendererID, &renderer) == 0) {
                [rows addObject:MIValue(@"OpenGL renderer ID", [NSString stringWithFormat:@"0x%x", (unsigned)renderer])];
                [rows addObject:MIValue(@"Renderer vendor", RendererVendor(renderer))];
            }
            if (CGLDescribeRenderer(renderers, index, kCGLRPAccelerated, &accelerated) == 0)
                [rows addObject:MIValue(@"Hardware accelerated", YesNo(accelerated))];
#if !defined(MI_LEOPARD)
            RendererProperty memory = 0;
            if (@available(macOS 10.7, *)) {
                if (accelerated && CGLDescribeRenderer(renderers, index, kCGLRPVideoMemoryMegabytes, &memory) == 0 && memory > 0)
                    [rows addObject:MIValue(@"OpenGL reported video memory", [NSString stringWithFormat:@"%d MB", memory])];
            }
#endif
        }
        CGLDestroyRendererInfo(renderers);
    } else if (status != 0) [rows addObject:MIStatus(@"OpenGL enumeration", MIError, [NSString stringWithUTF8String:CGLErrorString(status)])];
    return rows;
}

#else
static NSArray *Graphics(void) {
    return [NSArray arrayWithObjects:MIStatus(@"Metal devices", MINotApplicable, nil),
        MIStatus(@"OpenGL renderer inventory", MIUnavailable, nil), nil];
}
#endif

static NSArray *Storage(void) {
    NSMutableArray *rows = [NSMutableArray array];
#if defined(MI_PRE_TIGER)
    io_iterator_t iterator = MACH_PORT_NULL;
#if defined(MI_PUMA)
    mach_port_t master = MACH_PORT_NULL;
    kern_return_t result = IOMasterPort(MACH_PORT_NULL, &master);
    if (result == KERN_SUCCESS) {
        result = IOServiceGetMatchingServices(master, IOServiceMatching("IOMedia"), &iterator);
        mach_port_deallocate(mach_task_self(), master);
    }
#else
    kern_return_t result = IOServiceGetMatchingServices(kIOMasterPortDefault, IOServiceMatching("IOMedia"), &iterator);
#endif
    if (result != KERN_SUCCESS) {
        [rows addObject:MIStatus(@"Media inventory", MIError, [NSString stringWithFormat:@"IOKit error %d", result])];
    } else {
        io_service_t media;
        while ((media = IOIteratorNext(iterator))) {
            CFMutableDictionaryRef properties = NULL;
            if (IORegistryEntryCreateCFProperties(media, &properties, kCFAllocatorDefault, 0) == KERN_SUCCESS) {
                NSDictionary *fields = MITransferCF(properties);
                if ([[fields objectForKey:@kIOMediaWholeKey] boolValue]) {
                    [rows addObject:MIValue(@"Whole media", [fields objectForKey:@kIOBSDNameKey])];
                    [rows addObject:MIValue(@"Media capacity", Bytes([fields objectForKey:@kIOMediaSizeKey], NO))];
                }
            }
            IOObjectRelease(media);
        }
        IOObjectRelease(iterator);
    }
    [rows addObject:MIStatus(@"Physical device classification", MIUnavailable, nil)];
#else
    DASessionRef session = DASessionCreate(kCFAllocatorDefault);
    if (session) {
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wdeprecated-declarations"
        io_iterator_t iterator = IO_OBJECT_NULL;
        kern_return_t error = IOServiceGetMatchingServices(kIOMasterPortDefault, IOServiceMatching("IOMedia"), &iterator);
#pragma clang diagnostic pop
        if (error == KERN_SUCCESS) {
            io_service_t media;
            while ((media = IOIteratorNext(iterator))) {
                io_registry_entry_t parent = IO_OBJECT_NULL;
                BOOL blockDriver = NO;
                if (IORegistryEntryGetParentEntry(media, kIOServicePlane, &parent) == KERN_SUCCESS) {
                    blockDriver = IOObjectConformsTo(parent, "IOBlockStorageDriver");
                    IOObjectRelease(parent);
                }
                DADiskRef disk = blockDriver ? DADiskCreateFromIOMedia(kCFAllocatorDefault, session, media) : NULL;
                CFDictionaryRef description = disk ? DADiskCopyDescription(disk) : NULL;
                NSDictionary *fields = MITransferCF(description);
                NSString *transport = [fields objectForKey:(MI_BRIDGE NSString *)kDADiskDescriptionDeviceProtocolKey];
                if ([[fields objectForKey:(MI_BRIDGE NSString *)kDADiskDescriptionMediaWholeKey] boolValue] &&
                    transport.length && ![transport isEqualToString:@"Virtual Interface"]) {
                    const char *bsd = DADiskGetBSDName(disk);
                    [rows addObject:MIValue(@"Physical device", bsd ? [NSString stringWithUTF8String:bsd] : nil)];
                    [rows addObject:MIValue(@"Device model", [fields objectForKey:(MI_BRIDGE NSString *)kDADiskDescriptionDeviceModelKey])];
                    [rows addObject:MIValue(@"Device capacity", Bytes([fields objectForKey:(MI_BRIDGE NSString *)kDADiskDescriptionMediaSizeKey], NO))];
                    [rows addObject:MIValue(@"Transport", transport)];
                    NSDictionary *characteristics = MITransferCF(IORegistryEntrySearchCFProperty(
                        media, kIOServicePlane, CFSTR(kIOPropertyDeviceCharacteristicsKey), kCFAllocatorDefault,
                        kIORegistryIterateRecursively | kIORegistryIterateParents));
#if defined(MI_LEOPARD)
                    [rows addObject:MIValue(@"Medium type", [characteristics objectForKey:@"Medium Type"])];
#else
                    [rows addObject:MIValue(@"Medium type", [characteristics objectForKey:@kIOPropertyMediumTypeKey])];
#endif
                }
                if (disk) CFRelease(disk);
                IOObjectRelease(media);
            }
            IOObjectRelease(iterator);
        } else [rows addObject:MIStatus(@"Physical devices", MIError, [NSString stringWithFormat:@"IOKit error %d", error])];
        CFRelease(session);
    } else [rows addObject:MIStatus(@"Physical devices", MIError, @"Disk Arbitration session unavailable")];
#endif
#if defined(MI_LEOPARD)
    struct statfs *mounts = NULL;
    int mountCount = getmntinfo(&mounts, MNT_NOWAIT);
    if (mountCount <= 0) [rows addObject:MIStatus(@"Volumes", MIError, @"Mount inventory unavailable")];
    for (int index = 0; index < mountCount; ++index) {
        if (!(mounts[index].f_flags & MNT_LOCAL)) continue;
        NSString *path = [[NSFileManager defaultManager] stringWithFileSystemRepresentation:mounts[index].f_mntonname
            length:strlen(mounts[index].f_mntonname)];
#else
    NSArray *mounts = [[NSFileManager defaultManager] mountedVolumeURLsIncludingResourceValuesForKeys:nil options:0];
    if (!mounts) [rows addObject:MIStatus(@"Volumes", MIError, @"Mount inventory unavailable")];
    for (NSURL *url in mounts) {
        NSString *path = url.path;
#endif
        NSDictionary *volume = Volume(path);
        if (![[volume objectForKey:@"local"] boolValue]) continue;
        [rows addObject:MIValue(@"Mounted volume", path)];
        id rawFileSystem = [volume objectForKey:@"fileSystem"];
        NSString *fileSystem = [rawFileSystem isKindOfClass:[NSString class]] ? rawFileSystem : nil;
#if defined(MI_PRE_TIGER)
        [rows addObject:MIValue(@"Filesystem", [fileSystem isEqualToString:@"hfs"] ? @"HFS family" : MIFileSystem(fileSystem))];
#else
        [rows addObject:MIValue(@"Filesystem", MIFileSystem(fileSystem))];
#endif
        [rows addObject:MIValue(@"Allocation capacity", Bytes([volume objectForKey:@"total"], NO))];
        [rows addObject:MIValue(@"Available", Bytes([volume objectForKey:@"free"], NO))];
    }
    return rows;
}

#if defined(MI_PUMA)
#define MIGetDisplays CGGetActiveDisplayList
#else
#define MIGetDisplays CGGetOnlineDisplayList
#endif

static NSArray *Displays(void) {
    uint32_t count = 0;
    CGError status = MIGetDisplays(0, NULL, &count);
    if (status != kCGErrorSuccess)
        return [NSArray arrayWithObjects:MIStatus(@"Display inventory", MIError, [NSString stringWithFormat:@"Core Graphics error %d", status]), nil];
    if (count == 0) return [NSArray arrayWithObjects:MIValue(@"Online displays", [NSNumber numberWithInt:0]), nil];
    NSMutableData *ids = [NSMutableData dataWithLength:count * sizeof(CGDirectDisplayID)];
    status = MIGetDisplays(count, ids.mutableBytes, &count);
    if (status != kCGErrorSuccess)
        return [NSArray arrayWithObjects:MIStatus(@"Display inventory", MIError, [NSString stringWithFormat:@"Core Graphics error %d", status]), nil];
    const CGDirectDisplayID *displays = ids.bytes;
    NSMutableArray *rows = [NSMutableArray array];
    for (uint32_t index = 0; index < count; index++) {
        CGDirectDisplayID display = displays[index];
#if !defined(MI_TIGER)
        NSScreen *screen = nil;
        NSEnumerator *screens = [[NSScreen screens] objectEnumerator];
        NSScreen *candidate;
        while ((candidate = [screens nextObject]))
            if ([[candidate.deviceDescription objectForKey:@"NSScreenNumber"] unsignedIntValue] == display) { screen = candidate; break; }
#endif
#if !defined(MI_PUMA)
        NSString *name = nil;
#if __MAC_OS_X_VERSION_MAX_ALLOWED >= 101500
        if (@available(macOS 10.15, *)) name = screen.localizedName;
#endif
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wdeprecated-declarations"
        if (!name) {
            io_service_t service = CGDisplayIOServicePort(display);
            if (service) {
#if defined(MI_PRE_TIGER)
                NSDictionary *info = MITransferCF(IODisplayCreateInfoDictionary(service, 0));
#else
                NSDictionary *info = MITransferCF(IODisplayCreateInfoDictionary(service, kIODisplayOnlyPreferredName));
#endif
                NSDictionary *names = [info objectForKey:@kDisplayProductName];
                NSArray *keys = [names.allKeys sortedArrayUsingSelector:@selector(compare:)];
                if (keys.count) name = [names objectForKey:[keys objectAtIndex:0]];
            }
        }
#pragma clang diagnostic pop
        [rows addObject:MIValue(@"Display", name ?: [NSString stringWithFormat:@"Display %u", index + 1])];
#if defined(MI_TIGER)
        [rows addObject:MIValue(@"Display unit", [NSNumber numberWithUnsignedInt:CGDisplayUnitNumber(display)])];
#else
        [rows addObject:MIValue(@"Display ID", [NSNumber numberWithUnsignedInt:display])];
#endif
        [rows addObject:MIValue(@"Connection", CGDisplayIsBuiltin(display) ? @"Built-in" : @"External or virtual")];
        [rows addObject:MIValue(@"Main display", YesNo(CGDisplayIsMain(display)))];
#else
        [rows addObject:MIValue(@"Display", [NSString stringWithFormat:@"Display %u", index + 1])];
        [rows addObject:MIValue(@"Main display", YesNo(index == 0))];
        [rows addObject:MIValue(@"Connection", nil)];
#endif
#if defined(MI_LEOPARD)
#if defined(MI_TIGER)
        [rows addObject:MIStatus(@"Backing scale", MINotApplicable, nil)];
#else
        [rows addObject:MIValue(@"Backing scale", screen ? [NSNumber numberWithInt:1] : nil)];
#endif
        [rows addObject:MIValue(@"Logical mode", [NSString stringWithFormat:@"%zu %@ %zu",
            CGDisplayPixelsWide(display), MIUTF8("\xC3\x97"), CGDisplayPixelsHigh(display)])];
#else
        NSNumber *scale = nil;
        if (@available(macOS 10.7, *)) {
            if (screen) scale = [NSNumber numberWithDouble:screen.backingScaleFactor];
        } else if (screen) scale = [NSNumber numberWithInt:1];
        [rows addObject:MIValue(@"Backing scale", scale)];
        CGDisplayModeRef mode = CGDisplayCopyDisplayMode(display);
        if (mode) {
            [rows addObject:MIValue(@"Logical mode", [NSString stringWithFormat:@"%zu %@ %zu",
                CGDisplayModeGetWidth(mode), MIUTF8("\xC3\x97"), CGDisplayModeGetHeight(mode)])];
            if (@available(macOS 10.8, *)) {
                [rows addObject:MIValue(@"Backing resolution", [NSString stringWithFormat:@"%zu %@ %zu",
                    CGDisplayModeGetPixelWidth(mode), MIUTF8("\xC3\x97"), CGDisplayModeGetPixelHeight(mode)])];
            } else [rows addObject:MIValue(@"Backing resolution", nil)];
            double hz = CGDisplayModeGetRefreshRate(mode);
            [rows addObject:MIValue(@"Mode refresh", hz > 0 ? [NSString stringWithFormat:@"%g Hz", hz] : nil)];
            CGDisplayModeRelease(mode);
        }
#endif
    }
    return rows;
}

static NSArray *Power(void) {
#if defined(MI_PUMA)
    CFArrayRef batteryInfo = NULL;
    mach_port_t master = MACH_PORT_NULL;
    IOReturn status = IOMasterPort(MACH_PORT_NULL, &master);
    if (status == kIOReturnSuccess) {
        status = IOPMCopyBatteryInfo(master, &batteryInfo);
        mach_port_deallocate(mach_task_self(), master);
    }
    NSArray *batteries = MITransferCF(batteryInfo);
    if (status != kIOReturnSuccess || !batteries)
        return [NSArray arrayWithObject:MIStatus(@"Battery inventory", MIError, @"IOPM battery information unavailable")];
    NSMutableArray *rows = [NSMutableArray array];
    NSEnumerator *iterator = [batteries objectEnumerator];
    NSDictionary *battery;
    while ((battery = [iterator nextObject])) {
        NSNumber *flags = [battery objectForKey:@kIOBatteryFlagsKey];
        if (![flags isKindOfClass:[NSNumber class]]) {
            [rows addObject:MIValue(@"Battery state", nil)];
            continue;
        }
        if (!(flags.unsignedIntValue & kIOBatteryInstalled)) continue;
        NSNumber *charge = [battery objectForKey:@kIOBatteryCurrentChargeKey];
        NSNumber *capacity = [battery objectForKey:@kIOBatteryCapacityKey];
        double current = charge.doubleValue, maximum = capacity.doubleValue;
        [rows addObject:MIValue(@"Charge", charge && maximum > 0 && current >= 0 && current <= maximum
            ? [NSString stringWithFormat:@"%.0f%%", 100 * current / maximum] : nil)];
        [rows addObject:MIValue(@"Charging", YesNo((flags.unsignedIntValue & kIOBatteryCharge) != 0))];
    }
    return rows;
#else
    CFTypeRef info = IOPSCopyPowerSourcesInfo();
    CFArrayRef sources = info ? IOPSCopyPowerSourcesList(info) : NULL;
    if (!sources) {
        if (info) CFRelease(info);
        return [NSArray arrayWithObjects:MIStatus(@"Battery inventory", MIError, @"IOPowerSources inventory unavailable"), nil];
    }
    NSMutableArray *rows = [NSMutableArray array];
    NSUInteger batteries = 0;
    NSEnumerator *enumerator = [(MI_BRIDGE NSArray *)sources objectEnumerator];
    id source;
    while ((source = [enumerator nextObject])) {
        NSDictionary *description = (MI_BRIDGE NSDictionary *)IOPSGetPowerSourceDescription(info, (MI_BRIDGE CFTypeRef)source);
#if defined(MI_LEOPARD)
        NSString *type = [description objectForKey:@kIOPSTransportTypeKey];
        NSString *internal = @kIOPSInternalType;
#else
        NSString *type = [description objectForKey:@kIOPSTypeKey];
        NSString *internal = @kIOPSInternalBatteryType;
#endif
        if (!type) { [rows addObject:MIStatus(@"Power source", MIError, @"Unclassified power source")]; continue; }
        if (![type isEqualToString:internal] || [[description objectForKey:@kIOPSIsPresentKey] isEqual:[NSNumber numberWithBool:NO]]) continue;
        batteries++;
        NSNumber *charging = [description objectForKey:@kIOPSIsChargingKey];
        NSNumber *maximum = [description objectForKey:@kIOPSMaxCapacityKey], *current = [description objectForKey:@kIOPSCurrentCapacityKey];
        NSString *charge = current && maximum.doubleValue > 0 && current.doubleValue >= 0 &&
            current.doubleValue <= maximum.doubleValue ?
            [NSString stringWithFormat:@"%.0f%%", 100 * current.doubleValue / maximum.doubleValue] : nil;
        NSString *sourceState = [description objectForKey:@kIOPSPowerSourceStateKey];
        NSNumber *minutes = [description objectForKey:@kIOPSTimeToEmptyKey];
        [rows addObjectsFromArray:[NSArray
                                      arrayWithObjects:MIValue(@"Power source", sourceState),
                                                       MIValue(@"Charge", charge),
                                                       MIValue(@"Charging",
                                                               charging ? YesNo(charging.boolValue) : nil),
                                                       MIValue(@"Remaining",
                                                               [sourceState
                                                                   isEqualToString:@kIOPSBatteryPowerValue] &&
                                                                       minutes && minutes.intValue >= 0
                                                                   ? MIDuration(60 * minutes.doubleValue)
                                                                   : nil),
#if !defined(MI_PRE_TIGER)
                                                       MIValue(
                                                           @"Battery health",
                                                           [description objectForKey:@kIOPSBatteryHealthKey]),
#endif
                                                       nil]];
    }
    CFRelease(sources);
    CFRelease(info);
#if !defined(MI_PRE_TIGER)
    if (batteries == 1) {
        CFArrayRef batteryInfo = NULL;
        IOReturn status = IOPMCopyBatteryInfo(MACH_PORT_NULL, &batteryInfo);
        NSArray *details = MITransferCF(batteryInfo);
        if (status == kIOReturnSuccess) {
            [rows addObject:MIValue(@"Cycle count", details.count == 1 ? [(NSDictionary *)[details objectAtIndex:0] objectForKey:@kIOBatteryCycleCountKey] : nil)];
        } else if (status == kIOReturnUnsupported) {
            [rows addObject:MIValue(@"Cycle count", nil)];
        } else [rows addObject:MIStatus(@"Cycle count", MIError, [NSString stringWithFormat:@"IOKit error %d", status])];
    }
#endif
    return rows;
#endif
}

@implementation MISystemProvider
- (NSDictionary *)snapshot {
#if !defined(MI_PUMA)
    NSProcessInfo *process = [NSProcessInfo processInfo];
#endif
    NSString *model = String(@"hw.model");
    BOOL translated = Number(@"sysctl.proc_translated").boolValue;
    NSString *hardware = MIHardwareArchitecture(Number(@"hw.optional.arm64").boolValue, translated, Number(@"hw.optional.x86_64"));
    NSNumber *cores = Number(@"hw.physicalcpu"), *threads = Number(@"hw.logicalcpu");
    #if defined(MI_LEOPARD)
    NSNumber *frequency = Number(@"hw.cpufrequency");
#else
    NSNumber *frequency = translated ? nil : Number(@"hw.cpufrequency_max");
#endif
#if defined(MI_PUMA)
    NSDictionary *system = [NSDictionary dictionaryWithContentsOfFile:@"/System/Library/CoreServices/SystemVersion.plist"];
    NSString *version = [system objectForKey:@"ProductVersion"];
#else
    NSString *version = process.operatingSystemVersionString;
#endif
#if !defined(MI_LEOPARD)
    if (@available(macOS 10.10, *)) {
        NSOperatingSystemVersion os = process.operatingSystemVersion;
        version = [NSString stringWithFormat:@"%ld.%ld.%ld", (long)os.majorVersion, (long)os.minorVersion, (long)os.patchVersion];
    }
#endif
#if defined(MI_LEOPARD)
#if defined(__ppc__) || defined(__ppc64__)
    NSString *chip = PowerPCProcessor(Number(@"hw.cpusubtype"));
    NSNumber *altivec = Number(@"hw.optional.altivec");
    MIReading *vector = MIValue(@"AltiVec", altivec ? YesNo(altivec.boolValue) : nil);
#else
    NSString *chip = String(@"machdep.cpu.brand_string");
    MIReading *vector = MIStatus(@"AltiVec", MINotApplicable, nil);
#endif
    NSTimeInterval uptime = TimeSinceBoot();
    NSNumber *bus = Number(@"hw.busfrequency");
    NSArray *cpu = [NSArray arrayWithObjects:
        MIValue(@"Processor", chip),
        MIValue(@"Hardware architecture", hardware),
        MIValue(@"Process architecture", MIProcessArchitecture()),
        MIValue(@"Physical cores", cores),
        MIValue(@"Logical processors", threads ?: Number(@"hw.ncpu")),
        vector,
        MIValue(@"Reported CPU clock", frequency ? [NSString stringWithFormat:@"%.3g GHz", frequency.doubleValue / 1e9] : nil),
        MIValue(@"Bus frequency", bus ? [NSString stringWithFormat:@"%.3g MHz", bus.doubleValue / 1e6] : nil),
        MIValue(@"L2 cache", Bytes(Number(@"hw.l2cachesize"), YES)),
        MIValue(@"L3 cache", Bytes(Number(@"hw.l3cachesize"), YES)), nil];
    MIReading *processor = MIValue(@"Processor", chip);
#else
    NSTimeInterval uptime = process.systemUptime;
    MIReading *processor = SysReading(@"Processor", @"machdep.cpu.brand_string", YES);
    NSMutableArray *cpu = [NSMutableArray
        arrayWithArray:[NSArray
                           arrayWithObjects:SysReading(@"Processor", @"machdep.cpu.brand_string", YES),
                                            SysReading(@"Vendor", @"machdep.cpu.vendor", YES),
                                            MIValue(@"Hardware architecture", hardware),
                                            MIValue(@"Process architecture", MIProcessArchitecture()),
                                            MIValue(@"Rosetta", YesNo(translated)),
                                            MIValue(@"Physical cores", cores),
                                            MIValue(@"Logical cores", threads),
                                            translated ? MIStatus(@"Hyper-Threading", MINotApplicable, nil)
                                                       : MIValue(@"Hyper-Threading active",
                                                                 cores && threads ? YesNo(threads.intValue >
                                                                                          cores.intValue)
                                                                                  : nil),
                                            MIValue(
                                                @"Reported maximum CPU clock",
                                                frequency.unsignedLongLongValue > 0
                                                    ? [NSString stringWithFormat:@"%.3g GHz",
                                                                                 frequency.doubleValue / 1e9]
                                                    : nil),
                                            MIValue(@"L2 cache", Bytes(Number(@"hw.l2cachesize"), YES)),
                                            MIValue(@"L3 cache", Bytes(Number(@"hw.l3cachesize"), YES)),
                                            nil]];
    if (!translated)
        for (NSString *key in [NSArray arrayWithObjects:@"machdep.cpu.features", @"machdep.cpu.leaf7_features", nil])
            [cpu addObject:SysReading([key hasSuffix:@"leaf7_features"] ? @"Extended CPU features" : @"CPU features", key, YES)];
#endif
    NSDictionary *root = Volume(@"/");
    NSArray *overview =
        [NSArray arrayWithObjects:MIValue(@"Model", MIModelName(model)), MIValue(@"Model identifier", model),
                                  MIValue(@"Introduction / generation", MIModelGeneration(model)), processor,
                                  MIValue(@"Memory", Bytes(Number(@"hw.memsize"), YES)),
                                  MIValue(@"Startup allocation", Bytes([root objectForKey:@"total"], NO)),
                                  MIValue(@"Startup available", Bytes([root objectForKey:@"free"], NO)),
                                  MIValue(@"macOS", version), SysReading(@"OS build", @"kern.osversion", YES),
                                  MIValue(@"Hardware architecture", hardware),
                                  MIValue(@"Uptime", MIDuration(uptime)), nil];
    return
        [NSDictionary dictionaryWithObjectsAndKeys:overview, @"Overview", cpu, @"Processor", Memory(),
                                                   @"Memory", Graphics(), @"Graphics", Storage(), @"Storage",
                                                   Displays(), @"Displays", Power(), @"Power", nil];
}
@end
