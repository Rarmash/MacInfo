#import "Snapshot.h"
#import "Ownership.h"
#import <limits.h>
#import <math.h>
#if defined(MI_LEOPARD)
#import <sys/sysctl.h>
#endif

@interface MIReading ()
@property(nonatomic, readwrite, copy) NSString *label;
@property(nonatomic, readwrite, copy) NSString *value;
@property(nonatomic, readwrite) MIState state;
@end

@implementation MIReading
@synthesize state = _state;
#if defined(MI_TIGER)
MI_TIGER_ACCESSORS(NSString *, label, setLabel, _label, copy)
MI_TIGER_ACCESSORS(NSString *, value, setValue, _value, copy)
#else
@synthesize label = _label, value = _value;
#endif

#if !__has_feature(objc_arc)
- (void)dealloc {
    [_label release];
    [_value release];
    [super dealloc];
}
#endif

- (NSString *)textForDiagnostics:(BOOL)diagnostic {
    switch (self.state) {
        case MIAvailable: return self.value;
        case MIUnavailable: return @"Unavailable";
        case MINotApplicable: return diagnostic ? @"Not applicable" : nil;
        case MIError: return diagnostic ? [@"Error: " stringByAppendingString:self.value] : MIUTF8("Couldn\xE2\x80\x99t read this value");
    }
    return nil;
}
@end

MIReading *MIStatus(NSString *label, MIState state, NSString *detail) {
    MIReading *reading = MIAutorelease([MIReading new]);
    reading.label = label;
    reading.state = state;
    reading.value = detail ?: @"";
    return reading;
}

MIReading *MIValue(NSString *label, id value) {
    return MIStatus(label, value ? MIAvailable : MIUnavailable, [value description]);
}

NSString *MIBytes(uint64_t bytes, BOOL memory) {
#if !defined(__i386__) && !defined(MI_LEOPARD)
    if (@available(macOS 10.8, *)) {
        return [NSByteCountFormatter stringFromByteCount:MIN(bytes, (uint64_t)INT64_MAX)
            countStyle:memory ? NSByteCountFormatterCountStyleMemory : NSByteCountFormatterCountStyleFile];
    }
#endif
    const double radix = memory ? 1024 : 1000;
    NSArray *units = memory ? [NSArray arrayWithObjects:@"B", @"KiB", @"MiB", @"GiB", @"TiB", @"PiB", @"EiB", nil]
                            : [NSArray arrayWithObjects:@"B", @"KB", @"MB", @"GB", @"TB", @"PB", @"EB", nil];
    double value = bytes;
    NSUInteger unit = 0;
    while (value >= radix && unit + 1 < units.count) { value /= radix; unit++; }
    return [NSString localizedStringWithFormat:@"%.3g %@", value, [units objectAtIndex:unit]];
}

NSString *MIDuration(NSTimeInterval seconds) {
    if (!isfinite(seconds) || seconds < 0 || seconds >= (double)INT64_MAX) return nil;
#if !defined(__i386__) && !defined(MI_LEOPARD)
    if (@available(macOS 10.10, *)) {
    NSDateComponentsFormatter *format = MIAutorelease([NSDateComponentsFormatter new]);
    format.allowedUnits = NSCalendarUnitDay | NSCalendarUnitHour | NSCalendarUnitMinute | NSCalendarUnitSecond;
    format.unitsStyle = NSDateComponentsFormatterUnitsStyleAbbreviated;
    return [format stringFromTimeInterval:seconds];
    }
#endif
    unsigned long long total = (unsigned long long)seconds;
    if (total >= 86400) return [NSString stringWithFormat:@"%llud %02lluh %02llum", total / 86400, total / 3600 % 24, total / 60 % 60];
    return [NSString stringWithFormat:@"%llu:%02llu:%02llu", total / 3600, total / 60 % 60, total % 60];
}

NSString *MIModelGeneration(NSString *identifier) {
    if (!identifier) return nil;
    NSDictionary *catalog = [NSDictionary
        dictionaryWithObjectsAndKeys:@"2018", @"Macmini8,1", @"Late 2014", @"Macmini7,1",
                                     @"Retina, 13-inch, 2018", @"MacBookAir8,1", @"Retina, 13-inch, 2019",
                                     @"MacBookAir8,2", @"Mid 2011", @"Macmini5,1", @"Mid 2011", @"Macmini5,2",
                                     @"Mid 2011", @"Macmini5,3", @"Late 2012", @"Macmini6,1", @"Late 2012",
                                     @"Macmini6,2", @"13-inch, 2006", @"MacBook1,1", @"2006", @"Macmini1,1",
                                     @"11-inch, Mid 2012", @"MacBookAir5,1", @"13-inch, Mid 2012",
                                     @"MacBookAir5,2", @"2005 (Dual Core)", @"PowerMac11,2", @"2005",
                                     @"PowerBook5,8", nil];
    return [catalog objectForKey:identifier];
}

static BOOL MIModelSuffix(NSString *suffix) {
    NSScanner *scanner = [NSScanner scannerWithString:suffix];
    scanner.charactersToBeSkipped = nil;
    NSCharacterSet *digits = [NSCharacterSet characterSetWithCharactersInString:@"0123456789"];
    return [scanner scanCharactersFromSet:digits intoString:NULL] &&
        [scanner scanString:@"," intoString:NULL] &&
        [scanner scanCharactersFromSet:digits intoString:NULL] && scanner.isAtEnd;
}

