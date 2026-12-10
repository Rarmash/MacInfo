#import <Foundation/Foundation.h>
#if defined(MI_TIGER)
typedef int NSInteger;
typedef unsigned int NSUInteger;
typedef float CGFloat;
#endif


typedef NSInteger MIState;
enum { MIAvailable, MIUnavailable, MINotApplicable, MIError };
@interface MIReading : NSObject {
    NSString *_label;
    NSString *_value;
    MIState _state;
}
@property(nonatomic, readonly, copy) NSString *label;
@property(nonatomic, readonly, copy) NSString *value;
@property(nonatomic, readonly) MIState state;
- (NSString *)textForDiagnostics:(BOOL)diagnostic;
@end

MIReading *MIValue(NSString *label, id value);
MIReading *MIStatus(NSString *label, MIState state, NSString *detail);
NSString *MIBytes(uint64_t bytes, BOOL memory);
NSString *MIDuration(NSTimeInterval seconds);
NSString *MIModelGeneration(NSString *identifier);
NSString *MIModelName(NSString *identifier);
NSString *MIFileSystem(NSString *identifier);
NSString *MIHardwareArchitecture(BOOL arm, BOOL translated, NSNumber *intel64);
NSString *MIProcessArchitecture(void);
NSArray *MICategories(NSDictionary *snapshot);
NSString *MIReport(NSDictionary *snapshot, BOOL diagnostic, NSString *profile);

@protocol MIProvider <NSObject>
- (NSDictionary *)snapshot;
@end
