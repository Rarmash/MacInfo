#define GL_SILENCE_DEPRECATION
#import "SystemProvider.h"
#import "../Models/Ownership.h"
#import <AppKit/AppKit.h>
#import <DiskArbitration/DiskArbitration.h>
#import <IOKit/IOKitLib.h>
#import <IOKit/graphics/IOGraphicsLib.h>
#import <IOKit/pwr_mgt/IOPM.h>
#import <IOKit/ps/IOPowerSources.h>
#import <IOKit/ps/IOPSKeys.h>
#import <IOKit/pwr_mgt/IOPMLib.h>
#import <IOKit/storage/IOStorageDeviceCharacteristics.h>
#if __has_include(<Metal/Metal.h>) && !defined(MI_DISABLE_METAL)
#import <Metal/Metal.h>
#define MI_HAS_METAL_HEADERS 1
#endif
#import <OpenGL/OpenGL.h>
#import <OpenGL/CGLRenderers.h>
#import <mach/mach.h>
#import <sys/mount.h>
#import <stddef.h>
#import <unistd.h>
#import <sys/sysctl.h>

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
    if (size == sizeof(uint32_t)) { uint32_t value; memcpy(&value, data.bytes, size); return @(value); }
    if (size == sizeof(uint64_t)) { uint64_t value; memcpy(&value, data.bytes, size); return @(value); }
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
static NSString *Bytes(NSNumber *value, BOOL memory) { return [value isKindOfClass:NSNumber.class] ? MIBytes(value.unsignedLongLongValue, memory) : nil; }
static NSString *YesNo(BOOL value) { return value ? @"Yes" : @"No"; }

static NSNumber *AllocationBytes(uint64_t blocks, uint64_t blockSize) {
    if (!blockSize || blocks > UINT64_MAX / blockSize) return nil;
    return @(blocks * blockSize);
}

static NSDictionary *Volume(NSString *path) {
    struct statfs info;
    if (statfs(path.fileSystemRepresentation, &info) != 0) return nil;
    return @{@"fileSystem": @(info.f_fstypename), @"local": @((info.f_flags & MNT_LOCAL) != 0), @"total": AllocationBytes(info.f_blocks, info.f_bsize) ?: [NSNull null],
             @"free": AllocationBytes(info.f_bavail, info.f_bsize) ?: [NSNull null]};
}

static NSArray *Memory(void) {
    NSMutableArray *rows = [NSMutableArray arrayWithArray:@[MIValue(@"Physical memory", Bytes(Number(@"hw.memsize"), YES)),
                              MIStatus(@"Memory type", MIUnavailable, nil)]];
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
        [rows addObjectsFromArray:@[MIValue(@"Free pages", MIBytes((base64 ? stats.free_count : legacy.free_count) * (uint64_t)page, YES)),
            MIValue(@"Wired", MIBytes((base64 ? stats.wire_count : legacy.wire_count) * (uint64_t)page, YES)),
            MIValue(@"Active", MIBytes((base64 ? stats.active_count : legacy.active_count) * (uint64_t)page, YES)),
            MIValue(@"Inactive", MIBytes((base64 ? stats.inactive_count : legacy.inactive_count) * (uint64_t)page, YES))]];
        if (@available(macOS 10.9, *)) {
            BOOL compressor = base64 && (size_t)count * sizeof(integer_t) >=
                offsetof(vm_statistics64_data_t, compressor_page_count) + sizeof(stats.compressor_page_count);
            [rows addObject:MIValue(@"Compressor footprint", compressor ? MIBytes(stats.compressor_page_count * (uint64_t)page, YES) : nil)];
        } else [rows addObject:MIStatus(@"Compressor footprint", MINotApplicable, nil)];
    } else [rows addObject:MIStatus(@"VM statistics", MIError,
        [NSString stringWithFormat:@"Mach page/VM64/VM status: %d/%d/%d", pageStatus, result, legacyResult])];
    struct xsw_usage swap;
    size_t size = sizeof(swap);
    int status = sysctlbyname("vm.swapusage", &swap, &size, NULL, 0);
    int error = errno;
    [rows addObject:status == 0 && size == sizeof(swap) ? MIValue(@"Swap used", MIBytes(swap.xsu_used, YES)) :
        (error == ENOENT ? MIValue(@"Swap used", nil) :
         MIStatus(@"Swap used", MIError, status == 0 ? @"Unexpected vm.swapusage size" : @(strerror(error))))];
    return rows;
}

