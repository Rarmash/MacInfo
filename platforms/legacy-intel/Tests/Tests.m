#import "../Models/Snapshot.h"
#import "../Providers/SystemProvider.h"
#import <stdlib.h>

static void Check(BOOL value, const char *description) {
    if (!value) { fprintf(stderr, "FAIL: %s\n", description); exit(EXIT_FAILURE); }
}

@interface MIFixture : NSObject <MIProvider>
@property(nonatomic) BOOL battery;
@end
@implementation MIFixture
- (NSDictionary *)snapshot {
    return @{@"Overview": @[MIValue(@"Model", MIModelName(@"Unknown1,1"))],
        @"Processor": @[MIValue(@"Hardware architecture", MIHardwareArchitecture(NO, NO)),
            MIValue(@"Physical cores", @4), MIValue(@"Process architecture", @"x86-64")],
        @"Memory": @[MIValue(@"Free pages", @0)],
        @"Graphics": @[MIValue(@"Metal devices", @0), MIValue(@"Renderer 1", @"Intel integrated"), MIValue(@"Renderer 2", @"AMD discrete")],
        @"Storage": @[MIValue(@"Volume 1", MIFileSystem(@"hfs")), MIValue(@"Volume 2", MIFileSystem(@"apfs"))],
        @"Displays": @[MIValue(@"Display 1", @"Built-in"), MIValue(@"Display 2", @"External or virtual")],
        @"Power": self.battery ? @[MIValue(@"Charge", @"50%"), MIStatus(@"Cycle count", MIError, @"fixture error")] : @[],
        };
}
@end

int main(void) {
    @autoreleasepool {
        Check([MIModelName(@"MacBookPro14,1") isEqualToString:@"MacBook Pro"], "known family");
        Check([MIModelGeneration(@"Macmini8,1") isEqualToString:@"2018"], "verified generation");
        Check(!MIModelGeneration(@"Mac999,9"), "unknown generation");
        Check([MIModelName(@"Mac999,9") isEqualToString:@"Mac999,9"], "unknown identifier preserved");
        Check([MIHardwareArchitecture(NO, YES) isEqualToString:@"ARM64"], "translated hardware ISA");
        Check(MIBytes(1024, YES).length && MIBytes(1000, NO).length && MIDuration(3661).length, "formatting");
        Check(![MIStatus(@"VRAM", MINotApplicable, nil) textForDiagnostics:NO], "inapplicable is hidden");
        Check([[MIValue(@"Value", nil) textForDiagnostics:NO] isEqualToString:@"Unavailable"], "missing reading");
        MIFixture *fixture = [MIFixture new];
        Check(![MICategories(fixture.snapshot) containsObject:@"Power"], "desktop Power hidden");
        fixture.battery = YES;
        NSDictionary *snapshot = fixture.snapshot;
        NSString *normal = MIReport(snapshot, NO, @"legacy-intel");
        NSString *diagnostic = MIReport(snapshot, YES, @"legacy-intel");
        for (NSString *entry in @[@"Unknown1,1", @"Physical cores: 4", @"Metal devices: 0", @"AMD discrete",
            @"Intel integrated", @"Mac OS Extended (HFS+)", @"APFS", @"Display 2", @"Charge: 50%", @"Free pages: 0"])
            Check([normal containsString:entry], entry.UTF8String);
        Check(![normal containsString:@"fixture error"] && [diagnostic containsString:@"fixture error"], "diagnostic error");
        Check([diagnostic containsString:@"legacy-intel"], "diagnostic provenance");
        NSDictionary *live = [[MISystemProvider new] snapshot];
        Check([MIReport(live, YES, @"legacy-intel") containsString:@"Process architecture: x86-64"], "live x86-64");
        puts("Legacy Intel model, fixture and live-provider tests passed.");
    }
    return 0;
}
