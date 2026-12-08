#import "Snapshot.h"
#import <limits.h>
#import <math.h>

@interface MIReading ()
@property(nonatomic, readwrite, copy) NSString *label;
@property(nonatomic, readwrite, copy) NSString *value;
@property(nonatomic, readwrite) MIState state;
@end

@implementation MIReading
- (NSString *)textForDiagnostics:(BOOL)diagnostic {
    switch (self.state) {
        case MIAvailable: return self.value;
        case MIUnavailable: return @"Unavailable";
        case MINotApplicable: return diagnostic ? @"Not applicable" : nil;
        case MIError: return diagnostic ? [@"Error: " stringByAppendingString:self.value] : @"Couldn’t read this value";
    }
    return nil;
}
@end

MIReading *MIStatus(NSString *label, MIState state, NSString *detail) {
    MIReading *reading = [MIReading new];
    reading.label = label;
    reading.state = state;
    reading.value = detail ?: @"";
    return reading;
}

MIReading *MIValue(NSString *label, id value) {
    return MIStatus(label, value ? MIAvailable : MIUnavailable, [value description]);
}

NSString *MIBytes(uint64_t bytes, BOOL memory) {
    if (@available(macOS 10.8, *)) {
        return [NSByteCountFormatter stringFromByteCount:MIN(bytes, INT64_MAX)
            countStyle:memory ? NSByteCountFormatterCountStyleMemory : NSByteCountFormatterCountStyleFile];
    }
    const double radix = memory ? 1024 : 1000;
    NSArray *units = memory ? @[@"B", @"KiB", @"MiB", @"GiB", @"TiB", @"PiB", @"EiB"]
                            : @[@"B", @"KB", @"MB", @"GB", @"TB", @"PB", @"EB"];
    double value = bytes;
    NSUInteger unit = 0;
    while (value >= radix && unit + 1 < units.count) { value /= radix; unit++; }
    return [NSString localizedStringWithFormat:@"%.3g %@", value, [units objectAtIndex:unit]];
}

NSString *MIDuration(NSTimeInterval seconds) {
    if (!isfinite(seconds) || seconds < 0 || seconds >= (double)LLONG_MAX) return nil;
    if (@available(macOS 10.10, *)) {
    NSDateComponentsFormatter *format = [NSDateComponentsFormatter new];
    format.allowedUnits = NSCalendarUnitDay | NSCalendarUnitHour | NSCalendarUnitMinute | NSCalendarUnitSecond;
    format.unitsStyle = NSDateComponentsFormatterUnitsStyleAbbreviated;
    return [format stringFromTimeInterval:seconds];
    }
    unsigned long long total = (unsigned long long)seconds;
    if (total >= 86400) return [NSString stringWithFormat:@"%llud %02lluh %02llum", total / 86400, total / 3600 % 24, total / 60 % 60];
    return [NSString stringWithFormat:@"%llu:%02llu:%02llu", total / 3600, total / 60 % 60, total % 60];
}

NSString *MIModelGeneration(NSString *identifier) {
    if (!identifier) return nil;
    NSDictionary *catalog = @{@"Macmini8,1": @"2018", @"Macmini7,1": @"Late 2014",
        @"MacBookAir8,1": @"Retina, 13-inch, 2018", @"MacBookAir8,2": @"Retina, 13-inch, 2019",
        @"Macmini5,1": @"Mid 2011", @"Macmini5,2": @"Mid 2011", @"Macmini5,3": @"Mid 2011",
        @"Macmini6,1": @"Late 2012", @"Macmini6,2": @"Late 2012",
        @"MacBookAir5,1": @"11-inch, Mid 2012", @"MacBookAir5,2": @"13-inch, Mid 2012"};
    return [catalog objectForKey:identifier];
}

NSString *MIModelName(NSString *identifier) {
    NSArray *families = @[@"MacBookPro", @"MacBookAir", @"MacBook", @"Macmini", @"iMacPro", @"iMac", @"MacPro", @"VirtualMac"];
    NSArray *names = @[@"MacBook Pro", @"MacBook Air", @"MacBook", @"Mac mini", @"iMac Pro", @"iMac", @"Mac Pro", @"Virtual Mac"];
    for (NSUInteger index = 0; index < families.count; index++) {
        NSString *prefix = [families objectAtIndex:index];
        if ([identifier hasPrefix:prefix] &&
            [[identifier substringFromIndex:prefix.length] rangeOfString:@"^[0-9]+,[0-9]+$"
                options:NSRegularExpressionSearch].location != NSNotFound) return [names objectAtIndex:index];
    }
    return identifier ?: @"Mac";
}

NSString *MIFileSystem(NSString *identifier) {
    if ([identifier isEqualToString:@"hfs"]) return @"Mac OS Extended (HFS+)";
    if ([identifier isEqualToString:@"apfs"]) return @"APFS";
    return identifier;
}

NSString *MIHardwareArchitecture(BOOL arm, BOOL translated) {
    return arm || translated ? @"ARM64" : @"x86-64";
}

NSArray<NSString *> *MICategories(NSDictionary *snapshot) {
    NSMutableArray *names = [@[@"Overview", @"Processor", @"Memory", @"Graphics", @"Storage", @"Displays"] mutableCopy];
    if ([[snapshot objectForKey:@"Power"] count]) [names addObject:@"Power"];
    return names;
}

NSString *MIReport(NSDictionary *snapshot, BOOL diagnostic, NSString *profile) {
    NSMutableString *report = [NSMutableString stringWithString:diagnostic ? @"MacInfo Diagnostic Summary\n" : @"MacInfo System Summary\n"];
    NSDictionary *info = NSBundle.mainBundle.infoDictionary;
    if ([info objectForKey:@"CFBundleShortVersionString"])
        [report appendFormat:@"Version %@ (%@)\n", [info objectForKey:@"CFBundleShortVersionString"], [info objectForKey:@"CFBundleVersion"]];
    if (diagnostic) [report appendFormat:@"Build profile: %@\n", profile];
    for (NSString *name in MICategories(snapshot)) {
        [report appendFormat:@"\n%@\n", name];
        for (MIReading *reading in [snapshot objectForKey:name]) {
            NSString *text = [reading textForDiagnostics:diagnostic];
            if (text) [report appendFormat:@"%@: %@\n", reading.label, text];
        }
    }
    return report;
}