static NSString *RendererVendor(GLint renderer) {
    switch (renderer & kCGLRendererIDMatchingMask) {
        case kCGLRendererIntelHDID:
        case kCGLRendererIntelHD4000ID:
        case kCGLRendererIntelHD5000ID: return @"Intel";
        case kCGLRendererATIRadeonX2000ID:
        case kCGLRendererATIRadeonX3000ID:
        case kCGLRendererATIRadeonX4000ID: return @"AMD / ATI";
        case kCGLRendererGeForceID:
        case kCGLRendererGeForce8xxxID: return @"NVIDIA";
        case kCGLRendererAppleSWID:
        case kCGLRendererGenericFloatID: return @"Apple software renderer";
        default: return nil;
    }
}

static NSArray *Graphics(void) {
    NSMutableArray *rows = [NSMutableArray array];
#if MI_HAS_METAL_HEADERS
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
    GLint count = 0;
    CGLError status = CGLQueryRendererInfo(UINT32_MAX, &renderers, &count);
    if (status == kCGLNoError && renderers) {
        [rows addObject:MIValue(@"OpenGL renderers", @(count))];
        for (GLint index = 0; index < count; index++) {
            GLint renderer = 0, accelerated = 0, memory = 0;
            if (CGLDescribeRenderer(renderers, index, kCGLRPRendererID, &renderer) == kCGLNoError) {
                [rows addObject:MIValue(@"OpenGL renderer ID", [NSString stringWithFormat:@"0x%x", (unsigned)renderer])];
                [rows addObject:MIValue(@"Renderer vendor", RendererVendor(renderer))];
            }
            if (CGLDescribeRenderer(renderers, index, kCGLRPAccelerated, &accelerated) == kCGLNoError)
                [rows addObject:MIValue(@"Hardware accelerated", YesNo(accelerated))];
            if (@available(macOS 10.7, *)) {
                if (accelerated && CGLDescribeRenderer(renderers, index, kCGLRPVideoMemoryMegabytes, &memory) == kCGLNoError && memory > 0)
                    [rows addObject:MIValue(@"OpenGL reported video memory", [NSString stringWithFormat:@"%d MB", memory])];
            }
        }
        CGLDestroyRendererInfo(renderers);
    } else if (status != kCGLNoError) [rows addObject:MIStatus(@"OpenGL enumeration", MIError, @(CGLErrorString(status)))];
    return rows;
}

static NSArray *Storage(void) {
    NSMutableArray *rows = [NSMutableArray array];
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
                NSString *transport = [fields objectForKey:(__bridge NSString *)kDADiskDescriptionDeviceProtocolKey];
                if ([[fields objectForKey:(__bridge NSString *)kDADiskDescriptionMediaWholeKey] boolValue] &&
                    transport.length && ![transport isEqualToString:@"Virtual Interface"]) {
                    const char *bsd = DADiskGetBSDName(disk);
                    [rows addObject:MIValue(@"Physical device", bsd ? @(bsd) : nil)];
                    [rows addObject:MIValue(@"Device model", [fields objectForKey:(__bridge NSString *)kDADiskDescriptionDeviceModelKey])];
                    [rows addObject:MIValue(@"Device capacity", Bytes([fields objectForKey:(__bridge NSString *)kDADiskDescriptionMediaSizeKey], NO))];
                    [rows addObject:MIValue(@"Transport", transport)];
                    NSDictionary *characteristics = MITransferCF(IORegistryEntrySearchCFProperty(
                        media, kIOServicePlane, CFSTR(kIOPropertyDeviceCharacteristicsKey), kCFAllocatorDefault,
                        kIORegistryIterateRecursively | kIORegistryIterateParents));
                    [rows addObject:MIValue(@"Medium type", [characteristics objectForKey:@kIOPropertyMediumTypeKey])];
                }
                if (disk) CFRelease(disk);
                IOObjectRelease(media);
            }
            IOObjectRelease(iterator);
        } else [rows addObject:MIStatus(@"Physical devices", MIError, [NSString stringWithFormat:@"IOKit error %d", error])];
        CFRelease(session);
    } else [rows addObject:MIStatus(@"Physical devices", MIError, @"Disk Arbitration session unavailable")];
    NSArray *mounts = [NSFileManager.defaultManager mountedVolumeURLsIncludingResourceValuesForKeys:nil options:0];
    if (!mounts) [rows addObject:MIStatus(@"Volumes", MIError, @"Mount inventory unavailable")];
    for (NSURL *url in mounts) {
        NSDictionary *volume = Volume(url.path);
        if (![[volume objectForKey:@"local"] boolValue]) continue;
        [rows addObject:MIValue(@"Mounted volume", url.path)];
        [rows addObject:MIValue(@"Filesystem", MIFileSystem([volume objectForKey:@"fileSystem"]))];
        [rows addObject:MIValue(@"Allocation capacity", Bytes([volume objectForKey:@"total"], NO))];
        [rows addObject:MIValue(@"Available", Bytes([volume objectForKey:@"free"], NO))];
    }
    return rows;
}

