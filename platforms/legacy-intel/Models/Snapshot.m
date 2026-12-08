#import "Snapshot.h"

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
    return [NSByteCountFormatter stringFromByteCount:MIN(bytes, INT64_MAX)
        countStyle:memory ? NSByteCountFormatterCountStyleMemory : NSByteCountFormatterCountStyleFile];
}

NSString *MIDuration(NSTimeInterval seconds) {
    NSDateComponentsFormatter *format = [NSDateComponentsFormatter new];
    format.allowedUnits = NSCalendarUnitDay | NSCalendarUnitHour | NSCalendarUnitMinute | NSCalendarUnitSecond;
    format.unitsStyle = NSDateComponentsFormatterUnitsStyleAbbreviated;
    return [format stringFromTimeInterval:seconds];
}

NSString *MIModelGeneration(NSString *identifier) {
    if (!identifier) return nil;
    return @{@"Macmini8,1": @"2018", @"Macmini7,1": @"Late 2014",
        @"MacBookAir8,1": @"Retina, 13-inch, 2018", @"MacBookAir8,2": @"Retina, 13-inch, 2019"}[identifier];
}

NSString *MIModelName(NSString *identifier) {
    NSArray *families = @[@"MacBookPro", @"MacBookAir", @"MacBook", @"Macmini", @"iMacPro", @"iMac", @"MacPro", @"VirtualMac"];
    NSArray *names = @[@"MacBook Pro", @"MacBook Air", @"MacBook", @"Mac mini", @"iMac Pro", @"iMac", @"Mac Pro", @"Virtual Mac"];
    for (NSUInteger index = 0; index < families.count; index++) {
        NSString *prefix = families[index];
        if ([identifier hasPrefix:prefix] &&
            [[identifier substringFromIndex:prefix.length] rangeOfString:@"^[0-9]+,[0-9]+$"
                options:NSRegularExpressionSearch].location != NSNotFound) return names[index];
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
    if ([snapshot[@"Power"] count]) [names addObject:@"Power"];
    return names;
}

NSString *MIReport(NSDictionary *snapshot, BOOL diagnostic, NSString *profile) {
    NSMutableString *report = [NSMutableString stringWithString:diagnostic ? @"MacInfo Diagnostic Summary\n" : @"MacInfo System Summary\n"];
    NSDictionary *info = NSBundle.mainBundle.infoDictionary;
    if (info[@"CFBundleShortVersionString"])
        [report appendFormat:@"Version %@ (%@)\n", info[@"CFBundleShortVersionString"], info[@"CFBundleVersion"]];
    if (diagnostic) [report appendFormat:@"Build profile: %@\n", profile];
    for (NSString *name in MICategories(snapshot)) {
        [report appendFormat:@"\n%@\n", name];
        for (MIReading *reading in snapshot[name]) {
            NSString *text = [reading textForDiagnostics:diagnostic];
            if (text) [report appendFormat:@"%@: %@\n", reading.label, text];
        }
    }
    return report;
}
