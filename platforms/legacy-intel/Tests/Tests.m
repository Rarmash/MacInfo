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
    return [NSDictionary
        dictionaryWithObjectsAndKeys:
            [NSArray arrayWithObjects:MIValue(@"Model", MIModelName(@"Unknown1,1")), nil], @"Overview",
            [NSArray arrayWithObjects:MIValue(@"Hardware architecture",
                                              MIHardwareArchitecture(NO, NO, [NSNumber numberWithBool:YES])),
                                      MIValue(@"CPU model", @"Intel Core 2 Duo"),
                                      MIValue(@"Physical cores", [NSNumber numberWithInt:2]),
                                      MIValue(@"Process architecture", @"x86-64"), nil],
            @"Processor",
            [NSArray arrayWithObjects:MIValue(@"Free pages", [NSNumber numberWithInt:0]),
                                      MIStatus(@"Compressor footprint", MINotApplicable, nil), nil],
            @"Memory",
            [NSArray arrayWithObjects:MIStatus(@"Metal devices", MINotApplicable, nil),
                                      MIValue(@"Renderer 1", @"Intel integrated"),
                                      MIValue(@"Renderer 2", @"AMD discrete"), nil],
            @"Graphics",
            [NSArray arrayWithObjects:MIValue(@"Volume 1", MIFileSystem(@"hfs")),
                                      MIValue(@"Volume 2", MIFileSystem(@"apfs")), nil],
            @"Storage",
            [NSArray arrayWithObjects:MIValue(@"Display 1", @"Built-in"),
                                      MIValue(@"Backing scale", [NSNumber numberWithInt:1]),
                                      MIValue(@"Display 2", @"External or virtual"), nil],
            @"Displays",
            self.battery ? [NSArray arrayWithObjects:MIValue(@"Charge", @"50%"),
                                                     MIStatus(@"Cycle count", MIError, @"fixture error"), nil]
                         : [NSArray array],
            @"Power", nil];
}
@end

int main(void) {
#if defined(MI_LEOPARD)
    NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init];