static NSArray *Displays(void) {
    uint32_t count = 0;
    CGError status = CGGetOnlineDisplayList(0, NULL, &count);
    if (status != kCGErrorSuccess)
        return @[MIStatus(@"Display inventory", MIError, [NSString stringWithFormat:@"Core Graphics error %d", status])];
    if (count == 0) return @[MIValue(@"Online displays", @0)];
    NSMutableData *ids = [NSMutableData dataWithLength:count * sizeof(CGDirectDisplayID)];
    status = CGGetOnlineDisplayList(count, ids.mutableBytes, &count);
    if (status != kCGErrorSuccess)
        return @[MIStatus(@"Display inventory", MIError, [NSString stringWithFormat:@"Core Graphics error %d", status])];
    const CGDirectDisplayID *displays = ids.bytes;
    NSMutableArray *rows = [NSMutableArray array];
    for (uint32_t index = 0; index < count; index++) {
        CGDirectDisplayID display = displays[index];
        NSScreen *screen = nil;
        for (NSScreen *candidate in NSScreen.screens)
            if ([[candidate.deviceDescription objectForKey:@"NSScreenNumber"] unsignedIntValue] == display) { screen = candidate; break; }
        NSString *name = nil;
#if __MAC_OS_X_VERSION_MAX_ALLOWED >= 101500
        if (@available(macOS 10.15, *)) name = screen.localizedName;
#endif
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wdeprecated-declarations"
        if (!name) {
            io_service_t service = CGDisplayIOServicePort(display);
            if (service) {
                NSDictionary *info = MITransferCF(IODisplayCreateInfoDictionary(service, kIODisplayOnlyPreferredName));
                NSDictionary *names = [info objectForKey:@kDisplayProductName];
                NSArray *keys = [names.allKeys sortedArrayUsingSelector:@selector(compare:)];
                if (keys.count) name = [names objectForKey:[keys objectAtIndex:0]];
            }
        }
#pragma clang diagnostic pop
        [rows addObject:MIValue(@"Display", name ?: [NSString stringWithFormat:@"Display %u", index + 1])];
        [rows addObject:MIValue(@"Display ID", @(display))];
        [rows addObject:MIValue(@"Connection", CGDisplayIsBuiltin(display) ? @"Built-in" : @"External or virtual")];
        [rows addObject:MIValue(@"Main display", YesNo(CGDisplayIsMain(display)))];
        NSNumber *scale = nil;
        if (@available(macOS 10.7, *)) {
            if (screen) scale = @(screen.backingScaleFactor);
        } else if (screen) scale = @1;
        [rows addObject:MIValue(@"Backing scale", scale)];
        CGDisplayModeRef mode = CGDisplayCopyDisplayMode(display);
        if (mode) {
            [rows addObject:MIValue(@"Logical mode", [NSString stringWithFormat:@"%zu × %zu",
                CGDisplayModeGetWidth(mode), CGDisplayModeGetHeight(mode)])];
            if (@available(macOS 10.8, *)) {
                [rows addObject:MIValue(@"Backing resolution", [NSString stringWithFormat:@"%zu × %zu",
                    CGDisplayModeGetPixelWidth(mode), CGDisplayModeGetPixelHeight(mode)])];
            } else [rows addObject:MIValue(@"Backing resolution", nil)];
            double hz = CGDisplayModeGetRefreshRate(mode);
            [rows addObject:MIValue(@"Mode refresh", hz > 0 ? [NSString stringWithFormat:@"%g Hz", hz] : nil)];
            CGDisplayModeRelease(mode);
        }
    }
    return rows;
}