NSString *MIModelName(NSString *identifier) {
    if ([identifier isEqualToString:@"PowerMac1,1"]) return @"Power Macintosh G3";
    if ([identifier isEqualToString:@"PowerMac5,1"]) return @"Power Mac G4 Cube";
    if ([identifier isEqualToString:@"PowerBook3,1"]) return @"PowerBook G3";
    if ([identifier isEqualToString:@"PowerMac3,1"]) return @"Power Mac G4";
    if ([identifier isEqualToString:@"PowerMac4,1"]) return @"iMac G3";
    if ([identifier isEqualToString:@"PowerMac4,2"]) return @"iMac G4";
    if ([identifier isEqualToString:@"PowerMac4,4"]) return @"eMac";
    if ([identifier isEqualToString:@"PowerBook3,2"]) return @"PowerBook G4";
    if ([identifier isEqualToString:@"PowerBook4,1"]) return @"iBook G3";
    if ([identifier isEqualToString:@"PowerMac11,2"]) return @"Power Mac G5";
    if ([identifier isEqualToString:@"PowerBook5,8"]) return @"PowerBook G4";
    if ([identifier isEqualToString:@"PowerMac10,1"] || [identifier isEqualToString:@"PowerMac10,2"]) return @"Mac mini G4";

    NSArray *families = [NSArray arrayWithObjects:@"MacBookPro", @"MacBookAir", @"MacBook", @"Macmini", @"iMacPro", @"iMac", @"MacPro", @"VirtualMac", nil];
    NSArray *names = [NSArray arrayWithObjects:@"MacBook Pro", @"MacBook Air", @"MacBook", @"Mac mini", @"iMac Pro", @"iMac", @"Mac Pro", @"Virtual Mac", nil];
    for (NSUInteger index = 0; index < families.count; index++) {
        NSString *prefix = [families objectAtIndex:index];
        if ([identifier hasPrefix:prefix] &&
            MIModelSuffix([identifier substringFromIndex:prefix.length])) return [names objectAtIndex:index];
    }
    return identifier ?: @"Mac";
}

NSString *MIFileSystem(NSString *identifier) {
    if ([identifier isEqualToString:@"hfs"]) return @"Mac OS Extended (HFS+)";
    if ([identifier isEqualToString:@"apfs"]) return @"APFS";
    return identifier;
}

NSString *MIHardwareArchitecture(BOOL arm, BOOL translated, NSNumber *intel64) {
#if defined(__ppc__) || defined(__ppc64__)
    (void)arm;
    (void)translated;
    (void)intel64;
    int64_t capability = 0;
    size_t size = sizeof(capability);
    if (sysctlbyname("hw.optional.64bitops", &capability, &size, NULL, 0) == 0 && size == sizeof(int)) {
        int flag;
        memcpy(&flag, &capability, sizeof(flag));
        return flag ? @"PowerPC 64-bit" : @"PowerPC";
    }
#if defined(__ppc64__)
    return MIProcessArchitecture();
#else
    return nil;
#endif
#else
    if (arm || translated) return @"ARM64";
    if (intel64) return intel64.boolValue ? @"x86-64" : @"i386";
#if defined(__x86_64__)
    return @"x86-64";
#else
    return nil;
#endif
#endif
}

NSString *MIProcessArchitecture(void) {
#if defined(__ppc64__)
    return @"PowerPC 64-bit";
#elif defined(__ppc__)
    return @"PowerPC";
#elif defined(__i386__)
    return @"i386";
#else
    return @"x86-64";
#endif
}

NSArray *MICategories(NSDictionary *snapshot) {
    NSMutableArray *names = [NSMutableArray arrayWithArray:[NSArray arrayWithObjects:@"Overview", @"Processor", @"Memory", @"Graphics", @"Storage", @"Displays", nil]];
    if ([[snapshot objectForKey:@"Power"] count]) [names addObject:@"Power"];
    return names;
}

NSString *MIReport(NSDictionary *snapshot, BOOL diagnostic, NSString *profile) {
    NSMutableString *report = [NSMutableString stringWithString:diagnostic ? @"MacInfo Diagnostic Summary\n" : @"MacInfo System Summary\n"];
    NSDictionary *info = NSBundle.mainBundle.infoDictionary;
    if ([info objectForKey:@"CFBundleShortVersionString"])
        [report appendFormat:@"Version %@ (%@)\n", [info objectForKey:@"CFBundleShortVersionString"], [info objectForKey:@"CFBundleVersion"]];
    if (diagnostic) [report appendFormat:@"Build profile: %@\n", profile];
    NSEnumerator *names = [MICategories(snapshot) objectEnumerator];
    NSString *name;
    while ((name = [names nextObject])) {
        [report appendFormat:@"\n%@\n", name];
        NSEnumerator *readings = [[snapshot objectForKey:name] objectEnumerator];
        MIReading *reading;
        while ((reading = [readings nextObject])) {
            NSString *text = [reading textForDiagnostics:diagnostic];
            if (text) [report appendFormat:@"%@: %@\n", reading.label, text];
        }
    }
    return report;
}
