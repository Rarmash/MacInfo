#import "../Models/Snapshot.h"
#import "../Models/Ownership.h"
#import "../Providers/SystemProvider.h"
#import <stdlib.h>

static BOOL Contains(NSString *text, NSString *value) { return [text rangeOfString:value].location != NSNotFound; }

static void Check(BOOL value, const char *description) {
    if (!value) { fprintf(stderr, "FAIL: %s\n", description); exit(EXIT_FAILURE); }
}

@interface MIFixture : NSObject <MIProvider> { BOOL _battery; }
@property(nonatomic) BOOL battery;
@end
@implementation MIFixture
@synthesize battery = _battery;
- (NSDictionary *)snapshot {
    return @{@"Overview": @[MIValue(@"Model", MIModelName(@"Unknown1,1"))],
        @"Processor": @[MIValue(@"Hardware architecture", MIHardwareArchitecture(NO, NO, @YES)),
            MIValue(@"CPU model", @"Intel Core 2 Duo"), MIValue(@"Physical cores", @2), MIValue(@"Process architecture", @"x86-64")],
        @"Memory": @[MIValue(@"Free pages", @0), MIStatus(@"Compressor footprint", MINotApplicable, nil)],
        @"Graphics": @[MIStatus(@"Metal devices", MINotApplicable, nil), MIValue(@"Renderer 1", @"Intel integrated"), MIValue(@"Renderer 2", @"AMD discrete")],
        @"Storage": @[MIValue(@"Volume 1", MIFileSystem(@"hfs")), MIValue(@"Volume 2", MIFileSystem(@"apfs"))],
        @"Displays": @[MIValue(@"Display 1", @"Built-in"), MIValue(@"Backing scale", @1), MIValue(@"Display 2", @"External or virtual")],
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
        Check([MIHardwareArchitecture(NO, YES, nil) isEqualToString:@"ARM64"], "translated hardware ISA");
        Check(MIBytes(1024, YES).length && MIBytes(1000, NO).length && MIDuration(3661).length, "formatting");
        Check(![MIStatus(@"VRAM", MINotApplicable, nil) textForDiagnostics:NO], "inapplicable is hidden");
        Check([[MIValue(@"Value", nil) textForDiagnostics:NO] isEqualToString:@"Unavailable"], "missing reading");
        Check([MIHardwareArchitecture(NO, NO, @NO) isEqualToString:@"i386"], "32-bit Intel hardware");
        Check([MIHardwareArchitecture(NO, NO, @YES) isEqualToString:@"x86-64"], "64-bit Intel hardware");
        Check(![MIBytes(8ULL << 30, YES) isEqualToString:MIBytes(0, YES)], "memory above 4 GiB");
        Check(![MIBytes(10000000000ULL, NO) isEqualToString:MIBytes(0, NO)], "storage above 4 GB");
        for (int attempt = 0; attempt < 8; attempt++) {
            @autoreleasepool {
                MIReading *sample = MIValue(@"Retained value", [NSMutableString stringWithString:@"sample"]);
                Check([sample.value isEqualToString:@"sample"], "reading owns its value");
                NSDictionary *refresh = [MIAutorelease([MISystemProvider new]) snapshot];
                Check([refresh count] >= 6, "repeated snapshot");
            }
        }
        MIFixture *fixture = MIAutorelease([MIFixture new]);
        Check(![MICategories(fixture.snapshot) containsObject:@"Power"], "desktop Power hidden");
        fixture.battery = YES;
        NSDictionary *snapshot = fixture.snapshot;
        NSString *normal = MIReport(snapshot, NO, @"legacy-intel");
        NSString *diagnostic = MIReport(snapshot, YES, @"legacy-intel");
        for (NSString *entry in @[@"Unknown1,1", @"Physical cores: 2", @"Intel Core 2 Duo", @"Backing scale: 1", @"AMD discrete",
            @"Intel integrated", @"Mac OS Extended (HFS+)", @"APFS", @"Display 2", @"Charge: 50%", @"Free pages: 0"])
            Check(Contains(normal, entry), entry.UTF8String);
        Check(!Contains(normal, @"fixture error") && Contains(diagnostic, @"fixture error"), "diagnostic error");
        Check(!Contains(normal, @"Metal devices") && Contains(diagnostic, @"Metal devices: Not applicable"), "pre-Metal platform");
        Check(!Contains(normal, @"Compressor footprint") && Contains(diagnostic, @"Compressor footprint: Not applicable"), "pre-Mavericks memory");
        Check(Contains(diagnostic, @"legacy-intel"), "diagnostic provenance");
        NSDictionary *live = [MIAutorelease([MISystemProvider new]) snapshot];
        Check(Contains(MIReport(live, YES, @"legacy-intel"),  [@"Process architecture: " stringByAppendingString:MIProcessArchitecture()]), "live process architecture");
        puts("Legacy Intel model, fixture and live-provider tests passed.");
    }
    return 0;
}