static NSArray *Power(void) {
    CFTypeRef info = IOPSCopyPowerSourcesInfo();
    CFArrayRef sources = info ? IOPSCopyPowerSourcesList(info) : NULL;
    if (!sources) {
        if (info) CFRelease(info);
        return @[MIStatus(@"Battery inventory", MIError, @"IOPowerSources inventory unavailable")];
    }
    NSMutableArray *rows = [NSMutableArray array];
    NSUInteger batteries = 0;
    for (id source in (__bridge NSArray *)sources) {
        NSDictionary *description = (__bridge NSDictionary *)IOPSGetPowerSourceDescription(info, (__bridge CFTypeRef)source);
        NSString *type = [description objectForKey:@kIOPSTypeKey];
        if (!type) { [rows addObject:MIStatus(@"Power source", MIError, @"Unclassified power source")]; continue; }
        if (![type isEqualToString:@kIOPSInternalBatteryType] || [[description objectForKey:@kIOPSIsPresentKey] isEqual:@NO]) continue;
        batteries++;
        NSNumber *charging = [description objectForKey:@kIOPSIsChargingKey];
        NSNumber *maximum = [description objectForKey:@kIOPSMaxCapacityKey], *current = [description objectForKey:@kIOPSCurrentCapacityKey];
        NSString *charge = current && maximum.doubleValue > 0 && current.doubleValue >= 0 &&
            current.doubleValue <= maximum.doubleValue ?
            [NSString stringWithFormat:@"%.0f%%", 100 * current.doubleValue / maximum.doubleValue] : nil;
        NSString *sourceState = [description objectForKey:@kIOPSPowerSourceStateKey];
        NSNumber *minutes = [description objectForKey:@kIOPSTimeToEmptyKey];
        [rows addObjectsFromArray:@[MIValue(@"Power source", sourceState), MIValue(@"Charge", charge),
            MIValue(@"Charging", charging ? YesNo(charging.boolValue) : nil),
            MIValue(@"Remaining", [sourceState isEqualToString:@kIOPSBatteryPowerValue] && minutes && minutes.intValue >= 0 ?
                MIDuration(60 * minutes.doubleValue) : nil),
            MIValue(@"Battery health", [description objectForKey:@kIOPSBatteryHealthKey])]];
    }
    CFRelease(sources);
    CFRelease(info);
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
    return rows;
}

@implementation MISystemProvider
- (NSDictionary *)snapshot {
    NSProcessInfo *process = NSProcessInfo.processInfo;
    NSString *model = String(@"hw.model");
    BOOL translated = Number(@"sysctl.proc_translated").boolValue;
    NSString *hardware = MIHardwareArchitecture(Number(@"hw.optional.arm64").boolValue, translated, Number(@"hw.optional.x86_64"));
    NSNumber *cores = Number(@"hw.physicalcpu"), *threads = Number(@"hw.logicalcpu");
    NSNumber *frequency = translated ? nil : Number(@"hw.cpufrequency_max");
    NSString *version = process.operatingSystemVersionString;
    if (@available(macOS 10.10, *)) {
        NSOperatingSystemVersion os = process.operatingSystemVersion;
        version = [NSString stringWithFormat:@"%ld.%ld.%ld", (long)os.majorVersion, (long)os.minorVersion, (long)os.patchVersion];
    }
    NSMutableArray *cpu = [NSMutableArray arrayWithArray:@[SysReading(@"Processor", @"machdep.cpu.brand_string", YES),
        SysReading(@"Vendor", @"machdep.cpu.vendor", YES), MIValue(@"Hardware architecture", hardware),
        MIValue(@"Process architecture", MIProcessArchitecture()), MIValue(@"Rosetta", YesNo(translated)),
        MIValue(@"Physical cores", cores), MIValue(@"Logical cores", threads),
        translated ? MIStatus(@"Hyper-Threading", MINotApplicable, nil) :
            MIValue(@"Hyper-Threading active", cores && threads ? YesNo(threads.intValue > cores.intValue) : nil),
        MIValue(@"Reported maximum CPU clock", frequency.unsignedLongLongValue > 0 ?
            [NSString stringWithFormat:@"%.3g GHz", frequency.doubleValue / 1e9] : nil),
        MIValue(@"L2 cache", Bytes(Number(@"hw.l2cachesize"), YES)),
        MIValue(@"L3 cache", Bytes(Number(@"hw.l3cachesize"), YES))]];
    if (!translated)
        for (NSString *key in @[@"machdep.cpu.features", @"machdep.cpu.leaf7_features"])
            [cpu addObject:SysReading([key hasSuffix:@"leaf7_features"] ? @"Extended CPU features" : @"CPU features", key, YES)];
    NSDictionary *root = Volume(@"/");
    NSArray *overview = @[MIValue(@"Model", MIModelName(model)), MIValue(@"Model identifier", model),
        MIValue(@"Introduction / generation", MIModelGeneration(model)), SysReading(@"Processor", @"machdep.cpu.brand_string", YES),
        MIValue(@"Memory", Bytes(Number(@"hw.memsize"), YES)), MIValue(@"Startup allocation", Bytes([root objectForKey:@"total"], NO)),
        MIValue(@"Startup available", Bytes([root objectForKey:@"free"], NO)),
        MIValue(@"macOS", version),
        SysReading(@"OS build", @"kern.osversion", YES), MIValue(@"Hardware architecture", hardware),
        MIValue(@"Uptime", MIDuration(process.systemUptime))];
    return @{@"Overview": overview, @"Processor": cpu, @"Memory": Memory(), @"Graphics": Graphics(),
        @"Storage": Storage(), @"Displays": Displays(), @"Power": Power()};
}
@end