#else
    @autoreleasepool {
#endif
        Check([MIModelName(@"MacBookPro14,1") isEqualToString:@"MacBook Pro"], "known family");
        Check([MIModelGeneration(@"Macmini8,1") isEqualToString:@"2018"], "verified generation");
        Check([MIModelName(@"PowerMac11,2") isEqualToString:@"Power Mac G5"], "Power Mac G5 model");
        Check([MIModelName(@"PowerBook5,8") isEqualToString:@"PowerBook G4"], "PowerBook G4 model");
        Check([MIModelName(@"PowerMac10,2") isEqualToString:@"Mac mini G4"], "Mac mini G4 model");
        Check([MIModelName(@"PowerMac1,1") isEqualToString:@"Power Macintosh G3"], "Power Macintosh G3 family");
        Check([MIModelName(@"PowerMac5,1") isEqualToString:@"Power Mac G4 Cube"], "Cube family");
        Check([MIModelName(@"PowerBook3,1") isEqualToString:@"PowerBook G3"], "PowerBook G3 family");
        Check([MIModelName(@"PowerMac4,4") isEqualToString:@"eMac"], "eMac family");
        Check(!MIModelGeneration(@"Mac999,9"), "unknown generation");
        Check([MIModelName(@"Mac999,9") isEqualToString:@"Mac999,9"], "unknown identifier preserved");
#if defined(__i386__) || defined(__x86_64__)
        Check([MIHardwareArchitecture(NO, YES, nil) isEqualToString:@"ARM64"], "translated hardware ISA");
#endif
        Check(MIBytes(1024, YES).length && MIBytes(1000, NO).length && MIDuration(3661).length, "formatting");
        Check(![MIStatus(@"VRAM", MINotApplicable, nil) textForDiagnostics:NO], "inapplicable is hidden");
        Check([[MIValue(@"Value", nil) textForDiagnostics:NO] isEqualToString:@"Unavailable"], "missing reading");
#if defined(__i386__) || defined(__x86_64__)
        Check([MIHardwareArchitecture(NO, NO, [NSNumber numberWithBool:NO]) isEqualToString:@"i386"], "32-bit Intel hardware");
        Check([MIHardwareArchitecture(NO, NO, [NSNumber numberWithBool:YES]) isEqualToString:@"x86-64"], "64-bit Intel hardware");
#endif
        Check(![MIBytes(8ULL << 30, YES) isEqualToString:MIBytes(0, YES)], "memory above 4 GiB");
        Check(![MIBytes(10000000000ULL, NO) isEqualToString:MIBytes(0, NO)], "storage above 4 GB");
        for (int attempt = 0; attempt < 8; attempt++) {
#if defined(MI_LEOPARD)
            NSAutoreleasePool *iteration = [[NSAutoreleasePool alloc] init];
#else
            @autoreleasepool {
#endif
                MIReading *sample = MIValue(@"Retained value", [NSMutableString stringWithString:@"sample"]);
                Check([sample.value isEqualToString:@"sample"], "reading owns its value");
                NSDictionary *refresh = [MIAutorelease([MISystemProvider new]) snapshot];
                Check([refresh count] >= 6, "repeated snapshot");
#if defined(MI_LEOPARD)
            [iteration release];
#else
            }
#endif
        }
        MIFixture *fixture = MIAutorelease([MIFixture new]);
        Check(![MICategories(fixture.snapshot) containsObject:@"Power"], "desktop Power hidden");
        fixture.battery = YES;
        NSDictionary *snapshot = fixture.snapshot;
        NSString *normal = MIReport(snapshot, NO, @"legacy-intel");
        NSString *diagnostic = MIReport(snapshot, YES, @"legacy-intel");
        NSEnumerator *entries = [[NSArray arrayWithObjects:@"Unknown1,1", @"Physical cores: 2", @"Intel Core 2 Duo",
                                       @"Backing scale: 1", @"AMD discrete", @"Intel integrated",
                                       @"Mac OS Extended (HFS+)", @"APFS", @"Display 2", @"Charge: 50%",
                                       @"Free pages: 0", nil] objectEnumerator];
        NSString *entry;
        while ((entry = [entries nextObject]))
            Check(Contains(normal, entry), entry.UTF8String);
        Check(!Contains(normal, @"fixture error") && Contains(diagnostic, @"fixture error"), "diagnostic error");
        Check(!Contains(normal, @"Metal devices") && Contains(diagnostic, @"Metal devices: Not applicable"), "pre-Metal platform");
        Check(!Contains(normal, @"Compressor footprint") && Contains(diagnostic, @"Compressor footprint: Not applicable"), "pre-Mavericks memory");
        Check(Contains(diagnostic, @"legacy-intel"), "diagnostic provenance");
        NSDictionary *tiger = [NSDictionary dictionaryWithObjectsAndKeys:
            [NSArray arrayWithObjects:MIValue(@"Processor", @"PowerPC G3"),
                                      MIValue(@"AltiVec", @"No"), nil], @"Processor",
            [NSArray arrayWithObjects:MIValue(@"Transport", @"FireWire"),
                                      MIValue(@"Filesystem", MIFileSystem(@"hfs")),
                                      MIValue(@"Allocation capacity", MIBytes(10000000000ULL, NO)), nil], @"Storage",
            nil];
        NSString *tigerSummary = MIReport(tiger, NO, @"legacy-tiger");
        Check(Contains(tigerSummary, @"Processor: PowerPC G3") && Contains(tigerSummary, @"AltiVec: No"),
              "G3 without AltiVec in historical report fixture");
        Check(Contains(tigerSummary, @"Transport: FireWire") && Contains(tigerSummary, @"Filesystem: Mac OS Extended (HFS+)"),
              "historical storage transport and filesystem fixture");
        Check(Contains(tigerSummary, MIBytes(10000000000ULL, NO)), "historical allocation above 4 GB");

        NSDictionary *live = [MIAutorelease([MISystemProvider new]) snapshot];
        Check(Contains(MIReport(live, YES, @"legacy-intel"),  [@"Process architecture: " stringByAppendingString:MIProcessArchitecture()]), "live process architecture");
        const uint8_t bigEndian[] = {0x01, 0x23, 0x45, 0x67};
        const uint8_t littleEndian[] = {0x67, 0x45, 0x23, 0x01};
        uint32_t big, little;
        memcpy(&big, bigEndian, sizeof(big));
        memcpy(&little, littleEndian, sizeof(little));
        Check(CFSwapInt32BigToHost(big) == CFSwapInt32LittleToHost(little), "explicit byte order");
        puts("Legacy Intel model, fixture and live-provider tests passed.");
#if defined(MI_LEOPARD)
    [pool release];
#else
    }
#endif
    return 0;
}
